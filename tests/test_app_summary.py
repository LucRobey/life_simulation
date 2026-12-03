"""M0: summary.json values against numbers computed by hand on a 4-person run (docs/APP.md 4.2)."""
import json

import pytest

from app_fixtures import tiny_run
import summary


def test_tiny_run_by_hand(tmp_path):
    run = tiny_run(tmp_path / "t_s1")
    s = summary.write(run)
    assert json.loads((run / "summary.json").read_text()) == s
    # burn-in = min(100, 0.4 * 10) = 4 -> window = years 4..9 (6 daily rows, 6 snapshots)
    assert s["burn_years"] == 4 and s["window_years"] == 6
    assert s["growth_rate"] == pytest.approx(0.1)               # pop = 100 e^{0.1 t}
    assert s["births_per_year"] == pytest.approx(2.0)           # 12 births / 6 years
    assert s["deaths_per_year"] == pytest.approx(1.0)
    assert s["starvation_share"] == pytest.approx(1 / 6)        # one starvation death, year 7
    assert s["mean_H"] == pytest.approx((0.1 + 0.2 + 0 + 0.1 + 0.2 + 0) / 6)
    assert s["mean_p_food"] == pytest.approx(1.5)
    # money 0, 10, 10, 30: G = (-3*0 - 10 + 10 + 3*30) / (4 * 50) = 0.45
    assert s["gini_money"] == pytest.approx(0.45)
    assert s["gini_wealth"] == pytest.approx(0.45)               # K = 0
    assert s["top10_share"] == pytest.approx(30 / 50)            # richest 1 of 4 people
    assert s["share_H_below_half"] == pytest.approx(1 / 3)       # adults 0,1,2: only 0 below
    assert s["hunger_share"] == pytest.approx(1 / 4)
    assert s["mean_effort"] == pytest.approx(0.6)                # workers 0 and 1
    assert s["median_lambda"] == pytest.approx(1.0)              # adults: 1, 1, 3
    assert s["food_share"] == pytest.approx((6 + 2) / (10 + 10)) # households 0 and 1, once each
    assert s["edu_share"] == pytest.approx(2 / 3)
    assert s["n_pairs"] == 0 and s["lambda2"] is None           # nobody old enough
    assert s["seed"] == 1 and s["version"] == "v-test" and s["logs_deleted"] is False


def test_top_share():
    assert summary.top_share([1, 1, 1, 1, 1, 1, 1, 1, 1, 91]) == pytest.approx(0.91)


def test_burn_years():
    s = {"burn_years_max": 100, "burn_share": 0.4}
    assert summary.burn_years(150, s) == 60 and summary.burn_years(600, s) == 100
