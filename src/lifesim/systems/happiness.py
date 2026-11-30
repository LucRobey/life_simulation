"""Happiness = weighted geometric mean of satisfactions x joy of work (MODEL.md A4).

READS: p.h, p.F, p.e, p.traits, hh.m, hh.K, hh.a    WRITES: p.H, yearly accumulators
"""
import numpy as np

from ..state import T
from .weights import need_weights, security_satisfaction


def satisfactions(cfg, h, F, kappa, a, m_pc, p_food=None):
    """Each need's satisfaction in [0, 1]. kappa = K/n, m_pc = money per member."""
    s_h = np.maximum(0.0, 1.0 - h)    # h > 1 is a deficit: satisfaction already 0
    s_F = 1.0 - F
    s_c = (1.0 + kappa) / (2.0 + kappa + a)
    s_s = security_satisfaction(cfg, m_pc, p_food)
    return s_h, s_F, s_c, s_s


def happiness(cfg, traits, e, s_h, s_F, s_c, s_s):
    om = need_weights(cfg, traits)
    eps = cfg.needs.eps
    lnH = (om["h"] * np.log(s_h + eps) + om["F"] * np.log(s_F + eps)
           + om["c"] * np.log(s_c + eps) + om["s"] * np.log(s_s + eps))
    j = cfg.effort.j0 * traits[:, T["G"]]
    return np.exp(lnH) * (1.0 + j * e)


def run(w):
    p, hh, cfg = w.st.p, w.st.hh, w.cfg
    ids = w.alive
    hid = p.hh[ids]
    n = np.bincount(hid, minlength=hh.n).astype(float)[hid]
    s = satisfactions(cfg, p.h[ids], p.F[ids], hh.K[hid] / n, hh.a[hid], hh.m[hid] / n, w.p_food)
    p.H[ids] = happiness(cfg, p.traits[ids], p.e[ids], *s)

    age = w.age(ids)
    working = (age >= cfg.life.adult_age) & (age < cfg.life.R)
    p.acc_H[ids] += p.H[ids]
    p.acc_h[ids] += p.h[ids]
    p.acc_days[ids] += 1.0
    p.acc_e[ids] += p.e[ids]
    p.acc_w[ids] += p.wage[ids]
    p.acc_workdays[ids] += working
