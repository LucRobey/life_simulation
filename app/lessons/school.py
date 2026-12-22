"""The school lesson (docs/MODEL.md C9.4): when is a diploma worth its price?"""
from __future__ import annotations

import numpy as np

from lifesim.systems import education

from .. import notions as N
from ..notions import S, board
from . import kit
from .kit import Lesson, Try, new, num, with_guess


def patience(cfg, P):
    """γ, the yearly patience of the trait P (A6)."""
    return cfg.effort.gamma_min + (cfg.effort.gamma_max - cfg.effort.gamma_min) * P


def breakeven(cfg, alpha: float, gamma: float) -> float:
    """(λ/λ̄)*: how many times the usual a coin may be worth to parents who still lean towards secondary school."""
    ed = cfg.education
    b = ed.kappa_E * cfg.economy.Phi * cfg.prices.p_food * ed.e_bar
    return float(alpha * b * education.annuity(gamma, cfg.life.R - ed.age1 - ed.T1) / (ed.c1 * education.annuity(gamma, ed.T1)))


def chance(cfg, dU):
    """The probability of enrolling (A14)."""
    return 1.0 / (1.0 + np.exp(np.clip(-np.asarray(dU, float) / cfg.education.s_e, -50, 50)))


def look(cfg, run_dir, year) -> dict:
    d = kit.totals(run_dir, "diploma_share")
    yr, share = d["year"], d["diploma_share"]
    ok = np.flatnonzero(np.isfinite(share))
    if not ok.size:
        raise LookupError("This run has no adults to count diplomas on.")
    a, b = ok[0], ok[-1]
    say = (f"In year {int(yr[a])}, {num(100 * share[a], 0)} % of the adults had a diploma. In year {int(yr[b])}: {num(100 * share[b], 0)} %. "
           "Nobody decided that number: each home made up its own mind.")
    return {"claim": "At fifteen, a child can stay at school. It costs a little every day, and pays much later.", "say": say,
            "board": board(yr, [("adults with a diploma", share)], "year", "share of adults with a diploma", xint=True, ymax=1.0)}


def build(cfg) -> list[dict]:
    ed = cfg.education
    bonus = ed.kappa_E * cfg.economy.Phi * cfg.prices.p_food * ed.e_bar
    return [
        {"title": "What the parents weigh", "rule": "school", "steps": [
            {"tex": r"\Delta U = " + new(r"b \times \text{working years}"), "words": "worth of school = what a diploma adds to each day's pay × the working years",
             "say": f"A diploma adds about b = {num(bonus)} coin to every day of work, until retirement. Far years count a little less."},
            {"tex": r"\Delta U = " + new(r"\bar\alpha\, \bar\lambda") + r"\, b \times \text{working years}",
             "words": "worth of school = how much the child counts × what a coin is usually worth × what a diploma adds × the working years",
             "say": "But the child will earn it, not the parents. They feel it as much as they care, and count each coin at its usual worth. A bar marks an average."},
            {"tex": r"\Delta U = \bar\alpha\, \bar\lambda\, b \times \text{working years} " + new(r"-\ \lambda\, c \times \text{school years}"),
             "words": "worth of school = what the child gains, as the parents feel it − what the school costs them, at the worth of their own coins",
             "say": f"The school costs c = {num(ed.c1)} coin a day for {num(ed.T1)} years. To a poor home each of those coins is precious: λ is high."},
            {"tex": new(r"P(\text{school}) = \sigma\!\left(\frac{\Delta U}{s_e}\right)"), "words": "the better the balance, the likelier the child goes",
             "say": "The balance is a leaning, not an order: at ΔU = 0 the child goes one time in two."}]},
        {"title": "Passing the years", "rule": "school", "steps": [
            {"tex": "q = " + new(r"\sigma(I - I_{th})"), "words": "chance to pass a year = higher for the intelligent",
             "say": f"The chance to pass a year climbs with intelligence I. At I = {num(ed.I_th)} it is one in two."},
            {"tex": r"q = \sigma\!\left(\frac{I - I_{th}}{" + new("s_{pass}") + r"}\right)", "words": "chance to pass a year = climbs quickly around the threshold",
             "say": f"s_pass = {num(ed.s_pass)} makes the climb steep. A failed year ends school, and the price paid is lost."}]}]


