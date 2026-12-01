"""Love market (MODEL.md A11): attraction, two-sided acceptance, Becker sorting, founders' genes."""
import numpy as np

from conftest import make_cfg, make_world
from lifesim import genetics
from lifesim.state import GENES, GI
from lifesim.systems.pairing import attraction, choose


def genome_rows(n, **genes):
    g = np.zeros((n, len(GENES)))
    for name, v in genes.items():
        g[:, GI[name]] = v
    return g


def test_attraction_formula():
    g = genome_rows(1, b_age=-1.0, b_gap=0.5, b_wealth=2.0, b_wage=0.3, b_happy=-0.2, b_similar=1.5)[0]
    zf = np.array([[0.5, 1.0, -1.0, 2.0]])
    ti, tj = np.full(7, 0.5), np.full((1, 7), 0.7)
    sim_mu, sim_sd = 0.8, 0.1
    a = attraction(g, 30.0, ti, zf, np.array([40.0]), tj, sim_mu, sim_sd, np.array([0.25]))
    c = 1 - 0.2
    expected = -1.0 * 0.5 + 0.5 * 1.0 + 2.0 * 1.0 + 0.3 * -1.0 - 0.2 * 2.0 + 1.5 * (c - sim_mu) / sim_sd + 0.25
    assert abs(a[0] - expected) < 1e-12


def _pool(n, rng):
    age = rng.uniform(20, 40, n)
    traits = rng.uniform(0, 1, (n, 7))
    zf = rng.normal(size=(n, 4))
    return age, traits, zf


def test_pickiness_extremes():
    rng = np.random.default_rng(0)
    age, traits, zf = _pool(10, rng)
    easy = genome_rows(10, theta=-1e9)
    assert choose(rng, 0, np.arange(1, 6), easy, age, traits, zf, 0.8, 0.1) >= 0
    picky = genome_rows(10, theta=1e9)
    assert choose(rng, 0, np.arange(1, 6), picky, age, traits, zf, 0.8, 0.1) == -1
    # the searcher accepts everybody but the candidates refuse: no couple (two-sided)
    mixed = genome_rows(10, theta=1e9)
    mixed[0, GI["theta"]] = -1e9
    assert choose(rng, 0, np.arange(1, 6), mixed, age, traits, zf, 0.8, 0.1) == -1


def _market_correlation(b_wealth, rng, n=800, theta=1.0, rounds=60):
    """Two sexes of n singles; everybody shares the same genes; search rounds until most are paired.
    Returns the correlation of the partners' wealth feature."""
    age, traits, zf = _pool(2 * n, rng)
    g = genome_rows(2 * n, b_wealth=b_wealth, theta=theta)
    sex = np.r_[np.zeros(n, int), np.ones(n, int)]
    partner = -np.ones(2 * n, int)
    for _ in range(rounds):
        for a in rng.permutation(2 * n):
            if partner[a] >= 0:
                continue
            pool = np.flatnonzero((sex != sex[a]) & (partner < 0))
            if pool.size == 0:
                continue
            cands = rng.choice(pool, size=min(5, pool.size), replace=False)
            k = choose(rng, a, cands, g, age, traits, zf, 0.8, 0.1)
            if k >= 0:
                b = cands[k]
                partner[a], partner[b] = b, a
    w_ = np.flatnonzero((sex == 0) & (partner >= 0))
    return np.corrcoef(zf[w_, 1], zf[partner[w_], 1])[0, 1], w_.size / n


def test_becker_sorting_from_a_universal_preference():
    """Everybody prefers richer partners and nobody cares about similarity: two-sided acceptance
    alone makes couples positively assorted on wealth. With no preference: no assortment."""
    rng = np.random.default_rng(1)
    r_pref, paired = _market_correlation(2.0, rng)
    r_none, _ = _market_correlation(0.0, rng)
    assert paired > 0.6
    assert r_pref > 0.3, r_pref
    assert abs(r_none) < 0.1, r_none


def test_founders_preference_genes():
    cfg = make_cfg()
    rng = np.random.default_rng(2)
    g = genetics.founder_genomes(rng, cfg, 20_000)
    nt = 7
    love = slice(nt, GI["theta"] + 1)                     # the 7 love genes (betas + theta)
    np.testing.assert_allclose(g[:, nt:GI["theta"]].mean(axis=0), 0.0, atol=0.02)
    np.testing.assert_allclose(g[:, love].std(axis=0), cfg.genetics.sigma_pref, rtol=0.03)
    assert abs(g[:, GI["theta"]].mean() - cfg.genetics.theta0) < 0.02


def test_world_market_and_random_modes_form_couples():
    for mode in ("market", "random"):
        cfg = make_cfg(sim__n0=300, love__mode=mode)
        w = make_world(cfg, seed=5)
        w.run(5)
        assert w.log.pairs, mode
        assert len(w.log.pairs["a"]) > 30, mode
