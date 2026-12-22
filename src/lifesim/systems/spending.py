"""Household spending: food, comfort, savings, solved with the shadow price lambda (MODEL.md A5).

READS: hh.m, hh.K, hh.a, p.h, p.traits (weights, patience), p.hh, w.p_food
WRITES: hh.m, hh.K, hh.lam, p.h, hh.acc_food, hh.acc_food_minors, hh.acc_comfort, hh.acc_lam, ledger(food, comfort)
"""
import numpy as np

from .. import genetics
from .. import households as Hh
from ..state import T
from .needs import hunger_fed
from .weights import need_weights


def _prep(n, K, a, om_h, om_c, om_s, g_d, cfg, p_food=None, n_w=None, bequest=None):
    """Per-household constants of the closed forms (they do not depend on lambda).
    p_food = today's food price (A10); defaults to the base price.
    n_w = weighted head count sum(m_i) (A13; default n); bequest = alpha_bar * pi (A13; default 0)."""
    nc = cfg.needs
    u, pc = nc.r_h, cfg.prices.p_comfort
    pf = cfg.prices.p_food if p_food is None else p_food
    m_ref = nc.N_sec * pf
    a1 = 1.0 + a
    D = 1.0 / (1.0 - g_d * (1.0 - nc.delta_K))                 # user cost of durables
    F_s = (1.0 - g_d ** nc.T_sec) / (1.0 - g_d)                # security horizon (discounted days)
    share = 1.0 if n_w is None else n_w / n                    # weighted head count / n (A13)
    om_c, om_s = om_c * share, om_s * share
    if bequest is not None:                                    # a kept coin may go to the heirs (A13)
        om_s = om_s / np.maximum(1.0 - bequest, 1e-6)
    return {
        "food": om_h * u / ((1.0 - g_d) * pf),                 # h_target = 1 + eps - food / lambda
        "k1": 1.0 + K / n, "a1": a1, "a1sq": a1 * a1,
        "comf": 4.0 * D * om_c * a1 / pc,                      # k* = (-a1 + sqrt(a1^2 + comf/lambda)) / 2
        "n": n, "keep_scale": n * m_ref, "keep_c": F_s * om_s / m_ref,
        "log_floor": np.log(1.0 - nc.s_floor), "eps": nc.eps, "u": u, "pf": pf,
    }


def _alloc(lam, C, h_mem, hix, m_mem=None):
    """Closed-form demands given lambda, from the constants C (MODEL.md A5).
    m_mem = weight of each member in the household objective (A13; default 1)."""
    # food: each member fed down to h_target_i (hunger is a stock); weight m_i scales their claim
    if m_mem is None:
        h_target = np.clip(1.0 + C["eps"] - C["food"] / lam, 0.0, 1.0)
        food_units = np.maximum(0.0, h_mem - h_target[hix]) / C["u"]
    else:
        h_target = np.clip(1.0 + C["eps"] - m_mem * C["food"][hix] / lam[hix], 0.0, 1.0)
        food_units = np.maximum(0.0, h_mem - h_target) / C["u"]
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


def _bisect(lo, hi, iters, M, C, h_mem, hix, pc, m_mem=None):
    """Bisection on ln(lambda) inside [lo, hi] (arrays over households)."""
    for _ in range(iters):
        mid = 0.5 * (lo + hi)
        fc, cu, keep, _, _ = _alloc(np.exp(mid), C, h_mem, hix, m_mem)
        too_much = fc + pc * cu + keep > M
        lo = np.where(too_much, mid, lo)   # spending too much -> money is worth more
        hi = np.where(too_much, hi, mid)
    return lo, hi


