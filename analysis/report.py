"""Build the run report: PNG figures + one self-contained report.html (images embedded).

    python analysis/report.py runs/<run> [--burn 30] [--stories 5]

Writes runs/<run>/report/*.png and runs/<run>/report/report.html. The page has three tabs
(URL hash #monde, #vie, #tableau):
  1. "Le monde et ses règles"  -> pages.model_page.render(run_path) (HTML fragment)
  2. "Une vie racontée"        -> pages.life_page.render(run_path, outdir) (HTML fragment)
  3. "Tableau de bord"         -> the panels below, each with a French reading guide.
If a page module is missing or raises, its tab shows a placeholder. Every panel is optional:
if a column or table is missing (or a panel fails), the panel is skipped with a note.
Cross-section panels pool person-years after the burn-in (first --burn simulated years).

CSS classes available to the page fragments: .eq (equation block), .note (callout),
.grid2 (two columns, one on narrow screens), table.data (clean table).
"""
from __future__ import annotations

import argparse
import base64
import html
import io
import os
import sys
import time
import traceback

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from load import (TRAITS, Run, binned_means, gini, group_mean,  # noqa: E402
                  group_stats, mobility_pairs, quantile_bins)

# ---------------------------------------------------------------------------- style
# categorical slots (fixed order, never cycled)
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN, VIOLET, RED = (
    "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948")
INK, INK2, MUTED, GRID, BURN = "#0b0b0b", "#52514e", "#8a8984", "#e6e5e0", "#f1f0ec"

plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 130, "font.size": 9.5, "axes.titlesize": 11,
    "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.labelcolor": INK2,
    "axes.edgecolor": "#b9b8b2", "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "xtick.color": INK2,
    "ytick.color": INK2, "lines.linewidth": 2.0, "legend.frameon": False,
    "figure.facecolor": "white", "axes.facecolor": "white",
})

TRAIT_FR = {"I": "Intelligence", "D": "Discipline", "A": "Ambition", "W": "Chaleur",
            "P": "Patience", "C": "Contentement", "G": "Engagement"}


class Skip(Exception):
    """Raised by a panel when its data is missing; the message is shown in the report."""


def need(table: dict, *cols):
    if not table:
        raise Skip("table absente")
    miss = [c for c in cols if c not in table]
    if miss:
        raise Skip(f"colonne(s) absente(s) : {', '.join(miss)}")


class Ctx:
    """Everything the panels share: the run, burn-in and the pooled cross-section."""

    def __init__(self, run: Run, burn: int):
        self.run = run
        self.burn = burn
        y = run.yearly
        self.y0 = int(y["year"].min()) if y else 0
        self.y1 = int(y["year"].max()) if y else 0
        self.cs_note = ""
        if y:
            m = (y["year"] >= self.y0 + burn) & (y["age"] >= 18) & (y["age"] < 65)
            if not m.any():
                m = (y["age"] >= 18) & (y["age"] < 65)
                self.cs_note = (f"Simulation plus courte que le rodage ({burn} ans) : les coupes transversales "
                                f"utilisent TOUTES les années.")
            self.cs = {k: v[m] for k, v in y.items()}
            self.cs_rank = run.wealth_rank[m]
        else:
            self.cs, self.cs_rank = {}, np.array([])

    def daily_by_year(self, col, how="mean"):
        d = self.run.daily
        need(d, "year", col)
        yr = np.floor(d["year"] + 1e-9).astype(int)
        u = np.unique(yr)
        v = d[col].astype(float)
        if how == "sum":
            return u, np.array([v[yr == k].sum() for k in u])
        return group_mean(yr, v)

    def shade_burn(self, ax):
        if self.burn > 0:
            ax.axvspan(self.y0, self.y0 + self.burn, color=BURN, zorder=0, lw=0)


# ---------------------------------------------------------------------------- text helpers
def fr(x, d=2) -> str:
    """French number formatting: 0,72 ; 1 234."""
    try:
        if x is None or not np.isfinite(x):
            return "n.d."
    except TypeError:
        return str(x)
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


def pct(x, d=0) -> str:
    return fr(100 * x, d) + " %"


def G(montre: str, regarder: str, voit: str) -> dict:
    """Reading guide under a panel: what it shows / what to look at / what we see here."""
    return {"montre": montre, "regarder": regarder, "voit": voit}


ECHO = ("Les vagues sont des échos démographiques de la cohorte fondatrice : tous les fondateurs ont 18–40 ans "
        "à l'année 0, leurs enfants naissent donc à peu près en même temps, puis leurs petits-enfants, etc.")
BURN_TXT = "La zone grisée est le rodage (« burn-in »), exclu des statistiques transversales."


def _plain(v, _pos=None):
    if v == 0:
        return "0"
    if 1 <= abs(v) < 1e7:
        return f"{v:,.0f}".replace(",", " ")
    if 1e-3 <= abs(v) < 1:
        return f"{v:.3g}".replace(".", ",")
    return f"{v:.0e}"


def logaxis(ax, which="x"):
    """Log scale with plain-number tick labels (1, 10, 100 ... instead of 10^k)."""
    from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter
    axis = ax.xaxis if which == "x" else ax.yaxis
    (ax.set_xscale if which == "x" else ax.set_yscale)("log")
    lo, hi = (ax.get_xlim() if which == "x" else ax.get_ylim())
    decades = np.log10(max(hi, 1e-300)) - np.log10(max(lo, 1e-300))
    subs = (1.0, 2.0, 5.0) if decades < 3 else (1.0,)
    axis.set_major_locator(LogLocator(base=10, subs=subs, numticks=12))
    axis.set_major_formatter(FuncFormatter(_plain))
    axis.set_minor_formatter(NullFormatter())


