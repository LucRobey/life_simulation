"""Needs that move by themselves each morning (MODEL.md A3).

READS: p.h, hh.K    WRITES: p.h, hh.K
"""
import numpy as np


def hunger_rise(cfg, h):
    """Each morning hunger rises: h <- min(h_max, h + r_h); above 1 it is a deficit (A3)."""
    return np.minimum(cfg.needs.h_max, h + cfg.needs.r_h)


def hunger_fed(cfg, h, f):
    """Eating f units of food: h <- clip(h - u f, 0, h_max), u = r_h (A3)."""
    return np.clip(h - f * cfg.needs.r_h, 0.0, cfg.needs.h_max)


def run(w):
    p, hh, cfg = w.st.p, w.st.hh, w.cfg
    ids = w.alive
    p.h[ids] = hunger_rise(cfg, p.h[ids])
    hids = w.st.alive_households()
    hh.K[hids] *= 1.0 - cfg.needs.delta_K                  # possessions wear out
