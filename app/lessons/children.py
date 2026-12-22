"""The children lesson (docs/MODEL.md C9.6): why have one more?"""
from __future__ import annotations

import numpy as np

from lifesim.systems import births

from .. import notions as N
from ..notions import S, board
from . import kit
from .kit import Lesson, Try, new, num, with_guess
from .school import patience

MOST = 12            # nobody on the board weighs a thirteenth child


def next_child(cfg, settings, lam: float, delta: float, price: float) -> tuple[np.ndarray, np.ndarray]:
    """(joy, cost) of one more child for parents who already have n = 0, 1, 2... under 13 (A12): food and care are the cost."""
    n = np.arange(MOST + 1)
    two = lambda v: np.broadcast_to(np.asarray(v, float), (2, n.size)).copy()                       # noqa: E731
    tr = np.stack([N.traits(n.size), N.traits(n.size)])
    ages = np.array(settings["ages"], float)[:, None]
    joy, food, care = births.birth_utility_terms(cfg, np.full(n.size, lam), price, two(n), two(delta), tr, two(settings["skill"]),
                                                 two(ages), two(cfg.care.c0 * n / 2))
    return joy, food - care


def look(cfg, run_dir, year) -> dict:
    d = kit.totals(run_dir, "births")
    yr, rate = d["year"], 1000 * d["births"] / np.maximum(d["pop"], 1)
    hi, lo = int(np.argmax(rate)), int(np.argmin(rate))
    say = (f"In year {int(yr[hi])}, {num(d['births'][hi])} children were born among {num(d['pop'][hi])} people. "
           f"In year {int(yr[lo])}, {num(d['births'][lo])} among {num(d['pop'][lo])}. Same world, same rules, another moment.")
    return {"claim": "“Shall we have another one?” Every couple asks it, and answers with what it has.", "say": say,
            "board": board(yr, [("births", rate)], "year", "births for 1,000 people", xint=True)}


def build(cfg) -> list[dict]:
    fc = cfg.family
    if fc.birth_mode != "decision":
        raise LookupError("In this world births do not depend on the parents' balance: this lesson has nothing to show.")
    return [
        {"title": "Weighing one more child", "rule": "children", "steps": [
            {"tex": r"\Delta U = " + new(r"\text{joy}_n"), "words": "one more child = the joy it brings",
             "say": f"Parents want a family, some more than others. The first child fills most of the wish: without any, it is {num(100 * fc.s_f0)} % filled."},
            {"tex": r"\Delta U = \text{joy}_n " + new(r"\times \text{years to live}"), "words": "one more child = the joy it brings, for as long as the parents live",
             "say": "A child is not a treat for one day. The joy lasts, and patient parents feel more of it from here."},
            {"tex": r"\Delta U = \text{joy}_n \times \text{years to live} " + new(r"-\ \lambda\, p \times 18 \text{ years}"),
             "words": "one more child = a lasting joy − eighteen years of food",
             "say": "One more mouth, at today's price of food p. It weighs λ for each coin: more in a poor home."},
            {"tex": r"\Delta U = \text{joy}_n \times \text{years to live} - \lambda\, p \times 18 \text{ years} " + new(rf"-\ \text{{care}} \times {num(cfg.care.a_care)} \text{{ years}}"),
             "words": "one more child = a lasting joy − eighteen years of food − the years of care",
             "say": f"Until {num(cfg.care.a_care)}, a child needs care. It tires the parents and takes time from their work."},
            {"tex": new(r"P(\text{birth}) = p_{max}\, \sigma(\Delta U)"), "words": "the better the balance, the likelier a birth",
             "say": f"A couple that clearly wants a child has one with a chance of {num(100 * fc.p_max)} % a year. A poor balance makes it rare, not impossible."}]},
        {"title": "When they leave", "rule": "gifts", "steps": [
            {"tex": r"\text{gift} = " + new(r"\frac{M}{n}"), "words": "gift = one share of the home's money", "say": "A child who leaves home could take an equal share of what the n members own."},
            {"tex": r"\text{gift} = " + new(r"\bar\alpha") + r"\, \frac{M}{n}", "words": "gift = how much the parents care × one share of the home's money",
             "say": "They receive the part of it that their parents' heart allows: α, averaged over both. Possessions are shared the same way."}]}]


def try_years(cfg, settings, v, guess) -> dict:
    gamma, years = patience(cfg, S(v, "P", 0.5)), max(1, round(S(v, "T", 18)))
    x = np.arange(years + 1)
    y = births.annuity(gamma, x)
    answer = float(y[-1])
    return {"answer": answer,
            "say": f"Each year counts {num(100 * (1 - gamma), 1)} % less than the one before, so {years} years weigh like {num(answer, 1)} years of today.",
            "board": board(x, [("what they weigh today", y), ("dashed: if every year counted the same", x)], "years ahead", "years of today", xint=True, ymax=max(years, guess),
                           lines=with_guess(guess, answer, max(years, guess), axis="y", digits=1))}


def try_stop(cfg, settings, v, guess) -> dict:
    lam, price = max(1e-4, S(v, "lam", 0.05)), S(v, "p", 1.2)
    joy, cost = next_child(cfg, settings, lam, S(v, "delta", 0.5), price)
    lose = np.flatnonzero(joy <= cost)
    answer = int(lose[0]) if lose.size else None
    last = min(MOST, max(int(settings["n_max"]), int(np.ceil(guess)), (answer or 0) + 1))
    x = np.arange(last + 1)
    say = ("Even the first child costs more than the joy it brings: they lean towards none." if answer == 0 else
           f"The joy wins until {'one child is' if answer == 1 else f'{answer} children are'} there. The next one would cost more than it brings." if answer else
           f"With this wish and these prices, joy still wins at {MOST} children.")
    top = 1.2 * float(joy[0]) if answer != 0 else 1.2 * float(cost[0])
    lines = [] if answer is None else with_guess(guess, answer, last)
    return {"answer": answer, "say": say,
            "board": board(x, [("the joy of the next child", joy[:last + 1]), ("dashed: its cost, food and care", kit.below(cost[:last + 1], top))], "children already there",
                           "the joy of the next child", xint=True, ymax=top, lines=lines)}


