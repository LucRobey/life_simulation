"""The Island Gazette (B7, docs/APP.md 9.4): a small village newspaper about the real people of a run.

One issue per `gazette.years_per_issue` years: issue k covers the years [k·P, k·P + P). Nothing is
invented: every name (analysis/names.py), number and year comes from the logs.

Rules. Each rule is a small function rule(F, k, y0, y1) -> [candidate] over the issue's years
[y0, y1) (F = the run's facts, loaded once); a candidate is
    {rule, value, title, text, people: [{id, name}], years: [..]}
where `value` is the rule's raw size (a rise in fifths, a number of deaths, an age, ...). The rules:
    climb, fall     a lineage's (names.lines: the surname's line) mean wealth fifth rises / falls by at
                    least `min_rungs` between the year before the issue and its last year (lineages with
                    at least `min_line` members alive at both ends); value = the move in fifths
    rags            a person whose first yearly row (birth) is in the poorest fifth reaches the richest
                    fifth at `adult_age` or older, for the first time in the issue; value = rank gained
    hungry          the year of the issue with the most deaths of hunger (at least one); value = deaths
    inheritance     the largest estate passed in the issue (sum of the inherit events of one dead
                    person) and its heirs; value = coins
    oldest          the oldest person who dies in the issue; value = age at death
    couple          the couple together at the issue's last year with the most yearly snapshots
                    together so far; value = years together
    diploma         the first diploma of a lineage (its first school_done event); value = the members
                    of the lineage born before it
    boom            the issue's births, when more than the issue before; value = births
    record_*        food price, population, Gini of wealth, births of one year: the issue's highest
                    value above every earlier year; value = the jump over the previous record,
                    (new − old) / old
A "fifth" is the within-year rank of money_pc + K_pc (the wealth of the digest's fifths and of
gini_wealth), cut in five.

Choosing the page (the only math). Values of different rules are not comparable, so a candidate's
score is its rank among the same rule's values over all issues of the run (one value per issue: the
rule's best candidate there):
    score = #{rule's values over the run ≤ value} / #{rule's values}     (a percentile in (0, 1])
The page takes the best candidate of each rule, sorts them by score (ties: the order of
`gazette.rules`), the first is the lead, the next `short_max` are short stories. An issue with fewer
than 3 candidates is "A quiet decade" with the numbers box only.

Headlines come from templates (several per rule), the choice seeded by (run seed, issue, rule).

    python analysis/gazette.py runs/<run>       # prints every issue (and writes digest/gazette.json)
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import names as NM  # noqa: E402
from load import Run, group_mean, within_group_rank  # noqa: E402

GAZETTE_VERSION = 1
NAME = "The Island Gazette"
YEARLY = ["year", "id", "sex", "age", "partner", "mother", "father", "money_pc", "K_pc", "H_mean", "edu"]
FIFTHS = ["the poorest fifth", "the lower-middle fifth", "the middle fifth", "the upper-middle fifth", "the richest fifth"]
WORDS = ["zero", "one", "two", "three", "four", "five"]

WHY = {
    "climb": "the largest rise of a family's wealth in this decade",
    "fall": "the largest fall of a family's wealth in this decade",
    "rags": "the largest climb from the poorest fifth at birth to the richest fifth",
    "hungry": "the year of this decade with the most deaths of hunger",
    "inheritance": "the largest inheritance of this decade",
    "oldest": "the oldest person who died in this decade",
    "couple": "the couple together the longest, still together at the end of the decade",
    "diploma": "the first diploma of a family, the one that waited the longest",
    "boom": "more births than in the decade before",
    "record_price": "a new record food price",
    "record_pop": "a new record population",
    "record_gini": "a new record inequality of wealth",
    "record_births": "a new record of births in one year",
}

T = {   # the playful templates; {fields} come from the rule
    "climb": [("The {fam} family climbs {rungs} rungs", "In year {a} the {na} members of the {sur} family stood on average in {f0}; by year {b} the {nb} of them stood in {f1} (mean fifth {m0} → {m1} of 5). Leading the way: {top}."),
              ("Up, up, up: the {sur} family rises from {f0} to {f1}", "Between year {a} and year {b} the {sur} family's mean wealth fifth went from {m0} to {m1} of 5 ({nb} of them alive now). The richest of them: {top}."),
              ("Look who's moving up: the {sur} family", "{na} of the {sur} family in year {a}, {nb} in year {b}, and their mean wealth fifth went from {m0} to {m1} of 5: from {f0} to {f1}. Ask {top} how.")],
    "fall": [("The {fam} family tumbles {rungs} rungs", "In year {a} the {na} members of the {sur} family stood on average in {f0}; by year {b} the {nb} of them stood in {f1} (mean fifth {m0} → {m1} of 5). Hardest hit: {top}."),
             ("Hard times for the {sur} family", "Between year {a} and year {b} the {sur} family's mean wealth fifth fell from {m0} to {m1} of 5, from {f0} to {f1}. {top} has the least of them."),
             ("Down the ladder: the {sur} family slips from {f0} to {f1}", "{na} of the {sur} family in year {a}, {nb} in year {b}; mean wealth fifth {m0} → {m1} of 5. The poorest of them now: {top}.")],
    "rags": [("Rags to riches: {who}, born among the poorest, now among the richest", "{who} was born in year {born} in the poorest fifth (wealth percentile {p0}). In year {year}, aged {age}, {pr} stands at percentile {p1}, in the richest fifth."),
             ("From the bottom to the top: {who}", "Born in year {born} at wealth percentile {p0}, {who} reached percentile {p1} in year {year}, at {age}."),
             ("{who} makes it to the richest fifth", "Percentile {p0} at birth (year {born}), percentile {p1} in year {year} at age {age}: {who} climbed the whole ladder.")],
    "hungry": [("A hungry year: {n} {die} of hunger in year {year}", "In year {year} {n} {people} died of hunger{among}. Food cost {price} coins a day that year."),
               ("Empty bellies in year {year}", "Hunger took {n} {people} in year {year}{among}. The price of food: {price} coins a day."),
               ("Hunger strikes: {n} lost in year {year}", "{n_cap} {people} died of hunger in year {year}{among}; food was {price} coins a day.")],
    "inheritance": [("{dead} leaves {coins} coins to {nh} {heirs}", "{dead} died in year {year}, aged {age}, and left {coins} coins: {split}."),
                    ("A fortune changes hands: {coins} coins from {dead}", "When {dead} died in year {year} at {age}, {coins} coins went to {split}."),
                    ("The will of {dead}: {coins} coins", "{dead} (died in year {year}, aged {age}) left {coins} coins to {nh} {heirs}: {split}.")],
    "oldest": [("Farewell to {who}, {age}", "{who}, born in year {born}, died {cause} in year {year} at {age}, the oldest death of the decade."),
               ("{who} dies at {age}, the island's elder", "Born in year {born}, {who} lived to {age} and died {cause} in year {year}: nobody who died this decade was older."),
               ("A long life ends: {who}, {age}", "{who} died {cause} in year {year}, aged {age} (born in year {born}), the oldest of the decade's dead.")],
    "couple": [("{w} and {h}: {n} years together", "Together since year {since}, {w} and {h} are still a couple in year {year}: {n} years, more than anyone else."),
               ("Still in love after {n} years", "{w} and {h} have shared {n} years since year {since}, the longest couple still together in year {year}."),
               ("The island's longest couple: {w} and {h}", "{n} years together, from year {since} to year {year}, and counting.")],
    "diploma": [("A first for the {sur} family: {who} gets a diploma", "In year {year} {who} finished {level} school, the first of the {sur} family with a diploma, after {n} of them born before."),
                ("{who} brings home the family's first diploma", "{n} of the {sur} family were born before, none with a diploma; in year {year} {who} finished {level} school."),
                ("Hats off to {who}!", "{who} finished {level} school in year {year}: the first diploma of the {sur} family, after {n} of them born before.")],
    "boom": [("Baby boom: {n} babies in ten years", "{n} babies were born between year {a} and year {b}, {d} more than in the decade before. The first of them: {first}."),
             ("The nursery is full: {n} births", "Years {a} to {b}: {n} births, up from {prev}. {first} was the first to arrive."),
             ("Cradles everywhere: {n} newborns", "{n} births in years {a}–{b}, {d} more than the decade before; {first} opened the decade.")],
    "record_price": [("Bread at record price: {v} coins a day", "In year {year} food cost {v} coins a day on average, above the old record of {old} (year {old_year})."),
                     ("Food has never been so dear: {v} coins", "The mean food price of year {year}, {v} coins a day, beats the record of {old} set in year {old_year}."),
                     ("Record price at the bakery: {v} coins", "{v} coins a day in year {year}; the old record was {old}, in year {old_year}.")],
    "record_pop": [("The island has never been so full: {v} people", "{v} people alive at the end of year {year}, beating the record of {old} (year {old_year})."),
                   ("A record crowd: {v} islanders", "In year {year} the island counted {v} people, more than ever (old record {old}, year {old_year})."),
                   ("Population record: {v}", "{v} people alive in year {year}; the old record was {old}, in year {old_year}.")],
    "record_gini": [("Rich and poor further apart than ever", "The Gini of wealth reached {v} in year {year}, above the old record of {old} (year {old_year})."),
                    ("Inequality record: Gini {v}", "In year {year} the Gini of wealth was {v}, the highest so far (old record {old}, year {old_year})."),
                    ("The gap grows: Gini {v}", "A new record Gini of wealth, {v} in year {year}; the previous one was {old}, in year {old_year}.")],
    "record_births": [("Record year for the midwives: {v} births", "{v} babies were born in year {year}, more than in any year before (old record {old}, year {old_year}). Among them: {first}."),
                      ("{v} babies in one year!", "Year {year} saw {v} births, a record (the old one: {old} in year {old_year}). The first: {first}."),
                      ("Births record: {v}", "{v} births in year {year}, beating {old} (year {old_year}); {first} was the first of them.")],
}


def word(n: float) -> str:
    """'two' for 2, '2.4' for 2.4 (whole numbers up to five in words)."""
    r = round(n, 1)
    return WORDS[int(r)] if r == int(r) and 0 <= int(r) < len(WORDS) else f"{r:.1f}"


def fifth_name(m: float) -> str:
    return FIFTHS[int(min(4, max(0, round(m))))]


def pct(r: float) -> str:
    return f"{r * 100:.0f}"


def first_rows(ids: np.ndarray, years: np.ndarray, mask=None) -> np.ndarray:
    """Indices of each id's earliest row (optionally among the rows where mask is true)."""
    idx = np.arange(len(ids)) if mask is None else np.flatnonzero(mask)
    if not len(idx):
        return idx
    o = idx[np.lexsort((years[idx], ids[idx]))]
    keep = np.r_[True, ids[o][1:] != ids[o][:-1]]
    return o[keep]


