"""Mobility per era (docs/ANALYSIS.md "Mobility per era", panel B5): the parent -> child wealth
fifth matrix, its lambda_2, the memory -1/ln lambda_2 and the rank slope, for each era of the
children's birth years and for the whole run. Written to digest/mobility.json by digest.py.
Digest v6 (M10, ANALYSIS.md B5) adds per block: ige, ige_se, n_ige (OLS of ln child money on ln
parents' money over the pairs with both > 0), curve (the rank-rank curve: mobility.rank_bins
equal-count bins of the parents' rank, {x, y, se, n} each) and eigenvalues ([re, im] of P's).

    python analysis/mobility.py runs/<run_id>     -> prints the eras
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from load import Run, mobility_pairs, quantile_bins  # noqa: E402
from settings import app_settings  # noqa: E402

Q = 5


def ige(parent_mpc, child_mpc) -> tuple[float | None, float | None, int]:
    """Intergenerational elasticity (ANALYSIS.md B5): OLS slope of ln m_child on ln m_parent over the
    pairs with both > 0, its OLS se and the number of such pairs."""
    p, c = np.asarray(parent_mpc, float), np.asarray(child_mpc, float)
    ok = (p > 0) & (c > 0) & np.isfinite(p) & np.isfinite(c)
    n = int(ok.sum())
    if n <= 5:
        return None, None, n
    b, se = rank_slope(np.log(p[ok]), np.log(c[ok]))
    return b, se, n


def rank_curve(parent_rank, child_rank, bins: int) -> list[dict]:
    """The rank-rank curve (ANALYSIS.md B5): `bins` equal-count bins of the parents' rank; per bin
    the mean parents' rank x, the mean child rank y, its se = sd/√n and n."""
    pr, cr = np.asarray(parent_rank, float), np.asarray(child_rank, float)
    if len(pr) < 2 * bins:
        return []
    b = quantile_bins(pr, bins)
    out = []
    for k in range(bins):
        m = b == k
        n = int(m.sum())
        if n == 0:
            continue
        y = cr[m]
        out.append({"x": float(pr[m].mean()), "y": float(y.mean()),
                    "se": float(y.std(ddof=1) / np.sqrt(n)) if n > 1 else None, "n": n})
    return out


def matrix_stats(parent_q, child_q, parent_rank, child_rank, parent_mpc=None, child_mpc=None, bins: int = 10) -> dict:
    """P_qr = n_qr / sum_r n_qr (an empty row spread evenly), lambda_2, memory, rank slope; with the
    pairs' money also the IGE; the rank-rank curve and the eigenvalues (digest v6)."""
    counts = np.zeros((Q, Q))
    for i, j in zip(parent_q, child_q):
        counts[i, j] += 1
    rows = counts.sum(1, keepdims=True)
    P = np.where(rows > 0, counts / np.where(rows > 0, rows, 1), 1.0 / Q)
    ev = np.linalg.eigvals(P)
    ev = ev[np.argsort(-np.abs(ev))]
    lam2 = float(np.abs(ev[1]))
    memory = None if lam2 >= 1 else (0.0 if lam2 <= 0 else float(-1.0 / np.log(lam2)))
    n = int(len(parent_q))
    slope, slope_se = rank_slope(parent_rank, child_rank) if n > 5 else (None, None)
    out = {"n_pairs": n, "P": P.round(6).tolist(), "counts": counts.astype(int).tolist(),
           "lambda2": lam2, "memory": memory, "rank_slope": slope, "rank_slope_se": slope_se,
           "empty_rows": int((rows[:, 0] == 0).sum()),
           "eigenvalues": [[float(e.real), float(e.imag)] for e in ev],
           "curve": rank_curve(parent_rank, child_rank, bins)}
    if parent_mpc is not None:
        out["ige"], out["ige_se"], out["n_ige"] = ige(parent_mpc, child_mpc)
    return out


def rank_slope(x, y) -> tuple[float, float | None]:
    """OLS y = a + b x -> (b, se of b), se² = s² / Σ(x − x̄)², s² = RSS / (n − 2) (MODEL C5.6, C5.4 b)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    dx = x - x.mean()
    sxx = float(dx @ dx)
    if sxx <= 0:
        return None, None
    b = float(dx @ (y - y.mean())) / sxx
    resid = y - y.mean() - b * dx
    se = float(np.sqrt(resid @ resid / (len(x) - 2) / sxx)) if len(x) > 2 else None
    return b, se


def birth_years(run: Run, ids, child_age: int) -> np.ndarray:
    """Each child's birth year = the year it was child_age, minus child_age."""
    y = run.yearly
    m = y["age"] == child_age
    first = {}
    for i, yr in zip(y["id"][m].tolist(), y["year"][m].tolist()):
        first.setdefault(i, yr)
    return np.array([first[i] - child_age for i in np.asarray(ids).tolist()], dtype=float)


def compute(run_dir, settings: dict | None = None) -> dict:
    s = (settings or app_settings())["mobility"]
    era, min_pairs, child_age = int(s["era_years"]), int(s["min_pairs"]), int(s["child_age"])
    bins = int(s.get("rank_bins", 10))
    ages = tuple(int(a) for a in s["adult_ages"])
    run = run_dir if isinstance(run_dir, Run) else Run(run_dir)
    mp = mobility_pairs(run, child_age=child_age, adult_ages=ages)
    n = len(mp["id"])
    out = {"era_years": era, "min_pairs": min_pairs, "child_age": child_age, "adult_ages": list(ages),
           "n_pairs": n, "all": None, "eras": []}

    def too_few(k):
        return {"too_few": True, "n_pairs": int(k),
                "say": f"too few families: {k} parent-child pairs, at least {min_pairs} needed"}

    out["all"] = (matrix_stats(mp["parent_q"], mp["child_q"], mp["parent_rank"], mp["child_rank"],
                               mp["parent_mpc"], mp["child_mpc"], bins) if n >= min_pairs else too_few(n))
    if n == 0:
        return out
    born = birth_years(run, mp["id"], child_age)
    start = np.floor(born / era) * era
    for a in np.unique(start):
        sel = start == a
        k = int(sel.sum())
        row = {"from": int(a), "to": int(a + era)}
        if k < min_pairs:
            row.update(too_few(k))
        else:
            pr, cr = mp["parent_rank"][sel], mp["child_rank"][sel]
            row.update(matrix_stats(quantile_bins(pr, Q), quantile_bins(cr, Q), pr, cr,     # fifths within the era
                                    mp["parent_mpc"][sel], mp["child_mpc"][sel], bins))
            row["too_few"] = False
        out["eras"].append(row)
    return out


def main(argv=None):
    for p in (argv if argv is not None else sys.argv[1:]):
        m = compute(p)
        print(f"[mobility] {p}: {m['n_pairs']} pairs")
        for e in m["eras"]:
            print(f"  born {e['from']}-{e['to']}: " + (e["say"] if e["too_few"] else
                  f"{e['n_pairs']} pairs, lambda2 {e['lambda2']:.3f}, memory {e['memory']}, slope {e['rank_slope']:.3f}, "
                  f"IGE {e['ige']}"))


if __name__ == "__main__":
    main()
