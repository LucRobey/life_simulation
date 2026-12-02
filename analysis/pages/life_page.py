"""Tab 2 of the report: « Une vie racontée ».

Tells one person's life from the logs, year by year, and explains each choice with the model:
effort (utility curves recomputed with the person's own λ, skill, traits and age), spending,
happiness (decomposed by need), and the events that are pure chance in v1 (partner, births,
death) with their probabilities. Returns an HTML fragment.

Usage alone: python analysis/pages/life_page.py runs/<run> [person_id]   (writes life.html)
"""
from __future__ import annotations

import base64
import io
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis"))
sys.path.insert(0, str(ROOT / "src"))
from load import Run  # noqa: E402
from pages import life_v2 as V  # noqa: E402
from lifesim.config import load as load_cfg  # noqa: E402
from lifesim.state import T as TIDX  # noqa: E402
from lifesim.systems.happiness import satisfactions  # noqa: E402
from lifesim.systems.weights import family_satisfaction, need_weights  # noqa: E402
from lifesim.systems.work import effort_utilities  # noqa: E402

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

C = {"lam": "#5b4fd6", "eff": "#d9822b", "S": "#2f9e5b", "wage": "#1f77b4", "H": "#c2185b",
     "food": "#e0a33a", "comfort": "#7aa6d9", "save": "#8bc48a", "inc": "#333333"}


