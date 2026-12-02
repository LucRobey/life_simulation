"""Child care: load per household and its split between the adults (MODEL.md A12).

Every child under a_care needs c0 units of effort per day. A single adult carries the whole load;
a couple tries the shares {0, 0.1, ..., 1} for one partner and keeps the split that maximizes the
sum of both partners' best utilities (effort utility for workers, rest utility for the retired);
more than two adults share equally.

READS: p.birth_day, p.hh, p.traits, p.genome, p.S, hh.lam    WRITES: p.care
"""
import numpy as np

from .. import genetics
from .labor import best_utility


def split_for_couples(cfg, C, lam, S, traits, age, delta, edu=None):
    """Best care split for couples. All arrays have two rows per couple stacked: first partners
    then second partners (length 2n). Returns (t_first, t_second)."""
    n = C.size
    shares = np.linspace(0.0, 1.0, 11)
    t1 = C[:, None] * shares[None, :]
    t2 = C[:, None] - t1
    t = np.concatenate([t1, t2])
    working = age < cfg.life.R
    U = best_utility(cfg, lam, S, traits, age, delta, t, working, edu)
    best = (U[:n] + U[n:]).argmax(axis=1)
    rows = np.arange(n)
    return t1[rows, best], t2[rows, best]


def run(w):
    p, hh, cfg = w.st.p, w.st.hh, w.cfg
    cc = cfg.care
    ids = w.alive
    age = w.age(ids)
    p.care[ids] = 0.0
    kids = ids[age < cc.a_care]
    if kids.size == 0:
        return
    load = cc.c0 * np.bincount(p.hh[kids], minlength=hh.n)
    adult_mask = age >= cfg.life.adult_age
    adults = ids[adult_mask]
    a_hh = p.hh[adults]
    adults = adults[load[a_hh] > 0]
    if adults.size == 0:
        return
    a_hh = p.hh[adults]
    n_ad = np.bincount(a_hh, minlength=hh.n)
    # one adult carries everything; three or more share equally
    solo = n_ad[a_hh] != 2
    p.care[adults[solo]] = load[a_hh[solo]] / n_ad[a_hh[solo]]
    two = adults[~solo]
    if two.size == 0:
        return
    two = two[np.argsort(p.hh[two], kind="stable")]
    first, second = two[0::2], two[1::2]               # the two adults of each household
    both = np.concatenate([first, second])
    t_first, t_second = split_for_couples(
        cfg, load[p.hh[first]], hh.lam[p.hh[both]], p.S[both], p.traits[both], w.age(both),
        genetics.desire(p.genome[both]), p.edu[both])
    p.care[first] = t_first
    p.care[second] = t_second
