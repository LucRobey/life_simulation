"""Pension from the outside economy (MODEL.md A6). Placeholder for family support / planning.

amount per day = pension * Phi * (today's food price if pension_indexed else base price p0):
indexed, a pension is always worth the same number of days of food (D-013).

READS: p.birth_day, p.hh, w.p_food    WRITES: hh.m, hh.acc_income, ledger(pensions)
"""
import numpy as np


def run(w):
    p, hh, cfg = w.st.p, w.st.hh, w.cfg
    ids = w.alive
    retired = ids[w.age(ids) >= cfg.life.R]
    if retired.size == 0:
        return
    price = w.p_food if cfg.economy.pension_indexed else cfg.prices.p_food
    amount = cfg.economy.pension * cfg.economy.Phi * price
    income = np.bincount(p.hh[retired], minlength=hh.n) * amount
    hh.m[: hh.n] += income
    hh.acc_income[: hh.n] += income
    w.ledger.flow("pensions", amount * retired.size)
