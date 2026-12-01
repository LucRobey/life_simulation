"""Births (MODEL.md A8); genes come from genetics.inherit (A2).

READS: p.partner, p.sex, p.birth_day, p.traits, p.hh, hh.m
WRITES: new persons (genome, traits, parents, household), events
"""
import numpy as np

from .. import genetics
from .weights import security_satisfaction


def run(w):
    p, hh, cfg = w.st.p, w.st.hh, w.cfg
    fc = cfg.family
    ids = w.alive
    age = w.age(ids)
    women = ids[(p.sex[ids] == 0) & (p.partner[ids] >= 0)
                & (age >= fc.birth_age_min) & (age <= fc.birth_age_max)]
    if women.size == 0:
        return
    prob = fc.p_b / 365.0
    if fc.zeta != 0:
        hid = p.hh[women]
        n = np.bincount(p.hh[ids], minlength=hh.n).astype(float)[hid]
        s_s = security_satisfaction(cfg, hh.m[hid] / n, w.p_food)
        prob = prob * s_s ** fc.zeta
    mothers = women[w.rng.random(women.size) < prob]
    if mothers.size == 0:
        return
    fathers = p.partner[mothers]
    kids = p.add(mothers.size)
    p.alive[kids] = True
    p.sex[kids] = (w.rng.random(kids.size) < 0.5).astype(np.int8)
    p.birth_day[kids] = w.day
    p.mother[kids] = mothers
    p.father[kids] = fathers
    p.hh[kids] = p.hh[mothers]
    p.genome[kids] = genetics.inherit(w.rng, cfg, p.genome[mothers], p.genome[fathers])
    p.traits[kids] = genetics.traits_of(p.genome[kids])
    for k, mo, fa in zip(kids, mothers, fathers):
        w.event("birth", k, mo, float(fa), "")
    w.today["births"] += int(kids.size)
