"""Household spending: food, comfort, savings, solved with the shadow price lambda (MODEL.md A5).

READS: hh.m, hh.K, hh.a, p.h, p.traits (weights, patience), p.hh, w.p_food
WRITES: hh.m, hh.K, hh.lam, p.h, hh.acc_food, hh.acc_comfort, hh.acc_lam, ledger(food, comfort)
"""
import numpy as np

from .. import genetics
from ..state import T
from .weights import need_weights


def _prep(n, K, a, om_h, om_c, om_s, g_d, cfg, p_food=None):
    """Per-household constants of the closed forms (they do not depend on lambda).
    p_food = today's food price (A10); defaults to the base price."""
    nc = cfg.needs
    u, pc = nc.r_h, cfg.prices.p_comfort
    pf = cfg.prices.p_food if p_food is None else p_food
    m_ref = nc.N_sec * pf
    a1 = 1.0 + a
    D = 1.0 / (1.0 - g_d * (1.0 - nc.delta_K))                 # user cost of durables
    F_s = (1.0 - g_d ** nc.T_sec) / (1.0 - g_d)                # security horizon (discounted days)
    return {
        "food": om_h * u / ((1.0 - g_d) * pf),                 # h_target = 1 + eps - food / lambda
        "k1": 1.0 + K / n, "a1": a1, "a1sq": a1 * a1,
        "comf": 4.0 * D * om_c * a1 / pc,                      # k* = (-a1 + sqrt(a1^2 + comf/lambda)) / 2
        "n": n, "keep_scale": n * m_ref, "keep_c": F_s * om_s / m_ref,
        "log_floor": np.log(1.0 - nc.s_floor), "eps": nc.eps, "u": u, "pf": pf,
    }


def _alloc(lam, C, h_mem, hix):
    """Closed-form demands given lambda, from the constants C (MODEL.md A5)."""
    # food: everyone fed down to the same hunger level h_target (hunger is a stock)
    h_target = np.clip(1.0 + C["eps"] - C["food"] / lam, 0.0, 1.0)
    food_units = np.maximum(0.0, h_mem - h_target[hix]) / C["u"]
    food_cost = C["pf"] * np.bincount(hix, weights=food_units, minlength=lam.size)
    # comfort: per-member stock target from the quadratic
    k_star = 0.5 * (-C["a1"] + np.sqrt(C["a1sq"] + C["comf"] / lam))
    comfort_units = C["n"] * np.maximum(0.0, k_star - C["k1"])
    # money kept for security
    keep = C["keep_scale"] * np.maximum(0.0, C["log_floor"] + np.log1p(C["keep_c"] / lam))
    return food_cost, comfort_units, keep, h_target, food_units


def allocations(lam, M, n, K, a, om_h, om_c, om_s, g_d, h_mem, hix, cfg, p_food=None):
    """Closed-form demands given lambda (one value per household). Pure function.

    lam, M, n, K, a, om_*, g_d (daily discount factor): arrays over households.
    h_mem: hunger of members; hix: each member's household position.
    Returns (food_cost, comfort_units, keep, h_target, food_units).
    """
    return _alloc(lam, _prep(n, K, a, om_h, om_c, om_s, g_d, cfg, p_food), h_mem, hix)


def _bisect(lo, hi, iters, M, C, h_mem, hix, pc):
    """Bisection on ln(lambda) inside [lo, hi] (arrays over households)."""
    for _ in range(iters):
        mid = 0.5 * (lo + hi)
        fc, cu, keep, _, _ = _alloc(np.exp(mid), C, h_mem, hix)
        too_much = fc + pc * cu + keep > M
        lo = np.where(too_much, mid, lo)   # spending too much -> money is worth more
        hi = np.where(too_much, hi, mid)
    return lo, hi


