"""Adopt a newborn (G2, docs/ANALYSIS.md "Adopt a newborn"): the babies of a run, the deals, who wins.

    Pool(yearly).cohort(year)            the babies whose first yearly row is in `year`, at age 0
    year_range(last, burn, age)          (first, last) eligible birth years, or None: the run is too short
    deals(ids, wealth, I, m) -> (n, m)   every deal of a cohort: each baby is in exactly m of the n deals
    Outcomes(yearly, children, age, peers).rich / happy / lineage     the three measures of a person
    wins(question, values, cohort_values, top)    which babies of a deal win
    score(x, won)                        one strategy's share of wins in one deal (ties shared)
"""
from __future__ import annotations

import numpy as np

QUESTIONS = ("rich", "happy", "lineage")


class Pool:
    """Everyone's first yearly row: who is a newborn of which year."""

    def __init__(self, yearly: dict):
        y = yearly
        order = np.lexsort((y["year"], y["id"]))
        ids, first = np.unique(y["id"][order], return_index=True)
        self.ids, rows = ids.astype(int), order[first]
        self.year = y["year"][rows].astype(int)
        self.newborn = np.floor(y["age"][rows].astype(float)) == 0
        self.row_of = dict(zip(self.ids.tolist(), rows.tolist()))

    def cohort(self, year: int) -> np.ndarray:
        return self.ids[self.newborn & (self.year == int(year))]


def year_range(last: int, burn: float, age: int) -> tuple[int, int] | None:
    """Birth years offered: after the burn-in, and early enough that everyone is dead or past `age` by `last`."""
    a, b = int(np.ceil(burn)), int(last) - int(age) - 1
    return (a, b) if a <= b else None


def deals(ids, wealth, intelligence, m: int = 8) -> np.ndarray:
    """(n, m) ids: sorted by wealth quarter then intelligence, deal j = places (j + k n) // m."""
    ids, wealth = np.asarray(ids), np.asarray(wealth, float)
    n = len(ids)
    if n < m:
        return np.empty((0, m), int)
    quarter = np.empty(n, int)
    quarter[np.lexsort((ids, wealth))] = np.arange(n) * 4 // n
    ids = ids[np.lexsort((ids, np.asarray(intelligence, float), quarter))]
    return ids[(np.arange(n)[:, None] + np.arange(m)[None, :] * n) // m]


class Outcomes:
    def __init__(self, yearly: dict, children: dict[int, list[int]], age: int = 50, peers: int = 5):
        y = self.y = yearly
        self.age, self.peers, self.children = int(age), int(peers), children
        self.wealth = y["money_pc"].astype(float) + (y["K_pc"].astype(float) if "K_pc" in y else 0.0)
        self.ages = np.floor(y["age"].astype(float)).astype(int)
        order = np.argsort(y["year"], kind="stable")
        yr, start = np.unique(y["year"][order], return_index=True)
        self._of_year = dict(zip(yr.astype(int).tolist(), np.split(order, start[1:])))
        self.last = int(yr[-1])
        rows = np.lexsort((y["year"], y["id"]))
        ids, at = np.unique(y["id"][rows], return_index=True)
        self._rows = dict(zip(ids.astype(int).tolist(), np.split(rows, at[1:])))
        self.n = 1 + max(int(ids[-1]), max(children, default=0), max((max(c) for c in children.values() if c), default=0))
        self._living = None

    def rows(self, pid: int) -> np.ndarray:
        """A person's yearly rows, oldest first."""
        return self._rows.get(int(pid), np.empty(0, int))

    def peer_rank(self, row: int) -> float:
        """The wealth rank of a yearly row among that year's people of about the same age, in (0, 1)."""
        r = self._of_year[int(self.y["year"][row])]
        w = self.wealth[r[np.abs(self.ages[r] - self.ages[row]) <= self.peers]]
        return float((np.sum(w < self.wealth[row]) + np.sum(w == self.wealth[row]) / 2) / len(w))

    def row_at_age(self, pid: int) -> int | None:
        r = self.rows(pid)
        k = np.flatnonzero(self.ages[r] >= self.age)
        return int(r[k[0]]) if len(k) else None

    def rich(self, pid: int) -> float:
        """The rank among age-peers at `age`; nan for someone who never got there."""
        row = self.row_at_age(pid)
        return float("nan") if row is None else self.peer_rank(row)

    def happy(self, pid: int) -> float:
        return float(np.mean(self.y["H_mean"][self.rows(pid)]))

    def descendants(self, pid: int) -> set[int]:
        seen, todo = set(), [int(pid)]
        while todo:
            for c in self.children.get(todo.pop(), ()):
                if c not in seen:
                    seen.add(c)
                    todo.append(c)
        return seen

    def lineage(self, pid: int) -> float:
        """Descendants alive at the end. A child's id is larger than its parents', so one pass from the
        youngest parent up gives everyone's living descendants, as a bit set (nobody counts twice)."""
        if self._living is None:
            alive = set(self.y["id"][self._of_year[self.last]].astype(int).tolist())
            desc: dict[int, int] = {}
            for p in sorted(self.children, reverse=True):
                bits = 0
                for c in self.children[p]:
                    bits |= desc.get(c, 0) | ((1 << c) if c in alive else 0)
                desc[p] = bits
            self._living = {p: b.bit_count() for p, b in desc.items()}
        return float(self._living.get(int(pid), 0))

    def measure(self, question: str, pid: int) -> float:
        if question not in QUESTIONS:
            raise ValueError(question)
        return getattr(self, question)(pid)

    def path(self, question: str, pid: int, years) -> list:
        """The race: the measure as it stands each year (None before and after the life, except descendants)."""
        years = np.asarray(years, int)
        if question == "lineage":
            mark = np.zeros(self.n, bool)
            mark[list(self.descendants(pid))] = True
            hit = self.y["year"][mark[self.y["id"]]].astype(int)
            count = np.bincount(hit, minlength=int(years[-1]) + 1)
            return [int(count[t]) for t in years]
        r = self.rows(pid)
        yr = self.y["year"][r].astype(int).tolist()
        if question == "rich":
            by = {t: self.peer_rank(int(k)) for t, k in zip(yr, r)}
        else:
            H = self.y["H_mean"][r].astype(float)
            by = dict(zip(yr, (np.cumsum(H) / np.arange(1, len(H) + 1)).tolist()))
        return [by.get(int(t)) for t in years]


def wins(question: str, values, cohort_values, top: float = 0.8) -> np.ndarray:
    """Which babies of a deal win. `cohort_values` = the same measure over the whole birth year (happy)."""
    v = np.asarray(values, float)
    if question == "rich":
        return np.nan_to_num(v, nan=-1) > top
    if question == "happy":
        return v > np.median(cohort_values)
    return (v > 0) & (v == v.max())


def score(x, won) -> float:
    """"Pick the highest x" on one deal: the share of winners among those tied at the top."""
    x = np.asarray(x, float)
    return float(np.mean(np.asarray(won, float)[x == x.max()]))
