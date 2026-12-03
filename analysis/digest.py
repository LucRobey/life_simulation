"""Precomputed series of one run, written once at the end of the run (docs/APP.md 1, 8.5).

    python analysis/digest.py runs/<run_id> [...]    -> runs/<run_id>/digest/

The app's panels read the digest, never the full yearly table (reading a 600-year table cold
takes ~36 s). First part (milestone M0):

  digest/yearly_quantiles.parquet   one row per (year, group, column):
      year, group, column, n, mean, q10, q50, q90   (quantile names follow config/app.yaml)
      group = "all", or "wealth_1" (poorest fifth) ... "wealth_5" (richest fifth), where a
      person's fifth is the within-year rank of money_pc + K_pc (the same wealth as gini_wealth).
  digest/meta.json                  digest_version, groups, columns, quantiles.

Later parts (gene trajectories, mobility per era, hypothesis tests, insights) add files here.
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).parent))
from load import Run, within_group_rank  # noqa: E402
from settings import app_settings  # noqa: E402

DIGEST_VERSION = 1
NOT_SERIES = {"year", "id", "hh", "partner", "mother", "father", "age_exact"}


def qname(q: float) -> str:
    return f"q{round(q * 100):d}"


def wealth_group(y: dict, k: int) -> np.ndarray:
    """1..k: within-year wealth group of each yearly row (1 = poorest)."""
    r = within_group_rank(y["money_pc"] + y.get("K_pc", 0.0), y["year"])
    return np.minimum((r * k).astype(int), k - 1) + 1


def yearly_quantiles(y: dict, quantiles, k: int) -> dict[str, np.ndarray]:
    cols = [c for c in y if c not in NOT_SERIES and np.issubdtype(np.asarray(y[c]).dtype, np.number)]
    M = np.column_stack([np.asarray(y[c], dtype=float) for c in cols])
    group = wealth_group(y, k)
    years = np.asarray(y["year"])
    order = np.argsort(years, kind="mergesort")
    cut = np.flatnonzero(np.diff(years[order])) + 1
    out = {"year": [], "group": [], "column": [], "n": [], "mean": []}
    for q in quantiles:
        out[qname(q)] = []
    names = ["all"] + [f"wealth_{g}" for g in range(1, k + 1)]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)        # all-NaN slices -> NaN
        for rows in np.split(order, cut):
            yr = int(years[rows[0]])
            for gi, name in enumerate(names):
                sel = rows if gi == 0 else rows[group[rows] == gi]
                if sel.size == 0:
                    continue
                X = M[sel]
                Q = np.nanquantile(X, quantiles, axis=0)
                n = np.isfinite(X).sum(axis=0)
                out["year"] += [yr] * len(cols)
                out["group"] += [name] * len(cols)
                out["column"] += cols
                out["n"] += n.tolist()
                out["mean"] += np.nanmean(X, axis=0).tolist()
                for qi, q in enumerate(quantiles):
                    out[qname(q)] += Q[qi].tolist()
    return {k_: np.asarray(v) for k_, v in out.items()}, cols, names


def write(run_dir, settings: dict | None = None) -> Path:
    s = (settings or app_settings())["digest"]
    run = Run(run_dir)
    out_dir = Path(run_dir) / "digest"
    out_dir.mkdir(exist_ok=True)
    table, cols, groups = yearly_quantiles(run.yearly, list(s["quantiles"]), int(s["wealth_groups"]))
    pq.write_table(pa.table(table), out_dir / "yearly_quantiles.parquet")
    meta = {"digest_version": DIGEST_VERSION, "quantiles": list(s["quantiles"]),
            "groups": groups, "wealth": "within-year rank of money_pc + K_pc", "columns": cols}
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return out_dir


def read_quantiles(run_dir, column: str | None = None, group: str | None = None) -> dict:
    """The digest's yearly quantiles as {field: array}, optionally for one column and group."""
    path = Path(run_dir) / "digest" / "yearly_quantiles.parquet"
    filters = [(k, "=", v) for k, v in (("column", column), ("group", group)) if v is not None]
    t = pq.read_table(path, filters=filters or None)
    return {c: t.column(c).to_numpy(zero_copy_only=False) for c in t.column_names}


def main(argv=None):
    for p in (argv if argv is not None else sys.argv[1:]):
        print(f"[digest] wrote {write(p)}")


if __name__ == "__main__":
    main()
