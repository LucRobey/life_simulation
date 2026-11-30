"""Household solver (MODEL.md A5): budget, equal marginal utility per coin (KKT), Engel's law.

The money-keeping rule tested here is the one in the code (spending.allocations), which uses the
security curve with a floor (weights.security_satisfaction) and a finite horizon T_sec:
    s_s(m') = 1 - c exp(-x),  c = 1 - s_floor,  x = m' / (n m_ref)
    d/dm' [n w_s ln s_s] = w_s c / (m_ref (e^x - c))
    value of a kept coin = F_s * that,  F_s = (1 - g^T_sec) / (1 - g)  (discounted days)
Setting F_s * MU = lambda gives the code's keep = n m_ref ln(c (1 + F_s w_s / (m_ref lambda))).

Food is a stock too (hunger carries over), so a food unit eaten today is worth its one-day
marginal utility divided by (1 - g_d) (Euler equation):
    value per coin = w_h u / (p_food (1 - h + eps) (1 - g_d)).
With 1 - g_d ~ 1e-4 households ration food only when they are broke.
"""
import numpy as np
import pytest

from conftest import make_cfg
from lifesim.systems import spending
from lifesim.systems.weights import need_weights


def random_households(rng, cfg, H=400, M=None, h_range=(0.0, 1.0)):
    sizes = rng.integers(1, 5, H)
    hix = np.repeat(np.arange(H), sizes)
    n = sizes.astype(float)
    traits = rng.beta(2, 2, size=(hix.size, 7))
    om = need_weights(cfg, traits)
    om_h = np.bincount(hix, om["h"], H) / n
    om_c = np.bincount(hix, om["c"], H) / n
    om_s = np.bincount(hix, om["s"], H) / n
    ec = cfg.effort
    gamma = ec.gamma_min + (ec.gamma_max - ec.gamma_min) * traits[:, 4]
    g_d = np.bincount(hix, gamma ** (1 / 365), H) / n
    h_mem = rng.uniform(*h_range, hix.size)
    K = rng.uniform(0, 20, H) * n
    a = rng.uniform(0, 20, H)
    if M is None:
        M = np.exp(rng.uniform(np.log(0.01), np.log(2000.0), H))
    return dict(M=M, n=n, K=K, a=a, om_h=om_h, om_c=om_c, om_s=om_s, g_d=g_d, h_mem=h_mem, hix=hix)


def run_solve(hh, cfg, lam_prev=None):
    return spending.solve(hh["M"], hh["n"], hh["K"], hh["a"], hh["om_h"], hh["om_c"], hh["om_s"],
                          hh["g_d"], hh["h_mem"], hh["hix"], cfg, lam_prev=lam_prev)


@pytest.mark.parametrize("warm", [False, True])
def test_budget_exact(warm):
    cfg = make_cfg()
    rng = np.random.default_rng(1)
    hh = random_households(rng, cfg)
    lam_prev = np.exp(rng.uniform(np.log(1e-4), np.log(10), hh["M"].size)) if warm else None
    lam, fc, cu, keep, fu = run_solve(hh, cfg, lam_prev)
    total = fc + cfg.prices.p_comfort * cu + keep
    np.testing.assert_allclose(total, hh["M"], rtol=1e-12, atol=1e-12)
    assert (fc >= 0).all() and (cu >= 0).all() and (keep >= 0).all() and (fu >= 0).all()
    # food cost is the sum of member food units times the price
    np.testing.assert_allclose(fc, cfg.prices.p_food * np.bincount(hh["hix"], fu, lam.size), rtol=1e-12)
    # nobody is fed below hunger 0
    assert (hh["h_mem"] - fu * cfg.needs.r_h >= -1e-12).all()


def marginal_utilities(hh, cfg, lam, fc, cu, keep, fu):
    """Marginal utility per coin of food (per eating member), comfort, kept money."""
    nc, pr = cfg.needs, cfg.prices
    u, eps, pf, pc = nc.r_h, nc.eps, pr.p_food, pr.p_comfort
    n, g = hh["n"], hh["g_d"]
    # food: at the eater's post-meal hunger
    h_after = hh["h_mem"] - fu * u
    mu_food = hh["om_h"][hh["hix"]] * u / (pf * (1.0 - h_after + eps) * (1.0 - g[hh["hix"]]))
    # comfort: after the purchase
    kp = 1.0 + (hh["K"] + cu) / n
    ap = 1.0 + hh["a"]
    D = 1.0 / (1.0 - g * (1.0 - nc.delta_K))
    mu_comf = D * hh["om_c"] * ap / (kp * (kp + ap)) / pc
    # money kept
    m_ref = nc.N_sec * pf
    c = 1.0 - nc.s_floor
    x = keep / (n * m_ref)
    F_s = (1.0 - g ** nc.T_sec) / (1.0 - g)
    mu_money = F_s * hh["om_s"] * c / (m_ref * (np.exp(x) - c))
    return mu_food, mu_comf, mu_money


