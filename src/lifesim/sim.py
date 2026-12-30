"""The world: state + one seeded RNG + systems run in a fixed order each day."""
from __future__ import annotations

import time

import numpy as np

from . import founders
from . import genetics
from .hall import Hall
from . import households as H
from . import invariants
from . import luck
from .ledger import Ledger
from .logger import Logger
from .state import State
from .systems import (aspiration, births, care, education, happiness, harvest, lifecycle, market,
                      mortality, needs, pairing, pension, spending, store, village, work)

VERSION = "v1.8-birth-gap"

# The daily order (docs/ARCHITECTURE.md). Each entry: (name, system module).
SYSTEMS = [
    ("harvest", harvest),       # a bad year now and then, only with a village hall (A16)
    ("market", market),         # today's food price from the population (Malthusian limit)
    ("store", store),           # the hall keeps bread cheap in a bad year (A16)
    ("needs", needs),
    ("care", care),             # child-care load and its split between partners (A12)
    ("work", work),
    ("pension", pension),
    ("village", village),       # tax, help, land, debt (A16)
    ("education", education),   # school years, enrolment decisions, tuition (A14)
    ("spending", spending),
    ("aspiration", aspiration),
    ("happiness", happiness),
    ("mortality", mortality),
    ("births", births),
    ("lifecycle", lifecycle),   # leave home before pairing: a new adult pairs from their own home
    ("pairing", pairing),
]


class World:
    def __init__(self, cfg, seed: int | None = None, log: Logger | None = None):
        self.cfg = cfg
        self.seed = cfg.sim.seed if seed is None else seed
        self.rng = np.random.default_rng(self.seed)
        self.st = State()
        self.ledger = Ledger()
        self.log = log if log is not None else Logger()   # the test tube brings its own (testtube.py)
        self.day = 0
        self.today = {}
        self.alive = np.empty(0, dtype=np.int64)
        self.disabled: set[str] = set()   # systems can be switched off (tests, experiments)
        self.p_food = float(cfg.prices.p_food)   # today's food price (set by the market system)
        self.luck = luck.make(self)          # the dice of everything after the founding (MODEL A15)
        self.hall = Hall()                   # the village hall's books (A16), empty unless village.enabled
        self._found()
        self.st.hh.m_start[: self.st.hh.n] = self.st.hh.m[: self.st.hh.n]   # year 0 starts with the endowment (A9.1)

    # ---- helpers available to systems
    def age(self, ids):
        return (self.day - self.st.p.birth_day[ids]) / 365.0

    def alive_now(self):
        return self.st.alive_ids()

    def event(self, type_, person, other, value, info):
        self.log.event(self.day, type_, person, other, value, info)

    # ---- founders: N0 equal single adults
    def _found(self):
        """Founding population (MODEL.md A1, D-014): see founders.py."""
        ids = founders.found(self)
        self.luck.found(ids)
        p = self.st.p
        # how similar random adults are: the scale on which "character similarity" is perceived
        adults = ids[self.age(ids) >= self.cfg.life.adult_age]
        a, b = self.rng.integers(0, adults.size, size=(2, 5000))
        c = 1.0 - np.abs(p.traits[adults[a]] - p.traits[adults[b]]).mean(axis=1)
        self.sim_mu, self.sim_sd = float(c.mean()), float(c.std())

    # ---- one day
    def step(self):
        self.today = {"births": 0, "deaths": 0, "deaths_starvation": 0}
        hh = self.st.hh
        self.ledger.begin_day(float(hh.m[self.st.alive_households()].sum()))
        for name, system in SYSTEMS:
            if name in self.disabled:
                continue
            self.alive = self.st.alive_ids()
            system.run(self)
        self.ledger.check(float(hh.m[self.st.alive_households()].sum()), self.day)
        k = self.cfg.sim.invariants_every
        if k and self.day % k == 0:
            invariants.check(self)
        self.log.daily_row(self)
        if self.day % 365 == 364:
            invariants.check_household_year(self)
            self.log.yearly_snapshot(self, self.day // 365)
        self.day += 1

    def run(self, years: float, progress: bool = False):
        t0 = time.time()
        n_days = int(round(years * 365))
        for _ in range(n_days):
            self.step()
            if progress and self.day % 3650 == 0:
                pop = self.st.alive_ids().size
                print(f"  year {self.day // 365:4d}  pop {pop:6d}  ({time.time() - t0:5.1f}s)", flush=True)
            if self.st.alive_ids().size == 0:
                if progress:
                    print("  everyone is dead.")
                break
        return time.time() - t0

    def meta(self, runtime_s: float) -> dict:
        return {
            "version": VERSION,
            "seed": int(self.seed),
            "years": self.day / 365.0,
            "n0": int(self.cfg.sim.n0),
            "runtime_s": round(runtime_s, 2),
            "n_persons_ever": int(self.st.p.n),
            "final_pop": int(self.st.alive_ids().size),
            "disabled_systems": sorted(self.disabled),
            "invariant_errors": 0,
        }
