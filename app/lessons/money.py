"""The money lesson (docs/MODEL.md C9.2): what is one more coin worth?"""
from __future__ import annotations

import numpy as np

from .. import notions as N
from ..notions import S, board
from . import kit
from .kit import Lesson, Try, new, num, with_guess


def times_less(cfg, days):
    """v(0) / v(x) = (e^x - (1 - s_floor)) / s_floor, x = days of food saved per member / N_sec:
    how many times less one more coin kept is worth than the first one. None when s_floor = 0."""
    floor = float(cfg.needs.s_floor)
    return None if floor <= 0 else (np.exp(np.asarray(days, float) / float(cfg.needs.N_sec)) - (1.0 - floor)) / floor


def food_share(cfg, M: float, n: float, price: float) -> float:
    """The share of the day's money M that n members spend on food, from the household's own solver (A5)."""
    return N.household(cfg, {"n": n, "p_food": price}, M)["food"] / M


def look(cfg, run_dir, year) -> dict:
    yr, poor = kit.group(run_dir, "lambda_mean", "wealth_1")
    _, rich = kit.group(run_dir, "lambda_mean", "wealth_5")
    say = (f"In year {int(yr[-1])}, one more coin was worth {num(poor[-1])} to the middle person of the poorest fifth and "
           f"{num(rich[-1])} to the one of the richest fifth.")
    if rich[-1] > 0 and poor[-1] > 1.05 * rich[-1]:
        say += f" The same coin, {num(poor[-1] / rich[-1], 1)} times more precious."
    return {"claim": "A coin found on the road makes a poor person's day. A rich one may not bend down for it.", "say": say,
            "board": board(yr, [("the poorest fifth", poor), ("dashed: the richest fifth", rich)], "year", "a coin's worth: the poorest fifth", xint=True)}


def build(cfg) -> list[dict]:
    floor, days = float(cfg.needs.s_floor), float(cfg.needs.N_sec)
    return [
        {"title": "What savings feel like", "rule": "security", "steps": [
            {"tex": r"s_s = 1 - " + new(r"e^{-m}"), "words": "feeling safe = everything, minus a worry that melts as money is kept",
             "say": "Money kept calms a worry. Each coin removes a share of what is left of it, so the first ones do the most."},
            {"tex": r"s_s = 1 - e^{-m / " + new(r"(n\, N_{sec}\, p)") + "}",
             "words": "feeling safe = everything, minus a worry that melts as days of food are saved for each member",
             "say": f"What counts is not coins but days of food for each of the n members. Here N_sec = {num(days)} days calm most of it."},
            {"tex": r"s_s = 1 - " + new(r"(1 - s_{floor})") + r"\, e^{-m / (n\, N_{sec}\, p)}",
             "words": "feeling safe = everything, minus a smaller worry that melts as days of food are saved for each member",
             "say": f"Even with nothing, one still feels partly safe: s_floor = {num(floor)}."}]},
        {"title": "One day's money, three uses", "rule": "spending", "steps": [
            {"tex": new(r"p\,\textstyle\sum f_i") + r" = M", "words": "food = the money of the day",
             "say": "A home has M coins today. It buys f days of food for each member, at the price p."},
            {"tex": r"p\,\textstyle\sum f_i " + new(r"+\ p_c\, c + m'") + " = M", "words": "food + comfort + money kept = the money of the day",
             "say": "What is left buys comfort c, or is kept for tomorrow (m′)."},
            {"tex": new(r"\max \textstyle\sum_i \ln H_i") + r"\quad p\,\textstyle\sum f_i + p_c\, c + m' = M",
             "words": "food + comfort + money kept = the money of the day, split so that the home is as happy as it can be",
             "say": "The home looks for the split that makes its members happiest together."},
            {"tex": r"\text{worth of a coin in food} = \text{in comfort} = \text{kept} = " + new(r"\lambda"),
             "words": "the last coin is worth the same in food, in comfort and in the purse",
             "say": "At the best split, moving one coin from one use to another gains nothing. That common worth is λ: how precious money is in this home."}]}]


def try_coin(cfg, settings, v, guess) -> dict:
    days = max(0.0, S(v, "days", 30))
    answer = times_less(cfg, days)
    x = np.linspace(0, max(float(settings["days"]), days), 121)
    if answer is None:
        return {"answer": None, "say": "In this world someone with nothing feels no safety at all (s_floor = 0): the first coin has no equal.",
                "board": board(x, [], "days of food saved per member", "times less worth")}
    y, answer = times_less(cfg, x), float(answer)
    span = max(float(y[-1]), guess)
    return {"answer": answer,
            "say": f"With {num(days)} days of food saved, the same coin is worth {num(answer, 1)} times less than to someone with nothing.",
            "board": board(x, [("a coin is worth this many times less", y)], "days of food saved per member",
                           "how many times less a coin is worth", xint=True,
                           lines=[{"x": days, "label": ""}, *with_guess(guess, answer, span, " times", "y", 1)])}