def _img(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight")
    plt.close(fig)
    return f'<img src="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}" style="max-width:100%">'


def f2(x, d=2):
    return f"{x:.{d}f}".replace(".", ",")


# ----------------------------------------------------------------------------- choosing a person
def choose_person(r: Run, burn: float = 30) -> int | None:
    """A complete, typical life: born after burn-in, died of old age after 65, 3–4 children,
    never broke (yearly λ < 30), with the largest swing of effort over working life."""
    y = r.yearly
    best, best_score = None, -1.0
    for pid, by in r.birth_year.items():
        if by < burn + 2 or pid not in r.death_of:
            continue
        _, dage, cause = r.death_of[pid]
        if dage < 65 or cause != "old_age" or not (3 <= len(r.children.get(pid, [])) <= 4):
            continue
        rows = y["id"] == pid
        age, lam, eff = y["age"][rows], y["lambda_mean"][rows], y["effort_mean"][rows]
        work = (age >= 18) & (age < 65)
        if work.sum() < 30 or lam[age >= 18].max() > 30:
            continue
        score = float(eff[work].max() - eff[work].min())
        if score > best_score:
            best, best_score = pid, score
    return best


def big_family(r: Run, burn: float = 30):
    """The person with the most children among complete lives (contrast example)."""
    best = None
    for pid, by in r.birth_year.items():
        if by < burn or pid not in r.death_of:
            continue
        n = len(r.children.get(pid, []))
        if best is None or n > best[1]:
            best = (pid, n)
    return best


# ----------------------------------------------------------------------------- traits in words
def trait_words(t):
    def lvl(v):
        return "très faible" if v < 0.2 else "faible" if v < 0.4 else "moyenne" if v < 0.6 else "forte" if v < 0.8 else "très forte"
    return lvl


def poisson_ge(k, mu):
    return 1.0 - sum(math.exp(-mu) * mu ** i / math.factorial(i) for i in range(k))


def poisson_eq(k, mu):
    return math.exp(-mu) * mu ** k / math.factorial(k)


# ----------------------------------------------------------------------------- main render
def render(run_path: str, outdir: str | None = None, pid: int | None = None) -> str:
    r = Run(run_path)
    cfg = load_cfg(Path(run_path) / "config.yaml")
    y, ev = r.yearly, r.events
    pid = pid if pid is not None else choose_person(r)
    if pid is None:
        return "<p class='note'>Aucune vie complète assez typique dans cette simulation (lancez-la plus longtemps).</p>"

    rows = np.flatnonzero(y["id"] == pid)
    order = np.argsort(y["age"][rows])
    rows = rows[order]
    Y = {k: v[rows] for k, v in y.items()}
    age = Y["age"]
    sex = int(Y["sex"][0])
    elle = sex == 0
    il_elle = "elle" if elle else "il"
    Il_Elle = "Elle" if elle else "Il"
    e_ = "e" if elle else ""
    birth = r.birth_year[pid]
    death = r.death_of.get(pid)
    traits = {t: float(Y[t][0]) for t in "IDAWPCG"}
    lvl = trait_words(traits)
    mo, fa = r.parents.get(pid, (-1, -1))
    kids = sorted(r.children.get(pid, []), key=lambda k: r.birth_year.get(k, 0))

    # events involving this person
    def evs(type_, col="person"):
        m = (ev["type"] == type_) & (ev[col] == pid)
        return ev["year"][m], ev["other"][m], ev["value"][m]

    pair_y, pair_o, _ = evs("pair")
    pair2_y, pair2_o, _ = evs("pair", "other")
    pairs = sorted(list(zip(pair_y, pair_o)) + list(zip(pair2_y, ev["person"][(ev["type"] == "pair") & (ev["other"] == pid)])))
    partner = int(pairs[0][1]) if pairs else -1
    pair_age = pairs[0][0] - birth if pairs else None
    kid_ages = [r.birth_year[k] - birth for k in kids]
    inh_y, inh_from, inh_v = evs("inherit")

    # ---------------- parameters of this person (from the equations)
    k_eff = cfg.needs.k0 * (1.5 - traits["D"])
    L = cfg.skill.L0 * (0.5 + traits["I"])
    gamma = cfg.effort.gamma_min + (cfg.effort.gamma_max - cfg.effort.gamma_min) * traits["P"]
    j = cfg.effort.j0 * traits["G"]
    om = need_weights(cfg, np.array([[traits[t] for t in "IDAWPCG"]]))

    # ---------------- figure 1: the life on one page
    fig, ax = plt.subplots(4, 1, figsize=(10, 11), sharex=True)
    work = (age >= 18) & (age < cfg.life.R)
    ax[0].step(age, Y["n_hh"], where="post", color="#555")
    ax[0].set_ylabel("taille du ménage")
    ax[0].set_title("Sa famille : qui vit sous son toit", loc="left", fontweight="bold", fontsize=11)
    for a in kid_ages:
        ax[0].axvline(a, color=C["H"], lw=1, ls=":")
    if pair_age is not None:
        ax[0].axvline(pair_age, color=C["lam"], lw=1.5, ls="--")
    ax1 = ax[1]
    ax1.plot(age, Y["lambda_mean"], color=C["lam"], lw=2, label="λ (prix fictif de l'argent)")
    ax1.set_yscale("log")
    ax1.set_ylabel("λ (échelle log)", color=C["lam"])
    ax1b = ax1.twinx()
    ax1b.plot(age[work], Y["effort_mean"][work], color=C["eff"], lw=2, label="effort")
    ax1b.set_ylim(0, 1.05)
    ax1b.set_ylabel("effort e", color=C["eff"])
    ax1.set_title("Quand chaque pièce compte plus (λ ↑), on travaille plus (effort ↑)", loc="left", fontweight="bold", fontsize=11)
    ax[2].plot(age, Y["skill"], color=C["S"], lw=2, label="compétence S")
    ax[2].set_ylim(0, 1.05)
    ax[2].set_ylabel("compétence S", color=C["S"])
    a2 = ax[2].twinx()
    a2.plot(age[work], Y["wage_mean"][work], color=C["wage"], lw=2)
    a2.set_ylabel("salaire (pièces/jour)", color=C["wage"])
    ax[2].set_title("Compétence et salaire : on apprend en forçant, on oublie en se relâchant", loc="left", fontweight="bold", fontsize=11)
    inc, food, comf = Y["hh_income_year"], Y["hh_food_year"], Y["hh_comfort_year"]
    ax[3].fill_between(age, 0, food, step="post", color=C["food"], label="nourriture")
    ax[3].fill_between(age, food, food + comf, step="post", color=C["comfort"], label="confort (objets)")
    ax[3].step(age, inc, where="post", color=C["inc"], lw=1.5, label="revenu du ménage")
    ax[3].set_ylabel("pièces par an (ménage)")
    ax[3].set_xlabel("âge")
    ax[3].legend(frameon=False, loc="upper left", fontsize=9, ncol=3)
    ax[3].set_title("Où va l'argent du ménage chaque année", loc="left", fontweight="bold", fontsize=11)
    for a_ in ax:
        a_.axvspan(age.min(), 18, color="#f0f0f0", zorder=-1)
        a_.spines["top"].set_visible(False)
    fig.tight_layout()
    fig_life = _img(fig)

    # ---------------- figure 2: happiness decomposition (approximation from yearly means)
    n = Y["n_hh"].astype(float)
    care_y = Y["care_mean"] if "care_mean" in Y else np.zeros_like(age)
    F_ss = np.minimum(cfg.needs.f_work / cfg.needs.r_rest * k_eff * (np.where(work, Y["effort_mean"], 0.0) + care_y), 0.999)
    d = r.daily
    if "p_food" in d:      # food price of each year (Malthusian limit) for the security scale
        yr_idx = np.floor(d["year"]).astype(int)
        p_year = np.bincount(yr_idx, weights=d["p_food"]) / np.bincount(yr_idx)
        p_food_y = p_year[np.clip(Y["year"].astype(int), 0, p_year.size - 1)]
    else:
        p_food_y = None
    s_h, s_F, s_c, s_s = satisfactions(cfg, Y["hunger_mean"], F_ss, Y["K_pc"], Y["aspiration"], Y["money_pc"], p_food_y)
    eps = cfg.needs.eps
    if V.has_v2(Y):                     # weights with the family need (A12), adults only
        trs = np.repeat(np.array([[traits[t] for t in "IDAWPCG"]]), age.size, axis=0)
        omy = need_weights(cfg, trs, np.full(age.size, V.sig(V.gene(Y, "d_child"))), age >= cfg.life.adult_age)
        s_fam = family_satisfaction(cfg, Y["n_children"])
    else:
        omy = {k: np.full(age.size, v[0]) for k, v in om.items()}
        omy["fam"], s_fam = np.zeros(age.size), np.ones(age.size)
    contrib = {"faim": omy["h"] * np.log(s_h + eps), "repos": omy["F"] * np.log(s_F + eps),
               "confort": omy["c"] * np.log(s_c + eps), "sécurité": omy["s"] * np.log(s_s + eps)}
    if V.has_v2(Y):
        contrib["famille"] = omy["fam"] * np.log(s_fam + eps)
    joy = np.log1p(j * np.where(work, Y["effort_mean"], 0.0))
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
    cols = {"faim": C["food"], "repos": "#d62728", "confort": C["comfort"], "sécurité": C["save"], "famille": C["H"]}
    for kname, v in contrib.items():
        ax[0].plot(age, v, lw=2, color=cols[kname], label=kname)
    ax[0].plot(age, joy, lw=2, ls="--", color="#999", label="joie de travailler")
    ax[0].axhline(0, color="#ccc", lw=0.8)
    ax[0].set_title("Ce qui fait baisser (ou monter) son bonheur", loc="left", fontweight="bold", fontsize=11)
    ax[0].set_ylabel("contribution à ln H")
    ax[0].set_xlabel("âge")
    ax[0].legend(frameon=False, fontsize=8)
    ax[1].plot(age, Y["H_mean"], color=C["H"], lw=2)
    ax[1].set_ylim(0, 1)
    ax[1].set_title("Son bonheur H (moyenne de l'année)", loc="left", fontweight="bold", fontsize=11)
    ax[1].set_xlabel("âge")
    for a in kid_ages:
        ax[1].axvline(a, color=C["H"], lw=1, ls=":")
    for a_ in ax:
        a_.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig_happy = _img(fig)

    # ---------------- figure 3: why this effort? utility curves at three moments
    grid = np.linspace(0, 1, cfg.effort.n_levels)
    moments = []
    wa = np.flatnonzero(work)
    if wa.size:
        # three moments: just before the children, in the middle of the "full house" years, at 55
        first_kid = min(kid_ages) if kid_ages else 30.0
        full = wa[Y["n_hh"][wa] == Y["n_hh"][wa].max()]
        targets = [max(first_kid - 3, 20), float(np.median(age[full])) if full.size else first_kid + 7, 55.0]
        used = set()
        for tgt, name in zip(targets, ("avant", "pic", "après")):
            i = int(wa[np.argmin(np.abs(age[wa] - tgt))])
            if i not in used:
                moments.append((i, name))
                used.add(i)
    tr = np.array([[traits[t] for t in "IDAWPCG"]])
    fig, axu = plt.subplots(1, 1, figsize=(8, 3.8))
    rows_tbl = []
    colors = ["#7aa6d9", "#c2185b", "#2f9e5b"]
    for (i, name), colr in zip(moments, colors):
        lam_i, S_i, a_i = Y["lambda_mean"][i], Y["skill"][i], age[i]
        care_i = float(Y["care_mean"][i]) if "care_mean" in Y else 0.0
        edu_i = float(Y["edu"][i]) if "edu" in Y else 0.0
        U = effort_utilities(cfg, np.array([lam_i]), np.array([S_i]), tr, np.array([a_i]), grid,
                             care=np.array([care_i]), edu=np.array([edu_i]))[0]
        ok = np.isfinite(U)
        axu.plot(grid[ok], U[ok] - U[ok].max(), marker="o", color=colr, lw=2,
                 label=f"à {a_i:.0f} ans : λ = {f2(lam_i, 3)}, S = {f2(S_i)}")
        best = grid[ok][np.argmax(U[ok])]
        # decomposition at e = best vs e = 0
        w0 = cfg.economy.Phi * cfg.prices.p_food
        kE = cfg.get("education", {}).get("kappa_E", 0.0)
        money = lam_i * w0 * (1 + cfg.economy.kappa_S * S_i + kE * edu_i) * 0.5 * best
        T_left = max(cfg.life.R - a_i, 0)
        Gam = (1 - gamma ** T_left) / (1 - gamma)
        dS = lambda e: L * e * (1 - S_i) - cfg.skill.delta_S * (1 - e) * S_i  # noqa: E731
        dwdS = lambda e: w0 * cfg.economy.kappa_S * (0.5 + 0.5 * e)  # noqa: E731
        skill_term = lam_i * Gam * (dwdS(best) * dS(best) - dwdS(0) * dS(0))
        joy_t = math.log1p(j * best)
        f_r = cfg.needs.f_work / cfg.needs.r_rest
        fat = om["F"][0] * (math.log(max(1 - f_r * k_eff * (best + care_i), 0.01) + eps)
                            - math.log(max(1 - f_r * k_eff * care_i, 0.01) + eps))
        rows_tbl.append((a_i, lam_i, S_i, Y["effort_mean"][i], best, money, skill_term, joy_t, fat, T_left, int(Y["n_hh"][i])))
    axu.set_xlabel("effort e envisagé")
    axu.set_ylabel("utilité U(e) − max")
    axu.set_title("Pourquoi cet effort ? La courbe d'utilité de chaque niveau d'effort", loc="left", fontweight="bold", fontsize=11)
    axu.legend(frameon=False, fontsize=9)
    axu.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig_effort = _img(fig)

    # ---------------- texts
    T = traits
    parent_txt = ""
    if mo >= 0:
        q = r.quintile_of(pid)
        parent_txt = f"Ses parents sont #{mo} (mère) et #{fa} (père)."
    adult_rows = (age >= 25) & (age < 65)
    def at(a):
        i = np.argmin(np.abs(age - a))
        return i

    # children probabilities
    mother_id = pid if elle else partner
    fert_years = None
    if partner >= 0 and pair_age is not None:
        mother_birth = birth if elle else r.birth_year.get(partner, birth)
        start = max(pair_age + birth, mother_birth + cfg.family.birth_age_min)
        end_couple = r.death_of.get(partner, (1e9,))[0] if partner >= 0 else birth
        end = min(mother_birth + cfg.family.birth_age_max, end_couple, death[0] if death else 1e9)
        fert_years = max(0.0, end - start)
    mu = cfg.family.p_b * fert_years if fert_years is not None else None

    # survival to death age (Gompertz, conditional on 18)
    aG, bG = cfg.mortality.a_G, cfg.mortality.b_G
    cum = lambda x: aG / bG * (math.exp(bG * x) - 1)  # noqa: E731
    p_reach = math.exp(-(cum(death[1]) - cum(18))) if death else None

    # table every 5 years
    tbl = ["<table class='data'><tr><th>âge</th><th>année</th><th>ménage</th><th>salaire/jour</th><th>revenu/an</th>"
           "<th>nourriture/an</th><th>confort/an</th><th>épargne</th><th>λ</th><th>effort</th><th>compétence</th><th>bonheur</th></tr>"]
    for a in range(0, int(age.max()) + 1, 5):
        i = at(a)
        tbl.append(f"<tr><td>{age[i]:.0f}</td><td>{Y['year'][i]}</td><td>{Y['n_hh'][i]}</td>"
                   f"<td>{f2(Y['wage_mean'][i]) if work[i] else '—'}</td><td>{inc[i]:.0f}</td><td>{food[i]:.0f}</td>"
                   f"<td>{comf[i]:.0f}</td><td>{Y['money_hh'][i]:.0f}</td><td>{f2(Y['lambda_mean'][i], 3)}</td>"
                   f"<td>{f2(Y['effort_mean'][i]) if work[i] else '—'}</td><td>{f2(Y['skill'][i])}</td><td>{f2(Y['H_mean'][i])}</td></tr>")
    tbl.append("</table>")

    eff_tbl = ["<table class='data'><tr><th>âge</th><th>λ</th><th>compétence</th><th>années de travail restantes</th>"
               "<th>effort calculé</th><th>effort observé</th><th>+ argent</th><th>+ compétence future</th><th>+ joie</th><th>− fatigue</th></tr>"]
    for (a_i, lam_i, S_i, e_obs, best, money, skill_term, joy_t, fat, T_left, _n) in rows_tbl:
        eff_tbl.append(f"<tr><td>{a_i:.0f}</td><td>{f2(lam_i, 3)}</td><td>{f2(S_i)}</td><td>{T_left:.0f}</td><td><b>{f2(best, 1)}</b></td>"
                       f"<td>{f2(e_obs)}</td><td>{f2(money, 3)}</td><td>{f2(skill_term, 3)}</td><td>{f2(joy_t, 3)}</td><td>{f2(fat, 3)}</td></tr>")
    eff_tbl.append("</table>")

    # timeline
    tl = [f"<li><b>0 an</b> (année {birth:.0f}) — naissance. {parent_txt}</li>"]
    lv = (ev["type"] == "leave_home") & (ev["person"] == pid)
    leave_age = float(ev["year"][lv][0] - birth) if lv.any() else 18.0
    gm = (ev["type"] == "gift") & (ev["person"] == pid)
    gift_txt = (f" avec un don de {ev['value'][gm][0]:.0f} pièce(s) et {V.gifts_goods(ev['info'][gm][0]):.0f} de biens"
                if gm.any() else " <b>avec 0 pièce</b>")
    edu_now = int(Y["edu"][-1]) if "edu" in Y else 0
    diplo = {0: "sans diplôme", 1: "avec le secondaire", 2: "avec le supérieur"}[edu_now]
    tl.append(f"<li><b>{leave_age:.0f} ans</b> — quitte le foyer{gift_txt}, et commence à travailler {diplo}.</li>")
    for t_, word in (("school_start", "commence"), ("school_done", "termine"), ("school_fail", "échoue en"),
                     ("school_dropout", "abandonne")):
        mm = (ev["type"] == t_) & (ev["person"] == pid)
        for yy, vv in zip(ev["year"][mm], ev["value"][mm]):
            tl.append(f"<li><b>{yy - birth:.0f} ans</b> — {word} {'le secondaire' if vv == 1 else 'le supérieur'}.</li>")
    if pair_age is not None:
        tl.append(f"<li><b>{pair_age:.0f} ans</b> — se met en couple avec #{partner}. Les deux ménages fusionnent : argent et objets mis en commun.</li>")
    for k, a in zip(kids, kid_ages):
        tl.append(f"<li><b>{a:.0f} ans</b> — naissance d'un enfant (#{k}).</li>")
    for k in kids:
        mk = (ev["type"] == "leave_home") & (ev["person"] == k)
        if mk.any():
            tl.append(f"<li><b>{ev['year'][mk][0] - birth:.0f} ans</b> — l'enfant #{k} quitte le foyer "
                      f"(à {ev['year'][mk][0] - r.birth_year.get(k, 0):.0f} ans).</li>")
    indexed = cfg.economy.get("pension_indexed", False)
    tl.append(f"<li><b>{cfg.life.R} ans</b> — retraite (pension de {f2(cfg.economy.pension * cfg.economy.Phi)} "
              f"{'jours de nourriture par jour, indexée sur le prix' if indexed else 'pièces/jour'}).</li>")
    if partner >= 0 and partner in r.death_of:
        dpa = r.death_of[partner][0] - birth
        if dpa < (death[1] if death else 999):
            tl.append(f"<li><b>{dpa:.0f} ans</b> — décès de son/sa partenaire #{partner}.</li>")
    for yy, fr, vv in zip(inh_y, inh_from, inh_v):
        extra = " (le parent n'avait presque rien épargné : la v1 n'épargne que pour 30 jours de sécurité)" if vv < 1 else ""
        tl.append(f"<li><b>{yy - birth:.0f} ans</b> — hérite de {vv:.0f} pièce(s) de #{fr}{extra}.</li>")
    if death:
        tl.append(f"<li><b>{death[1]:.0f} ans</b> (année {death[0]:.0f}) — meurt ({'de vieillesse' if death[2] == 'old_age' else 'de faim'}).</li>")
    # sort timeline by age
    def key(li):                       # by age; at equal age, what ends comes before what starts
        try:
            return float(li.split("<b>")[1].split(" ")[0]) + (0.01 if "commence" in li else 0.0)
        except Exception:
            return 0.0
    tl = sorted(tl, key=key)

    bf = big_family(r)

    why_effort = ""
    names = {5: "l'argent gagné", 6: "la compétence future", 7: "la joie de travailler"}
    for row in rows_tbl:
        a_i, lam_i, S_i, e_obs, best, money, skill_term, joy_t, fat, T_left, n_i = row
        dom = max((5, 6, 7), key=lambda c: row[c])
        why_effort += (f"<li><b>À {a_i:.0f} ans</b> (ménage de {n_i}, λ = {f2(lam_i, 3)}, {T_left:.0f} ans de travail devant {il_elle}) : "
                       f"effort calculé {f2(best, 1)}. Ce qui pousse le plus à travailler : <b>{names[dom]}</b> "
                       f"(+{f2(row[dom], 3)}), contre une fatigue qui coûte {f2(-fat, 3)}.</li>")
    why_effort = f"<ul>{why_effort}</ul>"
    if len(rows_tbl) >= 2:
        lo, hi = rows_tbl[0], rows_tbl[1]
        why_effort += (f"<p>Entre {lo[0]:.0f} et {hi[0]:.0f} ans, la valeur d'une pièce λ passe de {f2(lo[1], 3)} à {f2(hi[1], 3)} "
                       f"(×{hi[1] / lo[1]:.1f}) parce qu'il y a {hi[10]} bouches à nourrir au lieu de {lo[10]}. Le terme « argent » de l'utilité "
                       f"(λ·w) est multiplié d'autant, le coût de la fatigue ne change pas : la courbe penche vers l'effort maximal. C'est "
                       f"« les pauvres travaillent plus » appliqué à une seule personne : ce qui compte n'est pas la richesse en soi, "
                       f"mais <b>la valeur d'une pièce pour ce ménage</b>.</p>")
    if len(rows_tbl) >= 3:
        late = rows_tbl[2]
        why_effort += (f"<p>À {late[0]:.0f} ans, les enfants sont partis : λ retombe à {f2(late[1], 3)}, et il ne reste que {late[9]:.0f} ans "
                       f"de travail, donc investir dans sa compétence rapporte peu. {Il_Elle} lève le pied (effort observé {f2(late[3])}) et "
                       f"sa compétence s'érode ({f2(late[2])}). Personne ne l'y oblige : c'est le calcul.</p>")

    kids_txt = ""
    if mu is not None:
        nk = len(kids)
        kids_txt = (f"<p>Dans la v1, <b>avoir un enfant n'est pas une décision</b> : un couple dont la femme a entre "
                    f"{cfg.family.birth_age_min} et {cfg.family.birth_age_max} ans a une chance de {f2(cfg.family.p_b * 100, 0)} % par an d'avoir un enfant, "
                    f"quels que soient ses moyens. Ce couple a passé {f2(fert_years, 1)} ans dans cette fenêtre : on attendait "
                    f"<b>{f2(mu, 1)} enfants en moyenne</b> (loi de Poisson). Probabilité d'en avoir exactement {nk} : "
                    f"{poisson_eq(nk, mu) * 100:.0f} % ; {nk} ou plus : {poisson_ge(nk, mu) * 100:.0f} % ; aucun : {poisson_eq(0, mu) * 100:.0f} %. "
                    f"Pourquoi à {', '.join(f'{a:.0f}' for a in kid_ages)} ans et pas avant ? Le hasard : la probabilité de n'avoir aucun "
                    f"enfant pendant 8 ans de couple est e<sup>−0,8</sup> ≈ 45 %.</p>")
    pair_txt = ""
    if pair_age is not None:
        pair_txt = (f"<p>La mise en couple aussi est du hasard : chaque célibataire de 18 à {cfg.family.pair_age_max} ans "
                    f"« cherche » avec une chance de {f2(cfg.family.p_pair * 100, 0)} % par an et tombe sur un célibataire de l'autre sexe au hasard "
                    f"(attente moyenne ≈ {f2(1 / cfg.family.p_pair, 1)} ans ; le fait d'être choisi par les autres l'accélère). "
                    f"{Il_Elle} l'a été à {pair_age:.0f} ans. Pas de compatibilité, pas de séparation : c'est le futur module « amour ».</p>")
    # data-driven: which need explains the change in happiness between "before" and "full house"?
    happy_txt = ""
    if len(moments) >= 2:
        i0, i1 = moments[0][0], moments[1][0]
        deltas = {kname: float(v[i1] - v[i0]) for kname, v in contrib.items()}
        deltas["joie de travailler"] = float(joy[i1] - joy[i0])
        ranked = sorted(deltas.items(), key=lambda kv: kv[1])
        main, dmain = ranked[0]
        lines = "".join(f"<li>{kname} : {'+' if d >= 0 else '−'}{f2(abs(d), 3)}</li>" for kname, d in ranked)
        happy_txt = (f"<p>Le graphe de gauche montre, pour chaque besoin, sa contribution au logarithme du bonheur (0 = parfaitement "
                     f"satisfait ; plus c'est bas, plus ce besoin pèse). Entre {age[i0]:.0f} ans et {age[i1]:.0f} ans, son bonheur passe de "
                     f"{f2(Y['H_mean'][i0])} à {f2(Y['H_mean'][i1])}. Variation de chaque contribution :</p><ul>{lines}</ul>"
                     f"<p>La cause principale est <b>{ {'repos': 'la fatigue (le besoin de repos)', 'sécurité': 'le manque d’épargne', 'confort': 'le confort', 'faim': 'la faim', 'joie de travailler': 'la joie de travailler'}[main] }</b>"
                     + (f" : pour nourrir {Y['n_hh'][i1]} personnes, {il_elle} travaille à un effort de {f2(Y['effort_mean'][i1])}, et "
                        f"sa fatigue tend vers k·e ≈ {f2(min(k_eff * Y['effort_mean'][i1], 1))} (k = {f2(k_eff)} vient de sa discipline). "
                        f"Ce n'est pas le manque d'argent qui {'la rend malheureuse' if elle else 'le rend malheureux'} : c'est l'<b>épuisement</b> qu'{il_elle} accepte pour ne pas en manquer."
                        if main == "repos" else ".")
                     + "</p>")
    if V.has_v2(Y):
        happy_txt += ("<p class='note'>Les enfants apportent aussi du bonheur : le besoin « famille » (courbe rose, poids δ) monte "
                      "avec chaque enfant. Le soin des moins de 13 ans s'ajoute à la fatigue (courbe rouge). Le bilan dépend de son "
                      "désir d'enfant δ ; en moyenne les parents sont plus heureux que les sans-enfants (0,71 contre 0,57, F-005).</p>")
    else:
        happy_txt += ("<p class='note'>Limite du modèle : dans la v1, <b>les enfants coûtent mais n'apportent rien</b> au bonheur de leurs "
                      "parents (il n'y a pas encore de besoin d'amour ou de famille). Le creux du bonheur pendant les années d'enfants est "
                      "donc exagéré par construction : c'est une propriété du modèle, pas un résultat sur la vraie vie.</p>")
    retire_txt = ""
    ret = age >= cfg.life.R
    if ret.any() and cfg.economy.get("pension_indexed", False):
        retire_txt = (f"<p>À la retraite, le revenu devient la pension, indexée sur le prix de la nourriture (1,2 jour de nourriture par "
                      f"jour, décision D-013) : λ passe à {f2(Y['lambda_mean'][ret].max(), 2)} au plus. Personne ne planifie sa retraite "
                      f"(il faudrait l'équation de Bellman), mais l'altruisme pousse à garder un peu plus d'argent quand la mort approche, "
                      f"pour les enfants (A13).</p>")
    elif ret.any():
        retire_txt = (f"<p>À la retraite, le revenu tombe à la pension et l'épargne fond jusqu'à {Y['money_hh'][ret][-1]:.0f} pièce(s) : "
                      f"λ remonte à {f2(Y['lambda_mean'][ret].max(), 2)}. Personne n'a mis de côté pour ses vieux jours, parce que la v1 ne "
                      f"planifie pas (elle ne garde de l'argent que pour se sentir en sécurité sur {cfg.needs.T_sec} jours). "
                      f"Planifier la retraite demandera l'équation de Bellman.</p>")
    death_txt = (f"<p>Mourir à {death[1]:.0f} ans : la loi de Gompertz donnait {p_reach * 100:.0f} % de chances à un adulte de 18 ans "
                 f"d'atteindre cet âge. Décès de vieillesse = hasard pur, identique pour tous.</p>") if death and p_reach else ""

    contrast = ""
    if bf and bf[0] != pid and cfg.family.get("birth_mode", "random") != "decision":
        rr = y["id"] == bf[0]
        contrast = (f"<p class='note'><b>Contre-exemple :</b> #{bf[0]} a eu <b>{bf[1]} enfants</b>. Comme les naissances ne dépendent pas des moyens, "
                    f"ce ménage n'a plus pu nourrir tout le monde : faim moyenne jusqu'à {f2(y['hunger_mean'][rr].max())}, λ annuel moyen jusqu'à "
                    f"{y['lambda_mean'][rr].max():.0f}. Dans la réalité on déciderait d'avoir moins d'enfants — c'est exactement ce qu'un futur "
                    f"module « désir d'enfant » devra modéliser (l'exposant ζ du modèle est un premier bouton pour ça).</p>")

    traits_tbl = (
        "<table class='data'><tr><th>Trait</th><th>Valeur</th><th>Ce que ça change pour elle/lui</th></tr>"
        f"<tr><td>I intelligence</td><td>{f2(T['I'])} ({lvl(T['I'])})</td><td>apprend à la vitesse L = {f2(L, 2)}/an</td></tr>"
        f"<tr><td>D discipline</td><td>{f2(T['D'])} ({lvl(T['D'])})</td><td>coût de l'effort k = {f2(k_eff, 2)} : à plein effort la fatigue tend vers {f2(min(k_eff, 1), 2)}</td></tr>"
        f"<tr><td>A ambition</td><td>{f2(T['A'])} ({lvl(T['A'])})</td><td>poids du confort {f2(om['c'][0] * 100, 0)} % du bonheur</td></tr>"
        f"<tr><td>P patience</td><td>{f2(T['P'])} ({lvl(T['P'])})</td><td>valorise une année future à {f2(gamma * 100, 1)} % d'une année présente</td></tr>"
        f"<tr><td>G goût du travail</td><td>{f2(T['G'])} ({lvl(T['G'])})</td><td>travailler à fond multiplie le bonheur par {f2(1 + j, 2)}</td></tr>"
        f"<tr><td>W, C</td><td>{f2(T['W'])}, {f2(T['C'])}</td><td>pas encore utilisés</td></tr></table>")

    return f"""
<h2 id="v-qui">Une vie racontée : #{pid}, {'une femme' if elle else 'un homme'} né{e_} en l'an {birth:.0f}</h2>
<p class="note">Personne choisie automatiquement : une vie complète (née après la période de démarrage, morte de vieillesse),
avec 3 ou 4 enfants, jamais ruinée, et dont l'effort a le plus varié. Tout ce qui suit est calculé à partir des journaux de la
simulation et des équations ; rien n'est écrit à la main. Pour raconter une autre vie :
<code>python analysis/pages/life_page.py {run_path} &lt;numéro&gt;</code>.</p>
<div class="grid2"><div>
<h3>Sa vie en bref</h3><ul>{''.join(tl)}</ul></div><div>
<h3>Sa personnalité</h3>{traits_tbl}{V.genes_table(Y)}</div></div>

<h3>Sa vie en quatre graphes</h3>
<p>Zone grise : l'enfance (les chiffres sont ceux du ménage des parents). Pointillés roses : naissance de ses enfants ;
tirets violets : mise en couple.</p>
{fig_life}

<h3>Année par année (tous les 5 ans)</h3>
<p>Revenu, nourriture et confort sont les totaux du <b>ménage</b> sur l'année ; l'épargne est l'argent gardé en fin d'année.
Un jour de nourriture coûte {cfg.prices.p_food:g} pièce au prix de base, plus quand la population est nombreuse (limite malthusienne) :
un ménage de {int(Y['n_hh'].max())} dépense donc au moins {int(Y['n_hh'].max()) * 365} pièces par an rien que pour manger.</p>
{''.join(tbl)}

<h2 id="v-pourquoi">Pourquoi ? Les choix expliqués par les équations</h2>
<h3>1. Pourquoi travaille-t-{il_elle} plus ou moins selon les périodes ?</h3>
<p>Chaque jour, {il_elle} compare tous les niveaux d'effort avec la formule U(e) (onglet 1, §6). Ci-dessous, les courbes recalculées
avec ses vraies valeurs à trois moments de sa vie. Le point le plus haut de chaque courbe est l'effort qu'{il_elle} choisit.</p>
{fig_effort}
{''.join(eff_tbl)}
<p>Les quatre dernières colonnes : ce que l'effort choisi apporte (ou coûte) par rapport à ne rien faire, en unités de bonheur par jour.</p>
{why_effort}

<h3>2. Pourquoi son bonheur chute-t-il quand les enfants arrivent ?</h3>
{fig_happy}
{happy_txt}

<h3>3. Pourquoi {len(kids)} enfants, et à ces âges-là ?</h3>
{V.births_section(r, cfg, pid, Y, partner, kid_ages, elle, _img) or kids_txt}
{contrast}

<h3>4. Pourquoi ce partenaire, à cet âge ?</h3>
{V.love_text(r, cfg, pid, Y, partner, pair_age if pair_age is not None else 0, il_elle) or pair_txt}

{V.school_text(r, cfg, pid, Y, birth, il_elle)}
{V.gifts_text(r, pid, kids, birth)}

<h3>5. Et la fin de vie ?</h3>
{retire_txt}
{death_txt}
"""


if __name__ == "__main__":
    run = sys.argv[1]
    who = int(sys.argv[2]) if len(sys.argv) > 2 else None
    html = render(run, None, who)
    out = Path(run) / "report" / f"life_{who or 'auto'}.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(f"<!doctype html><meta charset='utf-8'><body style='font-family:system-ui;max-width:1100px;margin:auto'>{html}</body>",
                   encoding="utf-8")
    print(f"wrote {out}")
