"""Tiny hand-built run folders for the app tests (never touch the real runs/)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import yaml

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "analysis", ROOT / "src"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

DEFAULT_CFG = yaml.safe_load((ROOT / "config" / "default.yaml").read_text(encoding="utf-8"))


def write_table(path, cols):
    pq.write_table(pa.table({k: np.asarray(v) for k, v in cols.items()}), path)


def tiny_run(path, version="v-test", seed=1, years=10, set=None, summary=None, events=False):
    """A 4-person, 10-year run whose summary can be computed by hand (see test_app_summary).
    events=True also writes events.parquet: one death a year, at mid-year, aged 60 + year."""
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    yr = np.arange(years, dtype=float)
    write_table(path / "daily.parquet", {
        "day": (yr * 365).astype(np.int64), "year": yr,
        "pop": 100 * np.exp(0.1 * yr),
        "births": np.full(years, 2, np.int64), "deaths": np.ones(years, np.int64),
        "deaths_starvation": (yr == 7).astype(np.int64),
        "mean_H": 0.1 * (yr % 3), "p_food": np.full(years, 1.5),
        "n_households": np.full(years, 3, np.int64), "n_couples": np.ones(years, np.int64)})
    if events:
        write_table(path / "events.parquet", {
            "day": (yr * 365 + 180).astype(np.int64), "type": np.array(["death"] * years),
            "person": np.arange(100, 100 + years), "other": np.full(years, -1), "value": 60 + yr,
            "info": np.array(["old_age"] * years), "year": yr + 0.5})
    rows = {k: [] for k in ("year", "id", "age", "hh", "mother", "father", "money_pc", "K_pc",
                            "H_mean", "hunger_mean", "effort_mean", "lambda_mean",
                            "hh_food_year", "hh_comfort_year", "edu", "skill")}
    people = [  # id, age, hh, mother, father, money_pc, H, hunger, effort, lambda, food, comfort, edu
        (0, 30, 0, -1, -1, 10, 0.4, 0.6, 0.5, 1, 6, 4, 1),
        (1, 30, 0, -1, -1, 10, 0.8, 0.0, 0.7, 1, 6, 4, 0),
        (2, 70, 1, -1, -1, 0, 0.6, 0.0, 0.0, 3, 2, 8, 2),
        (3, 10, 2, 1, 0, 30, 0.9, 0.0, 0.0, 9, 1, 1, 0),
    ]
    for y in range(years):
        for (i, a, h, m, f, mon, H, hu, e, lam, fo, co, ed) in people:
            for k, v in zip(rows, (y, i, a, h, m, f, mon, 0.0, H, hu, e, lam, fo, co, ed, 0.1 * y)):
                rows[k].append(v)
    write_table(path / "yearly.parquet", rows)
    cfg = json.loads(json.dumps(DEFAULT_CFG))
    cfg["sim"]["seed"] = seed
    for key, value in (set or {}).items():
        section, leaf = key.split(".")
        cfg[section][leaf] = value
    (path / "config.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")
    meta = {"version": version, "seed": seed, "years": float(years), "n0": 4, "runtime_s": 1.0,
            "invariant_errors": 0, "commit": "abc", "dirty": False}
    (path / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    if summary is not None:
        (path / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
    return path
