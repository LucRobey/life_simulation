"""The test tube (MODEL.md C8): one household alone under the real rules, day by day.

Nothing here is a rule. It builds a config (founders.mode = household, the market's population
frozen with malthus.N_market, invariants every day), switches the love market off (nobody to
meet), runs the unchanged World and records each day what the page draws.

    days = run(cfg, household, seed, years, n_market)
"""
from __future__ import annotations

import time

import numpy as np

from .logger import Logger
from .sim import World

PERSON_KEYS = ("age", "h", "F", "e", "t", "wage", "H", "school")
HH_KEYS = ("m", "K", "a", "lam", "income", "food", "comfort")
SAY = {"birth": "is born", "death": "dies", "leave_home": "leaves home", "school_done": "finishes school",
       "school_fail": "fails a school year", "retire": "retires", "gift": "gets a gift on leaving"}


def tube_config(cfg, household: dict, n_market=None):
    """A copy of cfg for the test tube: the household as founders, the market frozen, checks daily."""
    c = cfg.copy()
    c.founders["mode"] = "household"
    c.founders["household"] = household
    if n_market is not None:
        c.malthus["N_market"] = int(n_market)
    c.sim["invariants_every"] = 1
    return c


class TubeLogger(Logger):
    """Records the tube's household every day (daily_row runs after all systems, before the yearly
    snapshot resets the accumulators), on top of the usual logs."""

    def __init__(self):
        super().__init__()
        self.hid = None
        self.ids: list[int] = []
        self.days = {"price": [], **{k: [] for k in HH_KEYS}}
        self.people: dict[int, dict] = {}
        self.prev = {"income": 0.0, "food": 0.0, "comfort": 0.0}

    def daily_row(self, w):
        st, cfg = w.st, w.cfg
        p, hh = st.p, st.hh
        hid = self.hid
        day = len(self.days["price"])
        mem = np.flatnonzero(p.alive[: p.n] & (p.hh[: p.n] == hid)) if hh.alive[hid] else np.empty(0, int)
        d = self.days
        d["price"].append(float(w.p_food))
        for k, src in (("m", hh.m), ("K", hh.K), ("a", hh.a), ("lam", hh.lam)):
            d[k].append(float(src[hid]))
        for k, acc in (("income", hh.acc_income), ("food", hh.acc_food), ("comfort", hh.acc_comfort)):
            now = float(acc[hid])
            d[k].append(now - self.prev[k])
            self.prev[k] = 0.0 if w.day % 365 == 364 else now   # the yearly snapshot resets them tonight
        ages = w.age(mem)
        for i, age in zip(mem, ages):
            i = int(i)
            if i not in self.people:
                self.people[i] = {k: [None] * day for k in PERSON_KEYS}
                self.ids.append(i)
            row = self.people[i]
            for k, v in (("age", age), ("h", p.h[i]), ("F", p.F[i]), ("e", p.e[i]), ("t", p.care[i]),
                         ("wage", p.wage[i]), ("H", p.H[i]), ("school", p.school[i])):
                row[k].append(float(v))
        present = set(int(i) for i in mem)
        for i, row in self.people.items():
            if i not in present:
                for k in PERSON_KEYS:
                    row[k].append(None)


def run(cfg, household: dict, seed: int, years: float, n_market=None) -> dict:
    """Run one household alone for `years` (stops early when nobody of it is left). Returns the
    days, as docs/APP.md 9.10 says (members, hh, people, events, price)."""
    c = tube_config(cfg, household, n_market)
    t0 = time.time()
    log = TubeLogger()
    w = World(c, seed, log=log)
    w.disabled.add("pairing")                          # alone, there is nobody to meet (C8)
    founders0 = w.st.alive_ids()
    log.hid = int(w.st.p.hh[founders0[0]])
    roles = {int(i): ("adult" if k < len(household["adults"]) else "child") for k, i in enumerate(founders0)}
    stopped = ""
    for _ in range(int(round(years * 365))):
        w.step()
        hh_alive = w.st.hh.alive[log.hid]
        if not hh_alive or not (w.st.p.alive[: w.st.p.n] & (w.st.p.hh[: w.st.p.n] == log.hid)).any():
            stopped = "nobody is left in the household"
            break
    n = len(log.days["price"])
    ev = log.events
    events = []
    for day, typ, who, info in zip(ev["day"], ev["type"], ev["person"], ev["info"]):
        if who in log.people and typ in SAY:
            say = "dies of hunger" if typ == "death" and info == "starvation" else SAY[typ]
            events.append({"day": int(day), "type": typ, "person": int(who), "say": say})
    members = []
    for i in log.ids:
        seen = [k for k, v in enumerate(log.people[i]["age"]) if v is not None]
        members.append({"id": i, "sex": int(w.st.p.sex[i]), "role": roles.get(i, "born"),
                        "first": seen[0], "last": seen[-1]})

    def r4(a):
        return [None if v is None else round(float(v), 4) for v in a]
    return {"days": n, "seed": int(seed), "years": float(years), "price": r4(log.days["price"]),
            "runtime_s": round(time.time() - t0, 2), "stopped": stopped, "members": members,
            "hh": {k: r4(log.days[k]) for k in HH_KEYS},
            "people": {str(i): {k: r4(v) for k, v in log.people[i].items()} for i in log.ids},
            "events": events}
