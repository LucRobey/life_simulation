"""The grain store (MODEL.md A16): in a bad year the hall's coins keep bread at its normal price, while they last.

READS: w.p_food, hall.q, hall.coins    WRITES: w.p_food, hall.coins
"""
from .. import hall


def subsidy(price: float, q: float, eta: float, n: int, coins: float) -> float:
    """Coins the hall pays today: one ration per person, down to the price of a normal year."""
    return min(max(coins, 0.0), n * price * (1.0 - q ** eta))


def run(w):
    if not hall.on(w.cfg) or w.hall.q >= 1.0 or w.alive.size == 0:
        return
    h, n = w.hall, int(w.alive.size)
    paid = subsidy(w.p_food, h.q, w.cfg.malthus.eta, n, h.coins)
    h.coins -= paid
    h.spent_bread += paid
    w.p_food -= paid / n
