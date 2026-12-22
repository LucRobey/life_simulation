"""Every prediction becomes a test: effect e, its standard error se, z = e / se and a verdict
(MODEL.md C5.6, app milestone M7). Called by digest.write (digest v5; v7 adds ANALYSIS 6, v8 the second part of
ANALYSIS 1, v9 ANALYSIS 2).

    digest/hypotheses.parquet   one row per test or part of a test:
        id ("C5.4a"), test ("C5.4"), source ("MODEL C5", "A11 love", "ANALYSIS"), number ("4"),
        part ("a", "b" or ""), prediction (one sentence), topic (money, body, mind, family, learning,
        genes), gene (the gene it is about, or ""), e, se, z, n (observations), verdict (one of
        detectors.cards.VERDICTS), word (what the board writes: the verdict, or "within drift" for a
        supported "no effect" prediction), text (its numbers in words), waits (what an untestable
        test waits for), detail (JSON: the numbers the card draws).

One pure function per test below; each returns {e, se, z, n, ...}. `compute` reads the run and
the digest's other tables (genes, the generations of C1.1, mobility.json) and calls them.
Every test uses one observation per person, couple or household (MODEL C5.6 "Independence").
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from load import Run, group_mean, rank01, within_group_rank  # noqa: E402

NT = "not testable yet"
SOURCES = ("MODEL C5", "A11 love", "ANALYSIS")
COLUMNS = ("id", "test", "source", "number", "part", "prediction", "topic", "gene", "e", "se", "z", "n",
           "verdict", "word", "text", "waits", "detail")
TEXT_COLUMNS = ("id", "test", "source", "number", "part", "prediction", "topic", "gene", "verdict", "word",
                "text", "waits", "detail")

# Every prediction ever written, in board order: (test, source, number, prediction, topic, waits).
# waits = what an untestable prediction waits for ("" when this run can test it).
PREDICTIONS = [
    ("C5.1", "MODEL C5", "1", "Altruism α and the desire for children δ rise from a random start; lines with α ≈ 0 die out.",
     "family", ""),
    ("C5.2", "MODEL C5", "2", "Pickiness θ settles at an intermediate value: too picky and not picky enough both leave "
     "fewer children.", "family", ""),
    ("C5.3", "MODEL C5", "3", "The taste for wealth β_wealth becomes positive only in a world where parents' resources "
     "help their children, and only after α has risen.", "family",
     "two worlds, with and without parents' resources helping their children (experiments, M11's Atlas)"),
    ("C5.4", "MODEL C5", "4", "Dynasties appear: the wealth correlation within couples rises over generations and "
     "mobility falls.", "money", ""),
    ("C5.6a", "MODEL C5", "6a", "With care fatigue, births get spaced.", "family",
     "two worlds, with and without care fatigue (experiments, M11's Atlas)"),
    ("C5.6b", "MODEL C5", "6b", "Couples are worth more than singles: a person is happier in their years in a couple.",
     "mind", ""),
    ("C5.6c", "MODEL C5", "6c", "The partner with the lower wage takes more of the care.", "family", ""),
    ("A11.1", "A11 love", "1", "β_age becomes strongly negative: people come to prefer younger partners.", "family", ""),
    ("A11.2", "A11 love", "2", "Couples become similar in age, even if β_gap stays near 0.", "family", ""),
    ("A11.3", "A11 love", "3", "Pickiness θ settles at an intermediate value (the test of C5.2).", "family", ""),
    ("A11.4", "A11 love", "4", "β_wealth and β_wage stay weak: parents' money barely helps their children.", "family", ""),
    ("A11.5", "A11 love", "5", "β_happy and β_similar are neutral: they drift.", "family", ""),
    ("A11.6", "A11 love", "6", "Early generations: fertility drops, then recovers as β_age evolves.", "family",
     "a test of a shape over time (a dip then a recovery), not written yet"),
    ("AN.1", "ANALYSIS", "1", "The poor work harder (effort falls with wealth), because money is worth more to them.", "learning", ""),
    ("AN.2", "ANALYSIS", "2", "Head starts fade when skill does not compound, and persist when it does.", "learning", ""),
    ("AN.3", "ANALYSIS", "3", "Scarcity trap: hungry teenagers choose work over school even when school pays more.",
     "learning", "a test of the school choices of hungry teenagers, not written yet"),
    ("AN.4", "ANALYSIS", "4", "Poverty trap: with expensive school and no loans, dynasty wealth splits into two "
     "stable groups.", "money", "two worlds, cheap and expensive school, and a test of two stable groups (M11's Atlas)"),
    ("AN.5", "ANALYSIS", "5", "Engel's law and a concave (≈ log) money–happiness curve emerge without being coded.",
     "money", ""),
    ("AN.6", "ANALYSIS", "6", "Rich but unhappy: ambitious, comparing people get rich and stay unhappy; simple, warm "
     "people with modest means are among the happiest.", "mind", ""),
    ("AN.7", "ANALYSIS", "7", "Loneliness trap: unhappy people pair less, which keeps them unhappy.", "mind",
     "a test of the happiness of singles (two groups) and of who pairs, not written yet"),
    ("AN.9", "ANALYSIS", "9", "Couples survive shocks better, thanks to pooled food and money.", "family",
     "shocks (famines) in a world and a test of who survives them, not written yet"),
]
NULL_TESTS = {"A11.4", "A11.5"}          # "no effect" predictions: supported = within drift


# ---------------------------------------------------------------- verdicts (MODEL C5.6)
def verdict(z: float, flag: float) -> str:
    """The prediction says e > 0: supported when z >= flag, refuted when z <= -flag, undecided between."""
    if z is None or not np.isfinite(z):
        return NT
    return "supported" if z >= flag else "refuted" if z <= -flag else "undecided"


def null_verdict(z: float, flag: float) -> str:
    """A "no effect" prediction: supported (within drift) when |z| < flag, refuted otherwise."""
    if z is None or not np.isfinite(z):
        return NT
    return "supported" if abs(z) < flag else "refuted"


def combine(verdicts: list[str]) -> str:
    """Several parts: refuted when any is, supported when all are, not testable when none can be
    tested, undecided otherwise (a part untestable next to a supported one leaves the test open)."""
    v = list(verdicts)
    if "refuted" in v:
        return "refuted"
    if v and all(x == "supported" for x in v):
        return "supported"
    if all(x == NT for x in v):
        return NT
    return "undecided"


def result(e, se, n, **extra) -> dict:
    e = float(e) if e is not None else np.nan
    se = float(se) if se is not None else np.nan
    z = e / se if np.isfinite(e) and np.isfinite(se) and se > 0 else np.nan
    return {"e": e, "se": se, "z": z, "n": int(n), **extra}


def untestable(n=0, why="", **extra) -> dict:
    return {"e": np.nan, "se": np.nan, "z": np.nan, "n": int(n), "why": why, **extra}


# ---------------------------------------------------------------- the small statistics
def ols(y: np.ndarray, X: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """y = a + X b + e -> (b, se of b, R²); se² from s² (AᵀA)⁻¹, s² = RSS / (n − p − 1)."""
    y = np.asarray(y, float)
    X = np.asarray(X, float).reshape(len(y), -1)
    n, p = X.shape
    A = np.column_stack([np.ones(n), X])
    coef, *_ = np.linalg.lstsq(A, y, rcond=None)
    resid = y - A @ coef
    rss, tss = float(resid @ resid), float(((y - y.mean()) ** 2).sum())
    r2 = 1 - rss / tss if tss > 0 else np.nan
    if n - p - 1 <= 0:
        return coef[1:], np.full(p, np.nan), r2
    cov = rss / (n - p - 1) * np.linalg.pinv(A.T @ A)
    return coef[1:], np.sqrt(np.maximum(np.diag(cov), 0))[1:], r2


def spearman(a, b) -> float:
    ra, rb = rank01(a), rank01(b)
    if len(ra) < 3 or ra.std() == 0 or rb.std() == 0:
        return np.nan
    return float(np.corrcoef(ra, rb)[0, 1])


def per_key_mean(keys, values) -> tuple[np.ndarray, np.ndarray]:
    ok = np.isfinite(np.asarray(values, float))
    return group_mean(np.asarray(keys)[ok], np.asarray(values, float)[ok])


def eras(years, era: float) -> np.ndarray:
    return np.floor(np.asarray(years, float) / era) * era


# ---------------------------------------------------------------- the tests, one pure function each
def pooled_z(Z: float, K: int) -> dict:
    """C5.1, A11.1, A11.4, A11.5: the pooled selection score of C1.1 is already a z-score (se = 1).
    Fewer than 2 generations: not testable (as C1.1)."""
    if K < 2 or Z is None or not np.isfinite(Z):
        return untestable(K, "fewer than 2 generations count", K=int(K))
    return result(Z, 1.0, K, K=int(K))


def stabilizing(cohorts: list[tuple[np.ndarray, np.ndarray]], min_n: int = 3) -> dict:
    """C5.2: in each generation, w/w̄ = a + β x + (γ/2) x² (x = θ standardised in the generation),
    γ pooled over generations by inverse variance; e = −γ̂. Also β̂ (pooled the same way), the
    optimum x* = −β̂/γ̂ and the last generation's 5th and 95th percentiles of x."""
    g, gse, b, bse, used = [], [], [], [], []
    for w, theta in cohorts:
        w, theta = np.asarray(w, float), np.asarray(theta, float)
        if len(w) < max(min_n, 4) or w.mean() <= 0 or theta.std() == 0:
            continue
        x = (theta - theta.mean()) / theta.std()
        coef, se, _ = ols(w / w.mean(), np.column_stack([x, x ** 2 / 2]))
        if not (np.isfinite(se).all() and (se > 0).all()):
            continue
        b.append(coef[0]), bse.append(se[0]), g.append(coef[1]), gse.append(se[1]), used.append(x)
    if not g:
        return untestable(0, "no generation could be fitted", K=0)
    wg, wb = 1 / np.square(gse), 1 / np.square(bse)
    gamma, se_g = float((np.array(g) * wg).sum() / wg.sum()), float(1 / np.sqrt(wg.sum()))
    beta = float((np.array(b) * wb).sum() / wb.sum())
    x_star = -beta / gamma if gamma != 0 else np.nan
    q5, q95 = (float(v) for v in np.quantile(used[-1], [0.05, 0.95]))
    return result(-gamma, se_g, len(g), K=len(g), gamma=gamma, beta=beta, x_star=float(x_star), q5=q5, q95=q95,
                  inside=bool(np.isfinite(x_star) and q5 <= x_star <= q95), gammas=[float(v) for v in g],
                  gamma_se=[float(v) for v in gse])


