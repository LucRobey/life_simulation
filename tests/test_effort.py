"""Effort choice (MODEL.md A6).

U(e) = lambda * g(e) + h(e) with g(e) = w(e) + dw/dS Gamma dS(e) increasing in e, so U has
increasing differences in (e, lambda): the argmax is non-decreasing in lambda (the poor work
harder). The cost k = k0 (1.5 - D) only enters the fatigue term omega_F ln(1 - F*(e) + eps),
F* = (f_work/r_rest) k e, which has decreasing differences in (e, k): the argmax is
non-increasing in k, i.e. non-decreasing in discipline D. Levels with F*(e) >= 1 are not
sustainable and get U = -inf (excluded); a higher k excludes more levels, which preserves the
monotonicity.
"""
import numpy as np
import pytest

from conftest import make_cfg
from lifesim.state import T
from lifesim.systems import work

E_GRID = np.linspace(0.0, 1.0, 11)


def random_workers(rng, n):
    traits = rng.beta(2, 2, size=(n, 7))
    S = rng.uniform(0, 1, n)
    age = rng.uniform(18, 64.9, n)
    return traits, S, age


def test_money_part_of_utility_is_increasing_in_effort():
    cfg = make_cfg()
    rng = np.random.default_rng(0)
    traits, S, age = random_workers(rng, 500)
    U1 = work.effort_utilities(cfg, np.ones(500), S, traits, age, E_GRID)
    U0 = work.effort_utilities(cfg, np.zeros(500), S, traits, age, E_GRID)
    ok = np.isfinite(U0)
    np.testing.assert_array_equal(ok, np.isfinite(U1))           # exclusion does not depend on lambda
    with np.errstate(invalid="ignore"):
        g = np.where(ok, U1 - U0, np.nan)                        # the coefficient of lambda
    for row, m in zip(g, ok):
        assert (np.diff(row[m]) > 0).all()


def test_unsustainable_levels_are_excluded():
    """U = -inf exactly where F*(e) = (f_work/r_rest) k e >= 1; e = 0 is always allowed."""
    cfg = make_cfg()
    rng = np.random.default_rng(10)
    traits, S, age = random_workers(rng, 500)
    traits[:5, T["D"]] = [0.0, 0.25, 0.5, 0.75, 1.0]
    U = work.effort_utilities(cfg, np.full(500, 0.1), S, traits, age, E_GRID)
    k = cfg.needs.k0 * (1.5 - traits[:, T["D"]])
    F_star = cfg.needs.f_work / cfg.needs.r_rest * k[:, None] * E_GRID[None, :]
    np.testing.assert_array_equal(np.isneginf(U), F_star >= 1.0)
    assert np.isfinite(U[:, 0]).all()
    assert not np.isnan(U).any()


def test_effort_non_decreasing_in_lambda():
    cfg = make_cfg()
    rng = np.random.default_rng(1)
    n = 400
    traits, S, age = random_workers(rng, n)
    lams = np.exp(np.linspace(np.log(1e-4), np.log(100.0), 60))
    best = np.array([np.argmax(work.effort_utilities(cfg, np.full(n, l), S, traits, age, E_GRID), axis=1)
                     for l in lams])                       # (n_lambda, n)
    assert (np.diff(best, axis=0) >= 0).all(), "a higher shadow price never lowers effort"
    assert (best[-1] > best[0]).mean() > 0.9            # and usually raises it


def _best_effort_over_discipline(Ds, seed=2, n=300):
    cfg = make_cfg()
    rng = np.random.default_rng(seed)
    traits, S, age = random_workers(rng, n)
    lam = np.exp(rng.uniform(np.log(0.01), np.log(1.0), n))
    best = []
    for D in Ds:
        t = traits.copy()
        t[:, T["D"]] = D
        best.append(np.argmax(work.effort_utilities(cfg, lam, S, t, age, E_GRID), axis=1))
    return np.array(best)


def test_effort_non_increasing_in_effort_cost():
    """Low discipline (high k) -> lower or equal effort, everything else fixed, over the whole
    range D in [0, 1]. Regression (found 2026-11-30): with F* capped at 1, workers with D < 0.5
    jumped to e = 1 because effort beyond exhaustion looked free."""
    best = _best_effort_over_discipline(np.linspace(1.0, 0.0, 41))
    assert (np.diff(best, axis=0) <= 0).all()
    assert (best[-1] < best[0]).mean() > 0.2
    # the chosen level is always sustainable
    cfg = make_cfg()
    k = cfg.needs.k0 * (1.5 - np.linspace(1.0, 0.0, 41))
    assert (cfg.needs.f_work / cfg.needs.r_rest * k[:, None] * E_GRID[best] < 1.0).all()


