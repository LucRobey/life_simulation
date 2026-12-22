"""The love lesson (docs/MODEL.md C9.5): how long until two people say yes?"""
from __future__ import annotations

import math

import numpy as np

from ..notions import S, board
from .. import notions as N
from . import kit
from .kit import Lesson, Try, new, num, with_guess


def evening(a: float, n) -> np.ndarray:
    """s = 1 - (1 - a^2)^n: at least one of n meetings ends with two yeses, each side saying yes with chance a."""
    return 1.0 - (1.0 - a * a) ** np.asarray(n, float)


def rate(p: float, a: float, n: float) -> float:
    """r = 2 p s: couples end the wait of the one who searched and of the one who was found (a year)."""
    return float(2.0 * p * evening(a, n))


def often(p: float) -> str:
    return "once a year" if p == 1 else f"{num(p)} times a year"


def look(cfg, run_dir, year) -> dict:
    d = kit.totals(run_dir, "n_couples")
    yr, share = d["year"], 100 * 2 * d["n_couples"] / np.maximum(d["pop"], 1)
    say = f"In year {int(yr[-1])}, {num(d['n_couples'][-1])} couples lived here: {num(share[-1], 0)} people in 100 shared their life with someone."
    return {"claim": "You like someone. That is half of the story: they must like you too.", "say": say,
            "board": board(yr, [("people in a couple", share)], "year", "people in a couple, out of 100", xint=True, ymax=100)}


def build(cfg) -> list[dict]:
    lc = cfg.love
    if lc.mode != "market":
        raise LookupError("In this world couples form at random: the love market is off.")
    return [
        {"title": "How much i likes j", "rule": "love", "steps": [
            {"tex": "A_{ij} = " + new(r"\varepsilon_{ij}"), "words": "how much you like someone = a spark",
             "say": "Something nobody can explain. The spark is drawn at random for each meeting, good or bad."},
            {"tex": r"A_{ij} = " + new(r"\beta\, z(j)") + r" + \varepsilon_{ij}", "words": "how much you like someone = your taste × who they are + a spark",
             "say": "Your taste β says how much wealth, age, wage or joy count for you. z(j) says how j compares with the other singles."},
            {"tex": new(r"\textstyle\sum_x") + r"\ \beta_{i,x}\, z_x(j) + \varepsilon_{ij} = A_{ij}", "words": "how much you like someone = all your tastes added up + a spark",
             "say": "Each quality x has its own taste. Tastes are genes: children inherit them, and nobody is told what to like."}]},
        {"title": "Two yeses", "rule": "love", "steps": [
            {"tex": r"A_{ij} > " + new(r"\theta_i"), "words": "you say yes if you like them more than your pickiness",
             "say": "θ is how picky you are. It is a gene too."},
            {"tex": r"A_{ij} > \theta_i \quad" + new(r"\text{and}\quad A_{ji} > \theta_j"), "words": "a couple forms if both like each other more than their pickiness",
             "say": f"One yes is not enough. A single goes looking about {often(lc.p_search)} and meets {num(lc.n_meet)} people each time."}]}]


def try_evening(cfg, settings, v, guess) -> dict:
    a, n = min(max(S(v, "a", 0.5), 0.0), 1.0), max(1, round(S(v, "n", 5)))
    x = np.arange(max(12, n) + 1)
    answer = 100 * float(evening(a, n))
    return {"answer": answer,
            "say": f"A single meeting works {num(100 * a * a, 0)} times in 100. With {n} of them, the evening ends with a couple {num(answer, 0)} times in 100.",
            "board": board(x, [("chance of a couple", 100 * evening(a, x))], "people met in the evening", "% of evenings that end with a couple", xint=True, ymax=100,
                           lines=[{"x": n, "label": ""}, *with_guess(guess, answer, 100, " %", "y", 0)])}


def try_wait(cfg, settings, v, guess) -> dict:
    a, n, p = min(max(S(v, "a", 0.5), 0.0), 1.0), max(1, round(S(v, "n", 5))), S(v, "p", 1.0)
    r = rate(p, a, n)
    if r <= 0:
        return {"answer": None, "say": "If nobody ever says yes, the wait never ends.",
                "board": board(np.arange(2), [("still alone", [100, 100])], "days", "out of 100 singles, still alone", ymax=100)}
    answer = 365.0 / r
    x = np.linspace(0, max(3 * answer, 1.1 * guess), 151)
    say = (f"{num(answer, 0)} days on average. Half have found someone after {num(answer * math.log(2), 0)}. "
           "The chance is the same every day: having waited long does not bring the day closer.")
    return {"answer": answer, "say": say,
            "board": board(x, [("still alone", 100 * np.exp(-r * x / 365))], "days since they started looking", "out of 100 singles, still alone", xint=True, ymax=100,
                           lines=with_guess(guess, answer, x[-1], " days", digits=0))}


