"""Needs that move by themselves each morning (MODEL.md A3).

READS: p.h, hh.K    WRITES: p.h, hh.K
"""
import numpy as np


def run(w):
    p, hh, cfg = w.st.p, w.st.hh, w.cfg
    ids = w.alive
    p.h[ids] = np.minimum(cfg.needs.h_max, p.h[ids] + cfg.needs.r_h)  # hunger rises; > 1 = deficit
    hids = w.st.alive_households()
    hh.K[hids] *= 1.0 - cfg.needs.delta_K                  # possessions wear out
