"""The village hall (MODEL.md A16): tax on wages, land, help for the poorest homes, debt.

READS: p.wage, p.hh, hh.m    WRITES: hh.m, hh.acc_income, w.hall, ledger(tax, help), events(bankrupt)
"""
import numpy as np

from .. import hall


def pour(m, n, B):
    """Coins given to each home (m coins, n people) so that the poorest per head all reach one level, with B in all."""
    x = m / n
    order = np.argsort(x, kind="stable")
    people, coins = np.cumsum(n[order]), np.cumsum(m[order])
    below = x[order] * people - coins                  # what lifting every poorer home up to this one costs
    k = int(np.searchsorted(below, B, side="right")) - 1
    level = (B + coins[k]) / people[k]
    return np.maximum(0.0, level - x) * n


def land_price(cfg, cleared: float) -> float:
    """Coins to feed one more person: the best fields were cleared first."""
    return cfg.village.c_land * (1.0 + cfg.village.land_slope * cleared / cfg.malthus.N_ref)


def run(w):
    if not hall.on(w.cfg):
        return
    p, hh, h, vc = w.st.p, w.st.hh, w.hall, w.cfg.village
    ids = w.alive
    wages = float(p.wage[ids].sum())
    h.year_wages = 365.0 * wages if w.day == 0 or h.year_wages == 0.0 else h.year_wages + wages - h.year_wages / 365.0

    if vc.tau > 0:
        tax = vc.tau * np.bincount(p.hh[ids], weights=p.wage[ids], minlength=hh.n)
        tax = np.minimum(tax, hh.m[: hh.n])            # a rounding error must never make a purse negative
        hh.m[: hh.n] -= tax
        hh.acc_income[: hh.n] -= tax
        w.ledger.flow("tax", -tax.sum())
        h.taxes += float(tax.sum())
        h.coins += float(tax.sum())

    if vc.help > 0 and wages > 0:
        n = np.bincount(p.hh[ids], minlength=hh.n)
        homes = np.flatnonzero(n)
        gift = pour(hh.m[homes], n[homes], vc.help * wages)
        hh.m[homes] += gift
        hh.acc_income[homes] += gift
        w.ledger.flow("help", gift.sum())
        h.spent_help += float(gift.sum())
        h.coins -= float(gift.sum())

    if vc.land > 0:
        h.land += vc.land * wages / land_price(w.cfg, h.land)
        h.spent_land += vc.land * wages
        h.coins -= vc.land * wages

    if h.coins < 0:
        due = -h.coins * vc.interest / 365.0
        h.interest += due
        h.coins -= due
        if h.bankrupt < 0 and -h.coins > vc.debt_max * h.year_wages:
            h.bankrupt = w.day
            w.event("bankrupt", -1, -1, -h.coins, "")