def era_pick(era_of: np.ndarray, min_n: int) -> list[float]:
    """The eras holding at least min_n observations, in order."""
    u, c = np.unique(era_of, return_counts=True)
    return [float(a) for a, k in zip(u, c) if k >= min_n]


def couple_wealth(year, wealth_a, wealth_b, era: float, min_n: int) -> dict:
    """C5.4 a: Spearman ρ of the partners' wealths among the couples formed in an era; e = atanh ρ_last −
    atanh ρ_first, se = √(1/(n_first − 3) + 1/(n_last − 3)). Eras with fewer than min_n couples are skipped."""
    year, wa, wb = (np.asarray(v, float) for v in (year, wealth_a, wealth_b))
    ok = np.isfinite(year) & np.isfinite(wa) & np.isfinite(wb)
    e_of = eras(year[ok], era)
    keep = era_pick(e_of, max(min_n, 4))
    rows = [{"from": a, "to": a + era, "n": int((e_of == a).sum()),
             "rho": spearman(wa[ok][e_of == a], wb[ok][e_of == a])} for a in keep]
    if len(rows) < 2:
        return untestable(sum(r["n"] for r in rows), "fewer than two eras with enough couples", eras=rows)
    f, l = rows[0], rows[-1]
    e = math.atanh(np.clip(l["rho"], -0.999999, 0.999999)) - math.atanh(np.clip(f["rho"], -0.999999, 0.999999))
    return result(e, math.sqrt(1 / (f["n"] - 3) + 1 / (l["n"] - 3)), f["n"] + l["n"], eras=rows)


