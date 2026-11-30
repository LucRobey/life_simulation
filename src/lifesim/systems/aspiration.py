"""Hedonic treadmill: aspiration chases possessions per member (MODEL.md A3).

READS: hh.K, hh.a, p.traits, p.hh    WRITES: hh.a
"""
import numpy as np

from ..state import T


def run(w):
    p, hh, cfg = w.st.p, w.st.hh, w.cfg
    ids = w.alive
    n = np.bincount(p.hh[ids], minlength=hh.n).astype(float)
    sumA = np.bincount(p.hh[ids], weights=p.traits[ids, T["A"]], minlength=hh.n)
    hids = w.st.alive_households()
    meanA = sumA[hids] / n[hids]
    lam_a = cfg.needs.lambda0 * (0.5 + meanA)
    hh.a[hids] += lam_a * (hh.K[hids] / n[hids] - hh.a[hids])
