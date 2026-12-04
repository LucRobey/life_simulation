"""M0: the digest's per-year quantiles, overall and by wealth fifth (docs/APP.md 1)."""
import json

import numpy as np
import pytest

from app_fixtures import tiny_run
import digest


def test_quantiles_by_hand(tmp_path):
    run = tiny_run(tmp_path / "t_s1")
    digest.write(run)
    meta = json.loads((run / "digest" / "meta.json").read_text())
    assert meta["groups"][0] == "all" and "money_pc" in meta["columns"] and "id" not in meta["columns"]
    q = digest.read_quantiles(run, column="money_pc", group="all")
    assert list(q["year"]) == list(range(10))
    # money 0, 10, 10, 30 every year
    assert q["q50"] == pytest.approx(10) and q["mean"] == pytest.approx(12.5) and set(q["n"]) == {4}
    # ranks of 10, 10, 0, 30 -> (0.5, 0.5, 0.125, 0.875) -> fifths 3, 3, 1, 5; fifths 2 and 4 empty
    groups = set(digest.read_quantiles(run, column="money_pc")["group"])
    assert groups == {"all", "wealth_1", "wealth_3", "wealth_5", "age_1", "age_2", "age_4"}   # age groups: digest v6
    w3 = digest.read_quantiles(run, column="money_pc", group="wealth_3")
    assert w3["mean"] == pytest.approx(10) and set(w3["n"]) == {2}
    sk = digest.read_quantiles(run, column="skill", group="all")
    assert sk["q90"] == pytest.approx(0.1 * np.arange(10))     # everyone's skill is 0.1 * year


def test_headline_numbers_by_hand(tmp_path):
    """Digest v3 (M4): money 10, 10, 0, 30 and no possessions every year; diplomas 1, 0, 2, 0 at
    ages 30, 30, 70, 10; one death a year, aged 60 + year."""
    run = tiny_run(tmp_path / "t_s1", events=True)
    digest.write(run)
    assert digest.version(run) >= 3
    t = digest.read_totals(run)
    assert list(t["year"]) == list(range(10))
    # sorted 0, 10, 10, 30: sum (2i - n - 1) x = -10 + 10 + 90 = 90; G = 90 / (4 * 50)
    assert t["gini_money"] == pytest.approx(0.45) and t["gini_wealth"] == pytest.approx(0.45)
    assert t["diploma_share"] == pytest.approx(2 / 3)          # 3 people aged 25+, 2 with a diploma
    assert t["age_death_mean"] == pytest.approx(60 + np.arange(10))
    assert t["age_death_median"] == pytest.approx(60 + np.arange(10))
    assert t["p_food"] == pytest.approx(1.5) and set(t["n_couples"]) == {1} and set(t["n_households"]) == {3}


def test_headline_numbers_without_events(tmp_path):
    run = tiny_run(tmp_path / "t_s1")
    digest.write(run)
    t = digest.read_totals(run)
    assert np.isnan(t["age_death_mean"]).all() and np.isfinite(t["gini_wealth"]).all()
