"""The fitness landscape (docs/ANALYSIS.md "P2", APP.md 9.9, M10) and the personality map (P8),
read from digest/people.parquet. Pure functions on arrays.

- cohorts: the generations of MODEL.md C1.1 (people who reached 18, born in windows of gen_years
  from the first birth, only complete ones: t_k + L <= end - digest.complete_years, n >= min_cohort,
  someone had a child) -> index arrays, exactly those of evolution.generations.
- relative fitness: ω_i = w_i / w̄_k(i), the mean of the person's own cohort (pooled ω̄ = 1).
- curve: equal-count bins of a trait; per bin ω̄_b, sd_b/√n_b, n_b.
- quadratic: per cohort ω = a + βx + (γ/2)x² with x the trait standardised in the cohort (OLS), β̂ and
  γ̂ pooled over cohorts by inverse variance (Lande–Arnold, as C5.2 in analysis/hypotheses.py).
- map2: equal-count bins on two traits, a value per cell, its strength, blank under min_cell people.
- thirds (P8): an outcome's mean in the low, middle and high third of a trait, gap = high − low,
  se = √(s_h²/n_h + s_l²/n_l), z.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from hypotheses import ols  # noqa: E402

CHARACTER = list("IDAWPCG")
SIGMOID = set(CHARACTER) | {"d_child", "altruism"}       # traits = σ(gene); the love genes stay raw


def trait_values(people: dict, gene: str) -> np.ndarray:
    """The trait of a gene: σ(g) for the character genes, δ and α; the raw gene for the love genes."""
    g = np.asarray(people["g_" + gene], float)
    return 1 / (1 + np.exp(-g)) if gene in SIGMOID else g


def cohorts(birth, adult, w, gen_years: float, min_cohort: int, end: float, complete_years: float,
            burn: float = 0.0) -> list[dict]:
    """[{from, to, idx}] of the complete cohorts (the loop of evolution.generations)."""
    birth, adult, w = np.asarray(birth, float), np.asarray(adult, bool), np.asarray(w, float)
    ok = np.isfinite(birth)
    if not ok.any():
        return []
    t = max(float(birth[ok].min()), burn - 40)
    out = []
    while t + gen_years <= end - complete_years:
        idx = np.flatnonzero(ok & adult & (birth >= t) & (birth < t + gen_years))
        t0, t = t, t + gen_years
        if idx.size < min_cohort or w[idx].sum() == 0:
            continue
        out.append({"from": t0, "to": t0 + gen_years, "idx": idx})
    return out


def relative_fitness(w, groups: list[dict]) -> tuple[np.ndarray, np.ndarray]:
    """(ω of each person of the cohorts, their indices): ω_i = w_i / w̄ of the person's cohort."""
    w = np.asarray(w, float)
    idx = np.concatenate([c["idx"] for c in groups]) if groups else np.zeros(0, int)
    om = np.concatenate([w[c["idx"]] / w[c["idx"]].mean() for c in groups]) if groups else np.zeros(0)
    return om, idx


def mean_se(v) -> tuple[float, float, int]:
    v = np.asarray(v, float)
    n = v.size
    if n == 0:
        return np.nan, np.nan, 0
    return float(v.mean()), (float(v.std(ddof=1) / np.sqrt(n)) if n > 1 else np.nan), n


def equal_bins(x, bins: int) -> tuple[np.ndarray, np.ndarray]:
    """(bin of each x, the edges): edges = the quantiles k/bins of x."""
    x = np.asarray(x, float)
    edges = np.quantile(x, np.linspace(0, 1, bins + 1))
    return np.clip(np.searchsorted(edges[1:-1], x, side="right"), 0, bins - 1), edges


def curve(T, omega, bins: int) -> list[dict]:
    """Per equal-count bin of the trait: {lo, hi, w = ω̄_b, se = sd_b/√n_b, n}."""
    T, omega = np.asarray(T, float), np.asarray(omega, float)
    if T.size < bins:
        return []
    b, edges = equal_bins(T, bins)
    out = []
    for k in range(bins):
        m, se, n = mean_se(omega[b == k])
        out.append({"lo": float(edges[k]), "hi": float(edges[k + 1]), "w": m, "se": se, "n": n})
    return out


