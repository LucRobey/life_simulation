"""Pairing: random placeholder for the love module (MODEL.md A8).

Each eligible single seeks with daily probability p_pair/365 and pairs with a uniformly random
eligible single of the other sex.

READS: p.partner, p.sex, p.birth_day, p.hh    WRITES: p.partner, households (merge), events
"""
import numpy as np

from .. import households as H


def run(w):
    p, cfg = w.st.p, w.cfg
    fc = cfg.family
    ids = w.alive
    age = w.age(ids)
    single = ids[(p.partner[ids] < 0) & (age >= cfg.life.adult_age) & (age <= fc.pair_age_max)]
    seekers = single[w.rng.random(single.size) < fc.p_pair / 365.0]
    if seekers.size == 0:
        return
    for a in w.rng.permutation(seekers):
        if p.partner[a] >= 0:
            continue  # already chosen by someone today
        pool = single[(p.sex[single] != p.sex[a]) & (p.partner[single] < 0)]
        if pool.size == 0:
            continue
        b = int(w.rng.choice(pool))
        p.partner[a] = b
        p.partner[b] = a
        if p.hh[a] != p.hh[b]:
            H.merge(w.st, int(p.hh[a]), int(p.hh[b]))
        w.event("pair", a, b, 0.0, "")