def slope_change(mob: dict | None) -> dict:
    """C5.4 b: the rank slope of mobility.json, last era minus first (eras with too few pairs skipped)."""
    rows = [{"from": r["from"], "to": r["to"], "n": r["n_pairs"], "slope": r["rank_slope"], "se": r.get("rank_slope_se")}
            for r in (mob or {}).get("eras", []) if not r.get("too_few") and r.get("rank_slope") is not None
            and r.get("rank_slope_se") is not None]
    if len(rows) < 2:
        return untestable(sum(r["n"] for r in rows), "fewer than two eras with enough families", eras=rows)
    f, l = rows[0], rows[-1]
    return result(l["slope"] - f["slope"], math.sqrt(f["se"] ** 2 + l["se"] ** 2), f["n"] + l["n"], eras=rows)


def paired_difference(d) -> dict:
    """The mean of paired differences, se = sd / √n (ddof 1)."""
    d = np.asarray(d, float)
    d = d[np.isfinite(d)]
    if len(d) < 2:
        return untestable(len(d), "too few pairs")
    return result(d.mean(), d.std(ddof=1) / np.sqrt(len(d)), len(d))


def couple_vs_single(ids, age, in_couple, H, ages: tuple[float, float], min_n: int) -> dict:
    """C5.6 b: adults of the ages given, each person's mean H over the years in a couple minus over the
    years single (people with both kinds of years); e = mean difference, se = sd / √n."""
    ids, age, cpl, H = np.asarray(ids), np.asarray(age, float), np.asarray(in_couple, bool), np.asarray(H, float)
    m = (age >= ages[0]) & (age <= ages[1]) & np.isfinite(H)
    uc, hc = group_mean(ids[m & cpl], H[m & cpl])
    us, hs = group_mean(ids[m & ~cpl], H[m & ~cpl])
    both, ic, is_ = np.intersect1d(uc, us, return_indices=True)
    d = hc[ic] - hs[is_]
    if len(d) < max(min_n, 2):
        return untestable(len(d), f"only {len(d)} people lived both in a couple and single at these ages")
    r = paired_difference(d)
    return r | {"H_couple": float(hc[ic].mean()), "H_single": float(hs[is_].mean())}


def care_share(couple, lower_wage_cares_more, min_n: int) -> dict:
    """C5.6 c: per couple, the share of its years (child under a_care at home, both working) in which the
    lower-wage partner has the higher care (1, 0, ½ on a tie); s = mean over couples, e = s − ½, se = sd / √n."""
    u, s = group_mean(np.asarray(couple), np.asarray(lower_wage_cares_more, float))
    if len(s) < max(min_n, 2):
        return untestable(len(s), f"only {len(s)} couples with a young child and both partners working")
    return result(s.mean() - 0.5, s.std(ddof=1) / np.sqrt(len(s)), len(s), share=float(s.mean()))


def age_gap(year, age_a, age_b, era: float, min_n: int) -> dict:
    """A11.2: mean |age_a − age_b| of the couples formed in the first era minus the last era's,
    se = √(sd_first²/n_first + sd_last²/n_last)."""
    year = np.asarray(year, float)
    gap = np.abs(np.asarray(age_a, float) - np.asarray(age_b, float))
    ok = np.isfinite(year) & np.isfinite(gap)
    e_of = eras(year[ok], era)
    keep = era_pick(e_of, max(min_n, 2))
    rows = [{"from": a, "to": a + era, "n": int((e_of == a).sum()), "gap": float(gap[ok][e_of == a].mean()),
             "sd": float(gap[ok][e_of == a].std(ddof=1))} for a in keep]
    if len(rows) < 2:
        return untestable(sum(r["n"] for r in rows), "fewer than two eras with enough couples", eras=rows)
    f, l = rows[0], rows[-1]
    return result(f["gap"] - l["gap"], math.sqrt(f["sd"] ** 2 / f["n"] + l["sd"] ** 2 / l["n"]), f["n"] + l["n"], eras=rows)


