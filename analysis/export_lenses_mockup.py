"""Export a real sample of one run for the lenses mockup (app/static/design/lenses/).

Usage: python analysis/export_lenses_mockup.py runs/fstable_s42 [--every 10]

Writes app/static/design/lenses/<run>.json:
- `people`: {id: [sex, birth year, I, D, A, W, P, C, G, last year]} for everyone of the sampled
  households (traits as sigmoid values x 100; last year = the last year alive anywhere in the
  world, -1 if alive at the end), so a followed person's story can end in a death;
- `years`: one row per year: the sampled households alive that year, each [hh, r, smoke, members],
  r = wealth (money_pc + K_pc) / that year's median, smoke = every member ate enough all year
  (hunger_mean == 0), members = [[id, H x 100, hunger x 1000, edu, living children, wage x 100], ...];
- `lenses`: for the whole population (not the sample), per lens and year, the head count of each
  of the three classes and the moves between classes from the year before (3 x 3, by person id),
  plus arrivals into and departures out of each class (birth or death; for a lens that counts only
  some ages, also coming of age and leaving the age band). Each lens records its age band.
Lenses on people: genes (cut at the founders' thirds), education (adults: none / basic /
advanced), age (children / working age / retired), family (adults: living children 0 / 1-2 / 3+),
wage (working age: cut at the founders' thirds). The ages come from config/app.yaml (summary).
A household is sampled when its id is a multiple of --every, so it is followed for its whole life.
Exploration only (a mockup's data): the app itself will get these numbers from the digest.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import sys

import numpy as np
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
from settings import app_settings  # noqa: E402

TRAITS = ["I", "D", "A", "W", "P", "C", "G"]
CUTS = {"money": (0.5, 2.0), "happiness": (0.6, 0.75), "hunger": (1e-9, 0.1),   # the lens' class lines
        "education": (1, 2), "family": (1, 3)}


def classes(v, lo, hi):
    return np.where(v < lo, 0, np.where(v >= hi, 2, 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--every", type=int, default=10)
    a = ap.parse_args()
    run = Path(a.run)
    cols = ["year", "id", "sex", "age", "hh", "money_pc", "K_pc", "H_mean", "hunger_mean",
            "edu", "n_children", "wage_mean", *TRAITS]
    t = {k: np.asarray(v) for k, v in pq.read_table(run / "yearly.parquet", columns=cols).to_pydict().items()}
    year, pid, hh = t["year"].astype(int), t["id"].astype(int), t["hh"].astype(int)
    wealth = t["money_pc"].astype(float) + t["K_pc"].astype(float)
    r = np.empty_like(wealth)
    for y in np.unique(year):
        m = year == y
        r[m] = wealth[m] / np.median(wealth[m])
    H, hun = t["H_mean"].astype(float), t["hunger_mean"].astype(float)
    age, edu, kids, wage = t["age"].astype(float), t["edu"].astype(int), t["n_children"].astype(int), t["wage_mean"].astype(float)
    sm = app_settings()["summary"]
    adult, retire = float(sm["adult_age"]), float(sm["retire_age"])

    # ---- the sample: whole households, followed for their whole life
    order = np.argsort(year, kind="stable")
    last = dict(zip(pid[order].tolist(), year[order].tolist()))       # the last year each person is alive
    end = int(year.max())
    years_out, people = [], {}
    for y in np.unique(year):
        m = (year == y) & (hh % a.every == 0)
        rows = []
        for h in np.unique(hh[m]):
            k = np.flatnonzero(m & (hh == h))
            mem = [[int(pid[i]), round(float(H[i]) * 100), round(float(hun[i]) * 1000),
                    int(edu[i]), int(kids[i]), round(float(wage[i]) * 100)] for i in k]
            rows.append([int(h), round(float(r[k[0]]), 3), int(bool((hun[k] == 0).all())), mem])
            for i in k:
                if int(pid[i]) not in people:
                    people[int(pid[i])] = [int(t["sex"][i]), int(y - round(float(t["age"][i]))),
                                           *[round(float(t[g][i]) * 100) for g in TRAITS],
                                           -1 if last[int(pid[i])] == end else int(last[int(pid[i])])]
        years_out.append({"year": int(y), "households": rows})

    # ---- the lenses, over everyone
    first = year == year.min()
    thirds = lambda v, m: tuple(np.quantile(v[m], [1 / 3, 2 / 3]).round(4).tolist())
    gene_cuts = {g: thirds(t[g].astype(float), first) for g in TRAITS}
    working = (age >= adult) & (age < retire)
    values = {"money": r, "happiness": H, "hunger": hun, **{"gene_" + g: t[g].astype(float) for g in TRAITS},
              "education": edu, "age": age, "family": kids, "wage": wage}
    cuts = {**CUTS, **{"gene_" + g: gene_cuts[g] for g in TRAITS},
            "age": (adult, retire), "wage": thirds(wage, first & working)}
    bands = {"education": (adult, None), "family": (adult, None), "wage": (adult, retire)}   # who the lens counts
    lenses = {}
    for name, v in values.items():
        cl = classes(v, *cuts[name])
        lo, hi = bands.get(name, (None, None))
        inside = np.ones(len(v), bool)
        if lo is not None: inside &= age >= lo
        if hi is not None: inside &= age < hi
        prev, rows = {}, []
        for y in np.unique(year):
            m = (year == y) & inside
            now = dict(zip(pid[m].tolist(), cl[m].tolist()))
            moves = np.zeros((3, 3), int)
            born, died = [0, 0, 0], [0, 0, 0]
            for i, c in now.items():
                if i in prev:
                    moves[prev[i], c] += 1
                else:
                    born[c] += 1
            for i, c in prev.items():
                if i not in now:
                    died[c] += 1
            rows.append({"year": int(y), "n": np.bincount(cl[m], minlength=3).tolist(),
                         "moves": moves.tolist(), "in": born, "out": died})
            prev = now
        lenses[name] = {"cuts": list(cuts[name]), "ages": [lo, hi], "rows": rows}

    out = Path(__file__).resolve().parents[1] / "app" / "static" / "design" / "lenses" / f"{run.name}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"run": run.name, "every": a.every, "traits": TRAITS, "people": people,
                               "years": years_out, "lenses": lenses}, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size / 1e6:.2f} MB): {len(people)} people sampled")


if __name__ == "__main__":
    main()
