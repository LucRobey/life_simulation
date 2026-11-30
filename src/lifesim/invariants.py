"""Invariants (MODEL.md A9). A broken invariant is a bug: raise immediately."""
import numpy as np


class InvariantError(AssertionError):
    pass


def check(w):
    st, cfg = w.st, w.cfg
    p, hh = st.p, st.hh
    errs = []
    ids = st.alive_ids()
    hids = st.alive_households()

    def bad(cond, msg):
        if cond:
            errs.append(msg)

    bad((hh.m[hids] < -1e-9).any(), "negative money")
    bad((hh.K[hids] < -1e-9).any(), "negative comfort stock")
    bad(not np.isfinite(hh.m[hids]).all(), "non-finite money")
    hv = p.h[ids]
    bad(((hv < -1e-12) | (hv > cfg.needs.h_max + 1e-12)).any(), "h outside [0, h_max]")
    for name in ("F", "S"):
        v = getattr(p, name)[ids]
        bad(((v < -1e-12) | (v > 1 + 1e-12)).any(), f"{name} outside [0,1]")
    bad(((p.traits[ids] < 0) | (p.traits[ids] > 1)).any(), "trait outside [0,1]")
    # households
    bad((~hh.alive[p.hh[ids]]).any(), "living person in a dissolved household")
    counts = np.bincount(p.hh[ids], minlength=hh.n)
    bad((counts[hids] == 0).any(), "empty living household")
    # couples symmetric and alive
    paired = ids[p.partner[ids] >= 0]
    bad((p.partner[p.partner[paired]] != paired).any(), "asymmetric couple")
    bad((~p.alive[p.partner[paired]]).any(), "partner is dead")
    bad((p.hh[p.partner[paired]] != p.hh[paired]).any(), "partners in different households")
    # dead people take no part
    dead = np.flatnonzero(~p.alive[: p.n])
    bad((p.death_day[dead] < 0).any(), "dead person without death day")
    # parents exist
    kids = ids[p.mother[ids] >= 0]
    bad((p.mother[kids] >= p.n).any() or (p.father[kids] >= p.n).any(), "child with unknown parent")
    if errs:
        raise InvariantError(f"day {w.day}: " + "; ".join(errs))
