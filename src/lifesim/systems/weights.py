"""Need weights (MODEL.md A2) and the security satisfaction curve (A4): shared pure formulas.

READS: traits    WRITES: nothing (pure function)
"""
import numpy as np

from ..state import T


def need_weights(cfg, traits: np.ndarray) -> dict:
    """Normalized weights omega_k = w_k / sum(w) for each person (rows of traits)."""
    wc = cfg.weights
    n = traits.shape[0]
    w_h = np.full(n, wc.w_h)
    w_F = np.full(n, wc.w_F)
    w_c = wc.w_c0 * (0.5 + traits[:, T["A"]])
    w_s = np.full(n, wc.w_s)
    W = w_h + w_F + w_c + w_s
    return {"h": w_h / W, "F": w_F / W, "c": w_c / W, "s": w_s / W}


def security_satisfaction(cfg, m_pc, p_food=None):
    """s_s = 1 - (1 - s_floor) exp(-m_pc / m_ref): money per member in days of food at today's
    price (MODEL.md A4, A10)."""
    nc = cfg.needs
    pf = cfg.prices.p_food if p_food is None else p_food
    return 1.0 - (1.0 - nc.s_floor) * np.exp(-m_pc / (nc.N_sec * pf))
