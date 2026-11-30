"""Skill dynamics (MODEL.md A6): with alpha = 0 and constant effort e, S converges to
    S* = L e / (L e + delta_S (1 - e)),   L = L0 (0.5 + I),
whatever the starting point. The daily update S <- S + dS/365 has the same fixed point, and the
gap to S* shrinks by the factor (1 - (L e + delta_S (1 - e)) / 365) per day.
"""
import numpy as np
from conftest import make_cfg, make_world
from lifesim.state import T
from lifesim.systems import work


def s_star(cfg, I, e):
    L = cfg.skill.L0 * (0.5 + I)
    return L * e / (L * e + cfg.skill.delta_S * (1.0 - e))


def test_skill_converges_to_fixed_point(monkeypatch):
    """Run the real work system for 30 years with effort forced to e = 0.3, 0.5 or 0.8
    (a third of the workers each) and starting skills spread over [0, 1]."""
    cfg = make_cfg(sim__n0=90, sim__invariants_every=30, skill__alpha=0.0)
    w = make_world(cfg, seed=11, only={"work"})
    ids = w.st.alive_ids()
    w.st.p.birth_day[ids] = -20 * 365                      # all 20: nobody retires in 30 years
    idx = np.array([3, 5, 8])[np.arange(ids.size) % 3]
    w.st.p.S[ids] = (np.arange(ids.size) // 3) / (ids.size // 3 - 1)   # 0 .. 1 in each group
    monkeypatch.setattr(work, "softmax_choice", lambda rng, U, beta: idx)
    e = np.linspace(0.0, 1.0, cfg.effort.n_levels)[idx]

    I = w.st.p.traits[ids, T["I"]]
    L = cfg.skill.L0 * (0.5 + I)
    rate = L * e + cfg.skill.delta_S * (1 - e)             # per year
    S0 = w.st.p.S[ids].copy()
    target = s_star(cfg, I, e)

    w.run(30)
    S = w.st.p.S[ids]
    np.testing.assert_allclose(w.st.p.e[ids], e)
    # exact discrete-time prediction: gap * (1 - rate/365)^days
    gap = (S0 - target) * (1 - rate / 365.0) ** w.day
    np.testing.assert_allclose(S, target + gap, atol=1e-9)
    # and the gap is small: converged regardless of the start
    np.testing.assert_allclose(S, target, atol=5e-3)
    assert np.ptp(S0) == 1.0


def test_skill_daily_update_formula_one_step(monkeypatch):
    """One day of the work system = S + (L S^alpha e (1-S) - delta_S (1-e) S)/365, also alpha > 0."""
    cfg = make_cfg(sim__n0=50, skill__alpha=0.7)
    w = make_world(cfg, seed=3, only={"work"})
    ids = w.st.alive_ids()
    w.st.p.birth_day[ids] = -30 * 365
    rng = np.random.default_rng(0)
    w.st.p.S[ids] = rng.uniform(0, 1, ids.size)
    idx = rng.integers(0, cfg.effort.n_levels, ids.size)
    monkeypatch.setattr(work, "softmax_choice", lambda r, U, beta: idx)
    e = np.linspace(0, 1, cfg.effort.n_levels)[idx]
    S = w.st.p.S[ids].copy()
    L = cfg.skill.L0 * (0.5 + w.st.p.traits[ids, T["I"]])
    expected = S + (L * S ** 0.7 * e * (1 - S) - cfg.skill.delta_S * (1 - e) * S) / 365
    w.step()
    np.testing.assert_allclose(w.st.p.S[ids], expected, rtol=1e-12)
    # wage formula
    w0 = cfg.economy.Phi * cfg.prices.p_food
    np.testing.assert_allclose(w.st.p.wage[ids], w0 * (1 + cfg.economy.kappa_S * S) * (0.5 + 0.5 * e))


def test_skill_frozen_after_retirement_and_absent_for_children():
    cfg = make_cfg(sim__n0=20)
    w = make_world(cfg, seed=5, only={"work"})
    ids = w.st.alive_ids()
    w.st.p.birth_day[ids[:10]] = -70 * 365   # retired
    w.st.p.birth_day[ids[10:]] = -10 * 365   # children (founders made younger by hand)
    w.st.p.S[ids] = 0.4
    w.run(1)
    assert np.all(w.st.p.S[ids] == 0.4)
    assert np.all(w.st.p.e[ids] == 0.0) and np.all(w.st.p.wage[ids] == 0.0)