def quadratic(groups: list[tuple[np.ndarray, np.ndarray]], min_n: int = 4) -> dict:
    """β̂, γ̂ and their se pooled over cohorts by inverse variance; per cohort the OLS of w/w̄ on x and
    x²/2, x = (T − T̄_k)/sd_k (the same fit as hypotheses.stabilizing, C5.2)."""
    b, bse, g, gse = [], [], [], []
    for w, T in groups:
        w, T = np.asarray(w, float), np.asarray(T, float)
        if len(w) < max(min_n, 4) or w.mean() <= 0 or T.std() == 0:
            continue
        x = (T - T.mean()) / T.std()
        coef, se, _ = ols(w / w.mean(), np.column_stack([x, x ** 2 / 2]))
        if not (np.isfinite(se).all() and (se > 0).all()):
            continue
        b.append(coef[0]), bse.append(se[0]), g.append(coef[1]), gse.append(se[1])
    if not g:
        return {"beta": None, "gamma": None, "se_beta": None, "se_gamma": None, "K": 0}
    wb, wg = 1 / np.square(bse), 1 / np.square(gse)
    return {"beta": float((np.array(b) * wb).sum() / wb.sum()), "se_beta": float(1 / np.sqrt(wb.sum())),
            "gamma": float((np.array(g) * wg).sum() / wg.sum()), "se_gamma": float(1 / np.sqrt(wg.sum())), "K": len(g)}


def map2(T1, T2, value, bins: int, min_cell: int, centre: float = 1.0, minus: bool = False) -> dict:
    """Equal-count bins of T1 (columns) and T2 (rows); per cell the mean value (P2: ω̄; with minus, the
    mean minus `centre`, P8), its strength (mean − centre)/(sd/√n) and n; cells under min_cell are None."""
    T1, T2, v = (np.asarray(a, float) for a in (T1, T2, value))
    bx, ex = equal_bins(T1, bins)
    by, ey = equal_bins(T2, bins)
    val = [[None] * bins for _ in range(bins)]
    strength = [[None] * bins for _ in range(bins)]
    n = [[0] * bins for _ in range(bins)]
    for r in range(bins):
        for c in range(bins):
            cell = v[(by == r) & (bx == c)]
            n[r][c] = int(cell.size)
            if cell.size >= max(min_cell, 2):
                m, se, _ = mean_se(cell)
                val[r][c] = m - centre if minus else m
                strength[r][c] = (m - centre) / se if se > 0 else None
    return {"cols": [[float(ex[k]), float(ex[k + 1])] for k in range(bins)],
            "rows": [[float(ey[k]), float(ey[k + 1])] for k in range(bins)], "value": val, "strength": strength, "n": n}


def thirds(T, outcome, cuts=(1 / 3, 2 / 3)) -> dict:
    """P8: the outcome's mean in the low (T < cuts[0]), middle and high (T >= cuts[1]) third of a trait,
    gap = high − low, se = √(s_h²/n_h + s_l²/n_l), z = gap / se."""
    T, y = np.asarray(T, float), np.asarray(outcome, float)
    ok = np.isfinite(T) & np.isfinite(y)
    T, y = T[ok], y[ok]
    lo, hi = y[T < cuts[0]], y[T >= cuts[1]]
    mid = y[(T >= cuts[0]) & (T < cuts[1])]
    gap = hi.mean() - lo.mean() if lo.size and hi.size else np.nan
    se = (np.sqrt(hi.var(ddof=1) / hi.size + lo.var(ddof=1) / lo.size)
          if lo.size > 1 and hi.size > 1 else np.nan)
    return {"low": float(lo.mean()) if lo.size else None, "mid": float(mid.mean()) if mid.size else None,
            "high": float(hi.mean()) if hi.size else None, "n": [int(lo.size), int(mid.size), int(hi.size)],
            "gap": float(gap) if np.isfinite(gap) else None, "se": float(se) if np.isfinite(se) else None,
            "z": float(gap / se) if np.isfinite(gap) and np.isfinite(se) and se > 0 else None}