def waits(run_dir, burn: float, years: float) -> np.ndarray:
    """Years from leaving home to the first couple, for those who left after the burn-in and at least `years`
    before the end; infinite when no couple came."""
    e = kit.events(run_dir, ["leave_home", "pair"], ["person", "other"])
    left = (e["type"] == "leave_home") & (e["day"] >= 365 * burn) & (e["day"] <= last_day(run_dir) - 365 * years)
    pair = e["type"] == "pair"
    who = np.concatenate([e["person"][pair], e["other"][pair]])
    day = np.concatenate([e["day"][pair], e["day"][pair]]).astype(float)
    size = int(max(who.max(initial=0), e["person"][left].max(initial=0))) + 1
    first = np.full(size, np.inf)
    np.minimum.at(first, who, day)
    return (first[e["person"][left]] - e["day"][left]) / 365.0


def last_day(run_dir) -> float:
    import digest
    return 365.0 * (float(digest.read_totals(run_dir)["year"][-1]) + 1)


def check(cfg, runs, settings, burn: float) -> dict:
    """The share still alone t years after leaving home, over W(t) = e^(-rt) with a = 1/2 (C9.5)."""
    years, least = float(settings["years"]), int(settings["min_people"])
    seeds, missing = kit.gather(runs, lambda run_dir: waits(run_dir, burn, years))
    total = np.concatenate(seeds)
    if total.size < least:
        raise LookupError("This run is too short: too few people left home early enough to be followed.")
    x = np.arange(0, years + 1e-9, float(settings["step"]))
    alone = lambda w: np.array([np.mean(w > at) for at in x]) if w.size >= least else np.full(x.size, np.nan)   # noqa: E731
    seen = kit.spread(np.array([alone(w) for w in seeds]), alone(total)) | {"x": x}
    r = rate(float(cfg.love.p_search), 0.5, float(cfg.love.n_meet))
    law = np.exp(-r * x)
    half = float(np.median(total))
    say = (f"Half of the people who leave home are in a couple after {num(half) if np.isfinite(half) else 'more than ' + num(years)} years "
           f"(formula: {num(math.log(2) / r)}). After {num(years)} years, {num(100 * float(seen['y'][-1]), 0)} % are still alone (formula: {num(100 * law[-1], 0) + ' %' if law[-1] >= 0.005 else 'almost nobody'}).")
    note = (f"{kit.counted(total.size, 'people', seeds, burn)} The formula gives everyone the same chances. Here tastes and pickiness differ, so some are often "
            f"refused, and one sex can be short of singles. That is the long tail. {kit.WHISKERS}{missing}")
    out = board(x, [], "years after leaving home", "share still alone", ymax=1.0)
    return {"board": out | {"series": [kit.measured("the people", seen), kit.formula(law)]}, "say": say, "note": note, "n": [int(w.size) for w in seeds]}


A = {"key": "a", "label": "Chance that one says yes", "lo": 0.05, "hi": 1, "step": 0.05, "value": 0.5, "percent": True}
MET = {"key": "n", "label": "People met in an evening", "lo": 1, "hi": 20, "step": 1, "config": "love.n_meet"}
LOVE = Lesson(
    settings="love", look=look, build=build, check=check, derivations=["love.evening", "love.wait"],
    tries=[
        Try(lambda cfg: f"You go out and meet {num(cfg.love.n_meet)} people. You like each of them one time in two, and they like you one time in two. "
            "Out of 100 such evenings, how many end with a couple?",
            {"lo": 0, "hi": 100, "value": 50, "unit": "of 100"}, [A, MET], try_evening),
        Try(lambda cfg: f"Every single person has such an evening {often(cfg.love.p_search)}, and can also be met by others. "
            "How many days do they wait, on average?",
            {"lo": 1, "hi": 1000, "value": 500, "unit": "days"},
            [A, MET, {"key": "p", "label": "Evenings a year", "lo": 0.25, "hi": 6, "step": 0.25, "config": "love.p_search"}], try_wait)])