# ---------------------------------------------------------------------------- time series
def fig_population(ctx: Ctx):
    d = ctx.run.daily
    need(d, "year", "n_children", "n_workers", "n_retired")
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 3.8))
    yrs, c = ctx.daily_by_year("n_children")
    _, w = ctx.daily_by_year("n_workers")
    _, r = ctx.daily_by_year("n_retired")
    a1.stackplot(yrs, c, w, r, colors=[AQUA, BLUE, YELLOW], labels=["enfants (< 18 ans)", "actifs", "retraités"],
                 edgecolor="white", linewidth=0.6)
    a1.set(title="Population par âge de la vie", xlabel="année simulée", ylabel="personnes (moyenne annuelle)")
    a1.legend(loc="upper left", fontsize=8)
    b = de = ds = np.zeros_like(c)
    if "births" in d and "deaths" in d:
        _, b = ctx.daily_by_year("births", "sum")
        _, de = ctx.daily_by_year("deaths", "sum")
        ds = ctx.daily_by_year("deaths_starvation", "sum")[1] if "deaths_starvation" in d else np.zeros_like(de)
        a2.bar(yrs - 0.2, b, width=0.4, color=AQUA, label="naissances")
        a2.bar(yrs + 0.2, de - ds, width=0.4, color=INK2, label="décès : vieillesse")
        a2.bar(yrs + 0.2, ds, width=0.4, bottom=de - ds, color=RED, label="décès : famine")
        a2.set(title="Naissances et décès par an", xlabel="année simulée", ylabel="événements par an")
        a2.legend(loc="upper left", fontsize=8)
    else:
        a2.set_visible(False)
    fig.tight_layout()
    pop = c + w + r
    voit = (f"{fr(pop[0], 0)} personnes à l'année {yrs[0]}, {fr(pop[-1], 0)} à la fin (maximum {fr(pop.max(), 0)} "
            f"en année {int(yrs[int(np.argmax(pop))])}) ; pic d'enfants en année {int(yrs[int(np.argmax(c))])}. "
            f"Au total {fr(b.sum(), 0)} naissances et {fr(de.sum(), 0)} décès, dont {fr(ds.sum(), 0)} de famine.")
    return fig, G("À gauche, le nombre de personnes vivantes chaque année, empilé par âge de la vie (enfants, "
                  "actifs de 18 à 64 ans, retraités). À droite, une barre = les naissances (vert) ou les décès "
                  "(gris : vieillesse, rouge : famine) de l'année.",
                  "La forme en vagues et l'équilibre naissances / décès. " + ECHO, voit)


def fig_wellbeing(ctx: Ctx):
    panels = [("mean_H", "Bonheur moyen H", "H (0–1)", BLUE),
              ("__gini", "Gini de l'argent par personne", "Gini (0 = égalité parfaite)", ORANGE),
              ("mean_effort", "Effort moyen (actifs)", "effort e (0–1)", VIOLET),
              ("mean_skill", "Compétence moyenne (actifs)", "compétence S (0–1)", AQUA),
              ("mean_wage", "Salaire journalier moyen (actifs)", "argent par jour", GREEN),
              ("mean_lambda", "Prix fictif de l'argent λ (moyenne)", "λ (bonheur par pièce)", MAGENTA)]
    fig, axes = plt.subplots(2, 3, figsize=(12, 6.2))
    series = {}
    for ax, (col, title, ylab, color) in zip(axes.flat, panels):
        try:
            if col == "__gini":
                y = ctx.run.yearly
                need(y, "year", "money_pc")
                u = np.unique(y["year"])
                v = np.array([gini(y["money_pc"][y["year"] == k]) for k in u])
            else:
                u, v = ctx.daily_by_year(col)
        except Skip as s:
            ax.text(0.5, 0.5, f"{title}\n(absent : {s})", ha="center", va="center", transform=ax.transAxes,
                    color=MUTED)
            ax.set_axis_off()
            continue
        ctx.shade_burn(ax)
        ax.plot(u, v, color=color)
        ax.set(title=title, xlabel="année simulée", ylabel=ylab)
        series[col] = (u, v)
    if not series:
        raise Skip("aucune série de bien-être")
    fig.tight_layout()

    def after(col):
        u, v = series[col]
        return v[u >= ctx.y0 + ctx.burn]

    parts = []
    if "mean_H" in series and len(after("mean_H")):
        h = after("mean_H")
        parts.append(f"après rodage, le bonheur moyen oscille entre {fr(h.min())} et {fr(h.max())}")
    if "__gini" in series:
        g = series["__gini"][1]
        parts.append(f"Gini final {fr(g[-1])} (maximum {fr(np.nanmax(g))})")
    if "mean_effort" in series:
        parts.append(f"effort moyen final {fr(series['mean_effort'][1][-1])}")
    if "mean_lambda" in series:
        lv = series["mean_lambda"][1]
        parts.append(f"λ entre {fr(np.nanmin(lv), 3)} et {fr(np.nanmax(lv), 3)}")
    return fig, G("Six moyennes annuelles au cours du temps. λ = « prix fictif de l'argent » : ce que vaut une "
                  "pièce de plus pour le ménage, en unités de bonheur (λ élevé = ménage pauvre). " + BURN_TXT,
                  "Les mouvements communs : quand λ monte (plus de ménages pauvres), l'effort monte et le bonheur "
                  "baisse. " + ECHO,
                  ("Ici : " + " ; ".join(parts) + ".") if parts else "")


def fig_money(ctx: Ctx):
    d = ctx.run.daily
    need(d, "year", "total_money")
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 3.8))
    u, tm = ctx.daily_by_year("total_money")
    ctx.shade_burn(a1)
    a1.plot(u, tm, color=BLUE)
    a1.set(title="Argent total des ménages", xlabel="année simulée", ylabel="argent (stock, moyenne annuelle)")
    a1.set_ylim(bottom=0)
    flows = [("wages", "salaires (entrée)", GREEN), ("pensions", "retraites (entrée)", AQUA),
             ("food_spend", "dépenses de nourriture", ORANGE), ("comfort_spend", "dépenses de confort", VIOLET),
             ("estate_lost", "héritages perdus", RED)]
    ctx.shade_burn(a2)
    last = {}
    for col, lab, c in flows:
        if col in d:
            uu, v = ctx.daily_by_year(col, "sum")
            last[col] = v[-2] if len(v) > 1 else v[-1]  # last complete year
            if col == "estate_lost" and not np.any(v):
                continue
            a2.plot(uu, v, color=c, label=lab)
    a2.set(title="Flux d'argent par an", xlabel="année simulée", ylabel="argent par an")
    a2.legend(fontsize=8, loc="upper left")
    fig.tight_layout()
    inn = last.get("wages", 0) + last.get("pensions", 0)
    out = last.get("food_spend", 0) + last.get("comfort_spend", 0)
    return fig, G("À gauche, la somme de l'argent de tous les ménages. À droite, l'argent qui entre chaque année "
                  "(salaires et retraites, payés de l'extérieur) et qui sort (achats de nourriture et de confort).",
                  "Entrées > sorties : l'argent total monte (épargne) ; sinon il baisse. " + BURN_TXT,
                  f"Argent total : {fr(tm[0], 0)} au début, {fr(tm[-1], 0)} à la fin. Dernière année complète : "
                  f"entrées {fr(inn, 0)}, sorties {fr(out, 0)} (dont nourriture {fr(last.get('food_spend', 0), 0)}).")