def slope_test(x, y, min_n: int) -> dict:
    """y = a + b x by OLS on one point per person or household; e = −b (the prediction says y falls)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    ok = np.isfinite(x) & np.isfinite(y)
    if ok.sum() < max(min_n, 3) or x[ok].std() == 0:
        return untestable(int(ok.sum()), "too few people")
    b, se, r2 = ols(y[ok], x[ok])
    return result(-b[0], se[0], int(ok.sum()), b=float(b[0]), r2=float(r2))


def effort_on_wealth(ids, rank, effort, min_n: int) -> dict:
    """ANALYSIS 1: one point per working-age person with a wage: x = mean wealth rank, y = mean effort."""
    u, x = per_key_mean(ids, rank)
    u2, y = per_key_mean(ids, effort)
    both, i, j = np.intersect1d(u, u2, return_indices=True)
    return slope_test(x[i], y[j], min_n) | {"x_mean": float(x[i].mean()) if len(i) else np.nan}


def halves_difference(ids, key, value, half_years: int) -> np.ndarray:
    """One number per person with at least 2 · half_years rows: the mean of value over the upper half of their rows
    sorted by key, minus the mean over the lower half (the middle row of an odd count is left out)."""
    ids, key, value = np.asarray(ids), np.asarray(key, float), np.asarray(value, float)
    order = np.lexsort((key, ids))
    ids, value = ids[order], value[order]
    u, start, n = np.unique(ids, return_index=True, return_counts=True)
    h = n // 2
    who = np.repeat(np.arange(len(u)), n)
    pos = np.arange(len(ids)) - np.repeat(start, n)
    low, high = pos < np.repeat(h, n), pos >= np.repeat(n - h, n)
    lo = np.bincount(who[low], weights=value[low], minlength=len(u))
    hi = np.bincount(who[high], weights=value[high], minlength=len(u))
    ok = h >= max(int(half_years), 1)
    return (hi[ok] - lo[ok]) / h[ok]


def effort_on_need(ids, age, need, effort, free, half_years: int, min_n: int) -> dict:
    """ANALYSIS 1 b: each person against themselves. Over the worker-years with no care load (free), need and effort
    lose their mean at each age; d = a person's mean effort in the needier half of their years minus the other half;
    e = mean of d, se = sd / √n. d_all: the same mean over every worker-year, care included (not a test)."""
    from character import demean_by
    ids, age, need, effort = np.asarray(ids), np.asarray(age), np.asarray(need, float), np.asarray(effort, float)
    ok = np.isfinite(need) & np.isfinite(effort)
    free = np.asarray(free, bool) & ok

    def differences(m):
        if not m.any():
            return np.zeros(0)
        return halves_difference(ids[m], demean_by(need[m], age[m]), demean_by(effort[m], age[m]), half_years)

    d, every = differences(free), differences(ok)
    extra = {"d_all": float(every.mean()) if len(every) else np.nan, "n_all": int(len(every)),
             "share_free": float(free.sum() / ok.sum()) if ok.any() else np.nan, "half_years": int(half_years)}
    if len(d) < max(min_n, 2):
        return untestable(len(d), "too few people with enough working years and no child to care for") | extra
    return paired_difference(d) | extra


def engel(hh, food, income, income_pm, min_n: int) -> dict:
    """ANALYSIS 5 a: one point per household (one value per household-year given): f = Σ food / Σ income,
    x = ln(mean income per member); OLS f = a + b x, e = −b."""
    hh = np.asarray(hh)
    u, F = group_mean(hh, np.asarray(food, float))
    _, I = group_mean(hh, np.asarray(income, float))
    _, Ipm = group_mean(hh, np.asarray(income_pm, float))
    ok = (I > 0) & (Ipm > 0)
    return slope_test(np.log(Ipm[ok]), F[ok] / I[ok], min_n) | {"share_mean": float((F[ok] / I[ok]).mean()) if ok.any() else np.nan}


def concave(ids, H, r, min_n: int) -> dict:
    """ANALYSIS 5 b: one point per adult: H̄ and r̄ (wealth per member / the year's median); OLS
    H̄ = a + b r̄ + c r̄², e = −c. Also R² of H̄ on ln r̄ and on r̄."""
    u, Hm = per_key_mean(ids, H)
    u2, rm = per_key_mean(ids, r)
    both, i, j = np.intersect1d(u, u2, return_indices=True)
    Hm, rm = Hm[i], rm[j]
    if len(Hm) < max(min_n, 4) or rm.std() == 0:
        return untestable(len(Hm), "too few adults")
    coef, se, r2q = ols(Hm, np.column_stack([rm, rm ** 2]))
    _, _, r2_lin = ols(Hm, rm)
    pos = rm > 0
    r2_log = ols(Hm[pos], np.log(rm[pos]))[2] if pos.sum() > 3 else np.nan
    return result(-coef[1], se[1], len(Hm), b=float(coef[0]), c=float(coef[1]), r2=float(r2q),
                  r2_log=float(r2_log), r2_lin=float(r2_lin))


def rich_but_unhappy(people: dict | None, min_n: int) -> tuple[dict, dict]:
    """ANALYSIS 6 on the people of C5.5 (digest/people.parquet): wealth rank and lifetime happiness regressed on the
    standardised traits together (character.directions). a: e = ambition's coefficient on wealth; b: e = minus its
    coefficient on happiness. The other traits are held fixed because traits correlate by chance (MODEL C5.6)."""
    if not people or "g_A" not in people:
        r = untestable(0, "this run logged no ambition gene")
        return r, dict(r)
    n = int(np.asarray(people["eligible"], bool).sum())
    traits = [t for t in "IDAWPCG" if "g_" + t in people]
    if n < max(min_n, len(traits) + 2):
        r = untestable(n, "too few people")
        return r, dict(r)
    from character import directions
    try:
        with np.errstate(divide="ignore", invalid="ignore"):
            d = directions(people, traits=traits, outcomes={"wealth": "wealth", "happiness": "H"})
    except np.linalg.LinAlgError:
        d = None
    j = traits.index("A")
    if d is None or not all(np.isfinite(d[o][k][j]) for o in ("wealth", "happiness") for k in ("b", "se")):
        r = untestable(n, "a trait or an outcome does not vary")
        return r, dict(r)
    w, h = d["wealth"], d["happiness"]
    return (result(w["b"][j], w["se"][j], n, b=float(w["b"][j]), traits=len(traits)),
            result(-h["b"][j], h["se"][j], n, b=float(h["b"][j]), traits=len(traits)))


def skill_left(S, start, since, traits: dict, fam) -> dict:
    """ANALYSIS 2: OLS S = c + rho · start + a · since + Σ b_T · T + noise -> {left: rho, se (the residuals of one family
    added before squaring), n}. Columns that do not vary are left out; start must vary."""
    from catchup import family_se
    S, start = np.asarray(S, float), np.asarray(start, float)
    held = [np.asarray(v, float) for v in (since, *traits.values())]
    X = np.column_stack([np.ones(len(S)), start] + [(v - v.mean()) / v.std() for v in held if v.std() > 1e-12])
    inv = np.linalg.pinv(X.T @ X)
    b = inv @ X.T @ S
    return {"left": float(b[1]), "se": family_se((X @ inv)[:, 1] * (S - X @ b), fam), "n": len(S)}


def head_start_fades(alpha: float, left: dict, years: int, min_n: int) -> dict:
    """ANALYSIS 2. left = {years since leaving: skill_left}. Is half of the head start left after `years`? Without
    compounding the prediction is no (e = ½ − rho), with it yes (e = rho − ½)."""
    r = left.get(years)
    if r is None or r["n"] < min_n:
        return untestable(0 if r is None else r["n"], f"too few people seen {years} years after leaving home")
    return result((0.5 - r["left"]) if alpha == 0 else (r["left"] - 0.5), r["se"], r["n"], left5=r["left"], years=int(years),
                  alpha=float(alpha), curve=[[int(t), v["left"], v["se"], v["n"]] for t, v in sorted(left.items())])


# ---------------------------------------------------------------- reading the run
def read_head_starts(run: Run, settings: dict) -> dict:
    """ANALYSIS 2 on one run: everyone who left home after the burn-in, by whole years since leaving."""
    from catchup import years_since
    from summary import burn_years
    h, sm, min_n = settings["hypotheses"], settings["summary"], int(settings["digest"]["min_cohort"])
    y, gone, cfg = run.yearly, run.ev("leave_home"), run.config
    traits = [t for t in "IDAWPCG" if t in y]
    if not gone or not len(gone["person"]) or not traits or not has(y, "skill", "edu", "mother"):
        return untestable(0, "this run logged no one leaving home, or no skill, diploma or trait")
    after = gone["year"] >= burn_years(float(run.meta.get("years") or y["year"].max() + 1), sm)
    order = np.argsort(gone["person"][after])
    who, day = gone["person"][after][order], gone["day"][after][order]
    if not len(who):
        return untestable(0, "nobody left home after the burn-in")
    j = np.minimum(np.searchsorted(who, y["id"]), len(who) - 1)
    rows = np.flatnonzero((who[j] == y["id"]) & (np.asarray(y["age"], float) < float(sm["retire_age"])))
    j = j[rows]
    tau = years_since(y["year"][rows], day[j])
    start = float(cfg["skill"]["S0"]) + float(cfg["education"]["s_E"]) * np.asarray(y["edu"], float)[rows]
    left = {}
    for t in sorted({int(h["head_start_years"]), *map(int, h["head_start_shown"])}):
        k = np.flatnonzero(tau == t)
        if len(k) < min_n:
            continue
        if start[k].std() < 1e-12:
            if t == int(h["head_start_years"]):
                return untestable(len(k), "no diploma sets one head start apart from another")
            continue
        r = rows[k]
        mother = np.asarray(y["mother"])[r]
        since = 365.0 * (np.asarray(y["year"])[r] + 1) - day[j[k]]
        left[t] = skill_left(np.asarray(y["skill"], float)[r], start[k], since, {q: y[q][r] for q in traits},
                             np.where(mother >= 0, mother, -1 - np.asarray(y["id"])[r]))
    return head_start_fades(float(cfg["skill"].get("alpha", 0.0)), left, int(h["head_start_years"]), min_n)


def year_key(year, ids) -> np.ndarray:
    return np.asarray(year, np.int64) * (1 << 32) + np.asarray(ids, np.int64)


def lookup(keys_sorted, order, q) -> np.ndarray:
    """Row index of each query key in the yearly table (-1 when absent)."""
    q = np.asarray(q, np.int64)
    if not len(keys_sorted):
        return np.full(len(q), -1)
    pos = np.minimum(np.searchsorted(keys_sorted, q), len(keys_sorted) - 1)
    return np.where(keys_sorted[pos] == q, order[pos], -1)


def care_rows(y: dict, a_care: float) -> tuple[np.ndarray, np.ndarray]:
    """C5.6 c from the yearly table: (couple id, 1/0/½ = the lower-wage partner cared more) per couple-year
    with a child under a_care in the household and both partners working (wage_mean > 0)."""
    year, ids, part = np.asarray(y["year"], np.int64), np.asarray(y["id"], np.int64), np.asarray(y["partner"], np.int64)
    key = year_key(year, ids)
    order = np.argsort(key, kind="mergesort")
    ks = key[order]
    hh_key = year_key(year, y["hh"])
    young = np.unique(hh_key[np.asarray(y["age"], float) < a_care])
    a = np.flatnonzero((part >= 0) & (ids < part))                       # each couple once a year
    b = lookup(ks, order, year_key(year[a], part[a]))
    a, b = a[b >= 0], b[b >= 0]
    w, c = np.asarray(y["wage_mean"], float), np.asarray(y["care_mean"], float)
    keep = np.isin(hh_key[a], young) & (w[a] > 0) & (w[b] > 0) & (w[a] != w[b]) & np.isfinite(c[a]) & np.isfinite(c[b])
    a, b = a[keep], b[keep]
    low, high = np.where(w[a] < w[b], a, b), np.where(w[a] < w[b], b, a)
    score = np.where(c[low] > c[high], 1.0, np.where(c[low] < c[high], 0.0, 0.5))
    return ids[a] * (1 << 32) + part[a], score


def read_pairs(run_dir) -> dict | None:
    import pyarrow.parquet as pq
    path = Path(run_dir) / "pairs.parquet"
    if not path.exists():
        return None
    t = pq.read_table(path)
    return {c: t.column(c).to_numpy() for c in t.column_names}


def has(y: dict, *cols) -> bool:
    return all(c in y for c in cols)


def tests(run: Run, settings: dict, rows: list[dict], genes: dict, mob: dict | None, people: dict | None = None) -> dict[str, dict]:
    """Every test of MODEL C5.6 on one run: {row id: result}. rows = the generations of C1.1
    (evolution.generations), genes = digest/genes.parquet, mob = digest/mobility.json, people = digest/people.parquet."""
    d, h, sm = settings["digest"], settings["hypotheses"], settings["summary"]
    era, min_n = float(settings["mobility"]["era_years"]), int(d["min_cohort"])
    y = run.yearly
    pooled = {}
    for g in dict.fromkeys(np.asarray(genes.get("gene", [])).tolist()):
        m = genes["gene"] == g
        pooled[g] = (float(genes["Z"][m][0]), int(genes["K"][m][0]))
    Zg = lambda g: pooled.get(g, (np.nan, 0))   # noqa: E731
    out = {}
    out["C5.1a"] = pooled_z(*Zg("altruism")) | {"gene": "altruism"}
    out["C5.1b"] = pooled_z(*Zg("d_child")) | {"gene": "d_child"}
    from evolution import genes_in
    gl = genes_in(run) if y else []
    if "theta" in gl and rows:
        j = gl.index("theta")
        out["C5.2"] = stabilizing([(r["cohort"]["w"], r["cohort"]["Z"][:, j]) for r in rows], min_n) | {"gene": "theta"}
    else:
        out["C5.2"] = untestable(0, "this run logged no pickiness gene θ or too few generations") | {"gene": "theta"}
    z_bw = Zg("b_wealth")
    out["C5.3"] = untestable(z_bw[1], "it compares two worlds", Z_b_wealth=z_bw[0], K=z_bw[1]) | {"gene": "b_wealth"}
    pairs = read_pairs(run.path)
    if pairs is not None and len(pairs.get("day", [])) and "wealth_a" in pairs:
        out["C5.4a"] = couple_wealth(np.asarray(pairs["day"], float) / 365, pairs["wealth_a"], pairs["wealth_b"], era, min_n)
    else:
        out["C5.4a"] = untestable(0, "this run logged no couples formed (pairs.parquet)")
    out["C5.4b"] = slope_change(mob)
    out["C5.6a"] = untestable(0, "it compares two worlds")
    if has(y, "partner", "H_mean", "age"):
        out["C5.6b"] = couple_vs_single(y["id"], y["age"], np.asarray(y["partner"]) >= 0, y["H_mean"],
                                        tuple(float(a) for a in h["couple_ages"]), min_n)
    else:
        out["C5.6b"] = untestable(0, "this run logged no partners or happiness")
    if has(y, "partner", "hh", "wage_mean", "care_mean", "age"):
        cid, score = care_rows(y, float(run.param("a_care", 13)))
        out["C5.6c"] = care_share(cid, score, min_n)
    else:
        out["C5.6c"] = untestable(0, "this run logged no care or wages")
    za = pooled_z(*Zg("b_age"))
    out["A11.1"] = (za | {"e": -za["e"], "z": -za["z"]}) | {"gene": "b_age", "Z": za["e"]}
    if pairs is not None and len(pairs.get("day", [])) and "age_a" in pairs:
        out["A11.2"] = age_gap(np.asarray(pairs["day"], float) / 365, pairs["age_a"], pairs["age_b"], era, min_n)
    else:
        out["A11.2"] = untestable(0, "this run logged no couples formed (pairs.parquet)")
    out["A11.3"] = dict(out["C5.2"])
    for tid, (g1, g2) in (("A11.4", ("b_wealth", "b_wage")), ("A11.5", ("b_happy", "b_similar"))):
        out[tid + "a"] = pooled_z(*Zg(g1)) | {"gene": g1}
        out[tid + "b"] = pooled_z(*Zg(g2)) | {"gene": g2}
    out["A11.6"] = untestable(0, "its test is not written yet")
    if has(y, "money_pc", "wage_mean", "effort_mean", "age"):
        age = np.asarray(y["age"], float)
        rank = within_group_rank(np.asarray(y["money_pc"], float) + np.asarray(y.get("K_pc", 0.0), float), y["year"])
        work = (age >= float(sm["adult_age"])) & (age < float(sm["retire_age"])) & (np.asarray(y["wage_mean"], float) > 0)
        out["AN.1a"] = effort_on_wealth(np.asarray(y["id"])[work], rank[work], np.asarray(y["effort_mean"], float)[work], min_n)
        if has(y, "lambda_mean", "care_mean"):
            need = within_group_rank(np.asarray(y["lambda_mean"], float)[work], np.asarray(y["year"])[work])   # among the year's workers
            out["AN.1b"] = effort_on_need(np.asarray(y["id"])[work], np.floor(age[work] + 1e-9).astype(np.int64), need,
                                          np.asarray(y["effort_mean"], float)[work], np.asarray(y["care_mean"], float)[work] == 0,
                                          int(h["need_min_years"]), min_n)
        else:
            out["AN.1b"] = untestable(0, "this run logged no need for money (λ) or no care")
    else:
        out["AN.1a"] = untestable(0, "this run logged no wages or effort")
        out["AN.1b"] = untestable(0, "this run logged no wages or effort")
    if has(y, "hh", "hh_food_year", "hh_income_year", "n_hh"):
        hk = year_key(y["year"], y["hh"])
        _, first = np.unique(hk, return_index=True)                      # one row per household-year
        inc = np.asarray(y["hh_income_year"], float)[first]
        out["AN.5a"] = engel(np.asarray(y["hh"])[first], np.asarray(y["hh_food_year"], float)[first], inc,
                             inc / np.asarray(y["n_hh"], float)[first], min_n)
    else:
        out["AN.5a"] = untestable(0, "this run logged no household food and income")
    if has(y, "money_pc", "H_mean", "age"):
        wealth = np.asarray(y["money_pc"], float) + np.asarray(y.get("K_pc", 0.0), float)
        yr = np.asarray(y["year"])
        med = {int(a): float(np.median(wealth[yr == a])) for a in np.unique(yr)}
        mrow = np.array([med[int(a)] for a in yr])
        adult = (np.asarray(y["age"], float) >= float(sm["adult_age"])) & (mrow > 0)
        out["AN.5b"] = concave(np.asarray(y["id"])[adult], np.asarray(y["H_mean"], float)[adult],
                               wealth[adult] / mrow[adult], min_n)
    else:
        out["AN.5b"] = untestable(0, "this run logged no wealth or happiness")
    out["AN.6a"], out["AN.6b"] = rich_but_unhappy(people, min_n)
    out["AN.2"] = read_head_starts(run, settings)
    for tid in ("AN.3", "AN.4", "AN.7", "AN.9"):
        out[tid] = untestable(0, "its test is not written yet")
    return out


# ---------------------------------------------------------------- words
def f(v, digits=2) -> str:
    return "–" if v is None or not np.isfinite(v) else f"{v:+.{digits}f}".replace("-", "−")


def g(v, digits=2) -> str:
    return "–" if v is None or not np.isfinite(v) else f"{v:.{digits}f}"


def words(rid: str, r: dict, settings: dict) -> str:
    """The numbers of one row in a sentence (a scientist's voice: claim, number, caveat)."""
    if not np.isfinite(r["z"]) and rid not in ("C5.3",):
        return f"Not testable in this run: {r.get('why') or 'too few observations'}."
    L = settings["digest"]["gen_years"]
    era = settings["mobility"]["era_years"]
    z = f"z = {f(r['z'], 1)}"
    if rid in ("C5.1a", "C5.1b", "A11.4a", "A11.4b", "A11.5a", "A11.5b"):
        name = {"altruism": "altruism α", "d_child": "the desire for children δ", "b_wealth": "β_wealth",
                "b_wage": "β_wage", "b_happy": "β_happy", "b_similar": "β_similar"}[r["gene"]]
        return f"Pooled selection score of {name} over {r['K']} generations of {L} years: Z = {f(r['e'], 1)}."
    if rid in ("C5.2", "A11.3"):
        where = "inside" if r["inside"] else "outside"
        return (f"Quadratic gradient of fitness on pickiness, pooled over {r['K']} generations: γ = {f(r['gamma'], 3)} "
                f"(se {g(r['se'], 3)}; {z} for −γ). The curve's top x* = {f(r['x_star'])} sd lies {where} the last "
                f"generation's range from {f(r['q5'])} to {f(r['q95'])} sd (5th to 95th percentile).")
    if rid == "C5.3":
        return (f"Not testable in one run: the prediction compares two worlds. This run's own pooled Z of β_wealth "
                f"is {f(r.get('Z_b_wealth'), 1)}.")
    if rid == "C5.4a":
        a, b = r["eras"][0], r["eras"][-1]
        return (f"Rank correlation of the partners' wealth, couples formed in years {a['from']:.0f}–{a['to']:.0f}: "
                f"ρ = {f(a['rho'])} ({a['n']} couples); in {b['from']:.0f}–{b['to']:.0f}: ρ = {f(b['rho'])} ({b['n']}). "
                f"Fisher difference {f(r['e'], 3)} (se {g(r['se'], 3)}), {z}.")
    if rid == "C5.4b":
        a, b = r["eras"][0], r["eras"][-1]
        return (f"Rank slope (child on parents) for children born {a['from']}–{a['to']}: {g(a['slope'], 3)} ± {g(a['se'], 3)} "
                f"({a['n']} families); born {b['from']}–{b['to']}: {g(b['slope'], 3)} ± {g(b['se'], 3)} ({b['n']}). "
                f"Change {f(r['e'], 3)}, {z}.")
    if rid == "C5.6b":
        lo, hi = settings["hypotheses"]["couple_ages"]
        return (f"{r['n']} people aged {lo}–{hi} lived years both in a couple and single: mean happiness "
                f"{g(r['H_couple'], 3)} in a couple, {g(r['H_single'], 3)} single; paired difference {f(r['e'], 3)} "
                f"(se {g(r['se'], 3)}), {z}.")
    if rid == "C5.6c":
        return (f"{r['n']} couples with a young child at home and both partners working: the lower-paid partner "
                f"cared more in {r['share'] * 100:.0f} % of their years on average (50 % if care did not follow "
                f"wages); {z}.")
    if rid == "A11.1":
        return f"Pooled selection score of β_age over {r['K']} generations of {L} years: Z = {f(r['Z'], 1)} (negative = as predicted)."
    if rid == "A11.2":
        a, b = r["eras"][0], r["eras"][-1]
        return (f"Mean age gap of the couples formed in years {a['from']:.0f}–{a['to']:.0f}: {g(a['gap'], 1)} years "
                f"({a['n']} couples); in {b['from']:.0f}–{b['to']:.0f}: {g(b['gap'], 1)} years ({b['n']}). "
                f"The gap shrank by {f(r['e'], 2)} years (se {g(r['se'], 2)}), {z}.")
    if rid == "AN.1a":
        return (f"{r['n']} people of working age with a wage, one point each: effort = a + b × wealth rank, "
                f"b = {f(r['b'], 3)} (se {g(r['se'], 3)}), {z} for −b.")
    if rid == "AN.1b":
        return (f"{r['n']} people with at least {2 * r['half_years']} working years with no child to care for "
                f"({r['share_free'] * 100:.0f} % of the working years): at the same age, their effort is {f(r['e'], 3)} higher "
                f"in the half of those years when the household needed money most (se {g(r['se'], 3)}), {z}. Over all their "
                f"years, care included: {f(r['d_all'], 3)}.")
    if rid == "AN.2":
        later = ", ".join(f"{100 * c[1]:.0f} % after {c[0]}".replace("-", "−") for c in r["curve"] if c[0] > r["years"])
        rule = "does not compound" if r["alpha"] == 0 else "compounds"
        asks = "fading means that less than half is left" if r["alpha"] == 0 else "persisting means that more than half is left"
        return (f"Skill {rule} here (α = {r['alpha']:g}), so {asks}. {r['n']} people {r['years']} years after leaving home, "
                f"the traits held together: {100 * r['left5']:.0f} % (se {100 * r['se']:.0f} %) of the skill lead of a diploma "
                f"is left, {z}." + (f" Later: {later} years." if later else "")).replace(": -", ": −")
    if rid == "AN.5a":
        return (f"{r['n']} households: food share of income = a + b × ln(income per member), b = {f(r['b'], 3)} "
                f"(se {g(r['se'], 3)}), {z} for −b; mean food share {g(r['share_mean'] * 100, 0)} %.")
    if rid == "AN.5b":
        return (f"{r['n']} adults: happiness = a + b r + c r² with r = wealth per member / the year's median, "
                f"c = {f(r['c'], 4)} (se {g(r['se'], 4)}), {z} for −c. R² on ln r: {g(r['r2_log'], 3)}; on r: "
                f"{g(r['r2_lin'], 3)} (the log fits better when it is larger).")
    if rid in ("AN.6a", "AN.6b"):
        what, of = ("wealth rank", "b") if rid == "AN.6a" else ("lifetime happiness", "−b")
        return (f"{r['n']} people, the {r['traits']} traits held together: one sd of ambition is worth b = {f(r['b'], 3)} sd "
                f"of {what} (se {g(r['se'], 3)}), {z} for {of}.")
    return f"e = {f(r['e'], 3)}, se = {g(r['se'], 3)}, {z}."


# ---------------------------------------------------------------- the table
PARTS = {"C5.1": ("C5.1a", "C5.1b"), "C5.4": ("C5.4a", "C5.4b"), "A11.4": ("A11.4a", "A11.4b"), "AN.1": ("AN.1a", "AN.1b"),
         "A11.5": ("A11.5a", "A11.5b"), "AN.5": ("AN.5a", "AN.5b"), "AN.6": ("AN.6a", "AN.6b")}


def table(results: dict[str, dict], settings: dict) -> dict[str, np.ndarray]:
    """One row per test or part, in board order (see the module doc)."""
    flag = float(settings["digest"]["z_flag"])
    out = {c: [] for c in COLUMNS}
    for tid, source, number, prediction, topic, waits in PREDICTIONS:
        for rid in PARTS.get(tid, (tid,)):
            r = results[rid]
            v = null_verdict(r["z"], flag) if tid in NULL_TESTS else verdict(r["z"], flag)
            if waits:
                v = NT
            word = "within drift" if tid in NULL_TESTS and v == "supported" else v
            detail = {k: x for k, x in r.items() if k not in ("e", "se", "z", "n", "gene", "why")}
            row = {"id": rid, "test": tid, "source": source, "number": number, "part": rid[len(tid):],
                   "prediction": prediction, "topic": topic, "gene": r.get("gene", ""), "e": r["e"], "se": r["se"],
                   "z": r["z"], "n": r["n"], "verdict": v, "word": word, "text": words(rid, r, settings),
                   "waits": waits or ("" if v != NT else r.get("why", "")),
                   "detail": json.dumps(clean(detail), ensure_ascii=False, allow_nan=False)}
            for c in COLUMNS:
                out[c].append(row[c])
    return {c: np.asarray(v, dtype=str if c in TEXT_COLUMNS else (np.int64 if c == "n" else float))
            for c, v in out.items()}


def clean(v):
    if isinstance(v, dict):
        return {str(k): clean(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [clean(x) for x in v]
    if isinstance(v, (np.floating, float)):
        return float(v) if np.isfinite(v) else None
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, np.bool_):
        return bool(v)
    return v


def compute(run: Run, settings: dict, rows: list[dict], genes: dict, mob: dict | None,
            people: dict | None = None) -> dict[str, np.ndarray]:
    return table(tests(run, settings, rows, genes, mob, people), settings)


def empty() -> dict[str, np.ndarray]:
    return {c: np.asarray([], dtype=str if c in TEXT_COLUMNS else (np.int64 if c == "n" else float)) for c in COLUMNS}
