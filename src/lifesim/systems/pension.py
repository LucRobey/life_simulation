"""Pension from the outside economy (MODEL.md A6). Placeholder for family support / planning.

READS: p.birth_day, p.hh    WRITES: hh.m, hh.acc_income, ledger(pensions)
"""
import numpy as np


def run(w):
    p, hh, cfg = w.st.p, w.st.hh, w.cfg
    ids = w.alive
    retired = ids[w.age(ids) >= cfg.life.R]
    if retired.size == 0:
        return
    amount = cfg.economy.pension * cfg.economy.Phi * cfg.prices.p_food
    income = np.bincount(p.hh[retired], minlength=hh.n) * amount
    hh.m[: hh.n] += income
    hh.acc_income[: hh.n] += income
    w.ledger.flow("pensions", amount * retired.size)