def test_equal_marginal_utility_per_coin():
    """Comfort and kept money: random households of all wealth levels."""
    cfg = make_cfg()
    rng = np.random.default_rng(2)
    hh = random_households(rng, cfg, H=2000)
    lam, fc, cu, keep, fu = run_solve(hh, cfg)
    mu_food, mu_comf, mu_money = marginal_utilities(hh, cfg, lam, fc, cu, keep, fu)
    interior = lam < 0.99 * cfg.solver.lambda_max
    lam_m = lam[hh["hix"]]
    h_after = hh["h_mem"] - fu * cfg.needs.r_h
    sated = (fu > 1e-9) & (h_after <= 1e-9) & interior[hh["hix"]]   # corner: food saturates at h = 0
    assert sated.sum() > 100
    # one more coin of food would be worth more than lambda, but cannot be eaten
    assert (mu_food[sated] >= lam_m[sated] * (1 - 1e-4)).all()
    buy_c = (cu > 1e-9) & interior
    assert buy_c.sum() > 50
    np.testing.assert_allclose(mu_comf[buy_c], lam[buy_c], rtol=1e-4)
    keeps = (keep > 1e-6) & interior
    assert keeps.sum() > 50
    np.testing.assert_allclose(mu_money[keeps], lam[keeps], rtol=1e-4)
    assert (buy_c & keeps).sum() > 20

    # corner conditions: an unused option is worth at most lambda per coin
    no_c = (cu <= 0) & interior
    assert (mu_comf[no_c] <= lam[no_c] * (1 + 1e-4)).all()
    no_keep = (keep <= 1e-12) & interior
    assert (mu_money[no_keep] <= lam[no_keep] * (1 + 1e-4)).all()
    non_eat = (fu <= 0) & interior[hh["hix"]]
    assert (mu_food[non_eat] <= lam_m[non_eat] * (1 + 1e-4)).all()


def test_equal_marginal_utility_when_rationing_food():
    """Broke, hungry households: fed down to a common h_target in (0, 1) where the value of a
    food coin equals lambda; comfort and savings are then worth less than lambda (not bought)."""
    cfg = make_cfg()
    rng = np.random.default_rng(12)
    H = 2000
    hh = random_households(rng, cfg, H=H, M=np.exp(rng.uniform(np.log(0.01), np.log(1.0), H)),
                           h_range=(0.5, 1.0))
    lam, fc, cu, keep, fu = run_solve(hh, cfg)
    mu_food, mu_comf, mu_money = marginal_utilities(hh, cfg, lam, fc, cu, keep, fu)
    interior = lam < 0.99 * cfg.solver.lambda_max
    lam_m = lam[hh["hix"]]
    h_after = hh["h_mem"] - fu * cfg.needs.r_h
    eaters = (fu > 1e-9) & (h_after > 1e-9) & interior[hh["hix"]]
    assert eaters.sum() > 200
    np.testing.assert_allclose(mu_food[eaters], lam_m[eaters], rtol=1e-4)
    rationing = interior & (np.bincount(hh["hix"], eaters, H) > 0)
    np.testing.assert_allclose(fc[rationing], hh["M"][rationing], rtol=1e-6)   # all on food
    assert (mu_comf[rationing] <= lam[rationing]).all()
    assert (mu_money[rationing] <= lam[rationing]).all()
    non_eat = (fu <= 0) & interior[hh["hix"]]
    assert (mu_food[non_eat] <= lam_m[non_eat] * (1 + 1e-4)).all()
    # at lambda_max the purchases are scaled to the budget: still all money goes to food
    broke = ~interior
    np.testing.assert_allclose(fc[broke] + cu[broke] + keep[broke], hh["M"][broke], rtol=1e-12)


def _money_grid(base, Ms):
    G, m = Ms.size, base["hix"].size
    return dict(M=Ms, n=np.repeat(base["n"], G), K=np.repeat(base["K"], G), a=np.repeat(base["a"], G),
                om_h=np.repeat(base["om_h"], G), om_c=np.repeat(base["om_c"], G),
                om_s=np.repeat(base["om_s"], G), g_d=np.repeat(base["g_d"], G),
                h_mem=np.tile(base["h_mem"], G), hix=np.repeat(np.arange(G), m))


MONEY = np.exp(np.linspace(np.log(0.05), np.log(5000.0), 120))


def test_richer_lower_lambda_and_hunger_target():
    """Same household, more money: lower lambda, lower/equal hunger target, more food bought."""
    cfg = make_cfg()
    rng = np.random.default_rng(3)
    for _ in range(30):
        hh = _money_grid(random_households(rng, cfg, H=1, M=np.array([1.0])), MONEY)
        lam, fc, cu, keep, fu = run_solve(hh, cfg)
        _, _, _, h_target, _ = spending.allocations(
            lam, hh["M"], hh["n"], hh["K"], hh["a"], hh["om_h"], hh["om_c"], hh["om_s"],
            hh["g_d"], hh["h_mem"], hh["hix"], cfg)
        assert (np.diff(lam) <= 1e-12 * lam[:-1]).all(), "lambda must fall with money"
        assert (np.diff(lam) < 0).sum() > MONEY.size // 2
        assert (np.diff(h_target) <= 1e-12).all(), "hunger target must fall with money"
        assert (np.diff(fc) >= -1e-8 * (1 + MONEY[1:])).all(), "food is a normal good (spending rises with money)"
        assert (np.diff(cu) >= -1e-8 * (1 + MONEY[1:])).all(), "comfort is a normal good"
        assert (np.diff(keep) >= -1e-8 * (1 + MONEY[1:])).all(), "savings rise with money"
        # the rich end: everyone fully fed, food share tiny
        assert h_target[-1] == 0.0
        assert fc[-1] / MONEY[-1] < 0.01