# ============================================================ the facts of a run, loaded once
class Facts:
    def __init__(self, run: Run, g: dict):
        import digest
        self.run, self.g = run, g
        y = run.yearly
        self.y = y
        self.nm = NM.for_run(run)
        self.seed = run.meta.get("seed", run.param("seed", 0))
        self.year = y["year"].astype(np.int64)
        self.first, self.last = int(self.year.min()), int(self.year.max())
        self.P = int(g["years_per_issue"])
        self.n_issues = self.last // self.P + 1
        wealth = y["money_pc"] + (y["K_pc"] if "K_pc" in y else 0.0)
        self.rank = within_group_rank(wealth, self.year)
        self.fifth = np.minimum((self.rank * 5).astype(np.int64), 4)
        self.years = np.arange(self.first, self.last + 1)
        self.pop = np.bincount(self.year - self.first, minlength=len(self.years))
        ev = run.events
        self.ev = ev if ev else {k: np.array([]) for k in ("day", "type", "person", "other", "value", "info", "year")}
        self.ev_year = np.floor(np.asarray(self.ev["year"], dtype=float)).astype(np.int64)
        tot = digest.yearly_totals(run.daily, y, self.ev if ev else None) if run.daily else {}
        at = {int(v): i for i, v in enumerate(tot.get("year", []))}
        self.t = {}
        for c in ("births", "deaths", "deaths_starvation", "p_food", "gini_wealth"):
            s = np.full(len(self.years), np.nan)
            if c in tot:
                for j, yr in enumerate(self.years):
                    i = at.get(int(yr))
                    if i is not None:
                        s[j] = tot[c][i]
            self.t[c] = s
        self.t["pop"] = self.pop.astype(float)
        self.H = np.full(len(self.years), np.nan)
        u, h = group_mean(self.year, y["H_mean"]) if "H_mean" in y else (np.array([]), np.array([]))
        self.H[u.astype(np.int64) - self.first] = h
        self.birth = run.birth_year
        self._line_fifths = None

    def name(self, pid) -> str:
        return self.nm.of(int(pid))

    def who(self, *pids) -> list[dict]:
        return [{"id": int(p), "name": self.name(p)} for p in pids]

    def pick(self, k: int, rule: str, n: int) -> int:
        return NM._h(self.seed, "gazette", k, rule) % n

    def events(self, type_: str, y0: int, y1: int):
        m = (self.ev["type"] == type_) & (self.ev_year >= y0) & (self.ev_year < y1)
        return {c: np.asarray(v)[m] for c, v in self.ev.items()} | {"y": self.ev_year[m]}

    def at(self, s: str, yr: int) -> float:
        return float(self.t[s][yr - self.first]) if self.first <= yr <= self.last else float("nan")

    def line_fifths(self):
        """year -> {line: (mean fifth 0..4, members alive)}."""
        if self._line_fifths is None:
            line = self.nm.line[self.y["id"]]
            key = line.astype(np.int64) * (self.last + 1) + self.year
            u, m = group_mean(key, self.fifth)
            _, n = np.unique(key, return_counts=True)
            out: dict[int, dict[int, tuple[float, int]]] = {}
            for kk, mm, nn in zip(u.astype(np.int64).tolist(), m.tolist(), n.tolist()):
                out.setdefault(kk % (self.last + 1), {})[kk // (self.last + 1)] = (mm, nn)
            self._line_fifths = out
        return self._line_fifths

    def ends(self, y0: int, y1: int) -> tuple[int, int]:
        """The issue's two ends: the year before it (its first year for the first issue) and its last year."""
        return max(self.first, y0 - 1), min(y1 - 1, self.last)


def cand(rule, value, title, text, people, years) -> dict:
    return {"rule": rule, "value": float(value), "title": title, "text": text, "people": people,
            "years": [int(v) for v in years]}


def tell(F: Facts, k: int, rule: str, **f) -> tuple[str, str]:
    t, x = T[rule][F.pick(k, rule, len(T[rule]))]
    return t.format(**f), x.format(**f)


# ============================================================ the rules
def _move(F: Facts, k, y0, y1, sign: int, rule: str):
    a, b = F.ends(y0, y1)
    if b <= a:
        return []
    L = F.line_fifths()
    A, B = L.get(a, {}), L.get(b, {})
    lo, need = int(F.g["min_line"]), float(F.g["min_rungs"])
    best = None
    for ell, (mb, nb) in B.items():
        if ell not in A:
            continue
        ma, na = A[ell]
        if na < lo or nb < lo:
            continue
        d = sign * (mb - ma)
        if d >= need - 1e-9 and (best is None or (d, nb, -ell) > best[0]):
            best = ((d, nb, -ell), ell, ma, mb, na, nb)
    if best is None:
        return []
    (d, _, _), ell, ma, mb, na, nb = best
    rows = np.flatnonzero((F.year == b) & (F.nm.line[F.y["id"]] == ell))
    r = rows[np.argmax(F.rank[rows])] if sign > 0 else rows[np.argmin(F.rank[rows])]
    top = int(F.y["id"][r])
    sur = F.nm.surname(top)
    title, text = tell(F, k, rule, fam=sur, sur=sur, rungs=word(d), a=a, b=b, na=na, nb=nb,
                       f0=fifth_name(ma), f1=fifth_name(mb), m0=f"{ma + 1:.1f}", m1=f"{mb + 1:.1f}", top=F.name(top))
    return [cand(rule, d, title, text, F.who(top), [a, b])]


def climb(F, k, y0, y1):
    return _move(F, k, y0, y1, +1, "climb")


def fall(F, k, y0, y1):
    return _move(F, k, y0, y1, -1, "fall")


def rags(F: Facts, k, y0, y1):
    if not hasattr(F, "_rags"):
        y, ids = F.y, F.y["id"]
        b0 = first_rows(ids, F.year)
        births = set(F.run.ev("birth")["person"].astype(int).tolist()) if F.run.ev("birth") else set()
        poor = {int(ids[i]): (float(F.rank[i]), int(F.year[i])) for i in b0
                if int(ids[i]) in births and F.fifth[i] == 0}
        born = np.isin(ids, list(poor))
        top = first_rows(ids, F.year, born & (F.fifth == 4) & (y["age"] >= int(F.g["adult_age"])))
        F._rags = [(int(F.year[i]), int(ids[i]), poor[int(ids[i])], float(F.rank[i]), int(y["age"][i])) for i in top]
    best = None
    for yr, pid, (r0, by), r1, age in F._rags:
        if y0 <= yr < y1 and (best is None or (r1 - r0, -pid) > best[0]):
            best = ((r1 - r0, -pid), yr, pid, r0, by, r1, age)
    if best is None:
        return []
    (gain, _), yr, pid, r0, by, r1, age = best
    pr = "she" if int(F.nm.sex[pid]) == 0 else "he"
    title, text = tell(F, k, "rags", who=F.name(pid), born=by, p0=pct(r0), p1=pct(r1), year=yr, age=age, pr=pr)
    return [cand("rags", gain, title, text, F.who(pid), [by, yr])]


def hungry(F: Facts, k, y0, y1):
    d = F.events("death", y0, y1)
    m = d["info"] == "starvation"
    if not m.any():
        return []
    yrs, cnt = np.unique(d["y"][m], return_counts=True)
    i = int(np.argmax(cnt))
    yr, n = int(yrs[i]), int(cnt[i])
    dead = d["person"][m][d["y"][m] == yr]
    days = d["day"][m][d["y"][m] == yr]
    dead = [int(p) for p in dead[np.argsort(days, kind="mergesort")][:3]]
    among = ", among them " + join([F.name(p) for p in dead]) if dead else ""
    title, text = tell(F, k, "hungry", n=n, n_cap=str(n), year=yr, people="person" if n == 1 else "people", die="dies" if n == 1 else "die",
                       among=among, price=f"{F.at('p_food', yr):.2f}")
    return [cand("hungry", n, title, text, F.who(*dead), [yr])]


def join(xs: list[str]) -> str:
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def inheritance(F: Facts, k, y0, y1):
    e = F.events("inherit", y0, y1)
    if not len(e["person"]):
        return []
    dead = e["other"].astype(np.int64)
    u, inv = np.unique(dead, return_inverse=True)
    tot = np.bincount(inv, weights=e["value"].astype(float))
    i = int(np.lexsort((u, -tot))[0])
    who, coins = int(u[i]), float(tot[i])
    if money(coins) == money(0):                               # an estate that prints as nothing is no news
        return []
    m = dead == who
    heirs, got = e["person"][m].astype(np.int64), e["value"][m].astype(float)
    order = np.lexsort((heirs, -got))
    heirs, got = heirs[order], got[order]
    yr = int(e["y"][m][0])
    dy = F.run.death_of.get(who)
    age = f"{dy[1]:.0f}" if dy else "?"
    split = join([f"{F.name(h)} ({money(c)})" for h, c in zip(heirs[:4].tolist(), got[:4].tolist())]
                 + ([f"{len(heirs) - 4} more"] if len(heirs) > 4 else []))
    title, text = tell(F, k, "inheritance", dead=F.name(who), coins=money(coins), nh=len(heirs),
                       heirs="heir" if len(heirs) == 1 else "heirs", year=yr, age=age, split=split)
    return [cand("inheritance", coins, title, text, F.who(who, *heirs[:4].tolist()), [yr])]


def money(v: float) -> str:
    """Coins as printed: one decimal from 1 coin up, two below."""
    return f"{v:,.1f}" if abs(v) >= 1 else f"{v:.2f}"


CAUSE = {"old_age": "of old age", "starvation": "of hunger"}


def oldest(F: Facts, k, y0, y1):
    d = F.events("death", y0, y1)
    if not len(d["person"]):
        return []
    i = int(np.lexsort((d["person"], -d["value"].astype(float)))[0])
    pid, age, yr = int(d["person"][i]), float(d["value"][i]), int(d["y"][i])
    born = F.birth.get(pid)
    title, text = tell(F, k, "oldest", who=F.name(pid), age=f"{math.floor(age)}", year=yr,
                       born="?" if born is None else f"{math.floor(born)}", cause=CAUSE.get(str(d["info"][i]), ""))
    return [cand("oldest", age, title, text, F.who(pid), [yr])]


def couple(F: Facts, k, y0, y1):
    if not hasattr(F, "_couples"):
        y = F.y
        m = (y["sex"] == 0) & (y["partner"] >= 0)
        w, h, yr = y["id"][m].astype(np.int64), y["partner"][m].astype(np.int64), F.year[m]
        key = w * (int(h.max()) + 1 if len(h) else 1) + h
        o = np.lexsort((yr, key))
        key, w, h, yr = key[o], w[o], h[o], yr[o]
        start = np.r_[True, key[1:] != key[:-1]]
        gid = np.cumsum(start) - 1
        firsts = np.flatnonzero(start)
        n = np.arange(len(key)) - firsts[gid] + 1                 # snapshots together so far
        F._couples = (w, h, yr, n, yr[firsts][gid])
    w, h, yr, n, since = F._couples
    _, b = F.ends(y0, y1)
    m = np.flatnonzero(yr == b)
    if b < y0 or not len(m):
        return []
    i = m[np.lexsort((w[m], -n[m]))[0]]
    title, text = tell(F, k, "couple", w=F.name(w[i]), h=F.name(h[i]), n=int(n[i]), since=int(since[i]), year=b)
    return [cand("couple", n[i], title, text, F.who(w[i], h[i]), [int(since[i]), b])]


def diploma(F: Facts, k, y0, y1):
    if not hasattr(F, "_dipl"):
        ev = F.ev
        m = ev["type"] == "school_done"
        p, day, lvl, yy = ev["person"][m].astype(np.int64), ev["day"][m], ev["value"][m], F.ev_year[m]
        o = np.argsort(day, kind="mergesort")
        p, lvl, yy = p[o], lvl[o], yy[o]
        line = F.nm.line[p]
        _, i0 = np.unique(line, return_index=True)
        births = np.array([[F.nm.line[q] if q < len(F.nm.line) else q, b] for q, b in F.birth.items()], dtype=float)
        F._dipl = (p[i0], lvl[i0], yy[i0], line[i0], births)
    p, lvl, yy, line, births = F._dipl
    m = np.flatnonzero((yy >= y0) & (yy < y1))
    if not len(m):
        return []
    n = np.array([int(((births[:, 0] == line[i]) & (births[:, 1] < yy[i])).sum()) for i in m]) if len(births) else np.zeros(len(m), int)
    j = int(np.lexsort((p[m], -n))[0])
    i = m[j]
    pid = int(p[i])
    level = "advanced" if lvl[i] >= 2 else "basic"
    title, text = tell(F, k, "diploma", who=F.name(pid), sur=F.nm.surname(pid), year=int(yy[i]), level=level, n=int(n[j]))
    return [cand("diploma", n[j], title, text, F.who(pid), [int(yy[i])])]


def _births_between(F: Facts, a: int, b: int) -> float:
    s = F.t["births"][max(a, F.first) - F.first:min(b, F.last + 1) - F.first]
    return float(np.nansum(s))


def _first_baby(F: Facts, y0, y1):
    e = F.events("birth", y0, y1)
    if not len(e["person"]):
        return None
    return int(e["person"][np.argmin(e["day"])])


def boom(F: Facts, k, y0, y1):
    if k == 0 or not len(F.t["births"]) or np.isnan(F.t["births"]).all():
        return []
    n, prev = _births_between(F, y0, y1), _births_between(F, y0 - F.P, y0)
    if n <= prev:
        return []
    first = _first_baby(F, y0, y1)
    _, b = F.ends(y0, y1)
    title, text = tell(F, k, "boom", n=f"{n:.0f}", prev=f"{prev:.0f}", d=f"{n - prev:.0f}", a=y0, b=b,
                       first=F.name(first) if first is not None else "nobody we know")
    return [cand("boom", n, title, text, F.who(first) if first is not None else [], [y0, b])]


def _record(F: Facts, k, y0, y1, rule, col, fmt):
    s = F.t[col]
    if y0 <= F.first:
        return []
    before = s[:y0 - F.first]
    inside = s[y0 - F.first:min(y1, F.last + 1) - F.first]
    if not len(inside) or np.isnan(inside).all() or np.isnan(before).all():
        return []
    j, jo = int(np.nanargmax(inside)), int(np.nanargmax(before))
    new, old = float(inside[j]), float(before[jo])
    if not (new > old > 0):
        return []
    yr, old_year = y0 + j, F.first + jo
    extra, people = {}, []
    if rule == "record_births":
        first = _first_baby(F, yr, yr + 1)
        extra["first"] = F.name(first) if first is not None else "nobody we know"
        people = F.who(first) if first is not None else []
    title, text = tell(F, k, rule, v=fmt(new), old=fmt(old), year=yr, old_year=old_year, **extra)
    return [cand(rule, (new - old) / old, title, text, people, [yr])]


def record_price(F, k, y0, y1):
    return _record(F, k, y0, y1, "record_price", "p_food", lambda v: f"{v:.2f}")


def record_pop(F, k, y0, y1):
    return _record(F, k, y0, y1, "record_pop", "pop", lambda v: f"{v:,.0f}")


def record_gini(F, k, y0, y1):
    return _record(F, k, y0, y1, "record_gini", "gini_wealth", lambda v: f"{v:.3f}")


def record_births(F, k, y0, y1):
    return _record(F, k, y0, y1, "record_births", "births", lambda v: f"{v:.0f}")


RULES = {f.__name__: f for f in (climb, fall, rags, hungry, inheritance, oldest, couple, diploma, boom,
                                 record_price, record_pop, record_gini, record_births)}


# ============================================================ the numbers box
def numbers(F: Facts, k, y0, y1) -> dict:
    a, b = F.ends(y0, y1)
    sl = slice(max(y0, F.first) - F.first, min(y1, F.last + 1) - F.first)
    pf = F.run.daily.get("p_food") if F.run.daily else None
    price = float("nan")
    if pf is not None:
        dy = np.floor(np.asarray(F.run.daily["year"], dtype=float))
        m = (dy >= y0) & (dy < y1)
        price = float(np.mean(pf[m])) if m.any() else float("nan")
    d = F.events("school_done", y0, y1)
    g1, g0 = F.at("gini_wealth", b), F.at("gini_wealth", a)
    return {"alive": int(F.pop[b - F.first]), "year_end": b, "births": float(np.nansum(F.t["births"][sl])),
            "deaths": float(np.nansum(F.t["deaths"][sl])), "hunger": float(np.nansum(F.t["deaths_starvation"][sl])),
            "gini": g1, "gini_change": g1 - g0 if a != b else float("nan"), "H": float(F.H[b - F.first]),
            "price": price, "diplomas": int(len(d["person"]))}


def number_rows(n: dict) -> list[list[str]]:
    f = lambda v, fmt: "–" if v is None or (isinstance(v, float) and math.isnan(v)) else fmt.format(v)  # noqa: E731
    ch = n["gini_change"]
    gini = f(n["gini"], "{:.3f}") + ("" if isinstance(ch, float) and math.isnan(ch) else f" ({ch:+.3f})")
    return [[f"People alive (year {n['year_end']})", f(n["alive"], "{:,}")], ["Births", f(n["births"], "{:,.0f}")],
            ["Deaths", f(n["deaths"], "{:,.0f}")], ["Deaths of hunger", f(n["hunger"], "{:,.0f}")],
            ["Gini of wealth (change)", gini], ["Mean happiness", f(n["H"], "{:.2f}")],
            ["Food price, coins a day", f(n["price"], "{:.2f}")], ["New diplomas", f(n["diplomas"], "{:,}")]]


# ============================================================ the whole Gazette
def compute(run, settings: dict) -> dict:
    """Every issue of a run: {name, version, years_per_issue, issues: [...]} (see the module doc)."""
    g = settings["gazette"]
    if not isinstance(run, Run):
        import pyarrow.parquet as pq
        have = pq.read_schema(Path(run) / "yearly.parquet").names
        run = Run(str(run), yearly_columns=[c for c in YEARLY if c in have])
    F = Facts(run, g)
    order = [r for r in g["rules"] if r in RULES]
    raw = []                                                   # per issue: {rule: best candidate}
    for k in range(F.n_issues):
        y0, y1 = k * F.P, (k + 1) * F.P
        best = {}
        for r in order:
            cs = RULES[r](F, k, y0, y1)
            if cs:
                best[r] = max(cs, key=lambda c: c["value"])
        raw.append(best)
    values = {r: np.sort([b[r]["value"] for b in raw if r in b]) for r in order}
    issues = []
    for k, best in enumerate(raw):
        y0 = k * F.P
        for r, c in best.items():
            v = values[r]
            c["score"] = float(np.searchsorted(v, c["value"] + 1e-12 * max(1.0, abs(c["value"])), "right") / len(v))
            c["why"] = "chosen because: " + WHY[r]
        ranked = sorted(best.values(), key=lambda c: (-c["score"], order.index(c["rule"])))
        quiet = len(ranked) < 3
        n = numbers(F, k, y0, y0 + F.P)
        issues.append({"issue": k, "number": k + 1, "years": [max(y0, F.first), min(y0 + F.P - 1, F.last)],
                       "name": NAME, "quiet": quiet, "lead": None if quiet else ranked[0],
                       "shorts": [] if quiet else ranked[1:1 + int(g["short_max"])],
                       "numbers": number_rows(n), "raw": n})
    return {"name": NAME, "version": GAZETTE_VERSION, "years_per_issue": F.P, "issues": issues}


def listing(gz: dict) -> list[dict]:
    """The issue list: issue, number, years, the lead's title ("A quiet decade" when quiet)."""
    return [{"issue": i["issue"], "number": i["number"], "years": i["years"], "quiet": i["quiet"],
             "lead": "A quiet decade" if i["quiet"] else i["lead"]["title"]} for i in gz["issues"]]


def _json_safe(o):
    if isinstance(o, dict):
        return {k: _json_safe(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_json_safe(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (float, np.floating)):
        return None if not math.isfinite(float(o)) else float(o)
    return o


def cache_key(run_dir, settings: dict) -> dict:
    import digest
    words = NM._h(json.dumps([T, WHY], sort_keys=True))        # a new template refreshes the cache too
    return {"version": GAZETTE_VERSION, "words": words, "digest_version": digest.version(run_dir),
            "settings": {k: v for k, v in settings["gazette"].items() if k not in ("boy_seconds", "flip_seconds")}}


def load(run_dir, settings: dict) -> dict:
    """digest/gazette.json when it was made with this version, digest version and settings; else compute and write it."""
    path = Path(run_dir) / "digest" / "gazette.json"
    key = cache_key(run_dir, settings)
    if path.exists():
        try:
            got = json.loads(path.read_text(encoding="utf-8"))
            if got.get("key") == key:
                return got
        except (ValueError, OSError):
            pass
    gz = _json_safe(compute(run_dir, settings)) | {"key": key}
    path.parent.mkdir(exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(gz, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)
    return gz


def main(argv=None):
    from settings import app_settings
    sys.stdout.reconfigure(encoding="utf-8")
    argv = argv if argv is not None else sys.argv[1:]
    if not argv:
        print(__doc__)
        return
    for run_dir in argv:
        t0 = time.time()
        gz = load(run_dir, app_settings())
        quiet = sum(i["quiet"] for i in gz["issues"])
        print(f"{gz['name']} of {run_dir}: {len(gz['issues'])} issues, {quiet} quiet, {time.time() - t0:.1f} s")
        for i in gz["issues"]:
            print(f"\nNo. {i['number']} · years {i['years'][0]}–{i['years'][1]}")
            if i["quiet"]:
                print("  A quiet decade")
            for j, s in enumerate(([i["lead"]] if i["lead"] else []) + i["shorts"]):
                print(f"  {'LEAD ' if j == 0 else '     '}{s['title']}  [{s['rule']}, score {s['score']:.2f}]")
                if j == 0:
                    print(f"       {s['text']}")
            print("  " + " · ".join(f"{a}: {b}" for a, b in i["numbers"]))


if __name__ == "__main__":
    main()
