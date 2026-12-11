"""T9, which knobs matter (docs/ANALYSIS.md "Which knobs matter", APP.md 9.11)."""
import numpy as np
import pytest

from app_fixtures import tiny_run  # noqa: F401,I001 (puts analysis/ and src/ on the path first)
import screen as S


def test_the_two_values_of_a_knob():
    assert S.values(2.0, 2) == (1.0, 4.0) and S.values(0.005, 2) == (0.0025, 0.01)
    assert S.values(5, 2) == (3, 10) and S.values(1, 2) == (1, 2) and S.values(30, 2) == (15, 60)   # halves up, never below 1
    assert all(isinstance(v, int) for v in S.values(5, 2)) and all(isinstance(v, float) for v in S.values(1.0, 2))
    assert S.folder("love.n_meet", 3, 100.0, 42) == "screen_love.n_meet_3_y100_s42"
    assert S.folder("mortality.b_G", 0.0425, 100, 7) == "screen_mortality.b_G_0.0425_y100_s7"


def test_the_plan_skips_runs_already_made(tmp_path):
    screen = {"knobs": ["a.x", "a.n"], "factor": 2, "seeds": [1, 2], "years": 10}
    todo = S.plan(tmp_path, screen, {"a.x": 1.0, "a.n": 4})
    assert [(k, v, s) for k, v, s, _ in todo] == [("a.x", 0.5, 1), ("a.x", 0.5, 2), ("a.x", 2.0, 1), ("a.x", 2.0, 2),
                                                   ("a.n", 2, 1), ("a.n", 2, 2), ("a.n", 8, 1), ("a.n", 8, 2)]
    (tmp_path / todo[0][3]).mkdir()
    (tmp_path / todo[0][3] / "meta.json").write_text("{}")
    assert len(S.plan(tmp_path, screen, {"a.x": 1.0, "a.n": 4})) == 7


def test_effect_and_bend_by_hand():
    d = S.effect([1, 2, 3], [4, 5, 6], [10, 11, 12], 2.0, 3)
    assert (d["E"], d["B"]) == pytest.approx(((11 - 2) / 2, (11 + 2 - 10) / 2))
    assert (d["luckE"], d["luckB"]) == pytest.approx((np.sqrt(2 / 3), np.sqrt(2 / 3 + 4 / 3)))
    assert d["beyond"] and not d["bent"]                                            # 4.5 > 3·0.816; 1.5 < 3·1.414
    d = S.effect([1, 2, 3], [2, 2, 2, 2, 2], [1, 2], 1.0, 3)
    assert d["luckE"] == pytest.approx(np.sqrt(1 / 3 + 1 / 2)) and d["luckB"] == pytest.approx(np.sqrt(1 / 3 + 1 / 2 + 4 / 5))
    assert S.effect([], [1], [1], 1.0, 3)["E"] is None and S.effect([1], [1], [1], 0.0, 3)["B"] is None


def test_luck_alone_flags_at_the_rate_it_says():
    """A knob that does nothing: E ~ N(0, 1/n⁻ + 1/n⁺) with s exact, so |E| > k sd at the rate 2(1 − Φ(k))."""
    rng = np.random.default_rng(3)
    x = rng.normal(size=(200_000, 3, 3))                                            # s = 1: worlds lo, mid, hi of 3 seeds
    lo, mid, hi = x[:, 0].mean(1), x[:, 1].mean(1), x[:, 2].mean(1)
    E, B = hi - lo, hi + lo - 2 * mid
    d = S.effect([0] * 3, [0] * 3, [0] * 3, 1.0, 2)
    assert np.mean(np.abs(E) > 2 * d["luckE"]) == pytest.approx(0.0455, abs=0.002)
    assert np.mean(np.abs(B) > 2 * d["luckB"]) == pytest.approx(0.0455, abs=0.002)
    assert np.mean(np.abs(E)) == pytest.approx(0.65, abs=0.01)                      # the 0.65 of ANALYSIS.md