def test_engel_law_once_fully_fed():
    """Engel's law in the form that does hold: once everyone is fully fed (h_target = 0), food
    spending is fixed at sum(h_i)/u * p_food and its share of M falls like 1/M."""
    cfg = make_cfg()
    rng = np.random.default_rng(7)
    for _ in range(20):
        hh = _money_grid(random_households(rng, cfg, H=1, M=np.array([1.0])), MONEY)
        lam, fc, cu, keep, fu = run_solve(hh, cfg)
        _, _, _, h_target, _ = spending.allocations(
            lam, hh["M"], hh["n"], hh["K"], hh["a"], hh["om_h"], hh["om_c"], hh["om_s"],
            hh["g_d"], hh["h_mem"], hh["hix"], cfg)
        fed = h_target == 0.0
        assert fed[-1]
        full_cost = cfg.prices.p_food * hh["h_mem"][hh["hix"] == 0].sum() / cfg.needs.r_h
        np.testing.assert_allclose(fc[fed], full_cost, rtol=1e-9)
        assert (np.diff((fc / MONEY)[fed]) < 0).all()


def test_engel_law_food_share_falls_with_money():
    """Regression (found 2026-11-30): with food valued for one day only, hungry households
    bought comfort first and the food share rose with money. Now food comes first and the
    food share falls monotonically with M (Engel's law at the household level)."""
    cfg = make_cfg()
    rng = np.random.default_rng(3)
    for _ in range(20):
        hh = _money_grid(random_households(rng, cfg, H=1, M=np.array([1.0]), h_range=(0.6, 1.0)), MONEY)
        lam, fc, cu, keep, fu = run_solve(hh, cfg)
        share = fc / MONEY
        assert (np.diff(share) <= 1e-9).all(), "food share must fall with money (Engel)"


def test_starving_person_eats_before_buying_furniture():
    """Regression (found 2026-11-30): a starving single adult with 3 or 10 coins bought comfort
    and stayed above h_starve. Now all the money goes to food first."""
    cfg = make_cfg()
    om = need_weights(cfg, np.full((1, 7), 0.5))
    for M in (3.0, 10.0):
        hh = dict(M=np.array([M]), n=np.array([1.0]), K=np.array([0.0]), a=np.array([0.0]),
                  om_h=om["h"], om_c=om["c"], om_s=om["s"], g_d=np.array([0.95 ** (1 / 365)]),
                  h_mem=np.array([1.0]), hix=np.array([0]))
        lam, fc, cu, keep, fu = run_solve(hh, cfg)
        h_after = 1.0 - fu[0] * cfg.needs.r_h
        assert h_after < cfg.needs.h_starve - 0.25, f"M={M}: still at h={h_after:.2f}, bought {cu[0]:.2f} comfort"
        if M <= 1.0 / cfg.needs.r_h * cfg.prices.p_food:
            assert cu[0] == 0.0                    # not a single coin on comfort before food
        np.testing.assert_allclose(fc[0], min(M, 1.0 / cfg.needs.r_h * cfg.prices.p_food))


def test_zero_money():
    cfg = make_cfg()
    rng = np.random.default_rng(4)
    hh = random_households(rng, cfg, H=200, M=np.zeros(200))
    hh["h_mem"][:] = 1.0  # starving and penniless
    for lam_prev in (None, np.full(200, 0.1)):
        lam, fc, cu, keep, fu = run_solve(hh, cfg, lam_prev)
        assert (fc == 0).all() and (cu == 0).all() and (fu == 0).all()
        assert (keep == 0).all()
        assert np.isfinite(lam).all() and (lam > 0).all()


def test_zero_money_lambda_is_the_first_coins_value():
    """With M = 0, lambda should be at least the value of the first coin in its best use
    (otherwise the household would want to spend), capped at lambda_max."""
    cfg = make_cfg()
    rng = np.random.default_rng(5)
    hh = random_households(rng, cfg, H=200, M=np.zeros(200))
    lam, fc, cu, keep, fu = run_solve(hh, cfg)
    nc = cfg.needs
    g = hh["g_d"][hh["hix"]]
    first_food = hh["om_h"][hh["hix"]] * nc.r_h / (cfg.prices.p_food * (1 - hh["h_mem"] + nc.eps) * (1 - g))
    best_food = np.zeros(200)
    np.maximum.at(best_food, hh["hix"], first_food)
    assert (lam >= np.minimum(best_food, cfg.solver.lambda_max) * (1 - 1e-6)).all()
    assert (lam <= cfg.solver.lambda_max).all()