# ---------------------------------------------------------------------------- demography
def fig_pyramid(ctx: Ctx):
    y = ctx.run.yearly
    need(y, "year", "age", "sex")
    m = y["year"] == ctx.y1
    age, sex = y["age"][m], y["sex"][m]
    bins = np.arange(0, max(100, int(age.max()) + 5) + 1, 5)
    f, _ = np.histogram(age[sex == 0], bins)
    mm, _ = np.histogram(age[sex == 1], bins)
    fig, ax = plt.subplots(figsize=(6.5, 5))
    ax.barh(bins[:-1] + 2.5, -f, height=4.4, color=MAGENTA, label="femmes")
    ax.barh(bins[:-1] + 2.5, mm, height=4.4, color=BLUE, label="hommes")
    lim = max(f.max(), mm.max(), 1) * 1.1
    ax.set_xlim(-lim, lim)
    ticks = ax.get_xticks()
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{abs(int(t))}" for t in ticks])
    R = ctx.run.param("R", 65)
    ax.axhline(R, color=MUTED, lw=1, ls="--")
    ax.text(lim * 0.98, R + 1, f"âge de la retraite ({R})", ha="right", fontsize=8, color=MUTED)
    ax.set(title=f"Pyramide des âges, fin de l'année {ctx.y1}", xlabel="personnes (femmes ← | → hommes)",
           ylabel="âge (années)")
    ax.legend(loc="upper right", fontsize=8)
    fig.tight_layout()
    nf, nm = int((sex == 0).sum()), int((sex == 1).sum())
    return fig, G("Une barre = le nombre de personnes vivantes dans une tranche d'âge de 5 ans à la dernière "
                  "année ; femmes à gauche, hommes à droite.",
                  "Le sexe ne sert qu'à former les couples (sexe opposé) et aux naissances (femme de 20 à 42 ans) : "
                  "aucune différence de salaire, de mortalité ni de comportement. La pyramide doit donc être "
                  "symétrique, au bruit près. Bosses et creux = échos de la cohorte fondatrice.",
                  f"{fr(nm, 0)} hommes et {fr(nf, 0)} femmes (part d'hommes : {pct(nm / max(nm + nf, 1), 1)}).")


def fig_survival(ctx: Ctx):
    run = ctx.run
    y = run.yearly
    dth = run.ev("death")
    need(y, "age")
    if not dth or len(dth["value"]) == 0:
        raise Skip("aucun décès")
    a_G = float(run.param("mortality.a_G", np.nan))
    b_G = float(run.param("mortality.b_G", np.nan))
    amax = int(max(y["age"].max(), dth["value"].max())) + 1
    ages = np.arange(amax + 1)
    exposure = np.bincount(y["age"].astype(int).clip(0), minlength=amax + 1)[: amax + 1].astype(float)
    dage = np.floor(dth["value"]).astype(int).clip(0, amax)
    deaths = np.bincount(dage, minlength=amax + 1).astype(float)
    exposure = exposure + 0.5 * deaths  # people who die during the year are not in its snapshot
    q = np.where(exposure > 0, deaths / np.maximum(exposure, 1e-9), 0).clip(0, 0.999)
    S_emp = np.r_[1.0, np.exp(np.cumsum(np.log1p(-q)))][:-1]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4))
    a1.step(ages, S_emp, where="post", color=BLUE, label="simulé (table de mortalité)")
    if np.isfinite(a_G) and np.isfinite(b_G):
        x = np.linspace(0, amax, 300)
        S_g = np.exp(-(a_G / b_G) * (np.exp(b_G * x) - 1))
        a1.plot(x, S_g, color=ORANGE, ls="--", label=f"Gompertz S(x), a={a_G:g}, b={b_G:g}")
        e0_g = np.trapezoid(S_g, x) if hasattr(np, "trapezoid") else np.trapz(S_g, x)
        note = f"Espérance de vie à la naissance : {fr(S_emp.sum() - 0.5, 1)} ans simulée, {fr(e0_g, 1)} ans selon Gompertz. "
    else:
        note = (f"Espérance de vie simulée : {fr(S_emp.sum() - 0.5, 1)} ans (a_G / b_G absents de config.yaml, "
                f"pas de prédiction). ")
    a1.set(title="Survie : part encore en vie à chaque âge", xlabel="âge (années)", ylabel="S(âge)",
           ylim=(0, 1.02))
    a1.legend(fontsize=8, loc="lower left")
    cause = dth["info"]
    bins = np.arange(0, amax + 5, 5)
    old = dth["value"][cause != "starvation"]
    st = dth["value"][cause == "starvation"]
    a2.hist([old, st], bins=bins, stacked=True, color=[INK2, RED], label=["vieillesse", "famine"],
            edgecolor="white", linewidth=0.6)
    a2.set(title="Âge au décès, par cause", xlabel="âge au décès (années)", ylabel="décès")
    a2.legend(fontsize=8, loc="upper left")
    fig.tight_layout()
    n = len(dth["value"])
    if len(st):
        note += (f"{fr(len(st), 0)} décès de famine sur {fr(n, 0)} ({pct(len(st) / n, 1)}), "
                 f"âge médian {fr(np.median(st), 1)} ans.")
    else:
        note += "Aucun décès de famine."
    return fig, G("À gauche, S(âge) = probabilité d'être encore en vie à cet âge (bleu : simulation, calculée à "
                  "partir des taux de décès par âge ; pointillé orange : loi de Gompertz du modèle). À droite, une "
                  "barre = les décès d'une tranche de 5 ans d'âge, par cause.",
                  "Si le bleu colle à l'orange, on ne meurt que de vieillesse ; un bleu plus bas révèle une "
                  "mortalité en plus (la famine, en rouge à droite).", note)


# ---------------------------------------------------------------------------- cross-sections
def _cs(ctx: Ctx, *cols):
    need(ctx.cs, *cols)
    if len(ctx.cs[cols[0]]) < 20:
        raise Skip("moins de 20 personnes-années adultes après rodage")
    return ctx.cs