def solve(M, n, K, a, om_h, om_c, om_s, g_d, h_mem, hix, cfg, lam_prev=None, p_food=None,
          m_mem=None, bequest=None):
    """Find lambda per household so that spending + kept money = M (bisection on ln lambda).

    Warm start: search first in [lam_prev / e^3, lam_prev * e^3] (iters_warm steps); households
    whose answer lies outside that window are solved again on the full range.
    """
    sc = cfg.solver
    pc = cfg.prices.p_comfort
    lmin, lmax = np.log(sc.lambda_min), np.log(sc.lambda_max)
    n_w = None if m_mem is None else np.bincount(hix, weights=m_mem, minlength=M.size)
    C = _prep(n, K, a, om_h, om_c, om_s, g_d, cfg, p_food, n_w, bequest)
    if lam_prev is None:
        lo, hi = _bisect(np.full(M.size, lmin), np.full(M.size, lmax), sc.iters, M, C, h_mem, hix, pc, m_mem)
    else:
        c = np.clip(np.log(lam_prev), lmin, lmax)
        lo0, hi0 = np.maximum(c - 3.0, lmin), np.minimum(c + 3.0, lmax)
        lo, hi = _bisect(lo0, hi0, sc.iters_warm, M, C, h_mem, hix, pc, m_mem)
        edge = ((hi >= hi0 - 1e-9) & (hi0 < lmax)) | ((lo <= lo0 + 1e-9) & (lo0 > lmin))
        if edge.any():
            lo2, hi2 = _bisect(np.full(M.size, lmin), np.full(M.size, lmax), sc.iters, M, C, h_mem, hix, pc, m_mem)
            lo, hi = np.where(edge, lo2, lo), np.where(edge, hi2, hi)
    lam = np.exp(hi)                        # the feasible side
    fc, cu, keep, h_target, fu = _alloc(lam, C, h_mem, hix, m_mem)
    # at lambda_max a household with (almost) no money may still overshoot: scale purchases down
    spend = fc + pc * cu
    scale = np.where(spend > M, M / np.maximum(spend, 1e-300), 1.0)
    fc, cu = fc * scale, cu * scale
    fu = fu * scale[hix]
    keep = M - fc - pc * cu                 # leftover rounding goes to savings: exact budget
    return lam, fc, cu, np.maximum(keep, 0.0), fu


def death_within_year(cfg, age):
    """Gompertz probability of dying within the next year at this age (A7)."""
    mc = cfg.mortality
    return 1.0 - np.exp(-(mc.a_G / mc.b_G) * np.exp(mc.b_G * age) * (np.exp(mc.b_G) - 1.0))


def altruism_terms(w, ids, hids, hix, n):
    """Member weights m_i (1 adults, mean adult alpha for minors) and bequest = alpha_bar * pi (A13)."""
    p, cfg = w.st.p, w.cfg
    age = w.age(ids)
    adult = age >= cfg.life.adult_age
    alpha = genetics.altruism(p.genome[ids])
    n_ad = np.bincount(hix, weights=adult.astype(float), minlength=hids.size)
    a_bar = np.bincount(hix, weights=alpha * adult, minlength=hids.size) / np.maximum(n_ad, 1.0)
    m_mem = np.where(adult, 1.0, a_bar[hix])
    # pi = probability that all adults die within the year (estate passes); only if children exist
    log_q = np.bincount(hix, weights=np.where(adult, np.log(death_within_year(cfg, age) + 1e-300), 0.0),
                        minlength=hids.size)
    kids = Hh.living_children(w.st)[ids]
    has_kids = np.bincount(hix, weights=(adult & (kids > 0)).astype(float), minlength=hids.size) > 0
    pi = np.where(has_kids & (n_ad > 0), np.exp(log_q), 0.0)
    return m_mem, a_bar * pi


