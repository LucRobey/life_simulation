"""Altruism (MODEL.md A13): sacrifice weights, bequest motive, gifts when leaving home."""
import numpy as np

from conftest import make_cfg, make_world
from lifesim import genetics
from lifesim.state import GI
from lifesim.systems.spending import death_within_year, solve


def _household(cfg, M, m_mem=None, bequest=None, h=(1.0, 1.0)):
    """One household: an adult and a child, both very hungry, with M coins."""
    n = np.array([2.0])
    om = np.array([0.4])
    return solve(np.array([M]), n, np.array([0.0]), np.array([0.0]), om, np.array([0.15]),
                 np.array([0.15]), np.array([0.9998]), np.array(h), np.array([0, 0]), cfg,
                 m_mem=None if m_mem is None else np.array(m_mem), bequest=bequest)


def test_low_altruism_feeds_children_last_when_money_is_short():
    cfg = make_cfg()
    _, _, _, _, fu_equal = _household(cfg, 0.8)
    _, _, _, _, fu_low = _household(cfg, 0.8, m_mem=[1.0, 0.1])
    assert abs(fu_equal[0] - fu_equal[1]) < 1e-9            # equal weights: equal shares
    assert fu_low[1] < fu_low[0]                             # the child gets less food


def test_bequest_motive_increases_money_kept():
    cfg = make_cfg()
    keep0 = _household(cfg, 500.0, h=(0.0, 0.0))[3][0]
    keep1 = _household(cfg, 500.0, h=(0.0, 0.0), bequest=np.array([0.5]))[3][0]
    assert keep1 > keep0


def test_death_probability_rises_with_age():
    cfg = make_cfg()
    q = death_within_year(cfg, np.array([20.0, 50.0, 80.0, 95.0]))
    assert (np.diff(q) > 0).all() and (q > 0).all() and (q < 1).all()


def test_founders_altruism_gene():
    cfg = make_cfg()
    g = genetics.founder_genomes(np.random.default_rng(0), cfg, 20_000)
    a = g[:, GI["altruism"]]
    assert abs(a.mean() - cfg.genetics.g0_alpha) < 0.03
    assert abs(a.std() - cfg.genetics.sigma_founder) < 0.03
    alpha = genetics.altruism(g)
    assert ((alpha > 0) & (alpha < 1)).all()


def test_gifts_on_leaving_home_and_ledger():
    """Run long enough for founders' children to turn 18: gifts happen only when altruism is
    enabled; the ledger (checked every step) holds because gifts are internal transfers."""
    for enabled in (True, False):
        cfg = make_cfg(sim__n0=200, altruism__enabled=enabled)
        w = make_world(cfg, seed=2)
        w.run(20)
        types = set(w.log.events["type"])
        assert "leave_home" in types
        assert ("gift" in types) == enabled