def fig_money_dist(ctx: Ctx):
    cs = _cs(ctx, "money_pc")
    m = cs["money_pc"]
    pos = m[m > 0]
    if len(pos) < 10:
        raise Skip("presque personne n'a d'argent")
    fig, ax = plt.subplots(figsize=(6, 4))
    bins = np.logspace(np.log10(pos.min()), np.log10(pos.max()), 40)
    ax.hist(pos, bins=bins, color=BLUE, edgecolor="white", linewidth=0.5)
    logaxis(ax)
    med = np.median(m)
    ax.axvline(max(med, pos.min()), color=INK, lw=1, ls="--")
    ax.text(max(med, pos.min()), ax.get_ylim()[1] * 0.95, f" médiane {fr(med, 1)}", fontsize=8, color=INK)
    ax.set(title="Répartition de l'argent par personne (adultes 18–64)",
           xlabel="argent par membre du ménage (échelle log)", ylabel="personnes-années")
    fig.tight_layout()
    top = np.sort(m)[-max(1, len(m) // 10):].sum() / max(m.sum(), 1e-9)
    return fig, G("Histogramme : une barre = le nombre de « personnes-années » (une personne observée une année, "
                  "après rodage) ayant cet argent par membre du ménage. Axe horizontal logarithmique : chaque "
                  "graduation principale multiplie par 10.",
                  "La forme : une seule bosse, ou deux groupes séparés (pauvres / aisés) ? Ceux qui ont exactement "
                  "0 ne peuvent pas figurer sur un axe log.",
                  f"Médiane {fr(med, 1)} ; Gini {fr(gini(m), 3)} ; {pct((m <= 0).mean(), 1)} des personnes-années "
                  f"à 0 ; les 10 % les plus riches détiennent {pct(top)} de l'argent.")


def fig_engel(ctx: Ctx):
    cs = _cs(ctx, "hh_food_year", "hh_comfort_year", "hh_income_year", "n_hh")
    spend = cs["hh_food_year"] + cs["hh_comfort_year"]
    share = np.where(spend > 0, cs["hh_food_year"] / np.where(spend > 0, spend, 1), np.nan)
    inc = cs["hh_income_year"] / np.maximum(cs["n_hh"], 1)
    x, ym, se, n = binned_means(inc, share, nbins=15, log=True)
    if len(x) < 3:
        raise Skip("pas assez de ménages avec un revenu positif")
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.errorbar(x, ym, yerr=1.96 * se, color=ORANGE, marker="o", ms=5, capsize=2)
    logaxis(ax)
    ax.set(title="Courbe d'Engel : part de la nourriture selon le revenu",
           xlabel="revenu du ménage par membre et par an (échelle log)",
           ylabel="part de la nourriture dans les dépenses", ylim=(0, 1.02))
    fig.tight_layout()
    ok = np.isfinite(share) & (inc > 0)
    slope = np.polyfit(np.log(inc[ok]), share[ok], 1)[0] if ok.sum() > 10 else np.nan
    return fig, G("Un point = la moyenne d'un groupe de personnes-années de revenu proche (groupes de même "
                  "effectif) ; barre = intervalle de confiance à 95 %. Axe horizontal en log.",
                  "Loi d'Engel : la courbe doit descendre (les pauvres dépensent surtout pour manger). Elle n'est "
                  "pas codée : elle doit émerger.",
                  f"Part de la nourriture : {pct(ym[0])} pour les plus bas revenus, {pct(ym[-1])} pour les plus "
                  f"hauts ; pente {fr(slope, 3)} par unité de ln(revenu).")


def fig_money_happiness(ctx: Ctx):
    cs = _cs(ctx, "money_pc", "H_mean")
    x, ym, se, n = binned_means(cs["money_pc"], cs["H_mean"], nbins=20, log=True)
    if len(x) < 3:
        raise Skip("pas assez de données")
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.errorbar(x, ym, yerr=1.96 * se, color=BLUE, marker="o", ms=5, capsize=2)
    logaxis(ax)
    ax.set(title="Argent et bonheur", xlabel="argent par membre du ménage (échelle log)",
           ylabel="bonheur annuel moyen H̃")
    fig.tight_layout()
    ok = (cs["money_pc"] > 0) & np.isfinite(cs["H_mean"])
    b = np.polyfit(np.log(cs["money_pc"][ok]), cs["H_mean"][ok], 1)[0] if ok.sum() > 10 else np.nan
    h0 = cs["H_mean"][cs["money_pc"] <= 0]
    z = (f" Les personnes-années à 0 ({pct((~ok).mean(), 1)}, absentes du graphe) ont un bonheur moyen de "
         f"{fr(h0.mean())}.") if len(h0) else ""
    return fig, G("Un point = le bonheur moyen d'un groupe de personnes-années ayant à peu près le même argent "
                  "par personne ; barre = intervalle de confiance à 95 %. Axe horizontal en log.",
                  "Sur un axe log, une droite signifie « bonheur ∝ log(argent) » : chaque doublement ajoute le même "
                  "bonheur. Une courbe qui s'aplatit = l'argent compte de moins en moins.",
                  f"Bonheur {fr(ym[0])} dans le groupe le plus pauvre, {fr(ym[-1])} dans le plus riche ; pente "
                  f"{fr(b, 4)} par unité de ln(argent).{z}")


def fig_effort_lambda(ctx: Ctx):
    cs = _cs(ctx, "effort_mean", "lambda_mean")
    work = cs["effort_mean"] > 0
    if work.sum() < 20:
        raise Skip("aucun effort positif enregistré")
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4))
    lam, eff = cs["lambda_mean"][work], cs["effort_mean"][work]
    log = bool(np.all(lam > 0)) and lam.max() / max(lam.min(), 1e-12) > 20
    x, ym, se, n = binned_means(lam, eff, nbins=15, log=log)
    a1.errorbar(x, ym, yerr=1.96 * se, color=VIOLET, marker="o", ms=5, capsize=2)
    if log:
        logaxis(a1)
    a1.set(title="Les pauvres travaillent-ils plus ? Effort selon λ",
           xlabel="prix fictif de l'argent λ du ménage" + (" (échelle log)" if log else ""),
           ylabel="effort moyen (actifs)")
    q = quantile_bins(ctx.cs_rank[work], 5)
    u, mean, se2, n2 = group_stats(q, eff)
    a2.bar(u + 1, mean, yerr=1.96 * se2, color=VIOLET, width=0.6, capsize=3, error_kw={"ecolor": INK2, "lw": 1})
    a2.grid(axis="x", visible=False)
    a2.set(title="Effort par quintile de richesse", xlabel="quintile de richesse de l'année (1 = le plus pauvre)",
           ylabel="effort moyen (actifs)")
    a2.set_xticks([1, 2, 3, 4, 5])
    if len(mean):
        lo, hi = (mean - 1.96 * se2).min(), (mean + 1.96 * se2).max()
        a2.set_ylim(max(0.0, lo - 0.5 * (hi - lo) - 0.005), hi + 0.2 * (hi - lo) + 0.002)
    fig.tight_layout()
    rho = np.corrcoef(np.log(lam) if log else lam, eff)[0, 1]
    voit = f"Corrélation entre effort et {'ln ' if log else ''}λ : {fr(rho, 3)}."
    if len(mean) == 5:
        voit = (f"L'effort du quintile le plus pauvre est {fr(mean[0])} contre {fr(mean[-1])} pour le plus "
                f"riche. " + voit)
    return fig, G("À gauche, un point = l'effort moyen des actifs ayant un λ proche (λ = prix fictif de "
                  "l'argent : ce que vaut une pièce de plus en bonheur ; λ élevé = pauvre). À droite, une barre = "
                  "l'effort moyen de chaque cinquième de la population classée par richesse (erreur à 95 %).",
                  "Hypothèse 1 : les pauvres travaillent plus car l'argent vaut plus pour eux → courbe montante à "
                  "gauche, barres descendantes à droite. Attention : l'axe vertical ne part pas de 0.", voit)


