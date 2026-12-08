"""The test tube's routes (T6, docs/MODEL.md C8, docs/APP.md 9.10): the family builder's defaults
from the run's typical person, and one household run by the real engine (lifesim.testtube) on
the run's config. Nothing is written to disk: the days come back as JSON.
"""
from __future__ import annotations

from lifesim import testtube  # noqa: E402  (src/ is on the path, see app/__init__.py)
from lifesim.state import TRAITS  # noqa: E402

from . import notions as N
from .typical import typical

TRAIT_LABELS = [{"key": k, "label": N.TRAIT_NAMES[k]} for k in TRAITS]


def defaults(run_dir, year, cfg, settings: dict) -> dict:
    """The builder's starting household: the run's typical person as the adults (a woman one year
    younger, a man one year older when the typical household has two adults or more), as many
    children as it has beyond two (ages from testtube.kids_ages), its money and possessions; the
    market's population = the run's population in the year."""
    s = settings["testtube"]
    x = typical(run_dir, year, cfg)
    two = x["n"] >= 2
    adult = lambda sex, age: {"sex": sex, "age": round(age), "traits": {k: round(v, 2) for k, v in x["traits"].items()},  # noqa: E731
                              "S": round(x["S"], 2), "E": x["E"]}
    adults = [adult(0, x["age"] - 1), adult(1, x["age"] + 1)] if two else [adult(0, x["age"])]
    n_kids = max(0, min(int(s["kids_max"]), x["n"] - len(adults)))
    ages = list(s["kids_ages"])
    kids = [{"sex": k % 2, "age": ages[k % len(ages)]} for k in range(n_kids)]
    eta = float(cfg.malthus.eta) if "malthus" in cfg else 0.0
    return {"year": x["year"], "years": float(s["years"]), "years_max": float(s["years_max"]),
            "kids_max": int(s["kids_max"]), "seed": int(s["seed"]), "days_per_second": float(s["days_per_second"]),
            "N_market": int(round(x["N"])), "p_food": x["p"], "p0": float(cfg.prices.p_food), "eta": eta,
            "N_ref": float(cfg.malthus.N_ref) if "malthus" in cfg else None, "h_starve": float(cfg.needs.h_starve),
            "adult_age": float(cfg.life.adult_age), "R": float(cfg.life.R),
            "adults": adults, "kids": kids, "money": round(x["m"], 1), "K": round(x["K"]), "traits": TRAIT_LABELS}


def _num(v, lo, hi, name):
    try:
        v = float(v)
    except (TypeError, ValueError):
        raise ValueError(f"{name} is not a number.") from None
    if not lo <= v <= hi:
        raise ValueError(f"{name} must be between {lo:g} and {hi:g}.")
    return v


def household(body: dict, settings: dict, cfg) -> dict:
    """The household of a builder's body, checked (ages, traits in [0, 1], one or two adults)."""
    adults, kids = body.get("adults") or [], body.get("kids") or []
    if not 1 <= len(adults) <= 2:
        raise ValueError("A household in the tube has one or two adults.")
    if len(kids) > int(settings["testtube"]["kids_max"]):
        raise ValueError(f"At most {settings['testtube']['kids_max']} children.")
    adult_age, R = float(cfg.life.adult_age), 100.0
    out_adults = []
    for a in adults:
        tr = {k: _num((a.get("traits") or {}).get(k, 0.5), 0, 1, f"trait {k}") for k in TRAITS}
        out_adults.append({"sex": int(a.get("sex", 0)) % 2, "age": _num(a.get("age", 30), adult_age, R, "an adult's age"),
                           "traits": tr, "S": _num(a.get("S", cfg.founders.skill), 0, 1, "skill"),
                           "E": int(_num(a.get("E", 0), 0, 2, "diploma level"))})
    out_kids = [{"sex": int(k.get("sex", 0)) % 2, "age": _num(k.get("age", 5), 0, adult_age - 0.01, "a child's age")}
                for k in kids]
    return {"money": _num(body.get("money", 0), 0, 1e6, "money"), "K": _num(body.get("K", 0), 0, 1e7, "possessions"),
            "adults": out_adults, "kids": out_kids}


def run(run_dir, body: dict, cfg, settings: dict) -> dict:
    s = settings["testtube"]
    hh = household(body, settings, cfg)
    years = _num(body.get("years", s["years"]), 0.01, float(s["years_max"]), "years")
    seed = int(_num(body.get("seed", s["seed"]), 0, 2 ** 31, "seed"))
    n_market = body.get("N_market")
    n_market = None if n_market in (None, "") else int(_num(n_market, 1, 1e7, "the market's population"))
    out = testtube.run(cfg, hh, seed, years, n_market)
    out["household"] = hh
    out["N_market"] = n_market
    return out
