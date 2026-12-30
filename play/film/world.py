"""From a run folder to what the film draws: who lives where each year, in what home, with what mood.

Nothing is invented here: every number comes from yearly.parquet, daily.parquet or events.parquet.
The only choice is decoration: which spot of the village a household gets (the first free one).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
for p in ("analysis", "src"):
    if str(ROOT / p) not in sys.path:
        sys.path.insert(0, str(ROOT / p))

import names as names_mod  # noqa: E402
from load import Run, gini, within_group_rank  # noqa: E402

CUTS = (0.25, 0.5, 2.0, 3.0)      # a home's condition against the year's median wealth (config/app.yaml, lenses.home_conditions)
HUNGRY = 0.05                     # yearly mean hunger above which a person carries a bread bubble (0 = always fed)
STARVING = 0.25


class World:
    """One run, with the few derived tables the story and the film share."""

    def __init__(self, path):
        self.run = r = Run(str(path))
        self.y, self.d, self.ev = r.yearly, r.daily, r.events
        self.names = names_mod.for_run(r)
        self.n0, self.seed = int(r.meta["n0"]), int(r.meta["seed"])
        self.nref, self.eta = float(r.param("malthus.N_ref")), float(r.param("malthus.eta"))
        self.years = int(self.y["year"].max()) + 1
        self.wealth = self.y["money_pc"] + self.y["K_pc"]            # what a person owns: money + possessions, per member of the home
        self.rank = within_group_rank(self.wealth, self.y["year"])   # 0 = the poorest that year, 1 = the richest
        self.birth, self.death = r.birth_year, r.death_of
        self.kids, self.parents, self.rows = r.children, r.parents, r.rows_by_id
        n = max(int(r.meta["n_persons_ever"]), 1 + max(self.parents))
        self.n = n
        below = [0] * n                                              # descendants as bit sets, the youngest first
        for p in sorted(range(n), key=lambda q: -self.birth.get(q, 1e9)):
            for c in self.kids.get(p, ()):
                below[p] |= below[c] | (1 << c)
        self._below = below
        self.alive_end = self.y["id"][self.y["year"] == self.years - 1].tolist()
        self.year_day = np.floor(self.d["year"] + 1e-9).astype(int)

    def below(self, p) -> list[int]:
        s, out = self._below[p], []
        while s:
            b = s & -s
            out.append(b.bit_length() - 1)
            s ^= b
        return out

    def living_below(self, p) -> list[int]:
        a = set(self.alive_end)
        return [c for c in self.below(p) if c in a]

    def daily_year(self, col, how=np.mean) -> np.ndarray:
        v = self.d[col]
        return np.array([how(v[self.year_day == t]) for t in range(self.years)])

    def row(self, p, year):
        """The yearly row of person p in snapshot `year` (its end), or None."""
        ix = self.rows.get(p)
        if ix is None:
            return None
        k = np.flatnonzero(self.y["year"][ix] == year)
        return int(ix[k[0]]) if len(k) else None

    def first(self, p) -> str:
        return self.names.first(p)

    def cause(self, p):
        return self.death[p][2] if p in self.death else None

    def gini(self, year) -> float:
        return gini(self.wealth[self.y["year"] == year])


def export(w: World, line: set[int]) -> dict:
    """The whole village, year by year. `line` = the people whose name and life the film follows (drawn in coral)."""
    y, Y = w.y, w.years
    med = np.array([np.median(w.wealth[y["year"] == t]) for t in range(Y)])
    homes, people, used = {}, {}, set()
    where = {}
    for t in range(Y):
        ix = np.flatnonzero(y["year"] == t)
        ix = ix[np.lexsort((y["id"][ix], -y["age"][ix], y["hh"][ix]))]
        groups = {}
        for i in ix:
            groups.setdefault(int(y["hh"][i]), []).append(int(i))
        for h in [h for h in where if h not in groups]:
            used.discard(where.pop(h))
        for h, rows in groups.items():
            if h not in where:
                s = 0
                while s in used:
                    s += 1
                used.add(s)
                where[h] = s
                homes[h] = {"s": s, "y": t, "c": [], "n": []}
            rel = float(w.wealth[rows[0]]) / max(1e-9, med[t])
            H = homes[h]
            H["c"].append(int(np.searchsorted(CUTS, rel, side="right")))
            H["n"].append(len(rows))
            for j, i in enumerate(rows):
                p = int(y["id"][i])
                P = people.get(p)
                if P is None:
                    P = people[p] = {"s": int(y["sex"][i]), "b": round(w.birth[p], 2), "f": int(w.names.line[p]) % 8, "y": t,
                                     "h": [], "j": [], "m": [], "u": [], "r": []}
                    if p in w.death:
                        P["d"] = round(w.death[p][0], 2)
                        P["starved"] = int(w.death[p][2] == "starvation")
                    if p in line:
                        P["name"] = w.first(p)
                P["h"].append(h)
                P["j"].append(j)
                P["m"].append(int(round(100 * float(y["H_mean"][i]))))
                hm = float(y["hunger_mean"][i])
                P["u"].append(2 if hm >= STARVING else 1 if hm >= HUNGRY else 0)
                P["r"].append(round(float(w.rank[i]), 3))
    # people who change home between two yearly pictures: when exactly (events), so a scene of one year can show the day
    for a, k, who, v in zip(w.ev["year"], w.ev["type"], w.ev["person"], w.ev["value"]):
        P = people.get(int(who))
        if P is None or k not in ("orphan_moved", "leave_home"):
            continue
        i = int(np.floor(float(a))) - P["y"]                         # the picture that first shows the new home
        if 0 < i < len(P["h"]) and P["h"][i] == int(v):
            P.setdefault("mv", {})[i] = round(float(a), 2)
        elif i == len(P["h"]) and int(v) in homes:                   # they died before the next picture
            P["late"] = [round(float(a), 2), int(v)]
    for h, H in homes.items():                                       # a home that closes because its last members die: the day of the last death
        t = H["y"] + len(H["c"])
        ends = [w.death[p][0] for p, P in people.items() if P["h"][-1] == h and P["y"] + len(P["h"]) == t and p in w.death and w.death[p][0] < t + 1]
        if t < Y and ends:
            H["x"] = round(max(ends), 2)
    q = np.linspace(0.005, 0.995, 100)
    dead = [[round(float(a), 2), int(c == "starvation")] for a, c, k in zip(w.ev["year"], w.ev["info"], w.ev["type"]) if k == "death"]
    monthly = np.r_[np.arange(0, len(w.d["pop"]), 73), len(w.d["pop"]) - 1]                       # five points a year are enough for a smooth curve
    return {
        "years": Y, "n0": w.n0, "nref": w.nref, "seed": w.seed,
        "homes": homes, "people": people, "deaths": dead, "slots": 1 + max(h["s"] for h in homes.values()),
        "pop": [int(v) for v in w.d["pop"][monthly]], "price": [round(float(v), 4) for v in w.d["p_food"][monthly]], "perYear": 5,
        "happy": [round(float(y["H_mean"][y["year"] == t].mean()), 3) for t in range(Y)],
        "parade": [[round(float(v), 1) for v in np.quantile(w.wealth[y["year"] == t], q)] for t in range(Y)],
    }
