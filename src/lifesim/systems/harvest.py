"""The year's harvest (MODEL.md A16): bad with probability p_bad, the same for every twin world.

READS: the seed, the year    WRITES: hall.q (read by the market)
"""
from .. import hall
from ..luck import hash64, uniform

WEATHER = 101                      # what this draw is for: apart from every personal draw (luck.DRAWS)


def quality(cfg, seed: int, year: int) -> float:
    vc = cfg.village
    u = float(uniform(hash64(seed, cfg.sim.get("dice", 0), WEATHER, year)))
    return float(vc.q_bad) if u < vc.p_bad else 1.0


def run(w):
    if hall.on(w.cfg) and (w.day % 365 == 0 or w.day == 0):
        w.hall.q = quality(w.cfg, w.seed, w.day // 365)
