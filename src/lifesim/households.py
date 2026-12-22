"""State operations on households (bookkeeping, not rules): create, move members, dissolve."""
import numpy as np


def new_households(st, k, m=0.0, lam=None):
    ids = st.hh.add(k)
    st.hh.alive[ids] = True
    st.hh.m[ids] = m
    if lam is not None:
        st.hh.lam[ids] = lam
    return ids


def members(st, hid):
    p = st.p
    return np.flatnonzero(p.alive[: p.n] & (p.hh[: p.n] == hid))


def dissolve(st, hid):
    """Close an empty or emptied household. Its money must already be zero (moved by caller)."""
    assert abs(st.hh.m[hid]) < 1e-9, "dissolving a household that still holds money"
    st.hh.alive[hid] = False
    st.hh.K[hid] = 0.0


def merge(st, into, other):
    """Move every member, the money and the comfort of household `other` into `into`."""
    p, hh = st.p, st.hh
    mem_into = members(st, into).size
    mem_other = members(st, other)
    p.hh[mem_other] = into
    n_tot = mem_into + mem_other.size
    hh.a[into] = (hh.a[into] * mem_into + hh.a[other] * mem_other.size) / max(n_tot, 1)
    hh.m[into] += hh.m[other]
    hh.acc_brought[into] += hh.m[other]
    hh.K[into] += hh.K[other]
    hh.m[other] = 0.0
    dissolve(st, other)


def living_children(st) -> np.ndarray:
    """Number of living children of every person (array over all person rows)."""
    p = st.p
    ids = st.alive_ids()
    cnt = np.zeros(p.n)
    for parent in (p.mother[ids], p.father[ids]):
        parent = parent[parent >= 0]
        cnt += np.bincount(parent, minlength=p.n)[: p.n]
    return cnt
