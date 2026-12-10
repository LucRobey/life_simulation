"""Adopt a newborn (G2, docs/APP.md 9.7): the deal and its reveal. The math is analysis/newborns.py.

`deal` is what the page shows before the choice: it holds nothing later than the birth year about
a baby. `reveal` deals the same babies again (nothing is remembered between the two) and tells.
"""
from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np

from .. import notions as N
from . import people as PP

TRAITS = list("IDAWPCG")
ADJECTIVES = dict(zip(TRAITS, ("intelligent", "disciplined", "ambitious", "warm", "patient", "content", "engaged")))
QUESTIONS = [
    {"id": "rich", "label": "Rich at 50", "topic": "money", "ask": "Who will be in the richest fifth of their generation at 50?",
     "measure": "wealth rank among people of their age"},
    {"id": "happy", "label": "A happy life", "topic": "mind", "ask": "Whose life will be happier than half the lives begun this year?",
     "measure": "mean happiness so far"},
    {"id": "lineage", "label": "Most descendants", "topic": "family", "ask": "Who of the eight will have the most living descendants when the world ends?",
     "measure": "number of living descendants"},
]


class Game:
    """One run's game: the babies by year, their outcomes, the strategies' scores (kept per run)."""

    def __init__(self, run_dir, settings: dict):
        import newborns as NB
        from summary import burn_years
        self.NB, self.b, self.s = NB, PP.base(run_dir, settings), settings["newborn"]
        y = self.b.run.yearly
        self.pool = NB.Pool(y)
        self.out = NB.Outcomes(y, self.b.run.children, self.s["age"], self.s["peers"])
        self.last = self.out.last
        years = float(self.b.run.meta.get("years") or len(self.b.years))
        self.range = NB.year_range(self.last, burn_years(years, settings["summary"]), self.s["age"])
        self.seed = int(self.b.run.meta.get("seed") or 0)
        self._scores: dict[str, tuple] = {}

    def years(self) -> list[int]:
        """The eligible birth years: in range, with enough babies for a deal."""
        if self.range is None:
            raise LookupError(f"This run is too short for the game: it needs {self.s['age'] + 1} years after its first years settle.")
        a, z = self.range
        ok = [t for t in range(a, z + 1) if len(self.pool.cohort(t)) >= int(self.s["babies"])]
        if not ok:
            raise LookupError("No year of this run has enough babies for the game.")
        return ok

    def wealth(self, pid: int) -> float:
        return float(self.out.wealth[self.pool.row_of[int(pid)]])

    def trait(self, k: str, pid: int) -> float:
        return float(self.b.run.yearly[k][self.pool.row_of[int(pid)]])

    def deals(self, year: int) -> np.ndarray:
        ids = self.pool.cohort(year).tolist()
        return self.NB.deals(ids, [self.wealth(i) for i in ids], [self.trait("I", i) for i in ids], int(self.s["babies"]))

    def pick_year(self, year, draw: int) -> int:
        """The eligible year nearest the asked one if that is in range, else one drawn from the seed and the draw."""
        ok = self.years()
        if year not in (None, ""):
            t = int(float(year))
            if self.range[0] <= t <= self.range[1]:
                return min(ok, key=lambda u: abs(u - t))
        return int(np.random.default_rng([self.seed, draw]).choice(ok))

    def hand(self, year: int, draw: int) -> list[int]:
        """The eight ids of draw number `draw`: successive draws go through every deal of the year."""
        d = self.deals(year)
        order = np.random.default_rng([self.seed, year]).permutation(len(d))
        return np.random.default_rng([self.seed, year, draw]).permutation(d[order[draw % len(d)]]).tolist()

    def measures(self, question: str, year: int) -> tuple[dict, list]:
        """({id: measure}, the list wins() compares with) of a birth year."""
        v = {i: self.out.measure(question, i) for i in self.pool.cohort(year).tolist()}
        return v, list(v.values())

    def won(self, question: str, hand, year: int) -> tuple[list[float], np.ndarray]:
        v, cohort = self.measures(question, year)
        mine = [v[i] for i in hand]
        return mine, self.NB.wins(question, mine, cohort, float(self.s["top"]))

    def strategies(self, question: str) -> tuple[list[dict], int]:
        """Every strategy on every deal of the run's eligible years (exact, no sampling), best first."""
        if question not in self._scores:
            names = [str(k) for k in self.s["strategies"]]
            got, luck = {k: [] for k in names}, []
            for t in self.years():
                v, cohort = self.measures(question, t)
                x = {k: {i: self.wealth(i) if k == "wealth" else (-1 if k[0] == "-" else 1) * self.trait(k[1], i) for i in v} for k in names}
                for hand in self.deals(t).tolist():
                    w = self.NB.wins(question, [v[i] for i in hand], cohort, float(self.s["top"]))
                    luck.append(float(w.mean()))
                    for k in names:
                        got[k].append(self.NB.score([x[k][i] for i in hand], w))
            rows = [{"label": label(k), "score": float(np.mean(s)), "luck": False} for k, s in got.items()]
            rows.append({"label": "Pick at random", "score": float(np.mean(luck)), "luck": True})
            self._scores[question] = (sorted(rows, key=lambda r: -r["score"]), len(luck))
        return self._scores[question]


def label(k: str) -> str:
    if k == "wealth":
        return "Pick the richest parents"
    return f"Pick the {'least' if k[0] == '-' else 'most'} {ADJECTIVES[k[1]]}"


