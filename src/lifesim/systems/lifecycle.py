"""Birthdays that matter: leaving home at 18 (start work with skill S0), retiring at R (MODEL.md A8, A6).

READS: p.birth_day, p.hh    WRITES: p.hh, p.S, new households, events
"""
import numpy as np

from .. import households as H


def run(w):
    p, cfg = w.st.p, w.cfg
    ids = w.alive
    days_old = w.day - p.birth_day[ids]
    leavers = ids[days_old == cfg.life.adult_age * 365]
    if leavers.size:
        old = p.hh[leavers].copy()
        new = H.new_households(w.st, leavers.size, m=0.0, lam=cfg.solver.lambda_init)
        p.hh[leavers] = new
        p.S[leavers] = cfg.skill.S0
        for person, hid, old_hid in zip(leavers, new, old):
            w.event("leave_home", person, -1, float(hid), "")
            if H.members(w.st, old_hid).size == 0:   # left an otherwise empty household
                w.st.hh.m[hid] += w.st.hh.m[old_hid]
                w.st.hh.m[old_hid] = 0.0
                H.dissolve(w.st, old_hid)
    for person in ids[days_old == cfg.life.R * 365]:
        w.event("retire", person, -1, float(cfg.life.R), "")