# ---------------------------------------------------------------------------- mobility
def mobility_stats(mp):
    P = np.zeros((5, 5))
    for i, j in zip(mp["parent_q"], mp["child_q"]):
        P[i, j] += 1
    counts = P.copy()
    rows = P.sum(1, keepdims=True)
    empty_rows = int((rows[:, 0] == 0).sum())
    P = np.where(rows > 0, P / np.where(rows > 0, rows, 1), 0.2)
    ev = np.linalg.eigvals(P)
    ev = ev[np.argsort(-np.abs(ev))]
    lam2 = float(np.abs(ev[1]))
    gens = -1 / np.log(lam2) if 0 < lam2 < 1 else np.inf
    ok = (mp["parent_mpc"] > 0) & (mp["child_mpc"] > 0)
    ige = np.polyfit(np.log(mp["parent_mpc"][ok]), np.log(mp["child_mpc"][ok]), 1)[0] if ok.sum() > 5 else np.nan
    rr = np.polyfit(mp["parent_rank"], mp["child_rank"], 1)[0] if len(mp["id"]) > 5 else np.nan
    return dict(P=P, counts=counts, ev=ev, lam2=lam2, gens=gens, ige=ige, rank_slope=rr,
                n=len(mp["id"]), n_ige=int(ok.sum()), empty_rows=empty_rows)


def fig_mobility(ctx: Ctx):
    mp = mobility_pairs(ctx.run)
    n = len(mp["id"])
    if n < 25:
        raise Skip(f"seulement {n} paires parent–enfant (enfant observé à 10 ans ET à 35–45 ans) ; il en faut "
                   f"≥ 25. Simuler plus longtemps (≥ ~50 ans).")
    s = mobility_stats(mp)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.4), gridspec_kw={"width_ratios": [1.1, 1]})
    im = a1.imshow(s["P"], cmap="Blues", vmin=0, vmax=max(0.5, s["P"].max()), origin="upper")
    for i in range(5):
        for j in range(5):
            v = s["P"][i, j]
            a1.text(j, i, f"{fr(v)}\n(n={int(s['counts'][i, j])})", ha="center", va="center", fontsize=7.5,
                    color="white" if v > 0.35 else INK)
    a1.set_xticks(range(5), [f"Q{k}" for k in range(1, 6)])
    a1.set_yticks(range(5), [f"Q{k}" for k in range(1, 6)])
    a1.set(title="Mobilité : P(quintile enfant | quintile parents)", xlabel="quintile de l'enfant à 35–45 ans",
           ylabel="quintile des parents (enfant à 10 ans)")
    a1.grid(False)
    fig.colorbar(im, ax=a1, fraction=0.046, pad=0.04, label="probabilité de transition")
    ok = (mp["parent_mpc"] > 0) & (mp["child_mpc"] > 0)
    a2.scatter(mp["parent_mpc"][ok], mp["child_mpc"][ok], s=12, color=BLUE, alpha=0.5, edgecolor="none")
    if ok.sum() > 5:
        xs = np.logspace(np.log10(mp["parent_mpc"][ok].min()), np.log10(mp["parent_mpc"][ok].max()), 50)
        c = np.polyfit(np.log(mp["parent_mpc"][ok]), np.log(mp["child_mpc"][ok]), 1)
        a2.plot(xs, np.exp(c[1]) * xs ** c[0], color=ORANGE, label=f"pente (élasticité) = {fr(c[0])}")
        a2.legend(fontsize=8, loc="upper left")
    if ok.any():
        logaxis(a2)
        logaxis(a2, "y")
    a2.set(title="Argent de l'enfant selon celui des parents",
           xlabel="argent/pers. chez les parents (enfant à 10 ans, log)",
           ylabel="argent/pers. de l'enfant à 35–45 ans (log)")
    fig.tight_layout()
    evs = ", ".join(f"{e.real:+.3f}" + (f"{e.imag:+.3f}i" if abs(e.imag) > 1e-9 else "") for e in s["ev"])
    gens = "inf" if not np.isfinite(s["gens"]) else f"{s['gens']:.2f}"
    gens_fr = "∞ (l'origine ne s'efface jamais)" if not np.isfinite(s["gens"]) else fr(s["gens"])
    note = (f"{fr(s['n'], 0)} paires. Rester en bas (Q1→Q1) : {fr(s['P'][0, 0])} ; rester en haut (Q5→Q5) : "
            f"{fr(s['P'][4, 4])}. |λ₂| = {fr(s['lam2'], 3)} → l'origine cesse de compter après ≈ −1/ln|λ₂| = "
            f"{gens_fr} génération(s). Élasticité {fr(s['ige'], 3)}, pente rang–rang {fr(s['rank_slope'], 3)}. "
            f"Valeurs propres : {evs.replace('.', ',')}.")
    if s["n"] < 100:
        note += " ⚠ Peu de paires : chaque case est très bruitée."
    if s["empty_rows"]:
        note += f" ⚠ {s['empty_rows']} ligne(s) vide(s) remplacée(s) par l'uniforme."
    print(f"[mobility] eigenvalues: {evs}; |lambda2|={s['lam2']:.3f}; generations={gens}; IGE={s['ige']:.3f}")
    return fig, G("À gauche, la case (ligne i, colonne j) = probabilité qu'un enfant dont les parents étaient dans "
                  "le quintile i (quand il avait 10 ans) soit dans le quintile j à 35–45 ans ; chaque ligne somme "
                  "à 1. À droite, un point = une paire parent–enfant (axes log).",
                  "Mobilité parfaite : toutes les cases à 0,20. Diagonale foncée : les riches restent riches. "
                  "λ₂ (2e valeur propre) mesure la mémoire : proche de 0, l'origine est oubliée en une génération.",
                  note)