def try_price(cfg, settings, v, guess) -> dict:
    alpha, gamma = S(v, "alpha", 0.5), patience(cfg, S(v, "P", 0.5))
    answer = breakeven(cfg, alpha, gamma)
    bar = float(settings["lam_bar"])
    x = np.linspace(0, max(float(settings["ratio_max"]), 1.2 * answer, 1.2 * guess), 121)
    y = chance(cfg, education.enrol_utility(cfg, 1, x * bar, bar, alpha, gamma))
    say = f"They lean towards school as long as a coin is worth less than {num(answer, 1)} times the usual."
    if answer > 2:
        say += " A small gain over a whole life outweighs a price paid for a few years."
    return {"answer": answer, "say": say,
            "board": board(x, [("chance that the child goes", y)], "a coin's worth to the parents, times the usual (poor →)", "chance of going to school",
                           ymax=1.0, lines=[{"y": 0.5, "label": "one in two"}, *with_guess(guess, answer, x[-1], digits=1)])}


def try_finish(cfg, settings, v, guess) -> dict:
    I, years = S(v, "I", 0.3), max(1, round(S(v, "T", float(cfg.education.T1))))
    q = float(education.pass_probability(cfg, I))
    x = np.arange(years + 1)
    answer = 100 * q ** years
    return {"answer": answer, "say": f"Each year is passed {num(100 * q, 0)} times in 100. After {years} {'year' if years == 1 else 'years'} in a row, {num(answer, 0)} in 100 are left.",
            "board": board(x, [("still at school", 100 * q ** x)], "years passed", "out of 100 who started", xint=True, ymax=100,
                           lines=with_guess(guess, answer, 100, axis="y", digits=0))}


def fifteen(run_dir, cfg) -> dict:
    """Every child of 15 at the end of a year, living with adults: r = λ/λ̄ of the home, enrolled or not, the
    chance A14 gives with its parents' own altruism and patience, intelligence, and finished by 18 (NaN: not known)."""
    y = kit.yearly(run_dir, ["year", "id", "hh", "age", "lambda_mean", "school", "edu", "I", "P", "g_altruism"])
    year, age = y["year"].astype(np.int64), y["age"]
    span = int(y["hh"].max()) + 1
    home = year * span + y["hh"]
    kid = np.flatnonzero((age >= 15) & (age < 16))
    grown = np.flatnonzero(age >= cfg.life.adult_age)
    at, inv = np.unique(home[grown], return_inverse=True)
    count = np.bincount(inv, minlength=at.size)
    alpha = np.bincount(inv, weights=1 / (1 + np.exp(-y["g_altruism"][grown])), minlength=at.size) / np.maximum(count, 1)
    gamma = np.bincount(inv, weights=patience(cfg, y["P"][grown]), minlength=at.size) / np.maximum(count, 1)
    # λ̄: the median over the homes with someone at work, year by year
    work = np.flatnonzero((age >= cfg.life.adult_age) & (age < cfg.life.R) & (y["school"] == 0))
    first = work[np.unique(home[work], return_index=True)[1]]
    usual = np.full(int(year.max()) + 1, np.nan)
    order = first[np.argsort(year[first], kind="mergesort")]
    for part in np.split(order, np.flatnonzero(np.diff(year[order])) + 1):
        if part.size:
            usual[year[part[0]]] = np.median(y["lambda_mean"][part])
    pos = np.clip(np.searchsorted(at, home[kid]), 0, max(at.size - 1, 0))
    ok = (at[pos] == home[kid]) & (usual[year[kid]] > 0) if at.size else np.zeros(kid.size, bool)
    kid, pos = kid[ok], pos[ok]
    lam, bar = y["lambda_mean"][kid], usual[year[kid]]
    dU = education.enrol_utility(cfg, 1, lam, bar, alpha[pos], gamma[pos])
    # three years later: the same person at 18
    people = int(y["id"].max()) + 1
    key = year * people + y["id"]
    o = np.argsort(key, kind="mergesort")
    later = key[kid] + int(cfg.education.T1) * people
    j = np.clip(np.searchsorted(key[o], later), 0, key.size - 1)
    there = key[o][j] == later
    done = np.where(there, y["edu"][o][j] >= 1, np.nan)
    return {"year": year[kid], "r": lam / bar, "enrolled": (y["school"][kid] == 1).astype(float), "chance": chance(cfg, dU),
            "I": y["I"][kid], "done": done.astype(float)}


