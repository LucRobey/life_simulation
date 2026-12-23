"""The village hall (MODEL.md A16, D-027): books, help, harvest, store, debt, and nothing at all when it is off."""
import numpy as np
import pytest
from conftest import make_cfg, make_world

from lifesim.systems import education, harvest, labor, store
from lifesim.systems.market import food_price
from lifesim.systems.village import pour


def village(**values):
    base = dict(founders__mode="stable", sim__n0=110, sim__luck="personal", malthus__N_ref=110, malthus__eta=2.0, village__enabled=True)
    return make_cfg(**{**base, **{f"village__{k}": v for k, v in values.items()}})


def total(w):
    return float(w.st.hh.m[w.st.alive_households()].sum())


def test_an_idle_hall_without_bad_years_changes_nothing():
    a, b = make_world(village(enabled=False), seed=3), make_world(village(p_bad=0.0), seed=3)
    a.run(1), b.run(1)
    assert total(a) == total(b) and a.st.alive_ids().tolist() == b.st.alive_ids().tolist()
    assert b.hall.coins == 0 and b.hall.bankrupt == -1


def test_a_config_without_the_section_still_runs():
    cfg = village()
    del cfg["village"]
    make_world(cfg, seed=3).run(0.1)


def test_the_books_balance_to_the_coin():
    w = make_world(village(tau=0.2, land=0.1, help=0.15, p_bad=1.0), seed=3)       # the ledger and the hall are checked every day
    w.run(1)
    h = w.hall
    assert h.taxes > 0 and h.spent_help == pytest.approx(0.75 * h.taxes) and h.spent_land == pytest.approx(0.5 * h.taxes)
    assert h.coins == pytest.approx(h.balance()) and h.coins < 0 and h.interest > 0
    assert h.land == pytest.approx(110 * (np.sqrt(1 + 2 * h.spent_land / (5000 * 110)) - 1), rel=1e-3)      # the best fields first
    assert sum(w.log.daily["wages"]) * 0.2 == pytest.approx(h.taxes)


def test_help_raises_the_poorest_to_one_level_and_nobody_else():
    m, n = np.array([0.0, 12.0, 3.0, 40.0]), np.array([1, 2, 3, 1])
    g = pour(m, n, 13.0)
    each = (m + g) / n
    assert g.sum() == pytest.approx(13.0) and g[3] == 0
    assert np.ptp(each[g > 0]) < 1e-12 and each[g > 0].max() <= each[g == 0].min() + 1e-12
    np.testing.assert_allclose(pour(np.zeros(3), np.ones(3), 6.0), 2.0)            # all equally poor: equal parts
    np.testing.assert_allclose(pour(m, n, 0.0), 0.0)


def test_a_tax_scales_the_worth_of_money_in_every_choice():
    plain, taxed = village(enabled=False), village(tau=0.4)
    lam, S, tr, age, grid = np.array([.1]), np.array([.6]), np.full((1, 6), .5), np.array([35.]), np.linspace(0, 1, 11)
    tr = np.full((1, make_world(plain, seed=1).st.p.traits.shape[1]), .5)
    np.testing.assert_allclose(labor.effort_utilities(taxed, lam, S, tr, age, grid), labor.effort_utilities(plain, .6 * lam, S, tr, age, grid))
    assert education.enrol_utility(taxed, 1, .1, .1, .5, .95) < education.enrol_utility(plain, 1, .1, .1, .5, .95)


def test_the_weather_is_the_same_for_twins_and_as_frequent_as_said():
    cfg = village()
    q = np.array([harvest.quality(cfg, s, y) for s in range(40) for y in range(100)])
    assert set(q) == {1.0, 0.85} and abs((q < 1).mean() - 0.2) < 0.02
    assert harvest.quality(village(tau=.3), 7, 12) == harvest.quality(cfg, 7, 12)


def test_a_full_store_hides_the_bad_year_and_an_empty_one_does_not():
    cfg = village(p_bad=1.0)
    normal, bad = food_price(cfg, 100), food_price(cfg, 100, 110 * .85)
    assert bad == pytest.approx(normal / .85 ** 2)
    assert store.subsidy(bad, .85, 2.0, 100, 1e9) == pytest.approx(100 * (bad - normal))
    assert store.subsidy(bad, .85, 2.0, 100, 5.0) == 5.0 and store.subsidy(bad, .85, 2.0, 100, -50.0) == 0.0
    w = make_world(cfg, seed=3)
    w.hall.coins = w.hall.taxes = 1e6
    w.step()
    assert w.p_food == pytest.approx(food_price(cfg, 110)) and w.hall.coins < 1e6


def test_debt_follows_its_formula_until_nobody_lends():
    w = make_world(village(land=0.4, debt_max=0.5, p_bad=0.0), seed=3)
    w.run(2)
    days = w.hall.bankrupt / 365
    assert days == pytest.approx(np.log(1 + .5 * .05 / .4) / .05, rel=.12)           # wages move a little, the formula holds them still
    ev = w.log.events
    assert [d for d, k in zip(ev["day"], ev["type"]) if k == "bankrupt"] == [w.hall.bankrupt]