# ---------------------------------------------------------------------------- traits
def fig_traits(ctx: Ctx):
    cs = _cs(ctx, "H_mean", "money_pc")
    traits = [t for t in TRAITS if t in cs]
    if not traits:
        raise Skip("aucun trait")
    fig, axes = plt.subplots(2, len(traits), figsize=(1.75 * len(traits) + 1, 4.8), sharey="row")
    axes = np.atleast_2d(axes)
    cols = ["#9cc0ec", "#2a78d6", "#14498a"]  # one hue, light -> dark = low -> high trait
    gaps: dict[str, list] = {}
    for k, t in enumerate(traits):
        tb = np.digitize(cs[t], [1 / 3, 2 / 3])
        for r, (col, lab) in enumerate([("H_mean", "bonheur moyen H̃"), ("money_pc", "argent moyen / pers.")]):
            ax = axes[r, k]
            u, mean, se, n = group_stats(tb, cs[col])
            ax.bar(u, mean, yerr=1.96 * se, color=[cols[int(i)] for i in u], width=0.7, capsize=2,
                   error_kw={"ecolor": INK2, "lw": 1})
            ax.set_xticks([0, 1, 2], ["bas", "moyen", "haut"], fontsize=8)
            ax.grid(axis="x", visible=False)
            if len(mean) == 3:
                gaps.setdefault(col, []).append((mean[2] - mean[0], t))
            if r == 0:
                ax.set_title(TRAIT_FR.get(t, t), fontsize=9.5)
            if k == 0:
                ax.set_ylabel(lab)
    fig.suptitle("Bonheur (en haut) et argent (en bas) selon chaque trait de personnalité, en tiers de [0,1]",
                 x=0.01, ha="left", fontsize=11, weight="bold")
    fig.tight_layout()
    parts = []
    for col, word, d in (("H_mean", "le bonheur", 3), ("money_pc", "l'argent", 1)):
        if gaps.get(col):
            g, t = max(gaps[col], key=lambda z: abs(z[0]))
            parts.append(f"le trait qui sépare le plus {word} est {TRAIT_FR.get(t, t)} (haut − bas = {fr(g, d)})")
    return fig, G("Pour chaque trait (colonnes), les adultes de 18 à 64 ans sont rangés en trois groupes : bas "
                  "(< 1/3), moyen, haut (≥ 2/3). Barre = moyenne du groupe (bonheur en haut, argent en bas) ; "
                  "trait noir = intervalle de confiance à 95 %.",
                  "Les colonnes où les barres montent ou descendent nettement : ce trait compte. Chaleur (W) et "
                  "Contentement (C) sont « dormants » en v1 : ils ne devraient rien changer.",
                  ("Ici, " + " ; ".join(parts) + ".") if parts else "")


# ---------------------------------------------------------------------------- evolution
def fig_evolution(ctx: Ctx):
    from evolution import NAMES, generations, genes_in
    if "g_I" not in ctx.run.yearly:
        raise Skip("pas de génome dans cette simulation (version antérieure à l'ADN)")
    rows, G_, births = generations(ctx.run)
    if len(rows) < 2:
        raise Skip("moins de deux générations complètes : lancez une simulation plus longue")
    x = np.array([0.5 * (r["from"] + r["to"]) for r in rows])
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    GENES = genes_in(ctx.run)
    for g in GENES:
        axes[0].plot(x, [r[g]["mean"] for r in rows], marker="o", lw=1.6, label=f"{g} {NAMES[g]}")
        axes[1].plot(x, [r[g]["z"] for r in rows], marker="o", lw=1.2)
    axes[0].axhline(0, color="#bbb", lw=0.8)
    axes[0].set_title("Gène moyen de chaque génération", loc="left", fontweight="bold")
    axes[0].set_xlabel("génération (née autour de l'année)")
    axes[0].set_ylabel("gène moyen (0 = départ)")
    axes[0].legend(frameon=False, fontsize=8, ncol=2)
    axes[1].axhspan(-2, 2, color="#eeeeee")
    axes[1].axhline(3, color="#d9822b", ls="--", lw=1)
    axes[1].axhline(-3, color="#d9822b", ls="--", lw=1)
    axes[1].set_title("Force de la sélection (z-score de Price)", loc="left", fontweight="bold")
    axes[1].set_xlabel("génération (née autour de l'année)")
    axes[1].set_ylabel("z = sélection / son erreur type")
    fig.tight_layout()
    zs = np.array([[r[g]["z"] for g in GENES] for r in rows])
    big = [(GENES[j], rows[i]["from"]) for i, j in zip(*np.where(np.abs(zs) > 3))]
    voit = (f"{len(rows)} générations, {zs.size} tests : écart-type des z = {fr(np.nanstd(zs), 2)} (1 attendu sans "
            f"sélection), {fr(100 * (np.abs(zs) > 2).mean(), 0)} % au-delà de 2 (5 % attendus). ")
    voit += ("Aucun gène n'est sélectionné : les moyennes errent par pur hasard (dérive)." if not big else
             "Sélection détectée : " + ", ".join(f"{g} (génération née vers {t:.0f})" for g, t in big) + ".")
    return fig, G("Chaque génération = les personnes nées dans une fenêtre de 30 ans et devenues adultes. À gauche, "
                  "la moyenne de chaque gène (échelle logit : trait = sigmoïde du gène). À droite, pour chaque gène, "
                  "le terme de sélection de l'équation de Price (Cov(enfants arrivés à 18 ans, gène) / moyenne) divisé "
                  "par son erreur type s'il n'y avait aucune sélection.",
                  "Zone grise (|z| < 2) : compatible avec le hasard. Au-delà des tirets (|z| > 3) : ce caractère "
                  "donne réellement plus (ou moins) de descendants.",
                  voit)


# ---------------------------------------------------------------------------- html
def fig_to_b64(fig, path):
    fig.savefig(path, bbox_inches="tight")
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


