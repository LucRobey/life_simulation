"""Hunger as a deficit (MODEL.md A3): hunger may exceed 1, so chronic undernourishment
accumulates instead of being hidden by a cap at 1 (the loophole found in F-003)."""
import numpy as np

from conftest import make_cfg, make_world


def test_chronic_deficit_reaches_starvation():
    cfg = make_cfg(sim__n0=50)
    w = make_world(cfg, seed=0, only={"needs"})
    p = w.st.p
    ids = w.st.alive_ids()
    r = cfg.needs.r_h
    after = []
    for _ in range(40):
        w.step()                                  # hunger rises by r_h (no spending system)
        p.h[ids] = np.maximum(0.0, p.h[ids] - 0.7 * r)   # eat 70 % of needs
        after.append(p.h[ids].mean())
    after = np.array(after)
    # deficit grows by 0.3 r_h per day: after eating, h = 0.3 r_h * t (until h_max)
    expected = np.minimum(0.3 * r * np.arange(1, 41), cfg.needs.h_max - 0.7 * r)
    np.testing.assert_allclose(after, expected, atol=1e-12)
    assert after[-1] > cfg.needs.h_starve      # with the old cap at 1 it stayed at 1 - 0.7 r = 0.825
    assert (p.h[ids] <= cfg.needs.h_max).all()


def test_food_satisfaction_is_zero_beyond_one():
    from lifesim.systems.happiness import satisfactions
    cfg = make_cfg()
    s_h, *_ = satisfactions(cfg, np.array([0.0, 0.5, 1.0, 2.5]), np.zeros(4), np.zeros(4), np.zeros(4), np.ones(4))
    np.testing.assert_allclose(s_h, [1.0, 0.5, 0.0, 0.0])
