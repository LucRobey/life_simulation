"""Death: Gompertz aging + starvation (MODEL.md A7), then inheritance (A8).

READS: p.birth_day, p.h, p.hh, p.partner, p.mother, p.father, hh.m
WRITES: p.alive, p.death_day, p.partner, p.hh (orphans), hh.m, hh.acc_inherited, hh.alive, ledger(estate_lost), events
"""
import numpy as np

from .. import households as H


def hazard(cfg, age, h):
    """Daily hazard mu (MODEL.md A7). Pure function."""
    mc = cfg.mortality
    mu = mc.a_G * np.exp(mc.b_G * age) / 365.0
    return mu + mc.mu_starve * (h >= cfg.needs.h_starve)


def run(w):
    p, cfg = w.st.p, w.cfg
    ids = w.alive
    age = w.age(ids)
    mu = hazard(cfg, age, p.h[ids])
    dies = w.luck.chance("death", ids) < -np.expm1(-mu)
    dead = ids[dies]
    if dead.size == 0:
        return
    starving = p.h[dead] >= cfg.needs.h_starve
    for d, a, starv in zip(dead, age[dies], starving):
        p.alive[d] = False
        p.death_day[d] = w.day
        if p.partner[d] >= 0:
            p.partner[p.partner[d]] = -1    # survivor is widowed (event log keeps the history)
        w.event("death", d, -1, float(a), "starvation" if starv else "old_age")
    w.today["deaths"] += int(dead.size)
    w.today["deaths_starvation"] += int(starving.sum())

    # inheritance: households that lost their last adult
    for hid in np.unique(p.hh[dead]):
        settle_household(w, hid, dead[p.hh[dead] == hid])


def settle_household(w, hid, dead_here):
    st, p, hh, cfg = w.st, w.st.p, w.st.hh, w.cfg
    mem = H.members(st, hid)
    adult = w.age(mem) >= cfg.life.adult_age
    if adult.any():
        return  # partner / other adult keeps everything
    if mem.size and not (w.age(w.alive_now()) >= cfg.life.adult_age).any():
        return  # no adult left anywhere: the world is collapsing, nothing to settle
    estate = hh.m[hid]
    hh.m[hid] = 0.0
    goods = hh.K[hid]          # possessions: inherited like money, but outside the ledger
    hh.K[hid] = 0.0

    # inheritance tax, redistributed equally to all other living households
    others = st.alive_households()
    others = others[others != hid]
    tax = cfg.family.tau * estate if others.size else 0.0
    if tax > 0:
        hh.m[others] += tax / others.size
        hh.acc_inherited[others] += tax / others.size
    estate -= tax

    # minors in this household go to a foster household
    for child in mem:
        new_hid = foster_household(w, child, hid)
        p.hh[child] = new_hid
        w.event("orphan_moved", child, -1, float(new_hid), "")

    # heirs: living children of the dead adults of this household
    dead_ids = dead_here
    kids = np.flatnonzero(p.alive[: p.n] & (np.isin(p.mother[: p.n], dead_ids) | np.isin(p.father[: p.n], dead_ids)))
    if kids.size:
        for k in kids:
            hh.K[p.hh[k]] += goods / kids.size
    if kids.size and estate > 0:
        share = estate / kids.size
        for k in kids:
            hh.m[p.hh[k]] += share
            hh.acc_inherited[p.hh[k]] += share
            w.event("inherit", k, int(dead_ids[0]), float(share), "")
    elif estate > 0:
        w.ledger.flow("estate_lost", -estate)
        w.event("estate_lost", int(dead_ids[0]), -1, float(estate), "")
    H.dissolve(st, hid)


def foster_household(w, child, old_hid):
    """Oldest living adult sibling's household, else a random household with an adult."""
    st, p, cfg = w.st, w.st.p, w.cfg
    alive = np.flatnonzero(p.alive[: p.n])
    sib = alive[((p.mother[alive] == p.mother[child]) & (p.mother[child] >= 0))
                | ((p.father[alive] == p.father[child]) & (p.father[child] >= 0))]
    sib = sib[(w.age(sib) >= cfg.life.adult_age) & (p.hh[sib] != old_hid)]
    if sib.size:
        return int(p.hh[sib[np.argmin(p.birth_day[sib])]])
    adults = alive[(w.age(alive) >= cfg.life.adult_age) & (p.hh[alive] != old_hid)]
    if adults.size == 0:
        # nobody left to care: the child stays (the world is collapsing)
        return int(old_hid)
    return int(p.hh[w.luck.pick("foster", child, adults)])