def guide_html(g: dict) -> str:
    rows = [("Ce que montre le graphe", g.get("montre")), ("Ce qu'il faut regarder", g.get("regarder")),
            ("Ce qu'on voit ici", g.get("voit"))]
    body = "".join(f"<p><b>{html.escape(k)} :</b> {html.escape(v)}</p>" for k, v in rows if v)
    return f'<div class="guide"><div class="guide-h">Comment lire ce graphe</div>{body}</div>'


SECTIONS = [
    ("La population au fil du temps", [("population", fig_population), ("money", fig_money)]),
    ("Bien-être, inégalités et travail au fil du temps", [("wellbeing", fig_wellbeing)]),
    ("Démographie", [("pyramid", fig_pyramid), ("survival", fig_survival)]),
    ("Coupes transversales (adultes 18–64 ans, après rodage)",
     [("money_dist", fig_money_dist), ("engel", fig_engel), ("money_happiness", fig_money_happiness),
      ("effort_lambda", fig_effort_lambda)]),
    ("Mobilité entre générations", [("mobility", fig_mobility)]),
    ("Personnalité : qui est heureux, qui est riche ?", [("traits", fig_traits)]),
    ("Évolution : quels caractères se reproduisent le plus ?", [("evolution", fig_evolution)]),
]

TABS = [("monde", "1. Le monde et ses règles"), ("vie", "2. Une vie racontée"), ("tableau", "3. Tableau de bord")]

CSS = """
:root{--bg:#fcfcfb;--card:#ffffff;--ink:#0b0b0b;--ink2:#52514e;--muted:#8a8984;--line:#e6e5e0;
--accent:#2a78d6;--soft:#f3f6fb;--warn:#fff7e6}
*{box-sizing:border-box}html{background:var(--bg)}body{margin:0;background:var(--bg);color:var(--ink);
font:15px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
main{max-width:1180px;margin:0 auto;padding:20px 16px 64px}
h1{font-size:26px;margin:0 0 4px}h2{font-size:19px;margin:36px 0 12px;padding-top:12px;border-top:1px solid var(--line)}
h3{font-size:16px}
.sub{color:var(--ink2);margin:0 0 12px;font-size:13px}
.tabs{position:sticky;top:0;z-index:5;display:flex;flex-wrap:wrap;gap:4px;background:var(--bg);
border-bottom:1px solid var(--line);margin:0 -16px 16px;padding:8px 16px 0}
.tabs a{padding:9px 14px;border:1px solid transparent;border-bottom:none;border-radius:8px 8px 0 0;
color:var(--ink2);text-decoration:none;font-weight:600;font-size:14px}
.tabs a:hover{color:var(--ink);background:var(--card)}
.tabs a[aria-selected=true]{background:var(--card);border-color:var(--line);color:var(--accent);
margin-bottom:-1px;padding-bottom:10px}
.tab{display:none}.tab.active{display:block}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px}
.kpi b{display:block;font-size:20px}.kpi span{color:var(--ink2);font-size:12px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(480px,100%),1fr));gap:14px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px;align-items:start}
figure{margin:0;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px;min-width:0}
figure img{width:100%;height:auto;display:block}figcaption{color:var(--ink2);font-size:13px;margin-top:6px}
.guide{margin-top:10px;background:var(--soft);border-left:3px solid var(--accent);border-radius:6px;
padding:8px 12px;font-size:13px;color:var(--ink2)}
.guide p{margin:3px 0}.guide b{color:var(--ink)}
.guide-h{font-weight:700;color:var(--accent);font-size:12px;text-transform:uppercase;letter-spacing:.04em;margin-bottom:2px}
.eq{font-family:"Cambria Math","STIX Two Math","Latin Modern Math",ui-monospace,Consolas,monospace;
background:var(--soft);border:1px solid var(--line);border-radius:8px;padding:10px 14px;margin:10px 0;
overflow-x:auto;white-space:pre-wrap}
.note{background:var(--warn);border-left:3px solid #eda100;border-radius:6px;padding:10px 14px;margin:12px 0}
table.data{border-collapse:collapse;width:100%;margin:10px 0;font-size:14px;background:var(--card)}
table.data th,table.data td{border-bottom:1px solid var(--line);padding:6px 10px;text-align:left;vertical-align:top}
table.data th{background:var(--soft);font-weight:600}
table.data td.num,table.data th.num{text-align:right;font-variant-numeric:tabular-nums}
.skip{color:var(--muted);font-style:italic}
pre{white-space:pre-wrap;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px;
font:12.5px/1.45 ui-monospace,Consolas,monospace;overflow-x:auto}
.story h3{margin:22px 0 4px;font-size:16px}.story p{margin:0 0 6px;color:var(--ink2)}
nav.toc a{color:var(--accent);margin-right:12px;font-size:13px;text-decoration:none;display:inline-block}
@media (max-width:720px){.grid2{grid-template-columns:1fr}.grid{grid-template-columns:1fr}}
"""

JS = """
(function(){
  var ids=['monde','vie','tableau'];
  function show(id){
    ids.forEach(function(t){
      var on=t===id;
      document.getElementById('tab-'+t).classList.toggle('active',on);
      var a=document.querySelector('.tabs a[data-tab="'+t+'"]');
      if(a)a.setAttribute('aria-selected',on?'true':'false');
    });
  }
  function route(){
    var h=decodeURIComponent((location.hash||'').slice(1));
    if(ids.indexOf(h)>=0){show(h);window.scrollTo(0,0);return;}
    var el=h&&document.getElementById(h);
    if(el){var tab=el.closest('.tab');if(tab)show(tab.id.slice(4));el.scrollIntoView();return;}
    show('monde');
  }
  window.addEventListener('hashchange',route);
  route();
})();
"""


def kpis(ctx: Ctx) -> str:
    run = ctx.run
    items = []
    y = run.yearly
    if y:
        last = y["year"] == ctx.y1
        items += [(fr(ctx.y1 - ctx.y0 + 1, 0), "années simulées"),
                  (fr(last.sum(), 0), f"vivants à la fin (année {ctx.y1})"),
                  (fr(len(np.unique(y["id"])), 0), "personnes observées en tout"),
                  (fr(gini(y["money_pc"][last]), 3), "Gini argent/personne (dernière année)"),
                  (fr(np.mean(y["H_mean"][last]), 3), "bonheur moyen (dernière année)")]
    if run.death_of:
        a = np.array([v[1] for v in run.death_of.values()])
        c = np.array([v[2] for v in run.death_of.values()])
        items += [(fr(a.mean(), 1), "âge moyen au décès"), (pct((c == "starvation").mean(), 1), "décès de famine")]
    ie = run.meta.get("invariant_errors")
    if ie is not None:
        items.append((str(ie), "erreurs d'invariants" + (" ⚠" if ie else "")))
    return '<div class="kpis">' + "".join(f'<div class="kpi"><b>{html.escape(v)}</b><span>{html.escape(k)}</span></div>'
                                          for v, k in items) + "</div>"


