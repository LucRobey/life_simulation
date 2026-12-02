"""The world: state + one seeded RNG + systems run in a fixed order each day."""
from __future__ import annotations

import time

import numpy as np

from . import genetics
from . import households as H
from . import invariants
from .ledger import Ledger
from .logger import Logger
from .state import State
from .systems import (aspiration, births, care, education, happiness, lifecycle, market,
                      mortality, needs, pairing, pension, spending, work)

VERSION = "v1.6-education"

# The daily order (docs/ARCHITECTURE.md). Each entry: (name, system module).
SYSTEMS = [
    ("market", market),         # today's food price from the population (Malthusian limit)
    ("needs", needs),
    ("care", care),             # child-care load and its split between partners (A12)
    ("work", work),
    ("pension", pension),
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
    def __init__(self, cfg, seed: int | None = None):
        self.cfg = cfg
        self.seed = cfg.sim.seed if seed is None else seed
        self.rng = np.random.default_rng(self.seed)
        self.st = State()
        self.ledger = Ledger()
        self.log = Logger()
        self.day = 0
        self.today = {}
        self.alive = np.empty(0, dtype=np.int64)
        self.disabled: set[str] = set()   # systems can be switched off (tests, experiments)
        self.p_food = float(cfg.prices.p_food)   # today's food price (set by the market system)
        self._found()

    # ---- helpers available to systems
    def age(self, ids):
        return (self.day - self.st.p.birth_day[ids]) / 365.0

    def alive_now(self):
        return self.st.alive_ids()

    def event(self, type_, person, other, value, info):
        self.log.event(self.day, type_, person, other, value, info)

    # ---- founders: N0 equal single adults
    def _found(self):
        cfg = self.cfg
        n0 = cfg.sim.n0
        p = self.st.p
        ids = p.add(n0)
        p.alive[ids] = True
        p.sex[ids] = (self.rng.random(n0) < 0.5).astype(np.int8)
        ages = self.rng.uniform(cfg.life.adult_age, 40.0, n0)
        p.birth_day[ids] = -np.round(ages * 365).astype(np.int64)
        p.genome[ids] = genetics.founder_genomes(self.rng, cfg, n0)
        p.traits[ids] = genetics.traits_of(p.genome[ids])
        # how similar random founders are: the scale on which "character similarity" is perceived
        a, b = self.rng.integers(0, n0, size=(2, 5000))
        c = 1.0 - np.abs(p.traits[ids[a]] - p.traits[ids[b]]).mean(axis=1)
        self.sim_mu, self.sim_sd = float(c.mean()), float(c.std())
        p.S[ids] = cfg.skill.S0
        hids = H.new_households(self.st, n0, m=cfg.economy.m0, lam=cfg.solver.lambda_init)
        p.hh[ids] = hids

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
