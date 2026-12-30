"""THE MAYOR: tax the village, spend, store or borrow, and be elected again every ten years (rules: mayor/RULES.md).

The engine decides everything (MODEL A16). A budget writes three numbers of the village's own config; no person is
ever touched. Two villages run on the same dice (A15):
  now    yours, with your budgets
  rival  its twin, copied on the last election day, whose hall is closed: no tax, no spending, no store, no debt
On election day each adult compares their life with their own life in the rival's village.
"""
from __future__ import annotations

import math

import numpy as np

from keeper.engine import config, world
from keeper.game import Isle, first_name
from lifesim.systems.village import land_price

N0, ETA, TERMS, YEARS = 110, 2.0, 8, 10
MOST = 40                                            # no dial goes above this many coins in a hundred
SHARP = 0.01                                         # s of the vote: one point of happiness (out of 100) gives 73 %
SILENT = 2                                           # years without polls before each election
DIALS = ("tau", "land", "help")


class Town(Isle):
    """A Keeper's isle with a village hall, that also remembers how each person's last year felt."""

    def __init__(self, seed):
        self.w = world(config(N0, malthus={"eta": ETA}, village={"enabled": True}), seed)
        self.season, self.lived, self.graves = [], [], []
        self.lives, self.diary = {}, []               # each person's last year; the same, for each year of this term

    def look(self):
        y = self.w.log.yearly
        if y:                                         # called by year() before it empties the logs
            last = {k: y[k][-1] for k in ("id", "age", "sex", "H_mean", "money_pc", "effort_mean", "wage_mean", "hh")}
            bread = max(self.w.p_food, 1e-9)
            self.lives = {int(i): {"age": float(a), "sex": int(s), "H": float(h), "days": float(m) / bread, "work": float(e), "home": int(o)}
                          for i, a, s, h, m, e, o in zip(*(last[k] for k in ("id", "age", "sex", "H_mean", "money_pc", "effort_mean", "hh")))}
        return super().look()

    def set(self, budget):
        for dial, share in zip(DIALS, budget):
            self.w.cfg.village[dial] = share / 100

    def year(self):
        h = self.w.hall
        before = (h.taxes, h.spent_land, h.spent_help, h.spent_bread, h.interest)
        out = super().year()
        flows = [round(a - b, 1) for a, b in zip((h.taxes, h.spent_land, h.spent_help, h.spent_bread, h.interest), before)]
        self.diary.append(self.lives)
        out["hall"] = {"coins": round(h.coins, 1), "wages": round(h.year_wages, 1), "bad": h.q < 1, "bankrupt": h.bankrupt >= 0,
                       "feeds": round(self.w.cfg.malthus.N_ref + h.land, 1), **dict(zip(("tax", "land", "help", "bread", "interest"), flows))}
        return out

    def rival(self):
        """The village the rival promises, from today on."""
        t = self.twin()
        t.set((0, 0, 0))
        t.w.hall.close()
        t.season, t.lived, t.diary = [], [], []
        return t


def chance(mine, other):
    """The chance that someone votes for the mayor: their happiness here against there."""
    return 1 / (1 + math.exp(-max(-50.0, min(50.0, (mine - other) / SHARP))))


def election(mine, there, seed):
    """V = sum of chances over the living adults / (living adults + adults only alive with the rival)."""
    here = {i: p for i, p in mine.items() if p["age"] >= 18}
    votes = {i: 1.0 if i not in there else chance(p["H"], there[i]["H"]) for i, p in here.items()}
    lost = [i for i, p in there.items() if p["age"] >= 18 and i not in mine]
    n = len(votes) + len(lost)
    share = round(100 * sum(votes.values()) / n, 1) if n else 0.0

    def voice(i):
        a, b = here.get(i), there.get(i)
        p = a or b
        return {"id": i, "n": first_name(seed, i, p["sex"]), "age": int(p["age"]), "for": round(100 * votes.get(i, 0.0)),
                "here": a and {k: round(a[k] * (100 if k != "days" else 1), 1) for k in ("H", "days", "work")},
                "there": b and {k: round(b[k] * (100 if k != "days" else 1), 1) for k in ("H", "days", "work")}}
    both = sorted((i for i in votes if i in there), key=lambda i: here[i]["H"] - there[i]["H"])
    saved = [i for i in votes if i not in there]
    voices = [voice(i) for i in dict.fromkeys(both[-1:] + saved[:1] + both[:1] + lost[:1])]
    better = sum(here[i]["H"] - there[i]["H"] > 1e-9 for i in both)
    worse = sum(there[i]["H"] - here[i]["H"] > 1e-9 for i in both)
    return {"share": share, "won": share > 50, "voters": len(votes), "better": better, "worse": worse, "same": len(both) - better - worse,
            "saved": len(saved), "lost": len(lost), "voices": voices, "votes": {str(i): round(100 * v) for i, v in votes.items()}}