def stories_html(ctx: Ctx, outdir: str, max_stories: int) -> str:
    from biography import story
    from family_tree import draw_tree
    from stories import notable
    parts = []
    seen = set()
    for fname, pid, cap in notable(ctx.run):
        if pid in seen or len(seen) >= max_stories:
            continue
        seen.add(pid)
        parts.append(f"<h3>{html.escape(cap.split(':')[0])} — person #{pid}</h3><p>{html.escape(cap)}</p>")
        parts.append(f"<pre>{html.escape(story(ctx.run, pid))}</pre>")
        try:
            up, down = (0, 4) if fname == "richest_dynasty" else (2, 2)
            fig = draw_tree(ctx.run, pid, up=up, down=down)
            b64 = fig_to_b64(fig, os.path.join(outdir, f"tree_{pid}.png"))
            parts.append(f'<figure><img alt="arbre généalogique de {pid}" src="data:image/png;base64,{b64}"></figure>')
        except Exception as ex:
            parts.append(f'<p class="skip">arbre généalogique non tracé : {html.escape(str(ex))}</p>')
    if not parts:
        return '<p class="skip">Aucune vie remarquable trouvée (pas de données annuelles ?).</p>'
    return '<div class="story">' + "".join(parts) + "</div>"


def external_tab(module: str, label: str, *args) -> str:
    """Render tab content from analysis/pages/<module>.py; placeholder if missing or failing."""
    try:
        mod = __import__(f"pages.{module}", fromlist=["render"])
        out = mod.render(*args)
        if not isinstance(out, str) or not out.strip():
            raise ValueError("render() n'a rien renvoyé")
        print(f"[report] tab {module}: ok")
        return out
    except Exception as ex:
        print(f"[report] tab {module}: placeholder ({type(ex).__name__}: {ex})")
        return (f'<div class="note"><b>{html.escape(label)}</b> — page non disponible pour l\'instant '
                f'(<code>pages.{html.escape(module)}</code> : {html.escape(type(ex).__name__)}: '
                f'{html.escape(str(ex))}).</div>')


def dashboard_html(ctx: Ctx, outdir: str, max_stories: int) -> str:
    body, nav = [], []
    for si, (title, panels) in enumerate(SECTIONS):
        anchor = f"s{si}"
        nav.append(f'<a href="#{anchor}">{html.escape(title)}</a>')
        body.append(f'<h2 id="{anchor}">{html.escape(title)}</h2>')
        if si == 3 and ctx.cs_note:
            body.append(f'<p class="skip">{html.escape(ctx.cs_note)}</p>')
        body.append('<div class="grid">')
        for name, fn in panels:
            try:
                fig, guide = fn(ctx)
                b64 = fig_to_b64(fig, os.path.join(outdir, f"{name}.png"))
                wide = ' style="grid-column:1/-1"' if fig.get_size_inches()[0] > 8 else ""
                body.append(f'<figure{wide}><img alt="{name}" src="data:image/png;base64,{b64}">'
                            f'{guide_html(guide)}</figure>')
                print(f"[report] {name}: ok")
            except Skip as s:
                body.append(f'<figure><p class="skip">{html.escape(name)} : non affiché — {html.escape(str(s))}</p></figure>')
                print(f"[report] {name}: skipped ({s})")
            except Exception as ex:
                plt.close("all")
                traceback.print_exc()
                body.append(f'<figure><p class="skip">{html.escape(name)} : erreur — '
                            f'{html.escape(type(ex).__name__)}: {html.escape(str(ex))}</p></figure>')
                print(f"[report] {name}: FAILED ({ex})")
        body.append("</div>")
    nav.append('<a href="#vies">Vies remarquables</a>')
    body.append('<h2 id="vies">Vies remarquables</h2>')
    try:
        body.append(stories_html(ctx, outdir, max_stories))
    except Exception as ex:
        traceback.print_exc()
        body.append(f'<p class="skip">échec des biographies : {html.escape(str(ex))}</p>')
    return (f'<nav class="toc">{"".join(nav)}</nav><h2>En un coup d\'œil</h2>{kpis(ctx)}' + "".join(body))


def build(run_path: str, burn: int = 30, max_stories: int = 5) -> str:
    t0 = time.time()
    run = Run(run_path)
    outdir = os.path.join(run.path, "report")
    os.makedirs(outdir, exist_ok=True)
    ctx = Ctx(run, burn)
    contents = {
        "monde": external_tab("model_page", TABS[0][1], run.path),
        "vie": external_tab("life_page", TABS[1][1], run.path, outdir),
        "tableau": dashboard_html(ctx, outdir, max_stories),
    }
    meta = run.meta
    sub = (f"graine {meta.get('seed', '?')} · N0 {meta.get('n0', '?')} · version {meta.get('version', '?')} · "
           f"rodage {burn} ans (années {ctx.y0}–{ctx.y0 + burn - 1} exclues des coupes transversales) · "
           f"généré le {time.strftime('%Y-%m-%d %H:%M')}")
    tabs = "".join(f'<a href="#{t}" data-tab="{t}" role="tab" aria-selected="false">{html.escape(lab)}</a>'
                   for t, lab in TABS)
    sections = "".join(f'<section class="tab" id="tab-{t}" role="tabpanel">{contents[t]}</section>' for t, _ in TABS)
    page = (f"<!doctype html><html lang='fr'><head><meta charset='utf-8'>"
            f"<meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>Life Sim — {html.escape(run.name)}</title><style>{CSS}</style></head><body><main>"
            f"<h1>Life Sim : {html.escape(run.name)}</h1><p class='sub'>{html.escape(sub)}</p>"
            f"<div class='tabs' role='tablist'>{tabs}</div>{sections}</main><script>{JS}</script></body></html>")
    out = os.path.join(outdir, "report.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"[report] written {out} ({len(page) / 1e6:.1f} MB) in {time.time() - t0:.1f}s")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--burn", type=int, default=30, help="years ignored in cross-sections (default 30)")
    ap.add_argument("--stories", type=int, default=5, help="max notable biographies (default 5)")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    build(a.run, a.burn, a.stories)


if __name__ == "__main__":
    main()
