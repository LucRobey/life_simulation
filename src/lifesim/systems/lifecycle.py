"""Birthdays that matter: leaving home at 18 (start work with skill S0), retiring at R (MODEL.md A8, A6).

Gift (A13, altruism.enabled): the leaver receives alpha_bar(parents' household) x (money / n) and
x (possessions K / n).

READS: p.birth_day, p.hh, p.genome, hh.m, hh.K    WRITES: p.hh, p.S, hh.m, hh.K (gift), hh.acc_given, hh.acc_brought, new households, events
"""
import numpy as np

from .. import genetics
from .. import households as H


def leaving_gift(a_bar, m, K, n):
    """The gift to a child leaving home (A13): (alpha_bar m / n, alpha_bar K / n), money and goods."""
    return a_bar * m / n, a_bar * K / n


def run(w):
    p, cfg = w.st.p, w.cfg
    ids = w.alive
    days_old = w.day - p.birth_day[ids]
    # leave home on the 18th birthday, or later when studies end (A14)
    leavers = ids[p.home[ids] & (days_old >= cfg.life.adult_age * 365) & (p.school[ids] == 0)]
    if leavers.size:
        old = p.hh[leavers].copy()
        new = H.new_households(w.st, leavers.size, m=0.0, lam=cfg.solver.lambda_init)
        gifts = np.zeros(leavers.size)
        goods = np.zeros(leavers.size)
        if cfg.altruism.enabled:
            for i, old_hid in enumerate(old):
                mem = H.members(w.st, old_hid)
                adults = mem[w.age(mem) >= cfg.life.adult_age]
                adults = adults[adults != leavers[i]]
                if adults.size and mem.size:
                    a_bar = genetics.altruism(p.genome[adults]).mean()
                    gifts[i], goods[i] = leaving_gift(a_bar, w.st.hh.m[old_hid], w.st.hh.K[old_hid], mem.size)
                    w.st.hh.m[old_hid] -= gifts[i]
                    w.st.hh.acc_given[old_hid] += gifts[i]
                    w.st.hh.K[old_hid] -= goods[i]
        w.st.hh.m[new] += gifts
        w.st.hh.acc_brought[new] += gifts
        w.st.hh.K[new] += goods
        p.hh[leavers] = new
        p.S[leavers] = cfg.skill.S0 + cfg.education.s_E * p.edu[leavers]   # head start (A14)
        p.home[leavers] = False
        for person, hid, old_hid, g, k in zip(leavers, new, old, gifts, goods):
            w.event("leave_home", person, -1, float(hid), "")
            if g > 0 or k > 0:
                w.event("gift", person, -1, float(g), f"goods={k:.1f}")
            if H.members(w.st, old_hid).size == 0:   # left an otherwise empty household
                w.st.hh.m[hid] += w.st.hh.m[old_hid]
                w.st.hh.acc_brought[hid] += w.st.hh.m[old_hid]
                w.st.hh.m[old_hid] = 0.0
                H.dissolve(w.st, old_hid)
    for person in ids[days_old == cfg.life.R * 365]:
        w.event("retire", person, -1, float(cfg.life.R), "")
