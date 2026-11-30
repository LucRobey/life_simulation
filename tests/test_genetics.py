"""Heredity (MODEL.md A2, D-008) and the Price equation (C1).

Predictions checked:
- copying: without mutation each child gene is exactly the mother's or the father's, 50/50;
- variance is kept from parents to children (Mendel), unlike averaging which halves it;
- mutation changes a fraction mu of genes and adds mu * sigma_mut^2 of variance;
- neutral drift (haploid Wright-Fisher): after G generations Var(mean) = G V / N, and the
  variance decays as V (1 - 1/N)^G;
- the Price decomposition is an exact identity.
"""
import sys
from pathlib import Path

import numpy as np

from conftest import make_cfg
from lifesim import genetics

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis"))
from evolution import price  # noqa: E402


def test_sigmoid_range():
    g = np.linspace(-30, 30, 101)
    t = genetics.sigmoid(g)
    assert ((t >= 0) & (t <= 1)).all() and (np.diff(t) >= 0).all()
    assert abs(genetics.sigmoid(np.array([0.0]))[0] - 0.5) < 1e-12


def test_child_copies_one_parent_without_mutation():
    cfg = make_cfg(genetics__mu=0.0)
    rng = np.random.default_rng(0)
    n, k = 20_000, 7
    gm = rng.normal(size=(n, k))
    gf = rng.normal(size=(n, k))
    child = genetics.inherit(rng, cfg, gm, gf)
    from_m = child == gm
    from_f = child == gf
    assert (from_m | from_f).all()
    share = from_m.mean()
    assert abs(share - 0.5) < 4 * np.sqrt(0.25 / from_m.size)


def test_variance_is_kept_not_halved():
    cfg = make_cfg()
    rng = np.random.default_rng(1)
    n = 40_000
    parents = rng.normal(0, 1, size=(2 * n, 7))
    idx = rng.permutation(2 * n)
    child = genetics.inherit(rng, cfg, parents[idx[:n]], parents[idx[n:]])
    V_parents = parents.var(axis=0)
    V_child = child.var(axis=0)
    expected = V_parents + cfg.genetics.mu * cfg.genetics.sigma_mut ** 2
    se = np.sqrt(2.0 / n) * V_parents        # s.e. of a sample variance
    assert (np.abs(V_child - expected) < 4 * se).all()
    # averaging (blending) would give about half: make sure we are far from it
    assert (V_child > 0.8 * V_parents).all()


def test_mutation_rate_and_variance():
    cfg = make_cfg(genetics__mu=0.3, genetics__sigma_mut=0.5)
    rng = np.random.default_rng(2)
    n = 50_000
    g = np.zeros((n, 7))
    child = genetics.inherit(rng, cfg, g, g)
    changed = (child != 0).mean()
    assert abs(changed - 0.3) < 4 * np.sqrt(0.3 * 0.7 / child.size)
    assert abs(child.var() - 0.3 * 0.25) < 0.01


def test_neutral_drift_matches_wright_fisher():
    """Many independent populations of size N, random mating, no selection, no mutation."""
    cfg = make_cfg(genetics__mu=0.0)
    rng = np.random.default_rng(3)
    R, N, G = 300, 100, 30            # replicate populations, size, generations
    pop = rng.normal(0, 1, size=(R, N, 1))
    m0 = pop.mean(axis=1).ravel()
    V0 = pop.var(axis=1).mean()
    for _ in range(G):
        mo = rng.integers(0, N, size=(R, N))
        fa = rng.integers(0, N, size=(R, N))
        gm = np.take_along_axis(pop, mo[..., None], axis=1)
        gf = np.take_along_axis(pop, fa[..., None], axis=1)
        pop = genetics.inherit(rng, cfg, gm.reshape(-1, 1), gf.reshape(-1, 1)).reshape(R, N, 1)
    dm = pop.mean(axis=1).ravel() - m0
    # Each child copies one uniformly random parent: Var(Δmean) per generation = V_t / N, with
    # E[V_t] = V0 (1 - 1/N)^t, so after G generations Var = sum_t V0 (1-1/N)^t / N.
    expected_var = sum(V0 * (1 - 1 / N) ** t / N for t in range(G))
    assert abs(dm.var() / expected_var - 1) < 0.25          # ~4 s.e. for 300 replicates
    expected_V = V0 * (1 - 1 / N) ** G
    assert abs(pop.var(axis=1).mean() / expected_V - 1) < 0.08


def test_price_identity_is_exact():
    rng = np.random.default_rng(4)
    z = rng.normal(size=500)
    w = rng.poisson(2.0, size=500).astype(float)
    zk = z + rng.normal(0, 0.3, size=500)
    r = price(z, w, zk)
    assert abs(r["selection"] + r["transmission"] - r["total"]) < 1e-12
    # pure selection: children equal parents -> transmission 0, total = Cov(w,z)/w̄
    r2 = price(z, w, z)
    assert abs(r2["transmission"]) < 1e-12