@lru_cache(maxsize=2)
def _game(run_dir: str, stamp: float, key: str) -> Game:
    return Game(run_dir, json.loads(key))


def game(run_dir, settings: dict) -> Game:
    p = Path(run_dir).resolve()
    return _game(str(p), (p / "yearly.parquet").stat().st_mtime, json.dumps(settings, sort_keys=True))


def deal(run_dir, settings: dict, run_id: str, year=None, draw=0) -> dict:
    from load import rank01, rank_to_quintile
    g, draw = game(run_dir, settings), int(draw or 0)
    if draw < 0:
        raise ValueError("draw")
    year = g.pick_year(year, draw)
    y, run = g.b.run.yearly, g.b.run
    everyone = np.flatnonzero(y["year"] == year)
    rank = dict(zip(everyone.tolist(), rank01(g.out.wealth[everyone]).tolist()))
    babies = []
    for i in g.hand(year, draw):
        row = g.pool.row_of[i]
        parents = [p for p in run.parents.get(i, (-1, -1)) if p >= 0]
        older = {c for p in parents for c in run.children.get(p, []) if c < i}
        babies.append({"id": i, "name": g.b.name(i), "sex": int(y["sex"][row]), "parents": [g.b.name(p) for p in parents],
                       "rank": round(rank[row], 3), "fifth": PP.FIFTH[rank_to_quintile(rank[row])],
                       "siblings": len(older), "n_hh": int(y["n_hh"][row]),
                       "traits": {k: round(g.trait(k, i), 3) for k in TRAITS}})
    return {"run": run_id, "year": year, "draw": draw, "n": len(g.pool.cohort(year)), "range": list(g.range),
            "babies": babies, "questions": QUESTIONS, "traits": [{"key": k, "label": N.TRAIT_NAMES[k]} for k in TRAITS],
            "last": g.last, "age": int(g.s["age"]), "years_per_second": float(g.s["years_per_second"])}


def _says(g: Game, question: str, v: float) -> str:
    if question == "rich":
        return f"died before {g.s['age']}" if math.isnan(v) else f"richer at {g.s['age']} than {100 * v:.0f} % of their generation"
    if question == "happy":
        return f"mean happiness {v:.3f}"
    return f"{v:.0f} living descendant{'' if v == 1 else 's'}"


def _life(g: Game, pid: int) -> str:
    """How the life ended, in a few words."""
    d, kids = g.b.death.get(pid), len(g.b.run.children.get(pid, []))
    how = f"died {PP.CAUSE.get(d[2], d[2])} at {d[1]:.0f}" if d else f"still alive in year {g.last}"
    return f"{how}, {f'{kids} child' + ('' if kids == 1 else 'ren') if kids else 'no children'}"


def _num(x):
    return None if x is None or math.isnan(x) else round(float(x), 3)


def reveal(run_dir, settings: dict, body: dict) -> dict:
    g = game(run_dir, settings)
    question, draw, year, pick = body["question"], int(body["draw"]), int(body["year"]), int(body["pick"])
    if question not in g.NB.QUESTIONS or draw < 0 or year not in g.years():
        raise ValueError("question, draw or year")
    hand = g.hand(year, draw)
    if pick not in hand:
        raise ValueError("pick")
    v, w = g.won(question, hand, year)
    y = g.b.run.yearly
    if question == "rich":                       # the race stops when the last of them is read at `age`
        rows = [r for r in map(g.out.row_at_age, hand) if r is not None]
        end = max([int(y["year"][r]) for r in rows], default=year + int(g.s["age"]))
    elif question == "happy":                    # ... when the last of them has died
        end = max(int(y["year"][g.out.rows(i)[-1]]) for i in hand)
    else:
        end = g.last
    years, babies = list(range(year, end + 1)), []
    for i, vi, wi in zip(hand, v, w):
        by = {int(y["year"][k]): int(k) for k in g.out.rows(i)}
        d = g.b.death.get(i)
        babies.append({"id": i, "name": g.b.name(i), "won": bool(wi), "value": _num(vi), "says": _says(g, question, vi), "life": _life(g, i),
                       "path": [_num(p) for p in g.out.path(question, i, years)],
                       "H": [_num(y["H_mean"][by[t]]) if t in by else None for t in years],
                       "age": [int(g.out.ages[by[t]]) if t in by else None for t in years],
                       "died": int(d[0]) if d and int(d[0]) <= end else None})
    won, n_won = bool(w[hand.index(pick)]), int(w.sum())
    line = {"rich": float(g.s["top"]), "happy": float(np.median(g.measures(question, year)[1])), "lineage": None}[question]
    rows, n = g.strategies(question)
    ys = g.years()
    return {"question": question, "year": year, "draw": draw, "pick": pick, "won": won, "luck": float(w.mean()), "line": line,
            "say": f"{'You won!' if won else 'You lost.'} {g.b.name(pick)}: {_says(g, question, v[hand.index(pick)])}. "
                   f"{n_won or 'None'} of the {len(hand)} {'wins' if n_won == 1 else 'win'}.",
            "years": years, "babies": babies, "strategies": rows, "n_deals": n,
            "note": f"How often each strategy wins over all {n:,} deals of this run, birth years {ys[0]} to {ys[-1]}, with the "
                    "same question. Counted exactly, but on one run only."}