def try_share(cfg, settings, v, guess) -> dict:
    n, M, p = max(1, round(S(v, "n", 3))), max(1.0, S(v, "M", 50)), S(v, "p", 1.0)
    x = np.linspace(1, max(float(settings["m_max"]), M), 100)
    y = np.array([100 * food_share(cfg, m, n, p) for m in x])
    answer = 100 * food_share(cfg, M, n, p)
    say = (f"{n} {'member' if n == 1 else 'members'} eat {num(n * p)} coins of food, whatever they have. Out of {num(M)} coins, that is {num(answer, 0)} %."
           if M > n * p else f"{num(M)} coins cannot feed everyone here ({num(n * p)} are needed), so all of it goes on food.")
    return {"answer": answer, "say": say,
            "board": board(x, [("share spent on food", y)], "coins of the day M", "% of the money spent on food", xint=True, ymax=100,
                           lines=[{"x": M, "label": ""}, *with_guess(guess, answer, 100, " %", "y", 0)])}


def check(cfg, runs, settings, burn: float) -> dict:
    """The share of the income spent on food against rho, over min(1, 1 / rho) (C9.2)."""
    def read(run_dir):
        h = kit.late(kit.homes(run_dir), burn)
        if not np.isfinite(h["food"]).any() and h["rho"].size:
            raise LookupError("This run was made before homes logged their food: this check needs it.")
        return h

    seeds, missing = kit.gather(runs, read)
    rho, food = (np.concatenate([h[k] for h in seeds]) for k in ("rho", "food"))
    if not rho.size:
        raise LookupError("This run is too short: no home has lived a whole year after the burn-in.")
    least, share = int(settings["min_homes"]), lambda h: np.minimum(1.0, 1.0 / np.maximum(h["rho"], 1e-9))
    seen = kit.binned(settings["bins"], [(h["rho"], h["food"]) for h in seeds], least)
    law = kit.binned(settings["bins"], [(h["rho"], share(h)) for h in seeds], least)["y"]
    gap = np.nanmax(np.abs(seen["y"] - law)) if np.isfinite(seen["y"]).any() else np.nan
    poor, rich = rho < 1.2, rho >= 2
    part = lambda m: f"{num(100 * float(np.nanmean(food[m])), 0)} %" if m.sum() >= least else f"(fewer than {least} homes)"   # noqa: E731
    say = (f"Homes that can buy less than 1.2 days of food per member spend {part(poor)} of their income on it. "
           f"Those that can buy 2 days or more: {part(rich)}.")
    note = (f"{kit.counted(rho.size, 'home-years', seeds, burn)} "
            + (f"The formula and the world differ by at most {num(100 * gap, 1)} points. " if np.isfinite(gap) else "")
            + "Nobody wrote this law: it comes from plates that can be full and wishes that cannot. "
            f"{kit.WHISKERS}{missing}")
    out = board(seen["x"], [], "days of food per member the income buys", "share of the income spent on food", ymax=1.0)
    return {"board": out | {"series": [kit.measured("the homes", seen, dots=True), kit.formula(law)]}, "say": say, "note": note, "n": seen["n"]}


MONEY = Lesson(
    settings="money", look=look, build=build, check=check, derivations=["money.coin", "money.share"],
    tries=[
        Try("One person has nothing saved. Another has 30 days of food in the purse. Both find the same coin and keep it. "
            "How many times less is it worth to the second?",
            {"lo": 1, "hi": 20, "value": 2, "unit": "times", "step": 0.1},
            [{"key": "days", "label": "Days of food saved", "lo": 0, "hi": 60, "step": 1, "value": 30}], try_coin),
        Try("Three people live together and a day of food costs 1 coin each. With 5 coins for the day, 60 % goes on food. "
            "What share goes on food in a home of three with 50 coins?",
            {"lo": 0, "hi": 100, "value": 50, "unit": "%"},
            [{"key": "M", "label": "Coins of the day", "lo": 1, "hi": 200, "step": 1, "value": 50},
             {"key": "n", "label": "People at home", "lo": 1, "hi": 8, "step": 1, "value": 3},
             {"key": "p", "label": "Price of a day of food", "lo": 0.2, "hi": 4, "step": 0.1, "value": 1}], try_share)])
