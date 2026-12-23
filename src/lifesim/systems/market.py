"""Food price from population: the Malthusian limit (MODEL.md A10).

  p_food(t) = p0 * (N(t) / N_ref) ** eta        (eta = 0: fixed price)

N is the number of living people, or malthus.N_market when the config sets it: the test tube
(MODEL.md C8) freezes the market's population so a lone household faces a real world's price.

READS: number of living people, hall.land and hall.q (A16)    WRITES: w.p_food (read by spending, happiness, births)
"""
from .. import hall


def food_price(cfg, n_alive: int, n_ref: float | None = None) -> float:
    """Pure function: today's food price for a population of n_alive (n_ref: the land, malthus.N_ref by default)."""
    mc = cfg.malthus
    if mc.eta == 0 or n_alive <= 0:
        return float(cfg.prices.p_food)
    return float(cfg.prices.p_food * (n_alive / (mc.N_ref if n_ref is None else n_ref)) ** mc.eta)


def market_population(cfg, n_alive: int) -> int:
    """The N of the price: the living, unless the config freezes it (malthus.N_market, C8)."""
    fixed = cfg.malthus.get("N_market") if "malthus" in cfg else None
    return n_alive if fixed is None else int(fixed)


def run(w):
    land = (w.cfg.malthus.N_ref + w.hall.land) * w.hall.q if hall.on(w.cfg) else None      # cleared land, harvest (A16)
    w.p_food = food_price(w.cfg, market_population(w.cfg, int(w.alive.size)), land)
