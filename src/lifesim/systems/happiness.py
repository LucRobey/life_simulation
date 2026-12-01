"""Happiness = weighted geometric mean of satisfactions x joy of work (MODEL.md A4).

READS: p.h, p.F, p.e, p.care, p.traits, p.genome (desire), parents, hh.m, hh.K, hh.a
WRITES: p.H, yearly accumulators
"""
import numpy as np

from .. import genetics
from .. import households as Hh
from ..state import T
from .weights import family_satisfaction, need_weights, security_satisfaction


def satisfactions(cfg, h, F, kappa, a, m_pc, p_food=None):
    """Each need's satisfaction in [0, 1]. kappa = K/n, m_pc = money per member."""
    s_h = np.maximum(0.0, 1.0 - h)    # h > 1 is a deficit: satisfaction already 0
    s_F = 1.0 - F
    s_c = (1.0 + kappa) / (2.0 + kappa + a)
    s_s = security_satisfaction(cfg, m_pc, p_food)
    return s_h, s_F, s_c, s_s


def happiness(cfg, traits, e, s_h, s_F, s_c, s_s, delta=None, adult=None, s_fam=None):
    """H (A4); with delta/adult/s_fam the family need of adults is included (A12)."""
    om = need_weights(cfg, traits, delta, adult)
    eps = cfg.needs.eps
    lnH = (om["h"] * np.log(s_h + eps) + om["F"] * np.log(s_F + eps)
           + om["c"] * np.log(s_c + eps) + om["s"] * np.log(s_s + eps))
    if s_fam is not None:
        lnH = lnH + om["fam"] * np.log(s_fam + eps)
    j = cfg.effort.j0 * traits[:, T["G"]]
    return np.exp(lnH) * (1.0 + j * e)


def run(w):
    p, hh, cfg = w.st.p, w.st.hh, w.cfg
    ids = w.alive
    hid = p.hh[ids]
    n = np.bincount(hid, minlength=hh.n).astype(float)[hid]
    s = satisfactions(cfg, p.h[ids], p.F[ids], hh.K[hid] / n, hh.a[hid], hh.m[hid] / n, w.p_food)
    age = w.age(ids)
    adult = age >= cfg.life.adult_age
    s_fam = family_satisfaction(cfg, Hh.living_children(w.st)[ids])
    p.H[ids] = happiness(cfg, p.traits[ids], p.e[ids], *s, delta=genetics.desire(p.genome[ids]),
                         adult=adult, s_fam=s_fam)

    working = (age >= cfg.life.adult_age) & (age < cfg.life.R)
    p.acc_H[ids] += p.H[ids]
    p.acc_h[ids] += p.h[ids]
    p.acc_days[ids] += 1.0
    p.acc_e[ids] += p.e[ids]
    p.acc_w[ids] += p.wage[ids]
    p.acc_workdays[ids] += working
    p.acc_care[ids] += p.care[ids]
