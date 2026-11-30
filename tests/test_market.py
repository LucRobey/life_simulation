"""Malthusian food price (MODEL.md A10): p_food = p0 (N / N_ref)^eta, wages anchored to p0."""
import numpy as np

from conftest import make_cfg, make_world
from lifesim.systems.market import food_price


def test_price_formula():
    cfg = make_cfg(malthus__eta=1.0, malthus__N_ref=1000)
    assert food_price(cfg, 1000) == cfg.prices.p_food
    assert abs(food_price(cfg, 1500) - 1.5 * cfg.prices.p_food) < 1e-12
    cfg2 = make_cfg(malthus__eta=0.5, malthus__N_ref=1000)
    assert abs(food_price(cfg2, 4000) - 2.0 * cfg2.prices.p_food) < 1e-12


def test_eta_zero_is_fixed_price():
    cfg = make_cfg(malthus__eta=0.0)
    assert food_price(cfg, 10) == food_price(cfg, 10_000) == cfg.prices.p_food


def test_world_charges_todays_price_and_wages_stay_anchored():
    n0 = 400
    cfg = make_cfg(sim__n0=n0, malthus__eta=1.0, malthus__N_ref=n0 // 2)   # price = 2 p0 on day 0
    w = make_world(cfg, seed=3)
    w.step()
    assert abs(w.p_food - 2.0 * cfg.prices.p_food) < 1e-12
    d = w.log.daily
    food = d["food_spend"][-1]
    # everybody eats at most one unit (one day of food) on day 1, at the doubled price
    assert food <= 2.0 * n0 + 1e-9
    assert food > 1.5 * n0           # and almost everybody can afford it with m0 = 30
    # wages do not follow the food price: full-effort base wage is Phi * p0 (S0 premium aside)
    wages = d["wages"][-1] / d["n_workers"][-1]
    assert wages <= cfg.economy.Phi * cfg.prices.p_food * (1 + cfg.economy.kappa_S * 1.0) + 1e-9
