"""The food lesson (docs/MODEL.md C9.1): how many people can the land feed?"""
from __future__ import annotations

import math

import numpy as np

from .. import notions as N
from ..notions import S, board
from . import kit
from .kit import EPS, Lesson, Try, new, num, with_guess


def starve_day(cfg, phi: float) -> int | None:
    """d* = ceil(h_starve / (r (1 - phi))): the first day after which someone fed phi is starving."""
    short = cfg.needs.r_h * (1.0 - phi)
    return None if short <= EPS else math.ceil(cfg.needs.h_starve / short - EPS)


def family_wage(cfg, skill: float, effort: float, workers: int = 2) -> float:
    """W: what the parents earn a day, without a diploma (A6)."""
    from lifesim.systems import labor
    return workers * float(labor.wage(cfg, skill, 0, effort))


def full_land(cfg, wages: float, n: float) -> float | None:
    """N* = N_ref (W / (n p0))^(1/eta): the largest population a family of n can live with."""
    eta = float(cfg.malthus.eta)
    return None if eta <= 0 else float(cfg.malthus.N_ref) * (wages / (n * float(cfg.prices.p_food))) ** (1.0 / eta)


def food_look(cfg, run_dir, year) -> dict:
    import digest
    d = digest.read_totals(run_dir)
    if "p_food" not in d:
        raise LookupError("This run's digest is older than the app: compute it again.")
    yr, p, pop, hungry = (np.asarray(d[k], dtype=float) for k in ("year", "p_food", "pop", "deaths_starvation"))
    lo, hi = int(np.nanargmin(p)), int(np.nanargmax(p))
    k = int(np.argmax(hungry)) if hungry.max() > 0 else hi
    say = (f"In year {int(yr[lo])}, {num(pop[lo])} people shared this land and a day of food cost {num(p[lo])} coins. "
           f"In year {int(yr[hi])} they were {num(pop[hi])}, and it cost {num(p[hi])}. ")
    say += (f"The hungriest year was {int(yr[k])}: {num(hungry[k])} {'person' if hungry[k] == 1 else 'people'} died of hunger."
            if hungry.max() > 0 else "Nobody has died of hunger here so far.")
    return {"claim": "Everyone gets hungry again each morning, and everyone eats from the same land.", "say": say,
            "board": board(yr, [("food price", p)], "year", "price of a day of food, coins", xint=True,
                           lines=[{"x": float(yr[k]), "label": "the hungriest year" if hungry.max() > 0 else "the dearest year"}])}


def food_build(cfg) -> list[dict]:
    r, hs, mu = float(cfg.needs.r_h), float(cfg.needs.h_starve), float(cfg.mortality.mu_starve)
    eta, nref, p0 = float(cfg.malthus.eta), float(cfg.malthus.N_ref), float(cfg.prices.p_food)
    left = r"h_{\text{tonight}} = "
    crowd = (f"Here η = {num(eta)}: twice the people, {"twice" if eta == 1 else num(2 ** eta) + " times"} the price." if eta > 0 else
             "Here η = 0: the price never moves.")
    return [
        {"title": "What a missing meal leaves behind", "rule": "hunger", "steps": [
            {"tex": left + new(r"h_{\text{yesterday}}"), "words": "hunger tonight = hunger last night",
             "say": "Hunger has a memory. Tonight starts from where last night ended."},
            {"tex": left + r"h_{\text{yesterday}} " + new("+ r"), "words": "hunger tonight = hunger last night + one morning",
             "say": f"Every morning adds the same amount. Here r = {num(r)}."},
            {"tex": left + r"h_{\text{yesterday}} + r " + new(r"- r\,f"), "words": "hunger tonight = hunger last night + one morning − what you ate",
             "say": "Food takes it back. f counts days of food eaten today: f = 1 cancels the morning exactly."},
            {"tex": left + new(r"\max\big(0,\;") + r"h_{\text{yesterday}} + r - r\,f" + new(r"\big)"),
             "words": "hunger tonight = hunger last night + one morning − what you ate, never below zero",
             "say": "A feast cannot be stored: once you are full, eating more changes nothing."},
            {"tex": r"\text{starving when}\quad h_{\text{tonight}} " + new(r"\ge h_{starve}"),
             "words": "starving when hunger tonight reaches the danger line",
             "say": f"The danger line is h_starve = {num(hs)}. Beyond it, each day carries a {num(100 * mu)} % risk of dying."}]},
        {"title": "What the crowd does to the price", "rule": "food_price", "steps": [
            {"tex": "p = " + new("p_0"), "words": "price of a day of food = its base price",
             "say": f"Food has a base price. Here p₀ = {num(p0)} coin{'' if p0 == 1 else 's'} for a day of food."},
            {"tex": r"p = p_0 " + new(r"\cdot \frac{N}{N_{ref}}"), "words": "price of a day of food = its base price × how full the land is",
             "say": f"The land is limited. N is how many people are alive, N_ref the number it feeds at the base price: {num(nref)}."},
            {"tex": r"p = p_0 \left(\frac{N}{N_{ref}}\right)" + new(r"^{\eta}"),
             "words": "price of a day of food = its base price × how full the land is, felt more or less strongly",
             "say": f"η says how hard the crowd bites. {crowd}"}]}]


