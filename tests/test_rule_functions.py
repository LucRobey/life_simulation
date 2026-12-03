"""M6: the pure functions of A3, A5, A6, A13 equal the formulas the systems used to write inline,
and behave as MODEL.md says."""
import numpy as np
import pytest

from conftest import make_cfg

from lifesim import genetics
from lifesim.state import GI, T
from lifesim.systems import labor, lifecycle, needs, spending

RNG = np.random.default_rng(3)
N = 500


@pytest.fixture(scope="module")
def cfg():
    return make_cfg()


def test_wage_is_the_old_inline_formula(cfg):
    S, edu, e = RNG.random(N), RNG.integers(0, 3, N).astype(float), RNG.random(N)
    w0 = cfg.economy.Phi * cfg.prices.p_food
    old = w0 * (1.0 + cfg.economy.kappa_S * S + cfg.education.kappa_E * edu) * (0.5 + 0.5 * e)
    assert np.array_equal(labor.wage(cfg, S, edu, e), old)
    # the school decision's child wage, and the founders' check (no diploma)
    ed = cfg.education
    child = w0 * (1.0 + cfg.economy.kappa_S * (cfg.skill.S0 + ed.s_E) + ed.kappa_E) * ed.e_bar
    assert labor.wage(cfg, cfg.skill.S0 + ed.s_E, 1, 1.0) * ed.e_bar == child
    assert np.array_equal(labor.wage(cfg, S, 0, e), w0 * (1.0 + cfg.economy.kappa_S * S) * (0.5 + 0.5 * e))


def test_skill_rate_is_the_old_inline_formula(cfg):
    S, e, I = RNG.random(N), RNG.random(N), RNG.random(N)
    for alpha in (0.0, 0.5):
        c = make_cfg(skill__alpha=alpha)
        sc = c.skill
        L = sc.L0 * (0.5 + I)
        old = L * S ** sc.alpha * e * (1.0 - S) - sc.delta_S * (1.0 - e) * S
        assert np.array_equal(labor.skill_rate(c, S, e, I), old)


def test_skill_converges_to_its_star_when_alpha_is_zero(cfg):
    assert cfg.skill.alpha == 0
    I = np.array([0.2, 0.5, 0.9])
    for e in (0.3, 0.7, 1.0):
        for S0 in (0.0, 0.5, 1.0):
            S = np.full(3, S0)
            for _ in range(80 * 365):                               # the work system's daily step
                S = np.clip(S + labor.skill_rate(cfg, S, e, I) / 365.0, 0.0, 1.0)
            if S0 == 0.0:                                           # S = 0 is a fixed point too
                continue
            assert np.allclose(S, labor.skill_star(cfg, e, I), atol=1e-6)


def test_hunger_steps_are_the_old_inline_formulas(cfg):
    h, f = RNG.random(N) * 6, RNG.random(N) * 3
    nc = cfg.needs
    assert np.array_equal(needs.hunger_rise(cfg, h), np.minimum(nc.h_max, h + nc.r_h))
    assert np.array_equal(needs.hunger_fed(cfg, h, f), np.clip(h - f * nc.r_h, 0.0, nc.h_max))


def test_leaving_gift_is_the_old_inline_formula():
    a, m, K = RNG.random(N), RNG.random(N) * 100, RNG.random(N) * 1000
    n = RNG.integers(1, 8, N)
    g, k = lifecycle.leaving_gift(a, m, K, n)
    assert np.array_equal(g, a * m / n) and np.array_equal(k, a * K / n)


def members(k=3, adults=2, h=0.25):
    tr = np.full((k, len(T)), 0.5)
    return {"traits": tr, "genome": np.zeros((k, len(GI))), "adult": np.arange(k) < adults, "h": np.full(k, h)}


def test_one_household_is_solve_called_directly(cfg):
    mem = members()
    for M in (0.5, 3.0, 40.0, 400.0):
        got = spending.one_household(cfg, M, mem, 600.0, 200.0, 1.2)
        om = spending.need_weights(cfg, mem["traits"], genetics.desire(mem["genome"]), mem["adult"])
        gamma = cfg.effort.gamma_min + (cfg.effort.gamma_max - cfg.effort.gamma_min) * 0.5
        lam, fc, cu, keep, fu = spending.solve(
            np.array([M]), np.array([3.0]), np.array([600.0]), np.array([200.0]),
            np.array([om["h"].mean()]), np.array([om["c"].mean()]), np.array([om["s"].mean()]),
            np.array([gamma ** (1 / 365)]), mem["h"], np.zeros(3, int), cfg, p_food=1.2)
        assert got["lam"] == pytest.approx(lam[0], rel=1e-12)
        assert got["food"] == pytest.approx(fc[0], rel=1e-12)
        assert got["keep"] == pytest.approx(keep[0], rel=1e-12, abs=1e-12)
        assert got["food"] + got["comfort"] + got["keep"] == pytest.approx(M)


def test_household_terms_average_the_members(cfg):
    tr = RNG.random((5, len(T)))
    genome = RNG.normal(size=(5, len(GI)))
    adult = np.array([1, 1, 0, 1, 0], bool)
    hix = np.array([0, 0, 0, 1, 1])
    n = np.array([3.0, 2.0])
    om_h, om_c, om_s, g_d = spending.household_terms(cfg, tr, genome, adult, hix, n)
    om = spending.need_weights(cfg, tr, genetics.desire(genome), adult)
    assert om_h == pytest.approx([om["h"][:3].mean(), om["h"][3:].mean()])
    assert om_s == pytest.approx([om["s"][:3].mean(), om["s"][3:].mean()])
    gamma = cfg.effort.gamma_min + (cfg.effort.gamma_max - cfg.effort.gamma_min) * tr[:, T["P"]]
    assert g_d == pytest.approx([(gamma[:3] ** (1 / 365)).mean(), (gamma[3:] ** (1 / 365)).mean()])
