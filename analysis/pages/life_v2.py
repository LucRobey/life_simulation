"""Sections of « Une vie racontée » for the v2 mechanisms (MODEL.md A11–A14): genes, school,
love, births as decisions, gifts. Each function returns an HTML fragment (French), computed from the
logs and the model's own formulas, so every "why" is the equation evaluated on this person's data.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from lifesim.systems.births import birth_probability, birth_utility_terms  # noqa: E402
from lifesim.systems.education import enrol_utility, pass_probability  # noqa: E402

TR = "IDAWPCG"


def f2(x, d=2):
    return f"{x:.{d}f}".replace(".", ",")


def fs(x, d=2):
    """Signed number, French decimal comma."""
    return f"{x:+.{d}f}".replace(".", ",")


def sig(x):
    return 1.0 / (1.0 + math.exp(-x))


def has_v2(y) -> bool:
    return "g_d_child" in y


def person_rows(y, pid):
    rows = np.flatnonzero(y["id"] == pid)
    rows = rows[np.argsort(y["age"][rows])]
    return {k: v[rows] for k, v in y.items()}


def row_at(Y, year):
    i = np.flatnonzero(Y["year"] == year)
    return int(i[0]) if i.size else None


def gene(Y, name):
    col = "g_" + name
    return float(Y[col][0]) if col in Y else None


# ----------------------------------------------------------------------------- genes
LOVE_WORDS = {
    "b_age": ("l'âge", "attiré·e par plus âgé", "attiré·e par plus jeune"),
    "b_gap": ("l'écart d'âge", "aime les grands écarts", "préfère un âge proche"),
    "b_wealth": ("la richesse", "attiré·e par les riches", "méfiant·e envers les riches"),
    "b_wage": ("le salaire", "attiré·e par les bons salaires", "indifférent·e aux salaires, voire l'inverse"),
    "b_happy": ("le bonheur", "attiré·e par les gens heureux", "attiré·e par les gens moins heureux"),
    "b_similar": ("la ressemblance", "cherche quelqu'un qui lui ressemble", "attiré·e par les différences"),
}


def genes_table(Y) -> str:
    if not has_v2(Y):
        return ""
    rows = []
    d, a = gene(Y, "d_child"), gene(Y, "altruism")
    rows.append(f"<tr><td>δ désir d'enfant</td><td>{f2(sig(d))}</td><td>poids du besoin « famille » dans son bonheur</td></tr>")
    if a is not None:
        rows.append(f"<tr><td>α altruisme</td><td>{f2(sig(a))}</td><td>ce que comptent ses enfants dans ses choix (repas, dons, études, héritage)</td></tr>")
    for g, (what, plus, minus) in LOVE_WORDS.items():
        v = gene(Y, g)
        if v is None:
            continue
        word = "presque indifférent·e" if abs(v) < 0.15 else (plus if v > 0 else minus)
        rows.append(f"<tr><td>β {what}</td><td>{fs(v)}</td><td>{word}</td></tr>")
    th = gene(Y, "theta")
    if th is not None:
        word = "plutôt exigeant·e" if th > 0.15 else ("peu exigeant·e" if th < -0.15 else "exigence moyenne")
        rows.append(f"<tr><td>θ exigence</td><td>{fs(th)}</td><td>{word}</td></tr>")
    return ("<h3>Ses gènes de famille et d'amour</h3><table class='data'><tr><th>Gène</th><th>Valeur</th><th>Ce que ça veut dire</th></tr>"
            + "".join(rows) + "</table><p class='note'>Les poids d'attirance β sont sur l'échelle de la « chimie » (le hasard "
            "d'une rencontre, écart-type 1) : β = 0,5 veut dire qu'un écart-type de ce critère compte comme une demi-unité de chimie.</p>")


# ----------------------------------------------------------------------------- school
def school_text(r, cfg, pid, Y, birth, il_elle) -> str:
    if "edu" not in Y or not cfg.get("education", {}).get("enabled", False):
        return ""
    ev, y = r.events, r.yearly
    mine = ev["person"] == pid
    kinds = {"school_start": "commence", "school_done": "termine", "school_fail": "échoue en", "school_dropout": "abandonne (plus d'argent pour payer)"}
    lvl = {1: "le secondaire", 2: "le supérieur"}
    lines = []
    for t, word in kinds.items():
        m = mine & (ev["type"] == t)
        for yr, v in zip(ev["year"][m], ev["value"][m]):
            lines.append((yr, f"<li><b>{yr - birth:.0f} ans</b> — {word} {lvl.get(int(v), '')}.</li>"))
    lines.sort()
    out = ["<h3>Pourquoi ces études (ou pas) ?</h3>"]
    if lines:
        out.append("<ul>" + "".join(l for _, l in lines) + "</ul>")
    else:
        out.append(f"<p>{il_elle.capitalize()} n'a jamais été scolarisé·e après 15 ans.</p>")
    # the decision at 15, recomputed with the parents' values
    i14 = int(np.argmin(np.abs(Y["age"] - 14.5)))
    if Y["age"][i14] > 16:
        return "".join(out)
    yr = int(Y["year"][i14])
    mo, fa = r.parents.get(pid, (-1, -1))
    alphas, gammas = [], []
    ec = cfg.effort
    for par in (mo, fa):
        if par < 0:
            continue
        P = person_rows(y, par)
        if P["id"].size == 0 or "g_altruism" not in P:
            continue
        alphas.append(sig(P["g_altruism"][0]))
        gammas.append(ec.gamma_min + (ec.gamma_max - ec.gamma_min) * P["P"][0])
    if not alphas:
        return "".join(out)
    a_bar, g_bar = float(np.mean(alphas)), float(np.mean(gammas))
    lam = float(Y["lambda_mean"][i14])
    k = (y["year"] == yr) & (y["age"] >= 18) & (y["age"] < cfg.life.R)
    lam_bar = float(np.median(y["lambda_mean"][k])) if k.any() else lam
    dU = float(enrol_utility(cfg, 1, np.array([lam]), lam_bar, np.array([a_bar]), np.array([g_bar]))[0])
    tuition = -float(enrol_utility(cfg, 1, np.array([lam]), lam_bar, np.array([0.0]), np.array([g_bar]))[0])
    gain = dU + tuition
    prob = sig(dU / cfg.education.s_e)
    p_pass = float(pass_probability(cfg, np.array([Y["I"][0]]))[0])
    out.append(
        f"<p>À 15 ans, ses parents (altruisme moyen ᾱ = {f2(a_bar)}) ont comparé, en valeur actualisée (onglet 1) : "
        f"<b>ce que l'enfant gagnera</b> grâce au diplôme, compté avec leur altruisme et au λ d'un adulte typique "
        f"(λ̄ = {f2(lam_bar, 3)}) : +{f2(gain, 2)} ; et <b>les frais de scolarité</b>, qui leur coûtent leur propre λ = {f2(lam, 3)} : "
        f"−{f2(tuition, 2)}. Bilan ΔU = {f2(dU, 2)} → probabilité d'inscription {f2(100 * prob, 0)} %. "
        f"Un ménage plus pauvre (λ plus élevé) trouve l'école plus chère ; des parents moins altruistes en voient moins l'intérêt. "
        f"Son intelligence (I = {f2(Y['I'][0])}) lui donnait {f2(100 * p_pass, 0)} % de chances de réussir chaque année.</p>")
    return "".join(out)


# ----------------------------------------------------------------------------- love
def love_text(r, cfg, pid, Y, partner, pair_age, il_elle) -> str:
    path = Path(r.path) / "pairs.parquet" if hasattr(r, "path") else None
    if partner < 0 or path is None or not path.exists() or gene(Y, "b_age") is None:
        return ""
    t = {k: np.asarray(v) for k, v in pq.read_table(path).to_pydict().items()}
    m = ((t["a"] == pid) & (t["b"] == partner)) | ((t["b"] == pid) & (t["a"] == partner))
    if not m.any():
        return ""
    i = int(np.flatnonzero(m)[0])
    me_a = t["a"][i] == pid
    wcol = "wealth" if "wealth_a" in t else "money"
    me = {"age": t["age_a" if me_a else "age_b"][i]}
    other = {"age": t["age_b" if me_a else "age_a"][i], "wealth": t[f"{wcol}_b" if me_a else f"{wcol}_a"][i],
             "wage": t["wage_b" if me_a else "wage_a"][i], "H": t["H_b" if me_a else "H_a"][i]}
    sim = float(t["similarity"][i])
    yr = int(t["day"][i] // 365)
    y = r.yearly
    k = (y["year"] == yr) & (y["partner"] < 0) & (y["age"] >= 18)
    if k.sum() < 5:
        return ""
    wealth_y = np.log1p(y["money_pc"][k] + y["K_pc"][k]) if wcol == "wealth" else np.log1p(y["money_pc"][k])

    def z(val, arr):
        sd = arr.std()
        return (val - arr.mean()) / sd if sd > 0 else 0.0
    terms = {
        "son âge": gene(Y, "b_age") * z(other["age"], y["age"][k]),
        "l'écart d'âge": gene(Y, "b_gap") * abs(me["age"] - other["age"]) / 10.0,
        "sa richesse": gene(Y, "b_wealth") * z(math.log1p(other["wealth"]), wealth_y),
        "son salaire": gene(Y, "b_wage") * z(other["wage"], y["wage_mean"][k]),
        "son bonheur": gene(Y, "b_happy") * z(other["H"], y["H_mean"][k]),
    }
    rows = "".join(f"<li>{name} : {fs(v)}</li>" for name, v in terms.items())
    total = sum(terms.values())
    th = gene(Y, "theta")
    return (f"<p>À {pair_age:.0f} ans, {il_elle} a rencontré #{partner} ({other['age']:.0f} ans) sur le marché des célibataires. "
            f"Son attirance A pour cette personne se décompose, selon <b>ses propres gènes</b>, en (la ressemblance de caractère, "
            f"{f2(sim)}, compte en plus selon son gène β ressemblance) :</p><ul>{rows}</ul>"
            f"<p>Soit {fs(total)} avant la « chimie » de la rencontre (un tirage au hasard d'écart-type 1). "
            f"Le couple s'est formé parce que l'attirance, chimie comprise, dépassait son exigence θ = {fs(th)} — et que "
            f"l'autre l'acceptait aussi de son côté (acceptation mutuelle). Rien de tout cela n'est écrit dans une règle : "
            f"ce sont les poids que l'évolution a laissés dans ses gènes.</p>")


# ----------------------------------------------------------------------------- births as decisions
def births_section(r, cfg, pid, Y, partner, kid_ages, elle, img) -> str:
    if cfg.get("family", {}).get("birth_mode", "random") != "decision" or partner < 0 or not has_v2(Y):
        return ""
    y = r.yearly
    P = person_rows(y, partner)
    years = np.intersect1d(Y["year"], P["year"])
    mo_Y, fa_Y = (Y, P) if elle else (P, Y)
    d = r.daily
    yi = np.floor(d["year"]).astype(int)
    pf = np.bincount(yi, weights=d["p_food"]) / np.bincount(yi) if "p_food" in d else None
    rows = []
    for yr in years:
        im, ifa = row_at(mo_Y, yr), row_at(fa_Y, yr)
        if im is None or ifa is None:
            continue
        a_m = mo_Y["age"][im]
        if a_m < cfg.family.birth_age_min or a_m > cfg.family.birth_age_max:
            continue
        sel = (mo_Y, im), (fa_Y, ifa)
        tr = np.array([[[Z[t][i] for t in TR]] for Z, i in sel])
        g = lambda Z, i, n: np.array([[Z[n][i]]])  # noqa: E731
        n_c = np.vstack([g(Z, i, "n_children")[0] for Z, i in sel])
        delta = np.vstack([[sig(Z["g_d_child"][i])] for Z, i in sel])
        S = np.vstack([[Z["skill"][i]] for Z, i in sel])
        ag = np.vstack([[Z["age"][i]] for Z, i in sel])
        care = np.vstack([[Z["care_mean"][i]] for Z, i in sel]) if "care_mean" in Y else np.zeros((2, 1))
        edu = np.vstack([[Z["edu"][i]] for Z, i in sel]) if "edu" in Y else None
        lam = np.array([Y["lambda_mean"][row_at(Y, yr)]])
        price = float(pf[min(int(yr), pf.size - 1)]) if pf is not None else cfg.prices.p_food
        joy, food, care_c = birth_utility_terms(cfg, lam, price, n_c, delta, tr, S, ag, care, edu)
        dU = float(joy[0] - food[0] + care_c[0])
        p_year = 1 - math.exp(-365 * float(birth_probability(cfg, np.array([dU]))[0]))
        rows.append((float(Y["age"][row_at(Y, yr)]), float(joy[0]), float(food[0]), float(care_c[0]), dU, p_year, int(n_c[0, 0])))
    if not rows:
        return ""
    R = np.array(rows)
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.6))
    ax[0].plot(R[:, 0], R[:, 1], color="#c2185b", lw=2, label="joie d'un enfant de plus (à vie)")
    ax[0].plot(R[:, 0], -R[:, 2], color="#e0a33a", lw=2, label="coût nourriture (18 ans)")
    ax[0].plot(R[:, 0], R[:, 3], color="#d62728", lw=2, label="coût du soin (13 ans)")
    ax[0].plot(R[:, 0], R[:, 4], color="#222", lw=2.2, ls="--", label="bilan ΔU")
    ax[0].axhline(0, color="#bbb", lw=0.8)
    ax[0].set_title("La décision d'avoir un enfant, année par année", loc="left", fontweight="bold", fontsize=11)
    ax[0].set_xlabel("âge")
    ax[0].legend(frameon=False, fontsize=8)
    ax[1].plot(R[:, 0], 100 * R[:, 5], color="#5b4fd6", lw=2)
    for a in kid_ages:
        ax[0].axvline(a, color="#c2185b", ls=":", lw=1)
        ax[1].axvline(a, color="#c2185b", ls=":", lw=1)
    ax[1].set_ylim(0, 100 * cfg.family.p_max * 1.05)
    ax[1].set_title("Probabilité d'une naissance dans l'année (%)", loc="left", fontweight="bold", fontsize=11)
    ax[1].set_xlabel("âge")
    for a_ in ax:
        a_.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    first = R[R[:, 6] == 0]
    later = R[R[:, 6] >= 1]
    txt = (f"<p>Les enfants sont maintenant une <b>décision</b> du couple (onglet 1, A12). Chaque année on compare, en valeur "
           f"actualisée : la <b>joie</b> d'un enfant de plus pour les deux parents, toute leur vie (elle diminue avec le nombre "
           f"d'enfants déjà là), le <b>coût de la nourriture</b> pendant 18 ans (au prix fictif de l'argent λ du ménage) et le "
           f"<b>coût du soin</b> pendant 13 ans (l'utilité perdue en réduisant le travail et en se fatiguant). Les pointillés roses "
           f"marquent les naissances réelles.</p>")
    if first.size:
        txt += (f"<p>Sans enfant, le bilan valait en moyenne {f2(first[:, 4].mean())} (probabilité {f2(100 * first[:, 5].mean(), 0)} % par an). ")
    if later.size:
        txt += (f"Avec déjà des enfants, il tombait à {f2(later[:, 4].mean())} ({f2(100 * later[:, 5].mean(), 0)} % par an) : "
                f"la joie supplémentaire diminue et le soin des petits pèse.</p>")
    return txt + img(fig)


# ----------------------------------------------------------------------------- gifts
def gifts_goods(info) -> float:
    try:
        return float(str(info).split("=")[1])
    except Exception:
        return 0.0


def gifts_text(r, pid, kids, birth) -> str:
    ev = r.events
    m = ev["type"] == "gift"
    if not m.any():
        return ""
    goods = gifts_goods
    out = []
    mine = m & (ev["person"] == pid)
    for yr, v, info in zip(ev["year"][mine], ev["value"][mine], ev["info"][mine]):
        out.append(f"<li>En quittant ses parents à {yr - birth:.0f} ans, a reçu {v:.0f} pièce(s) et {goods(info):.0f} unités de biens.</li>")
    for k in kids:
        mk = m & (ev["person"] == k)
        for yr, v, info in zip(ev["year"][mk], ev["value"][mk], ev["info"][mk]):
            out.append(f"<li>À {yr - birth:.0f} ans, a donné à #{k} qui partait : {v:.0f} pièce(s) et {goods(info):.0f} unités de biens.</li>")
    if not out:
        return ""
    return ("<h3>Dons au départ du foyer</h3><ul>" + "".join(out) + "</ul><p>Le don vaut α × la part de chacun dans l'argent et les "
            "biens du ménage (A13). Les parents altruistes donnent plus — mais en F-005, l'évolution a pénalisé ces dons de biens, "
            "qui ne rapportent pas de descendants (règle de Hamilton).</p>")
