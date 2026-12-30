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
    bad(abs(w.hall.coins - w.hall.balance()) > 1e-6 * max(1.0, w.hall.taxes, abs(w.hall.coins)), "the village hall's books do not balance")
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


def household_balance(hh, hids):
    """What a household's year leaves unexplained (MODEL.md A9.1), and the money it handled:
    m0 + Y + X + B - F - C - T - G - m1, which must be 0, and m0 + Y + X + B."""
    came = hh.m_start[hids] + hh.acc_income[hids] + hh.acc_inherited[hids] + hh.acc_brought[hids]
    went = hh.acc_food[hids] + hh.acc_comfort[hids] + hh.acc_tuition[hids] + hh.acc_given[hids]
    return came - went - hh.m[hids], came


def check_household_year(w):
    """Every living household's year must balance, just before the yearly snapshot (MODEL.md A9.1)."""
    hids = w.st.alive_households()
    gap, came = household_balance(w.st.hh, hids)
    bad = ~(np.abs(gap) <= 1e-7 * np.maximum(1.0, came))
    if bad.any():
        k = int(np.flatnonzero(bad)[0])
        raise InvariantError(f"day {w.day}: the year of household {hids[k]} does not balance by {gap[k]:.6g} coins "
                             f"({int(bad.sum())} households)")
