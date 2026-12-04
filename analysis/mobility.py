"""Mobility per era (docs/ANALYSIS.md "Mobility per era", panel B5): the parent -> child wealth
fifth matrix, its lambda_2, the memory -1/ln lambda_2 and the rank slope, for each era of the
children's birth years and for the whole run. Written to digest/mobility.json by digest.py.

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


def matrix_stats(parent_q, child_q, parent_rank, child_rank) -> dict:
    """P_qr = n_qr / sum_r n_qr (an empty row spread evenly), lambda_2, memory, rank slope."""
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
    return {"n_pairs": n, "P": P.round(6).tolist(), "counts": counts.astype(int).tolist(),
            "lambda2": lam2, "memory": memory, "rank_slope": slope, "rank_slope_se": slope_se,
            "empty_rows": int((rows[:, 0] == 0).sum())}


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
    ages = tuple(int(a) for a in s["adult_ages"])
    run = run_dir if isinstance(run_dir, Run) else Run(run_dir)
    mp = mobility_pairs(run, child_age=child_age, adult_ages=ages)
    n = len(mp["id"])
    out = {"era_years": era, "min_pairs": min_pairs, "child_age": child_age, "adult_ages": list(ages),
           "n_pairs": n, "all": None, "eras": []}

    def too_few(k):
        return {"too_few": True, "n_pairs": int(k),
                "say": f"too few families: {k} parent-child pairs, at least {min_pairs} needed"}

    out["all"] = (matrix_stats(mp["parent_q"], mp["child_q"], mp["parent_rank"], mp["child_rank"])
                  if n >= min_pairs else too_few(n))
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
            row.update(matrix_stats(quantile_bins(pr, Q), quantile_bins(cr, Q), pr, cr))   # fifths within the era
            row["too_few"] = False
        out["eras"].append(row)
    return out


def main(argv=None):
    for p in (argv if argv is not None else sys.argv[1:]):
        m = compute(p)
        print(f"[mobility] {p}: {m['n_pairs']} pairs")
        for e in m["eras"]:
            print(f"  born {e['from']}-{e['to']}: " + (e["say"] if e["too_few"] else
                  f"{e['n_pairs']} pairs, lambda2 {e['lambda2']:.3f}, memory {e['memory']}, slope {e['rank_slope']:.3f}"))


if __name__ == "__main__":
    main()
