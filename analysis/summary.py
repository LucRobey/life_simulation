"""The run card: a few dozen numbers describing one run (docs/APP.md 4.2, REPORTING.md L1).

    python analysis/summary.py runs/<run_id> [runs/<other> ...]    -> writes summary.json

Every value is computed over the window after burn-in,
burn = min(burn_years_max, burn_share * years)   (config/app.yaml, section summary),
and is null when it cannot be computed. New keys may be added later: readers must tolerate them.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from load import Run, gini, mobility_pairs  # noqa: E402
from settings import app_settings  # noqa: E402

SUMMARY_VERSION = 1
META_KEYS = ("invariant_errors", "runtime_s", "years", "n0", "seed", "version", "commit", "dirty")
YEARLY_COLUMNS = ["year", "id", "age", "hh", "mother", "father", "money_pc", "K_pc", "H_mean",
                  "hunger_mean", "effort_mean", "lambda_mean", "hh_food_year", "hh_comfort_year",
                  "edu"]


def _num(x):
    """float, or None when not finite (JSON has no NaN)."""
    if x is None:
        return None
    x = float(x)
    return x if math.isfinite(x) else None


def _mean(x):
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    return float(x.mean()) if x.size else None


def burn_years(years: float, s: dict) -> float:
    return float(min(s["burn_years_max"], s["burn_share"] * years))


def top_share(x, share=0.1) -> float:
    """Share of the total held by the richest ``share`` of the sample."""
    x = np.sort(np.clip(np.asarray(x, dtype=float), 0, None))[::-1]
    total = x.sum()
    if x.size == 0 or total <= 0:
        return float("nan")
    k = max(1, int(round(share * x.size)))
    return float(x[:k].sum() / total)


def by_year(years, values):
    """Split ``values`` by year: list of arrays, one per distinct year (sorted)."""
    order = np.argsort(years, kind="mergesort")
    ys, vs = np.asarray(years)[order], np.asarray(values, dtype=float)[order]
    cut = np.flatnonzero(np.diff(ys)) + 1
    return np.split(vs, cut)


def lambda2_of(parent_q, child_q, k: int = 5) -> float:
    """Second largest |eigenvalue| of the row-normalised k x k matrix counting the pairs (parent's class, child's class)."""
    P = np.zeros((k, k))
    np.add.at(P, (np.asarray(parent_q).astype(int), np.asarray(child_q).astype(int)), 1)
    P /= np.maximum(P.sum(axis=1, keepdims=True), 1)
    return float(np.sort(np.abs(np.linalg.eigvals(P)))[::-1][1])


def mobility(run: Run, burn: float, min_pairs: int) -> dict:
    """Parent -> child wealth quintiles (load.mobility_pairs), for children who were 10 after burn-in.
    rank_corr = Pearson correlation of the two ranks; lambda2 = second largest |eigenvalue| of the
    row-normalised 5x5 transition matrix (how slowly a family forgets its origin)."""
    out = {"rank_corr_parent_child": None, "lambda2": None, "n_pairs": 0}
    mp = mobility_pairs(run)
    y = run.yearly
    ten = y["id"][(y["age"] == 10) & (y["year"] >= burn)]
    keep = np.isin(mp["id"], ten)
    n = int(keep.sum())
    out["n_pairs"] = n
    if n < min_pairs:
        return out
    pr, cr = mp["parent_rank"][keep], mp["child_rank"][keep]
    pq_, cq = mp["parent_q"][keep], mp["child_q"][keep]
    out["rank_corr_parent_child"] = _num(np.corrcoef(pr, cr)[0, 1])
    out["lambda2"] = _num(lambda2_of(pq_, cq))
    return out


def summarise(run_dir, settings: dict | None = None) -> dict:
    s = (settings or app_settings())["summary"]
    run = Run(run_dir, yearly_columns=YEARLY_COLUMNS)
    meta, d, y = run.meta, run.daily, run.yearly
    years = float(meta.get("years") or (d["year"][-1] if d else 0))
    burn = burn_years(years, s)
    out: dict = {"summary_version": SUMMARY_VERSION, "burn_years": burn,
                 "window_years": max(0.0, years - burn)}
    win_years = out["window_years"]

    # ---- daily series
    dk = d["year"] >= burn
    pop = d["pop"][dk].astype(float)
    out["pop_final"] = int(d["pop"][-1])
    out["pop_mean"] = _mean(pop)
    ok = pop > 0
    out["growth_rate"] = (_num(np.polyfit(d["year"][dk][ok], np.log(pop[ok]), 1)[0])
                          if ok.sum() >= 2 else None)
    deaths = float(d["deaths"][dk].sum())
    out["births_per_year"] = _num(d["births"][dk].sum() / win_years) if win_years > 0 else None
    out["deaths_per_year"] = _num(deaths / win_years) if win_years > 0 else None
    out["starvation_share"] = _num(d["deaths_starvation"][dk].sum() / deaths) if deaths > 0 else None
    out["mean_H"] = _mean(d["mean_H"][dk])
    out["mean_p_food"] = _mean(d["p_food"][dk]) if "p_food" in d else None

    # ---- yearly person rows
    yk = y["year"] >= burn
    age = y["age"]
    adult = yk & (age >= s["adult_age"])
    worker = adult & (age < s["retire_age"])
    out["share_H_below_half"] = _mean(y["H_mean"][adult] < s["unhappy_threshold"]) if adult.any() else None
    out["hunger_share"] = _mean(y["hunger_mean"][yk] > s["hunger_threshold"]) if yk.any() else None
    out["mean_effort"] = _mean(y["effort_mean"][worker])
    lam = y["lambda_mean"][adult]
    out["median_lambda"] = _num(np.median(lam)) if lam.size else None
    # food share of household spending: one row per household-year (persons repeat their household)
    _, first = np.unique(np.stack([y["year"][adult], y["hh"][adult]]), axis=1, return_index=True)
    food, comfort = y["hh_food_year"][adult][first], y["hh_comfort_year"][adult][first]
    spend = food.sum() + comfort.sum()
    out["food_share"] = _num(food.sum() / spend) if spend > 0 else None
    edu_rows = yk & (age >= s["edu_age"])
    out["edu_share"] = _mean(y["edu"][edu_rows] >= 1) if "edu" in y and edu_rows.any() else None

    # ---- inequality, year by year, then averaged
    money = y["money_pc"][yk]
    wealth = money + y["K_pc"][yk]
    yr = y["year"][yk]
    out["gini_money"] = _mean([gini(v) for v in by_year(yr, money)]) if yk.any() else None
    out["gini_wealth"] = _mean([gini(v) for v in by_year(yr, wealth)]) if yk.any() else None
    out["top10_share"] = _mean([top_share(v) for v in by_year(yr, wealth)]) if yk.any() else None

    out.update(mobility(run, burn, s["mobility_min_pairs"]))

    for k in META_KEYS:
        out[k] = meta.get(k)
    out["logs_deleted"] = False
    return {k: (_num(v) if isinstance(v, (float, np.floating)) else v) for k, v in out.items()}


def write(run_dir, settings: dict | None = None) -> dict:
    out = summarise(run_dir, settings)
    with open(Path(run_dir) / "summary.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    return out


def main(argv=None):
    for p in (argv if argv is not None else sys.argv[1:]):
        out = write(p)
        print(f"[summary] {p}: pop {out['pop_final']}, Gini of wealth {out['gini_wealth']}, "
              f"mean H {out['mean_H']}, lambda2 {out['lambda2']}")


if __name__ == "__main__":
    main()