def check(cfg, runs, settings, burn: float) -> dict:
    """The share of children enrolled at 15 against λ/λ̄, over the chance of A14 (C9.4)."""
    ed = cfg.education
    if not ed.enabled or ed.age1 != 15:
        raise LookupError("In this world school does not start at 15: there is nothing to compare.")
    seeds, missing = kit.gather(runs, lambda run_dir: kit.late(fifteen(run_dir, cfg), burn))
    least = int(settings["min_people"])
    all_ = {k: np.concatenate([h[k] for h in seeds]) for k in seeds[0]}
    if all_["r"].size < least:
        raise LookupError("This run is too short: too few children turned 15 after the burn-in.")
    seen = kit.binned(settings["bins"], [(h["r"], h["enrolled"]) for h in seeds], least)
    law = kit.binned(settings["bins"], [(h["r"], h["chance"]) for h in seeds], least)["y"]
    pct = lambda m: f"{num(100 * float(all_['enrolled'][m].mean()), 0)} %" if m.sum() >= least else f"(fewer than {least} children)"   # noqa: E731
    say = (f"Where a coin is worth less than twice the usual, {pct(all_['r'] < 2)} of the children go to school. "
           f"Where it is worth more than four times the usual: {pct(all_['r'] >= 4)}. ")
    low = (all_["I"] < settings["low_I"]) & (all_["enrolled"] == 1) & np.isfinite(all_["done"])
    if low.sum() >= least:
        q3 = education.pass_probability(cfg, all_["I"][low]) ** ed.T1
        say += (f"Of those with intelligence below {num(settings['low_I'])} who went, {num(100 * float(all_['done'][low].mean()), 0)} % finished "
                f"(formula: {num(100 * float(q3.mean()), 0)} %).")
    note = (f"{kit.counted(all_['r'].size, 'children', seeds, burn)} The dashed line uses each child's own parents. Parents decide on one day, and the board "
            f"only knows a coin's worth over the year, which blurs it. {kit.WHISKERS}{missing}")
    out = board(seen["x"], [], "a coin's worth at home, times the usual (poor →)", "share who go to school at 15", ymax=1.0)
    return {"board": out | {"series": [kit.measured("the children", seen, dots=True), kit.formula(law)]}, "say": say.strip(), "note": note, "n": seen["n"]}


SCHOOL = Lesson(
    settings="school", look=look, build=build, check=check, derivations=["school.price", "school.finish"],
    tries=[
        Try("Two parents care about their child as much as most do. School costs them a little every day for three years. "
            "The poorer they are, the more each coin hurts. How many times the usual can a coin be worth to them before they lean towards no?",
            {"lo": 0, "hi": 10, "value": 2, "unit": "times", "step": 0.1},
            [{"key": "alpha", "label": "How much they care", "lo": 0, "hi": 1, "step": 0.05, "value": 0.5},
             {"key": "P", "label": "Their patience", "lo": 0, "hi": 1, "step": 0.05, "value": 0.5}], try_price),
        Try(lambda cfg: f"A child of modest intelligence (0.3) passes each year {num(100 * float(education.pass_probability(cfg, 0.3)), 0)} times in 100. "
            f"A failed year ends school. Out of 100 such children, how many finish the {num(cfg.education.T1)} years?",
            {"lo": 0, "hi": 100, "value": 70, "unit": "of 100"},
            [{"key": "I", "label": "Intelligence", "lo": 0, "hi": 1, "step": 0.05, "value": 0.3},
             {"key": "T", "label": "Years of school", "lo": 1, "hi": 7, "step": 1, "config": "education.T1"}], try_finish)])
