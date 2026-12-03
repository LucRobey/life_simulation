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


FAMILY_GENES = ("I", "D", "d_child", "altruism")


def family_run(path, seed=3, years=150):
    """A small family run with known genomes (M5): 20 founders (10 couples) born in years -28..-19,
    their children born 3..25, grandchildren 33..58, great-grandchildren 63..85 (about 70 people).
    Children copy each gene from a random parent; a third of the copies mutate by N(0, 0.2²); the
    number of children of a couple rises with its mean d_child gene. Some children die before 18.
    Returns (path, truth): truth = {people: {id: {...}}, genes, end} for hand-recomputed tests."""
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    people = {}

    def person(pid, sex, birth, genome, mother=-1, father=-1):
        people[pid] = {"id": pid, "sex": sex, "birth": float(birth), "g": np.asarray(genome, float),
                       "mother": mother, "father": father, "death": None, "partner": -1}
        return people[pid]

    nid = 0
    for i in range(20):
        person(nid, i % 2, -28 + int(rng.integers(0, 10)) + 0.5, rng.normal(0, 1, len(FAMILY_GENES)))
        nid += 1
    gen = list(people.values())
    for lo, hi in ((3, 25), (33, 58), (63, 85)):
        women = [p for p in gen if p["sex"] == 0 and p["death"] is None]
        men = [p for p in gen if p["sex"] == 1 and p["death"] is None]
        rng.shuffle(women)
        rng.shuffle(men)
        kids = []
        for m, f in zip(women, men):
            m["partner"], f["partner"] = f["id"], m["id"]
            k = int(np.clip(np.round(2.0 + 1.2 * (m["g"][2] + f["g"][2]) / 2 + rng.normal(0, 0.7)), 0, 5))
            for _ in range(k):
                pick = rng.random(len(FAMILY_GENES)) < 0.5
                g = np.where(pick, m["g"], f["g"]) + (rng.random(len(FAMILY_GENES)) < 1 / 3) * rng.normal(0, 0.2, len(FAMILY_GENES))
                c = person(nid, int(rng.integers(0, 2)), lo + int(rng.integers(0, hi - lo)) + 0.25, g, m["id"], f["id"])
                nid += 1
                if rng.random() < 0.12:
                    c["death"] = c["birth"] + rng.uniform(1, 15)          # dies a child
                kids.append(c)
        gen = kids
    for p in people.values():                                            # the grown-ups die old
        if p["death"] is None and p["birth"] < 40:
            p["death"] = min(years - 1.0, p["birth"] + 70 + rng.uniform(0, 20))
    # yearly snapshots at the end of each year: age = y + 1 - birth
    cols = {k: [] for k in ("year", "id", "sex", "age", "hh", "partner", "mother", "father", "money_pc", "K_pc",
                            "H_mean", "edu", *(f"g_{g}" for g in FAMILY_GENES))}
    for y in range(years):
        for p in people.values():
            age = y + 1 - p["birth"]
            if age <= 0 or (p["death"] is not None and p["death"] <= y + 1):
                continue
            money = 5 + 3 * p["g"][1] + 0.1 * age + ((p["id"] * 7919 + y) % 13) / 13
            for k, v in (("year", y), ("id", p["id"]), ("sex", p["sex"]), ("age", age), ("hh", p["id"]),
                         ("partner", p["partner"] if age >= 18 else -1), ("mother", p["mother"]), ("father", p["father"]),
                         ("money_pc", money), ("K_pc", 1.0), ("H_mean", 0.5 + 0.1 * np.tanh(p["g"][0]) + 0.001 * (y % 7)),
                         ("edu", 0)):
                cols[k].append(v)
            for j, g in enumerate(FAMILY_GENES):
                cols[f"g_{g}"].append(p["g"][j])
    write_table(path / "yearly.parquet", cols)
    ev = {k: [] for k in ("day", "type", "person", "other", "value", "info", "year")}

    def event(t, pid, year, other=-1, value=0.0, info=""):
        for k, v in zip(ev, (int(year * 365), t, pid, other, float(value), info, float(year))):
            ev[k].append(v)

    for p in people.values():
        if p["mother"] >= 0:
            event("birth", p["id"], p["birth"], p["mother"], p["father"])
        grown = p["birth"] + 18
        if 0 < grown < min(p["death"] if p["death"] is not None else years, years):
            event("leave_home", p["id"], grown)
        if p["death"] is not None:
            event("death", p["id"], p["death"], value=p["death"] - p["birth"], info="old_age")
    order = np.argsort(ev["year"], kind="mergesort")
    write_table(path / "events.parquet", {k: np.asarray(v)[order] for k, v in ev.items()})
    yr = np.arange(years, dtype=float)
    pop = np.bincount(np.asarray(cols["year"]), minlength=years)
    write_table(path / "daily.parquet", {
        "day": (yr * 365).astype(np.int64), "year": yr, "pop": pop.astype(np.int64),
        "births": np.zeros(years, np.int64), "deaths": np.zeros(years, np.int64),
        "deaths_starvation": np.zeros(years, np.int64), "p_food": np.ones(years),
        "n_households": pop.astype(np.int64), "n_couples": np.zeros(years, np.int64)})
    cfg = json.loads(json.dumps(DEFAULT_CFG))
    cfg["sim"]["seed"] = seed
    (path / "config.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")
    meta = {"version": "v-test", "seed": seed, "years": float(years), "n0": 20, "runtime_s": 1.0,
            "invariant_errors": 0, "commit": "abc", "dirty": False}
    (path / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    return path, {"people": people, "genes": FAMILY_GENES, "end": years - 1.0}