def test_utility_matches_formula():
    """Spot-check one worker against the A6 formula written out by hand."""
    cfg = make_cfg()
    tr = np.array([[0.7, 0.2, 0.6, 0.5, 0.3, 0.5, 0.8]])   # D = 0.2: k = 1.3, e >= 0.8 excluded
    lam, S, age = 0.3, 0.4, 30.0
    U = work.effort_utilities(cfg, np.array([lam]), np.array([S]), tr, np.array([age]), E_GRID)[0]
    I, D, A, P, G = tr[0, 0], tr[0, 1], tr[0, 2], tr[0, 4], tr[0, 6]
    w0 = cfg.economy.Phi * cfg.prices.p_food
    k = cfg.needs.k0 * (1.5 - D)
    j = cfg.effort.j0 * G
    L = cfg.skill.L0 * (0.5 + I)
    gam = cfg.effort.gamma_min + (cfg.effort.gamma_max - cfg.effort.gamma_min) * P
    Gam = (1 - gam ** (cfg.life.R - age)) / (1 - gam)
    wts = np.array([cfg.weights.w_h, cfg.weights.w_F, cfg.weights.w_c0 * (0.5 + A), cfg.weights.w_s])
    omF = wts[1] / wts.sum()
    for e, u in zip(E_GRID, U):
        wage = w0 * (1 + cfg.economy.kappa_S * S) * (0.5 + 0.5 * e)
        dS = L * e * (1 - S) - cfg.skill.delta_S * (1 - e) * S
        Fs = cfg.needs.f_work / cfg.needs.r_rest * k * e
        if Fs >= 1.0:
            assert u == -np.inf
            continue
        expected = (lam * wage + lam * w0 * cfg.economy.kappa_S * (0.5 + 0.5 * e) * Gam * dS + np.log(1 + j * e)
                    + omF * np.log(1 - Fs + cfg.needs.eps))
        assert abs(u - expected) < 1e-12


def test_softmax_choice_frequencies():
    """Sampled frequencies match P = exp(beta U) / sum exp(beta U) (chi-square, 10 dof)."""
    rng_u = np.random.default_rng(3)
    u_row = rng_u.normal(0, 1, 11) / 4.0
    beta = 4.0
    N = 200_000
    U = np.tile(u_row, (N, 1))
    choice = work.softmax_choice(np.random.default_rng(4), U, beta)
    P = np.exp(beta * (u_row - u_row.max()))
    P /= P.sum()
    counts = np.bincount(choice, minlength=11)
    expected = N * P
    chi2 = ((counts - expected) ** 2 / expected).sum()
    assert chi2 < 35.0, f"chi2 = {chi2:.1f} (99.99% quantile of chi2_10 is ~35.6)"
    assert counts.sum() == N and choice.min() >= 0 and choice.max() <= 10


def test_softmax_choice_extremes():
    rng = np.random.default_rng(5)
    U = np.array([[0.0, 1.0, 0.0], [5.0, 0.0, 0.0]])
    # very high beta: argmax
    c = np.array([work.softmax_choice(rng, U, 1e6) for _ in range(50)])
    assert (c[:, 0] == 1).all() and (c[:, 1] == 0).all()
    # beta = 0: uniform
    c = work.softmax_choice(rng, np.zeros((30_000, 3)), 0.0)
    np.testing.assert_allclose(np.bincount(c, minlength=3) / 30_000, 1 / 3, atol=0.015)


def test_softmax_never_picks_excluded_levels():
    """Rows with -inf utilities (excluded effort levels): those columns are never sampled."""
    rng = np.random.default_rng(6)
    N = 50_000
    U = rng.normal(0, 0.01, (N, 11))
    cut = rng.integers(1, 11, N)                          # levels >= cut are excluded
    U[np.arange(11)[None, :] >= cut[:, None]] = -np.inf
    c = work.softmax_choice(rng, U, 200.0)
    assert (c < cut).all()


class _MaxRng:
    """Stub RNG whose uniforms are the largest double below 1 (the worst case for inverse-CDF)."""
    def random(self, size):
        return np.full(size, np.nextafter(1.0, 0.0))


# Regression: this edge bug (excluded level sampled when r ~ 1) was fixed on 2026-11-30.
def test_softmax_extreme_uniform_stays_in_allowed_levels():
    U = np.array([[0.0, 0.3, 0.1, 0.2, 0.15, 0.05, 0.25, -np.inf, -np.inf, -np.inf, -np.inf]] * 200)
    U[:, :7] += np.random.default_rng(7).normal(0, 0.05, (200, 7))
    c = work.softmax_choice(_MaxRng(), U, 30.0)
    assert (c <= 6).all(), "an excluded level was sampled because the cumsum rounded below r"