def forecast(hall, budget, interest=.05, limit=1.0):
    """What this budget does if wages stay as they are: coins a day, and the years until nobody lends (None: never)."""
    tau, land, help_ = (b / 100 for b in budget)
    Y, T = max(hall["wages"], 1e-9), hall["coins"]
    gap, years, d = land + help_ - tau, None, -T / Y
    if d >= limit:
        years = 0.0
    elif gap > 0 or (d > 0 and gap + interest * d > 0):
        t = 0.0
        if d < 0:                                     # the store is eaten first, without interest
            t, d = -d / gap, 0.0
        years = t + math.log((limit + gap / interest) / (d + gap / interest)) / interest
    return {"day": round((tau - land - help_) * Y / 365 - max(0.0, -T) * interest / 365, 1), "years": None if years is None else round(years, 1)}


class Game:
    def __init__(self, seed):
        self.seed = int(seed)
        self.now = Town(seed)
        self.first = self.now.year()                  # the first year: the settlers find their feet, nobody rules
        self.last = self.first
        self.term, self.over, self.hist, self.budgets = 1, None, [], []
        self.start()

    def start(self):
        self.now.season, self.now.lived, self.now.diary = [], [], []
        self.rival = self.now.rival()

    # ---- a year
    def year(self, budget, n=None):
        """Live year n of this term with this budget. A year already lived is given again."""
        lived = self.now.lived
        n = len(lived) if n is None else int(n)
        if n < len(lived):
            return lived[n]
        budget = [int(b) for b in budget]
        if self.over or n != len(lived) or n >= YEARS:
            raise ValueError("no such year to live")
        if len(budget) != 3 or any(not 0 <= b <= MOST for b in budget):
            raise ValueError(f"each dial goes from 0 to {MOST}")
        self.now.set(budget)
        self.budgets.append(budget)
        self.last = y = self.now.year()
        y["budget"] = budget
        if y["hall"]["bankrupt"] or not y["people"]:
            self.over = "bankrupt" if y["people"] else "empty"
            y["over"] = self.over
        return y

    def shadow(self, n=None):
        """The rival's year n."""
        lived = self.rival.lived
        n = len(lived) if n is None else int(n)
        if n < len(lived):
            return lived[n]
        if n != len(lived) or n >= YEARS:
            raise ValueError("no such year to live")
        return self.rival.year()

    def poll(self, n):
        """If they voted after year n of this term: how many percent would keep the mayor? None in the last years before the vote."""
        n = int(n)
        if n >= YEARS - SILENT:
            return {"share": None}
        self.shadow(n)
        return {"share": election(self.now.diary[n], self.rival.diary[n], self.seed)["share"]}

    # ---- election day
    def vote(self):
        if self.over or len(self.now.lived) < YEARS:
            raise ValueError("the ten years are not over")
        while len(self.rival.lived) < YEARS:
            self.rival.year()
        out = election(self.now.lives, self.rival.lives, self.seed)
        out.update(self.compare(), term=self.term, rival_scene=self.rival.lived[-1])
        self.next({k: out[k] for k in ("share", "won", "term", "starved", "starved_rival", "happy", "happy_rival")})
        out["over"], out["table"] = self.over, self.table()
        return out

    def next(self, result):
        """After an election. A game lived again from its choices passes the results it already knows: no rival needed."""
        self.hist.append(result)
        if not result["won"]:
            self.over = "voted"
        elif self.term == TERMS:
            self.over = "retired"
        else:
            self.term += 1
            self.start()

    def compare(self):
        a, b = self.now.lived, self.rival.lived
        add = lambda ys, k: int(round(sum(y["numbers"][k] for y in ys)))
        end = lambda ys, k: ys[-1]["numbers"][k]
        out = {}
        for k in ("starved", "births"):
            out[k], out[k + "_rival"] = add(a, k), add(b, k)
        for k in ("happy", "people", "bread", "work", "top"):
            out[k], out[k + "_rival"] = end(a, k), end(b, k)
        return out

    def table(self):
        v = self.now.w.cfg.village
        return {"term": self.term, "of": TERMS, "years": YEARS, "most": MOST, "hall": self.last.get("hall"), "budget": self.budgets[-1] if self.budgets else None,
                "c_land": round(land_price(self.now.w.cfg, self.now.w.hall.land)), "interest": v.interest, "limit": v.debt_max, "bad": v.p_bad, "hist": self.hist, "over": self.over,
                "office": len(self.budgets), "silent": SILENT}

    def resume(self):
        return {"scene": self.last, "table": self.table(), "graves": self.now.graves, "now": self.now.lived, "rival": self.rival.lived}


GAMES = {}


def call(method, args):
    if method == "new":
        if len(GAMES) > 5:
            GAMES.pop(next(iter(GAMES)))
        g = GAMES[args["id"]] = Game(args["seed"])
        return {"scene": g.first, "table": g.table()}
    g = GAMES.get(args.get("id"))
    if method == "resume":
        return g and g.resume()
    if g is None:
        raise ValueError("this village is not in memory any more")
    if method == "year":
        return g.year(args["budget"], args.get("n"))
    if method == "shadow":
        return g.shadow(args.get("n"))
    if method == "poll":
        return g.poll(args["n"])
    if method == "vote":
        return g.vote()
    if method == "known":                             # a saved game lived again: this election is already told
        g.next(args["result"])
        return g.table()
    raise ValueError(f"unknown method {method}")