def try_starve(cfg, settings, v, guess) -> dict:
    phi = min(max(S(v, "phi", 0.8), 0.0), 1.0)
    d = starve_day(cfg, phi)
    span = max(settings["days"], int(1.2 * max(d or 0, guess)))
    days, h = N.hunger_path(cfg, phi, 0.0, span)
    hs = float(cfg.needs.h_starve)
    lines = [{"y": hs, "label": "the danger line"}] + (with_guess(guess, d, span, " days") if d else [])
    say = (f"Eating {num(100 * phi)} % of the need, the danger line is reached on day {d}." if d else
           "Someone who eats enough never gets there: every evening brings hunger back to zero.")
    return {"answer": d, "say": say,
            "board": board(days, [("hunger after eating", h)], "days since the last full plate", "hunger",
                           xint=True, lines=lines)}


def try_land(cfg, settings, v, guess) -> dict:
    from lifesim.systems import market
    kids = max(0, int(round(S(v, "kids", 3))))
    W = family_wage(cfg, min(max(S(v, "skill", 0.7), 0.0), 1.0), min(max(S(v, "effort", 0.7), 0.0), 1.0))
    n = 2 + kids
    star = full_land(cfg, W, n)
    span = max(settings["n_max"], 1.2 * max(star or 0, guess))
    x = np.linspace(0, span, 151)
    cost = np.array([n * market.food_price(cfg, int(round(k))) if k > 0 or cfg.malthus.eta == 0 else 0.0 for k in x])
    answer = None if star is None else int(star + EPS)
    lines = [{"y": W, "label": f"what they earn: {num(W)}"}] + ([] if answer is None else with_guess(guess, answer, span))
    mouths = f"{n} mouths" + (f", {kids} of them children" if kids else "")
    say = (f"{mouths}, {num(W)} coins a day: they can pay for their food until {num(answer)} people share the land." if answer is not None else
           "In this world the price of food never moves (η = 0): no crowd can price them out.")
    return {"answer": answer, "say": say[:1].upper() + say[1:],
            "board": board(x, [("a day of food for the family", cost)], "people alive N", "coins a day", xint=True, lines=lines)}


def food_check(cfg, runs, settings, burn: float) -> dict:
    """The share of hungry homes against rho, one point per bin: the seeds together, whiskers from the
    lowest to the highest seed (a seed counts in a bin where it has min_homes homes)."""
    least = int(settings["min_homes"])
    seeds, missing = kit.gather(runs, lambda run_dir: kit.late(kit.homes(run_dir), burn))
    rho, hungry, n = (np.concatenate([h[k] for h in seeds]) for k in ("rho", "hungry", "n"))
    if not rho.size:
        raise LookupError("This run is too short: no home has lived a whole year after the burn-in.")
    point = kit.binned(settings["bins"], [(h["rho"], h["hungry"]) for h in seeds], least)
    below, above = rho < 1, rho >= 1.1
    pct = lambda m: num(100 * float(hungry[m].mean()), 1) if m.sum() >= least else None              # noqa: E731
    few = f"fewer than {least} homes to count"
    say = (f"Homes whose income buys less than one day of food per member: {pct(below) + ' % had someone hungry' if pct(below) else few}. "
           f"Homes that can buy at least 1.1 days: {pct(above) + ' %' if pct(above) else few}.")
    rare = 100 * float(n[below].sum() / n.sum())
    note = (f"{kit.counted(rho.size, 'home-years', seeds, burn)} "
            f"{'Fewer than 0.1' if rare < 0.1 else num(rare, 1)} % of people live below 1. "
            "The edge is soft because the formula leaves things out: a home below 1 can eat its savings, and a year's mean can hide the bad "
            f"months of a home just above it. {kit.WHISKERS}{missing}")
    out = board(point["x"], [], "days of food per member", "share of homes with someone hungry",
                ymax=1.0, lines=[{"x": 1.0, "label": "exactly one day of food"}])
    return {"board": out | {"series": [kit.measured("hungry homes", point)]}, "say": say, "note": note, "n": point["n"]}


FOOD = Lesson(
    settings="food", look=food_look, build=food_build, check=food_check,
    derivations=["food.starve", "food.land"],
    tries=[
        Try("Someone eats 80 % of what they need, every day. After how many days does the danger start?",
            {"lo": 1, "hi": 60, "value": 30, "unit": "days"},
            [{"key": "phi", "label": "Share of the need eaten", "lo": 0, "hi": 1, "step": 0.01, "value": 0.8, "percent": True}],
            try_starve),
        Try("Two parents work and feed three children. How many people can share the land before this family cannot pay for its food?",
            {"lo": 100, "hi": 3000, "value": 2000, "unit": "people"},
            [{"key": "kids", "label": "Children", "lo": 0, "hi": 8, "step": 1, "value": 3},
             {"key": "skill", "label": "Parents' skill", "lo": 0, "hi": 1, "step": 0.05, "value": 0.7},
             {"key": "effort", "label": "Parents' effort", "lo": 0, "hi": 1, "step": 0.05, "value": 0.7}],
            try_land)])
