"""Stable founding population (MODEL.md A1, D-014) and the tangent fatigue cost (A12)."""
import numpy as np

from conftest import make_cfg, make_world
from lifesim.founders import stationary_ages
from lifesim.systems.labor import fatigue_cost


def _world(seed=0, n0=3000):
    return make_world(make_cfg(sim__n0=n0, founders__mode="stable"), seed=seed)


def test_ages_follow_the_stationary_population():
    cfg = make_cfg()
    a = stationary_ages(np.random.default_rng(0), cfg, 200_000)
    mc = cfg.mortality
    grid = np.arange(cfg.founders.a_max)
    S = np.exp(-(mc.a_G / mc.b_G) * (np.exp(mc.b_G * grid) - 1))
    expected = S / S.sum()
    for lo, hi in ((0, 18), (18, 45), (45, 65), (65, 100)):
        share = np.mean((a >= lo) & (a < hi))
        assert abs(share - expected[lo:hi].sum()) < 0.005


def test_families_are_coherent():
    w = _world()
    p = w.st.p
    ids = w.st.alive_ids()
    age = w.age(ids)
    kids = ids[age < 18]
    assert kids.size > 0.15 * ids.size
    # every child has at least one parent, who is an adult living in the same household
    for c in kids:
        parents = [x for x in (p.mother[c], p.father[c]) if x >= 0]
        assert parents
        for par in parents:
            assert p.alive[par] and w.age(np.array([par]))[0] >= 18 and p.hh[par] == p.hh[c]
        assert p.home[c]
    # children's genes are copies of a parent's (up to mutation)
    both = kids[(p.mother[kids] >= 0) & (p.father[kids] >= 0)]
    g = p.genome
    same = np.isclose(g[both], g[p.mother[both]]) | np.isclose(g[both], g[p.father[both]])
    assert same.mean() > 0.95
    # about couple_share of women 22-75 start in a couple, with close ages
    women = ids[(p.sex[ids] == 0) & (age >= 22) & (age <= 75)]
    share = np.mean(p.partner[women] >= 0)
    assert abs(share - w.cfg.founders.couple_share) < 0.06
    cw = women[p.partner[women] >= 0]
    gap = w.age(p.partner[cw]) - w.age(cw)
    assert abs(np.median(gap) - w.cfg.founders.gap_mean) < 1.5


def test_equal_endowment_per_person():
    w = _world(seed=1, n0=1500)
    p, hh = w.st.p, w.st.hh
    ids = w.st.alive_ids()
    hids = w.st.alive_households()
    n = np.bincount(p.hh[ids], minlength=hh.n)[hids]
    np.testing.assert_allclose(hh.m[hids] / n, w.cfg.economy.m0)
    np.testing.assert_allclose(hh.K[hids] / n, w.cfg.founders.K_pc)
    adults = ids[w.age(ids) >= 18]
    np.testing.assert_allclose(p.S[adults], w.cfg.founders.skill)
    assert (p.edu[ids] == 0).all() and (p.school[ids] == 0).all()


def test_stable_start_runs_without_a_founding_famine():
    w = _world(seed=2, n0=800)
    w.run(2)
    d = w.log.daily
    assert sum(d["deaths_starvation"]) < 0.02 * 800


def test_fatigue_cost_keeps_rising_beyond_exhaustion():
    cfg = make_cfg()
    F = np.linspace(0.0, 2.0, 401)
    c = fatigue_cost(cfg, F)
    assert (np.diff(c) < 0).all()                       # strictly decreasing: overload always costs
    left, right = fatigue_cost(cfg, np.array([0.99 - 1e-9, 0.99 + 1e-9]))
    assert abs(left - right) < 1e-6                     # continuous at the junction