def household_terms(cfg, traits, genome, adult, hix, n):
    """Each household's need weights and patience: the means over its members of omega_h, omega_c,
    omega_s (A4 weights) and of the daily discount factor gamma_d = gamma^(1/365) (A5).
    traits, genome, adult: members; hix: each member's household position; n: members per household."""
    om = need_weights(cfg, traits, genetics.desire(genome), adult)
    size = np.asarray(n).size
    om_h = np.bincount(hix, weights=om["h"], minlength=size) / n
    om_c = np.bincount(hix, weights=om["c"], minlength=size) / n
    om_s = np.bincount(hix, weights=om["s"], minlength=size) / n
    ec = cfg.effort
    gamma = ec.gamma_min + (ec.gamma_max - ec.gamma_min) * traits[:, T["P"]]
    g_d = np.bincount(hix, weights=gamma ** (1.0 / 365.0), minlength=size) / n
    return om_h, om_c, om_s, g_d


def one_household(cfg, M, members, K, a, p_food=None, m_mem=None, bequest=None):
    """One household's day of spending (A5): household_terms then solve, on arrays of length 1.
    members = {"traits": (k, 7), "genome": (k, G), "adult": (k,), "h": (k,) hunger before eating};
    m_mem, bequest: the altruism terms (A13), optional. Returns {lam, food, comfort, keep,
    food_units (per member), h (hunger after eating)}: food and comfort in coins, keep = money kept."""
    tr = np.asarray(members["traits"], float)
    k = tr.shape[0]
    hix = np.zeros(k, dtype=np.int64)
    n = np.array([float(k)])
    om_h, om_c, om_s, g_d = household_terms(cfg, tr, np.asarray(members["genome"], float),
                                            np.asarray(members["adult"], bool), hix, n)
    h = np.asarray(members["h"], float)
    lam, fc, cu, keep, fu = solve(np.array([float(M)]), n, np.array([float(K)]), np.array([float(a)]),
                                  om_h, om_c, om_s, g_d, h, hix, cfg, p_food=p_food,
                                  m_mem=None if m_mem is None else np.asarray(m_mem, float),
                                  bequest=None if bequest is None else np.array([float(bequest)]))
    return {"lam": float(lam[0]), "food": float(fc[0]), "comfort": float(cu[0] * cfg.prices.p_comfort),
            "keep": float(keep[0]), "food_units": fu, "h": hunger_fed(cfg, h, fu)}


def run(w):
    p, hh, cfg = w.st.p, w.st.hh, w.cfg
    ids = w.alive
    hids = w.st.alive_households()
    pos = np.full(hh.n, -1)
    pos[hids] = np.arange(hids.size)
    hix = pos[p.hh[ids]]
    n = np.bincount(hix, minlength=hids.size).astype(float)

    adult = w.age(ids) >= cfg.life.adult_age
    om_h, om_c, om_s, g_d = household_terms(cfg, p.traits[ids], p.genome[ids], adult, hix, n)

    M = hh.m[hids].copy()
    m_mem, bequest = None, None
    if cfg.altruism.enabled:
        m_mem, bequest = altruism_terms(w, ids, hids, hix, n)
    lam, food_cost, comfort_units, keep, food_units = solve(
        M, n, hh.K[hids], hh.a[hids], om_h, om_c, om_s, g_d, p.h[ids], hix, cfg,
        lam_prev=hh.lam[hids], p_food=w.p_food, m_mem=m_mem, bequest=bequest)

    p.h[ids] = hunger_fed(cfg, p.h[ids], food_units)
    hh.K[hids] += comfort_units
    hh.m[hids] = keep
    hh.lam[hids] = lam
    comfort_cost = comfort_units * cfg.prices.p_comfort
    hh.acc_food[hids] += food_cost
    hh.acc_food_minors[hids] += w.p_food * np.bincount(hix, weights=food_units * ~adult, minlength=hids.size)
    hh.acc_comfort[hids] += comfort_cost
    hh.acc_lam[hids] += lam
    hh.acc_days[hids] += 1.0
    w.ledger.flow("food", -food_cost.sum())
    w.ledger.flow("comfort", -comfort_cost.sum())
    w.today["mean_lambda"] = float(lam.mean()) if lam.size else 0.0
