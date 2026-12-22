"""State of the world as a struct of NumPy arrays.

Persons and households are integer ids = row indices. Rows are never deleted: dead people and
dissolved households keep their row with alive = False, so ids stay valid for the logs.
Arrays grow by doubling when full.
"""
from __future__ import annotations

import numpy as np

TRAITS = "IDAWPCG"  # intelligence, discipline, ambition, warmth, patience, contentment, engagement
T = {name: i for i, name in enumerate(TRAITS)}
# Preference genes of the love market (MODEL.md A11): weights on what one perceives in a candidate,
# and the pickiness threshold theta. Used raw (no sigmoid).
LOVE_GENES = ("b_age", "b_gap", "b_wealth", "b_wage", "b_happy", "b_similar", "theta")
# Family genes: desire for children delta (A12) and altruism alpha (A13), both = sigmoid(gene).
FAMILY_GENES = ("d_child", "altruism")
GENES = tuple(TRAITS) + LOVE_GENES + FAMILY_GENES   # genome layout: traits, love genes, family genes
GI = {name: i for i, name in enumerate(GENES)}

PERSON_FIELDS = {
    # name: (dtype, fill value, extra shape)
    "alive": (bool, False, ()),
    "sex": (np.int8, 0, ()),            # 0 = female, 1 = male
    "birth_day": (np.int64, 0, ()),
    "death_day": (np.int64, -1, ()),
    "hh": (np.int64, -1, ()),
    "partner": (np.int64, -1, ()),
    "mother": (np.int64, -1, ()),
    "father": (np.int64, -1, ()),
    "genome": (np.float64, 0.0, (len(GENES),)),    # genes; traits = sigmoid(trait genes)
    "traits": (np.float64, 0.5, (len(TRAITS),)),
    "h": (np.float64, 0.0, ()),         # hunger
    "F": (np.float64, 0.0, ()),         # fatigue
    "S": (np.float64, 0.0, ()),         # skill
    "e": (np.float64, 0.0, ()),         # today's effort
    "H": (np.float64, 0.0, ()),         # today's happiness
    "wage": (np.float64, 0.0, ()),      # today's wage
    "care": (np.float64, 0.0, ()),      # today's child-care load (effort units, A12)
    "home": (bool, False, ()),          # still living in the parents' household (A14)
    "edu": (np.int8, 0, ()),            # completed education level 0/1/2 (A14)
    "school": (np.int8, 0, ()),         # level being studied now (0 = not a student)
    "school_day": (np.int64, 0, ()),    # day the current school level started
    # yearly accumulators (reset at each yearly snapshot)
    "acc_e": (np.float64, 0.0, ()),
    "acc_H": (np.float64, 0.0, ()),
    "acc_h": (np.float64, 0.0, ()),
    "acc_w": (np.float64, 0.0, ()),
    "acc_days": (np.float64, 0.0, ()),
    "acc_workdays": (np.float64, 0.0, ()),
    "acc_care": (np.float64, 0.0, ()),
}

HOUSEHOLD_FIELDS = {
    "alive": (bool, False, ()),
    "m": (np.float64, 0.0, ()),         # money
    "K": (np.float64, 0.0, ()),         # comfort stock
    "a": (np.float64, 0.0, ()),         # comfort aspiration (per member)
    "lam": (np.float64, 0.1, ()),       # shadow price of money (last solved)
    "acc_income": (np.float64, 0.0, ()),
    "acc_food": (np.float64, 0.0, ()),
    "acc_comfort": (np.float64, 0.0, ()),
    "acc_lam": (np.float64, 0.0, ()),
    # the rest of a household's year (MODEL.md A9.1)
    "m_start": (np.float64, 0.0, ()),   # money when the year began (0 for a home founded since)
    "acc_inherited": (np.float64, 0.0, ()),
    "acc_brought": (np.float64, 0.0, ()),
    "acc_food_minors": (np.float64, 0.0, ()),
    "acc_tuition": (np.float64, 0.0, ()),
    "acc_given": (np.float64, 0.0, ()),
    "acc_days": (np.float64, 0.0, ()),
}


class Table:
    """A growable set of equally long arrays."""

    def __init__(self, fields: dict, capacity: int):
        self._fields = fields
        self.n = 0  # rows in use
        self.cap = capacity
        for name, (dtype, fill, shape) in fields.items():
            setattr(self, name, np.full((capacity, *shape), fill, dtype=dtype))

    def add(self, k: int) -> np.ndarray:
        """Allocate k new rows (filled with defaults) and return their ids."""
        while self.n + k > self.cap:
            self._grow()
        ids = np.arange(self.n, self.n + k)
        self.n += k
        return ids

    def _grow(self):
        new_cap = self.cap * 2
        for name, (dtype, fill, shape) in self._fields.items():
            old = getattr(self, name)
            new = np.full((new_cap, *shape), fill, dtype=dtype)
            new[: self.cap] = old
            setattr(self, name, new)
        self.cap = new_cap


class State:
    def __init__(self, cap_persons: int = 4096, cap_households: int = 4096):
        self.p = Table(PERSON_FIELDS, cap_persons)
        self.hh = Table(HOUSEHOLD_FIELDS, cap_households)

    def alive_ids(self) -> np.ndarray:
        return np.flatnonzero(self.p.alive[: self.p.n])

    def alive_households(self) -> np.ndarray:
        return np.flatnonzero(self.hh.alive[: self.hh.n])
