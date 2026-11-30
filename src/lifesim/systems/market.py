"""Food price from population: the Malthusian limit (MODEL.md A10).

  p_food(t) = p0 * (N(t) / N_ref) ** eta        (eta = 0: fixed price)

READS: number of living people    WRITES: w.p_food (read by spending, happiness, births)
"""


def food_price(cfg, n_alive: int) -> float:
    """Pure function: today's food price for a population of n_alive."""
    mc = cfg.malthus
    if mc.eta == 0 or n_alive <= 0:
        return float(cfg.prices.p_food)
    return float(cfg.prices.p_food * (n_alive / mc.N_ref) ** mc.eta)


def run(w):
    w.p_food = food_price(w.cfg, int(w.alive.size))