def couples(run_dir, cfg, burn: float) -> dict:
    """Couple-years whose woman is of an age to have a child during the whole next year: children already there, the
    births of the next year, and the births A12 expects from this year's state (one first birth, or births with the wait of D-021)."""
    traits = list("IDAWPCG")
    y = kit.yearly(run_dir, ["year", "id", "sex", "age", "partner", "n_children", "lambda_mean", "care_mean", "skill", "edu", "g_d_child", *traits])
    tot = kit.totals(run_dir, "p_food")
    fc, year = cfg.family, y["year"].astype(np.int64)
    end = int(year.max())
    she = np.flatnonzero((year >= burn) & (year < end) & (y["sex"] == 0) & (y["partner"] >= 0)
                         & (y["age"] >= fc.birth_age_min) & (y["age"] < fc.birth_age_max - 1))
    people = int(max(y["id"].max(), y["partner"].max())) + 1
    key = year * people + y["id"]
    o = np.argsort(key, kind="mergesort")
    want = year[she] * people + y["partner"][she].astype(np.int64)
    j = np.clip(np.searchsorted(key[o], want), 0, key.size - 1)
    both = key[o][j] == want
    she, he = she[both], o[j[both]]
    two = lambda c: np.stack([y[c][she], y[c][he]]).astype(float)                                     # noqa: E731
    tr = np.stack([np.column_stack([y[c][who] for c in traits]) for who in (she, he)])
    price = np.interp(year[she], tot["year"], tot["p_food"])
    dU = births.birth_utility(cfg, y["lambda_mean"][she].astype(float), price, two("n_children"), 1 / (1 + np.exp(-two("g_d_child"))),
                              tr, two("skill"), two("age"), two("care_mean"), two("edu"))
    P = 365 * births.birth_probability(cfg, dU)
    n = y["n_children"][she].astype(np.int64)
    expected = np.where(n > 0, P / (1 + P * fc.get("birth_gap", 0) / 365.0), 1 - np.exp(-P))
    e = kit.events(run_dir, ["birth"], ["other"])
    born = np.sort((e["day"] // 365 - 1).astype(np.int64) * people + e["other"].astype(np.int64))      # filed under the year before
    mine = key[she]
    return {"n": n, "births": (np.searchsorted(born, mine, "right") - np.searchsorted(born, mine, "left")).astype(float), "expected": expected}


def check(cfg, runs, settings, burn: float) -> dict:
    """Births per couple and year by number of children already there, over the mean of A12's own prediction (C9.6)."""
    if cfg.family.birth_mode != "decision":
        raise LookupError("In this world births do not depend on the parents' balance: there is nothing to compare.")
    seeds, missing = kit.gather(runs, lambda run_dir: couples(run_dir, cfg, burn))
    least, kids = int(settings["min_couples"]), int(settings["kids"])
    edges = np.arange(kids + 2) - 0.5
    seen = kit.binned(edges, [(c["n"], c["births"]) for c in seeds], least)
    law = kit.binned(edges, [(c["n"], c["expected"]) for c in seeds], least)["y"]
    total = sum(c["n"].size for c in seeds)
    if not np.isfinite(seen["y"]).any():
        raise LookupError("This run is too short or too small: too few couples after the burn-in.")
    say = " ".join(f"{who}: {num(100 * seen['y'][k], 0)} births a year for 100 couples (formula: {num(100 * law[k], 0)})."
                   for k, who in enumerate(("No child yet", "One child", "Two children")) if np.isfinite(seen["y"][k]))
    note = (f"{kit.counted(total, 'couple-years', seeds, burn)} The formula reads each couple's own state at the end of a year and is compared with the births "
            f"of the next one. {kit.WHISKERS}{missing}")
    out = board(seen["x"], [], "children already there", "births per couple and year", xint=True, ymax=1.05 * float(np.nanmax(seen["hi"])))
    return {"board": out | {"series": [kit.measured("the couples", seen, dots=True), kit.formula(law)]}, "say": say, "note": note, "n": seen["n"]}


CHILDREN = Lesson(
    settings="children", look=look, build=build, check=check, derivations=["children.years", "children.stop"],
    tries=[
        Try("A child eats at home for 18 years. But a year far away weighs less than this one, about 5 % less for each year of wait. "
            "Seen from today, how many years do the 18 weigh?",
            {"lo": 0, "hi": 18, "value": 16, "unit": "years", "step": 0.5},
            [{"key": "P", "label": "Patience", "lo": 0, "hi": 1, "step": 0.05, "value": 0.5},
             {"key": "T", "label": "Years", "lo": 1, "hi": 60, "step": 1, "value": 18}], try_years),
        Try("Two parents of 28 and 30, average in everything. A coin is worth 0.05 at home, a little less than usual. "
            "After how many children does the next one cost more than the joy it brings?",
            {"lo": 0, "hi": 8, "value": 4, "unit": "children"},
            [{"key": "lam", "label": "What a coin is worth at home", "lo": 0.01, "hi": 0.25, "step": 0.01, "value": 0.05},
             {"key": "delta", "label": "Wish for children", "lo": 0, "hi": 1, "step": 0.05, "value": 0.5},
             {"key": "p", "label": "Price of a day of food", "lo": 0.2, "hi": 4, "step": 0.1, "value": 1.2}], try_stop)])
