"""Where the dice come from (MODEL.md A15, D-020).

StreamLuck: one sequence of random numbers feeds everything, in the order it is asked (the default).
PersonalLuck: a draw depends on who it is for, what it is for and the day, never on other people,
so two worlds with the same seed and one rule changed stay comparable.

Both answer the same questions; systems never ask which one they have.
"""
from __future__ import annotations

import numpy as np

from . import genetics

# what a draw is for. Numbers are part of every personal history: never renumber, only add.
DRAWS = {"work": 1, "death": 2, "birth": 3, "sex": 4, "school_pass": 5, "school_enrol": 6,
         "search": 7, "order": 8, "meet": 9, "taste_out": 10, "taste_back": 11, "foster": 12, "genome": 13}

U64 = np.uint64


def _mix(z):
    """SplitMix64: a bijection of 64-bit integers that looks random."""
    with np.errstate(over="ignore"):
        z = np.asarray(z, U64) + U64(0x9E3779B97F4A7C15)
        z = (z ^ (z >> U64(30))) * U64(0xBF58476D1CE4E5B9)
        z = (z ^ (z >> U64(27))) * U64(0x94D049BB133111EB)
        return z ^ (z >> U64(31))


def hash64(*parts):
    """One 64-bit number from several (integers or arrays of them, broadcast together)."""
    z = U64(0)
    for x in parts:
        z = _mix(z ^ np.asarray(x).astype(U64))
    return z


def uniform(z):
    """A 64-bit number as a float in [0, 1)."""
    return (z >> U64(11)).astype(np.float64) * 2.0 ** -53


def normal(z):
    """A standard normal from one 64-bit number (Box-Muller on two hashes of it)."""
    u1, u2 = uniform(hash64(z, 1)), uniform(hash64(z, 2))
    return np.sqrt(-2.0 * np.log(1.0 - u1)) * np.cos(2.0 * np.pi * u2)


class StreamLuck:
    def __init__(self, world):
        self.w = world

    def found(self, ids):
        pass

    def born(self, kids, mothers):
        pass

    def chance(self, what, ids):
        """One uniform number in [0, 1) per person."""
        return self.w.rng.random(ids.size)

    def order(self, ids):
        """The people in a random order."""
        return self.w.rng.permutation(ids)

    def meet(self, i, pool, k):
        """k different people of the pool, met by i."""
        return self.w.rng.choice(pool, size=k, replace=False)

    def pick(self, what, i, pool):
        """One person of the pool, drawn for i."""
        return int(self.w.rng.choice(pool))

    def tastes(self, i, others):
        """The noise of attraction: (of i for each other, of each other for i)."""
        return self.w.rng.normal(size=others.size), self.w.rng.normal(size=others.size)

    def genomes(self, cfg, kids, g_mother, g_father):
        return genetics.inherit(self.w.rng, cfg, g_mother, g_father)


class PersonalLuck:
    def __init__(self, world):
        self.w = world
        self.base = hash64(world.seed, world.cfg.sim.get("dice", 0))
        self.key = np.zeros(0, U64)            # one key per person ever born, in the order of their ids

    def found(self, ids):
        if not np.array_equal(ids, np.arange(ids.size)):
            raise ValueError("founders must be the first people of the world")
        self.key = hash64(0, ids)

    def born(self, kids, mothers):
        """A baby's key: its mother's key and its rank among her children."""
        p = self.w.st.p
        rank = [np.count_nonzero(p.mother[:k] == m) for k, m in zip(kids, mothers)]
        if kids[0] != self.key.size:
            raise ValueError("somebody was born without dice")
        self.key = np.concatenate([self.key, hash64(1, self.key[mothers], rank)])

    def _z(self, what, *parts):
        return hash64(self.base, DRAWS[what], self.w.day, *parts)

    def chance(self, what, ids):
        return uniform(self._z(what, self.key[ids]))

    def order(self, ids):
        return ids[np.argsort(self._z("order", self.key[ids]), kind="stable")]

    def meet(self, i, pool, k):
        return pool[np.argsort(self._z("meet", self.key[i], self.key[pool]), kind="stable")[:k]]

    def pick(self, what, i, pool):
        return int(pool[np.argmin(self._z(what, self.key[i], self.key[pool]))])

    def tastes(self, i, others):
        return (normal(self._z("taste_out", self.key[i], self.key[others])),
                normal(self._z("taste_back", self.key[i], self.key[others])))

    def genomes(self, cfg, kids, g_mother, g_father):
        rngs = [np.random.default_rng(int(hash64(self.base, DRAWS["genome"], k))) for k in self.key[kids]]
        return np.vstack([genetics.inherit(r, cfg, g_mother[n:n + 1], g_father[n:n + 1])
                          for n, r in enumerate(rngs)])


KINDS = {"stream": StreamLuck, "personal": PersonalLuck}


def make(world):
    sim = world.cfg.sim
    kind = sim.get("luck", "stream")
    if kind not in KINDS:
        raise ValueError(f"sim.luck must be one of {', '.join(KINDS)}, not '{kind}'")
    if sim.get("dice", 0) and kind != "personal":
        raise ValueError("sim.dice needs sim.luck = personal: with one sequence, change the seed")
    return KINDS[kind](world)
