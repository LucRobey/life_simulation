"""The ageing and death lesson (docs/MODEL.md C9.8): how long is a life?"""
from __future__ import annotations

import math

import numpy as np

from lifesim.systems import mortality

from ..notions import S, board, cfg_with
from .. import notions as N
from ..theory import survival
from . import kit
from .kit import Lesson, Try, new, num, with_guess


def doubling(cfg) -> float | None:
    """d* = ln 2 / b_G: the years that double the risk of dying."""
    return None if cfg.mortality.b_G <= 0 else math.log(2) / float(cfg.mortality.b_G)


def median_life(cfg) -> float:
    """x* = ln(1 + b_G ln 2 / a_G) / b_G: the age half of a generation reaches, without starvation."""
    a, b = float(cfg.mortality.a_G), float(cfg.mortality.b_G)
    return math.log(2) / a if b <= 0 else math.log1p(b * math.log(2) / a) / b


def risk(cfg, age):
    """The risk of dying at this age, a year, for someone who eats enough (the model's daily hazard × 365)."""
    return 365 * mortality.hazard(cfg, np.asarray(age, float), 0.0)


def look(cfg, run_dir, year) -> dict:
    d = kit.totals(run_dir, "age_death_median")
    yr, mid = d["year"], d["age_death_median"]
    ok = np.flatnonzero(np.isfinite(mid))
    if not ok.size:
        raise LookupError("Nobody has died in this run yet.")
    k = ok[-1]
    say = (f"In year {int(yr[k])}, {num(d['deaths'][k])} {'person' if d['deaths'][k] == 1 else 'people'} died here. Half of them were older than {num(mid[k], 0)}. "
           "Nobody set that age: each day, chance decides.")
    return {"claim": "At twenty, death is a rumour. At eighty, it is a neighbour.", "say": say,
            "board": board(yr, [("middle age at death", mid)], "year", "age at death (the middle one)", xint=True)}


def build(cfg) -> list[dict]:
    mc = cfg.mortality
    return [
        {"title": "The risk of each day", "rule": "mortality", "steps": [
            {"tex": r"\mu = " + new("a_G"), "words": "risk of dying in a year = a small base",
             "say": f"At birth the risk is tiny: a_G = {num(mc.a_G, 6)}, one chance in {num(1 / mc.a_G)} a year."},
            {"tex": r"\mu = a_G\, " + new(r"e^{\,b_G\, a}"), "words": "risk of dying in a year = a small base, growing with age",
             "say": f"It grows by the same share every year of age a: about {num(100 * math.expm1(mc.b_G), 0)} %. That is all ageing is here."},
            {"tex": r"\mu_{\text{day}} = a_G\, e^{\,b_G\, a}\; " + new("/ 365"),
             "words": "risk of dying today = a small base, growing with age, for one day",
             "say": "The world lives day by day, so each morning carries one part in 365 of the year's risk."},
            {"tex": r"\mu_{\text{day}} = a_G\, e^{\,b_G\, a} / 365\ " + new(r"+\ \mu_{starve}\ \text{if starving}"),
             "words": "risk of dying today = a small base, growing with age, plus a large risk for the starving",
             "say": f"Hunger kills at any age: {num(100 * mc.mu_starve)} % more a day for as long as someone is starving."}]}]


def try_double(cfg, settings, v, guess) -> dict:
    age, d = S(v, "age", float(settings["age"])), doubling(cfg)
    x = np.linspace(0, max(20.0, 1.2 * (d or 0), 1.1 * guess), 121)
    y = risk(cfg, age + x) / risk(cfg, age)
    if d is None:
        return {"answer": None, "say": "In this world the risk never grows: nobody ages.", "board": board(x, [("risk", y)], "years later", "times the risk", ymax=3)}
    return {"answer": d, "say": f"{num(d, 1)} years, at any age. Over 50 years it doubles {num(50 / d, 0)} times: about {num(2 ** (50 / d), 0)} times the risk.",
            "board": board(x, [("the risk of dying", y)], f"years after {num(age)}", "times the risk of today", ymax=6,
                           lines=[{"y": 2, "label": "twice"}, *with_guess(guess, d, x[-1], " years", digits=1)])}