def solve(M, n, K, a, om_h, om_c, om_s, g_d, h_mem, hix, cfg, lam_prev=None, p_food=None):
    """Find lambda per household so that spending + kept money = M (bisection on ln lambda).

    Warm start: search first in [lam_prev / e^3, lam_prev * e^3] (iters_warm steps); households
    whose answer lies outside that window are solved again on the full range.
    """
    sc = cfg.solver
    pc = cfg.prices.p_comfort
    lmin, lmax = np.log(sc.lambda_min), np.log(sc.lambda_max)
    C = _prep(n, K, a, om_h, om_c, om_s, g_d, cfg, p_food)
    if lam_prev is None:
        lo, hi = _bisect(np.full(M.size, lmin), np.full(M.size, lmax), sc.iters, M, C, h_mem, hix, pc)
    else:
        c = np.clip(np.log(lam_prev), lmin, lmax)
        lo0, hi0 = np.maximum(c - 3.0, lmin), np.minimum(c + 3.0, lmax)
        lo, hi = _bisect(lo0, hi0, sc.iters_warm, M, C, h_mem, hix, pc)
        edge = ((hi >= hi0 - 1e-9) & (hi0 < lmax)) | ((lo <= lo0 + 1e-9) & (lo0 > lmin))
        if edge.any():
            lo2, hi2 = _bisect(np.full(M.size, lmin), np.full(M.size, lmax), sc.iters, M, C, h_mem, hix, pc)
            lo, hi = np.where(edge, lo2, lo), np.where(edge, hi2, hi)
    lam = np.exp(hi)                        # the feasible side
    fc, cu, keep, h_target, fu = _alloc(lam, C, h_mem, hix)
    # at lambda_max a household with (almost) no money may still overshoot: scale purchases down
    spend = fc + pc * cu
    scale = np.where(spend > M, M / np.maximum(spend, 1e-300), 1.0)
    fc, cu = fc * scale, cu * scale
    fu = fu * scale[hix]
    keep = M - fc - pc * cu                 # leftover rounding goes to savings: exact budget
    return lam, fc, cu, np.maximum(keep, 0.0), fu


def run(w):
    p, hh, cfg = w.st.p, w.st.hh, w.cfg
    ids = w.alive
    hids = w.st.alive_households()
    pos = np.full(hh.n, -1)
    pos[hids] = np.arange(hids.size)
    hix = pos[p.hh[ids]]
    n = np.bincount(hix, minlength=hids.size).astype(float)

    om = need_weights(cfg, p.traits[ids], genetics.desire(p.genome[ids]),
                      w.age(ids) >= cfg.life.adult_age)
    om_h = np.bincount(hix, weights=om["h"], minlength=hids.size) / n
    om_c = np.bincount(hix, weights=om["c"], minlength=hids.size) / n
    om_s = np.bincount(hix, weights=om["s"], minlength=hids.size) / n
    ec = cfg.effort
    gamma = ec.gamma_min + (ec.gamma_max - ec.gamma_min) * p.traits[ids, T["P"]]
    g_d = np.bincount(hix, weights=gamma ** (1.0 / 365.0), minlength=hids.size) / n

    M = hh.m[hids].copy()
    lam, food_cost, comfort_units, keep, food_units = solve(
        M, n, hh.K[hids], hh.a[hids], om_h, om_c, om_s, g_d, p.h[ids], hix, cfg,
        lam_prev=hh.lam[hids], p_food=w.p_food)

    p.h[ids] = np.clip(p.h[ids] - food_units * cfg.needs.r_h, 0.0, cfg.needs.h_max)
    hh.K[hids] += comfort_units
    hh.m[hids] = keep
    hh.lam[hids] = lam
    comfort_cost = comfort_units * cfg.prices.p_comfort
    hh.acc_food[hids] += food_cost
    hh.acc_comfort[hids] += comfort_cost
    hh.acc_lam[hids] += lam
    hh.acc_days[hids] += 1.0
    w.ledger.flow("food", -food_cost.sum())
    w.ledger.flow("comfort", -comfort_cost.sum())
    w.today["mean_lambda"] = float(lam.mean()) if lam.size else 0.0
