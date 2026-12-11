"""Twin worlds (G3, docs/ANALYSIS.md "Twin worlds"): who is who in two worlds that share their dice,
the day two lives part, and what a changed rule did. Pure functions on the logs of two runs."""
from __future__ import annotations

import numpy as np

DAYS = 365.0


def lines(births, founder_mothers: dict[int, int], n0: int) -> dict[int, tuple]:
    """person id -> line: (founder,) or the mother's line + (rank among her children,).
    births = [(baby, mother)] in birth order; founder_mothers = {founder: mother} of founding children."""
    out = {i: (i,) for i in range(n0)}
    rank: dict[int, int] = {}
    for i in range(n0):
        m = founder_mothers.get(i, -1)
        if m >= 0:
            rank[m] = rank.get(m, 0) + 1
    for baby, m in births:
        r = rank.get(m, 0)
        rank[m] = r + 1
        out[int(baby)] = out[int(m)] + (r,)
    return out


def lives(events, line: dict[int, tuple], n0: int) -> dict[int, list]:
    """founder -> its life: [(day, kind, key, other id)] in time order. events = [(day, type, person, other, value, info)].
    Couples formed at the founding are the same in every world and are left out."""
    out: dict[int, list] = {i: [] for i in range(n0)}

    def add(i, *e):
        if i in out:
            out[i].append(e)
    for day, kind, a, b, value, info in events:
        if kind == "pair" and info != "founder":
            add(a, day, "pair", line[b], b)
            add(b, day, "pair", line[a], a)
        elif kind == "birth":
            add(b, day, "birth", line[a], a)
            if int(value) != b:
                add(int(value), day, "birth", line[a], a)
        elif kind == "death":
            add(a, day, "death", day, a)
    return out


def own(a: list, b: list) -> tuple[list[bool], list[bool]]:
    """For each event of life a (of life b): is it missing from the other life?"""
    def flags(x, y):
        left: dict = {}
        for _, kind, key, _ in y:
            left[kind, key] = left.get((kind, key), 0) + 1
        out = []
        for _, kind, key, _ in x:
            n = left.get((kind, key), 0)
            out.append(n == 0)
            left[kind, key] = n - 1 if n else 0
        return out
    return flags(a, b), flags(b, a)


def parting(a: list, b: list) -> float:
    """The day two lives part; inf if they never do."""
    fa, fb = own(a, b)
    return min([e[0] for e, f in zip(a + b, fa + fb) if f], default=float("inf"))


def together(days, years: int) -> list[float]:
    """S(t) for t = 0 .. years: the share of lives that have not parted before the end of year t."""
    d = np.asarray(list(days), float)
    return [float(np.mean(d >= t * DAYS)) for t in range(years + 1)]


def mean_sd(x):
    x = np.asarray(x, float)
    return float(x.mean()), float(x.std(ddof=1)) if x.size > 1 else None