def try_median(cfg, settings, v, guess) -> dict:
    times = max(0.01, S(v, "times", 1.0))
    other = cfg_with({"mortality.a_G": float(cfg.mortality.a_G) * times}, cfg)
    answer = median_life(other)
    x = np.arange(0, 111)
    say = f"Half of them are gone by {num(answer, 0)}."
    if abs(times - 1) > 1e-9:
        say += f" With the usual risk it was {num(median_life(cfg), 0)}: {num(times)} times the danger, every day of life, moves it by {num(abs(answer - median_life(cfg)), 0)} years."
    return {"answer": answer, "say": say,
            "board": board(x, [("still alive", 100 * survival(other, x))], "age", "still alive, out of 100 born", xint=True, ymax=100,
                           lines=[{"y": 50, "label": "half"}, *with_guess(guess, answer, 110, digits=0)])}


def table(run_dir, burn: float, edges) -> tuple[np.ndarray, np.ndarray]:
    """(deaths of old age, person-years) per age class after the burn-in; the starved leave without counting."""
    y = kit.late(kit.yearly(run_dir, ["year", "age"]), burn)
    e = kit.events(run_dir, ["death"], ["value", "info"])
    old = (e["day"] >= 365 * burn) & (e["info"] == "old_age")
    return np.histogram(e["value"][old].astype(float), edges)[0], np.histogram(y["age"], edges)[0]


def alive(deaths, years, band: float, least: float) -> np.ndarray:
    """S at the end of each class: exp(-band Σ deaths / years); NaN from the first class with too few people."""
    some = np.cumprod(years >= max(least, 1)).astype(bool)
    return np.where(some, np.exp(-band * np.cumsum(deaths / np.maximum(years, 1))), np.nan)


def check(cfg, runs, settings, burn: float) -> dict:
    """The survivors of the world's own life table over the formula's S(x) (C9.8)."""
    band, least = float(settings["band"]), float(settings["min_years"])
    edges = np.arange(0, 110 + band, band)
    seeds, missing = kit.gather(runs, lambda run_dir: table(run_dir, burn, edges))
    deaths, years = (np.sum([s[k] for s in seeds], axis=0) for k in (0, 1))
    seen = kit.spread(np.array([alive(d, n, band, least) for d, n in seeds]), alive(deaths, years, band, least))
    if not np.isfinite(seen["y"]).any() or not deaths.sum():
        raise LookupError("This run is too short or too small: too few lives after the burn-in.")
    x, law = edges[1:], survival(cfg, edges[1:])
    y = seen["y"]
    ok = np.isfinite(y)
    below = np.flatnonzero(ok & (y < 0.5))
    half = None
    if below.size and below[0] > 0:
        k = below[0]
        half = float(np.interp(0.5, [y[k], y[k - 1]], [x[k], x[k - 1]]))
    say = (f"Out of 100 people who never starve, half are gone by {num(half, 0)} in this world (formula: {num(median_life(cfg), 0)})." if half else
           "Too few old people yet to see by what age half are gone.")
    note = (f"{num(deaths.sum(), 0)} deaths of old age in {num(years.sum(), 0)} years lived, {len(seeds)} seed{'s' if len(seeds) > 1 else ''} of this world, "
            f"after year {num(burn)}. The starved are left out: the formula is about age alone. {kit.WHISKERS}{missing}")
    out = board(x, [], "age", "share still alive", xint=True, ymax=1.0, lines=[{"y": 0.5, "label": "half"}])
    return {"board": out | {"series": [kit.measured("the people", seen, dots=True), kit.formula(law)]}, "say": say, "note": note, "n": years.tolist()}


AGEING = Lesson(
    settings="ageing", look=look, build=build, check=check, derivations=["ageing.double", "ageing.median"],
    tries=[
        Try("At 30, the risk of dying within the year is very small. After how many years is it twice as large?",
            {"lo": 1, "hi": 40, "value": 20, "unit": "years"},
            [{"key": "age", "label": "Starting age", "lo": 0, "hi": 80, "step": 1, "value": 30}], try_double),
        Try("A hundred children are born the same day and never go hungry. At what age are half of them gone?",
            {"lo": 20, "hi": 110, "value": 60, "unit": "years old"},
            [{"key": "times", "label": "Danger of each day, times the usual", "lo": 0.25, "hi": 4, "step": 0.25, "value": 1}], try_median)])
