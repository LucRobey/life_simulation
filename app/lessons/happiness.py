"""The happiness lesson (docs/MODEL.md C9.7): why doesn't more always feel better?"""
from __future__ import annotations

import math

import numpy as np

from lifesim.systems.happiness import happiness, satisfactions
from lifesim.systems.weights import need_weights

from .. import notions as N
from ..notions import S, board
from . import kit
from .kit import EPS, Lesson, Try, new, num, with_guess


def habit(cfg, A: float) -> float:
    """λ_a = λ0 (0.5 + A): the share of the gap one gets used to in a day (A3)."""
    return float(cfg.needs.lambda0) * (0.5 + A)


def half_used(cfg, A: float) -> int | None:
    """d* = ceil(ln 2 / -ln(1 - λ_a)): the first day on which half of the gap is gone."""
    lam = habit(cfg, A)
    return None if lam <= 0 else 1 if lam >= 0.5 else math.ceil(math.log(2) / -math.log1p(-lam) - EPS)


def felt(cfg, food: float, rest: float) -> tuple[float, float]:
    """(happiness out of 100, the plain weighted average) of an average adult who does not work: food met at
    `food`, the three other needs at `rest`, from the model's own happiness (A4)."""
    tr, one = N.traits(1), lambda v: np.array([float(v)])                                             # noqa: E731
    H = float(happiness(cfg, tr, one(0), one(food), one(rest), one(rest), one(rest))[0])
    w = float(need_weights(cfg, tr)["h"][0])
    return 100 * H, 100 * (w * food + (1 - w) * rest)


def look(cfg, run_dir, year) -> dict:
    yr, poor = kit.group(run_dir, "H_mean", "wealth_1")
    _, rich = kit.group(run_dir, "H_mean", "wealth_5")
    (_, few), (_, many) = kit.group(run_dir, "K_pc", "wealth_1"), kit.group(run_dir, "K_pc", "wealth_5")
    say = f"In year {int(yr[-1])}, happiness was {num(100 * poor[-1], 0)} out of 100 in the poorest fifth and {num(100 * rich[-1], 0)} in the richest"
    say += f", who owned {num(many[-1] / few[-1], 1)} times more." if few[-1] > 0 else "."
    return {"claim": "The first week, you admire the new sofa. A year later, you just sit on it.", "say": say,
            "board": board(yr, [("the richest fifth", rich), ("dashed: the poorest fifth", poor)], "year", "happiness: solid line, the richest fifth", xint=True, ymax=1.0)}


def build(cfg) -> list[dict]:
    H = r"H = "
    return [
        {"title": "Used to it", "rule": "comfort", "steps": [
            {"tex": "s_c = " + new(r"\frac{\kappa}{\kappa + a}"), "words": "comfort = what you have, compared with what you are used to",
             "say": "κ is what you own, a is what you are used to. Own exactly what you are used to, and comfort is one half."},
            {"tex": r"s_c = \frac{" + new("1") + r" + \kappa}{" + new("2") + r" + \kappa + a}", "words": "comfort = what you have, compared with what you are used to",
             "say": "The 1 and the 2 only matter for someone who owns nothing: comfort is then still one half, not a division by zero."},
            {"tex": r"a \leftarrow a + " + new(r"\lambda_a\,(\kappa - a)"), "words": "what you are used to moves, each day, a little towards what you have",
             "say": f"Every day closes {num(100 * habit(cfg, 0.5))} % of the gap, for a person of average ambition. The ambitious get used to things sooner."}]},
        {"title": "All the needs together", "rule": "happiness", "steps": [
            {"tex": H + new("s_h"), "words": "happiness = how well you eat", "say": "Start with one need. s = 1 is a need fully met, s = 0 not met at all."},
            {"tex": H + "s_h " + new(r"\times s_F \times s_c \times s_s"), "words": "happiness = how well you eat × rest × comfort × safety",
             "say": "The needs multiply. If one of them is near zero, so is the whole."},
            {"tex": H + new(r"s_h^{\,\omega_h}\, s_F^{\,\omega_F}\, s_c^{\,\omega_c}\, s_s^{\,\omega_s}"), "words": "happiness = food × rest × comfort × safety, each with its weight",
             "say": "Food weighs the most. The weights ω add up to one, so meeting every need at 0.8 gives a happiness of 0.8."},
            {"tex": H + r"s_h^{\,\omega_h}\, s_F^{\,\omega_F}\, s_c^{\,\omega_c}\, s_s^{\,\omega_s}\; " + new(r"(1 + j\, e)"),
             "words": "happiness = food × rest × comfort × safety, each with its weight, plus the joy of work",
             "say": "Work one enjoys adds a little. Adults also have a fifth need, a family, that works the same way."}]}]


def try_habit(cfg, settings, v, guess) -> dict:
    A = S(v, "A", 0.5)
    a0, k = (float(x) for x in settings["kappa"])
    d = half_used(cfg, A)
    x = np.arange(int(max(float(settings["days"]), 1.2 * (d or 0), 1.1 * guess)) + 1)
    used = 100 * (1 - (1 - habit(cfg, A)) ** x)
    if d is None:
        return {"answer": None, "say": "In this world nobody gets used to anything (λ₀ = 0).", "board": board(x, [("used to", used)], "days", "% of the gain", ymax=100)}
    s = lambda a: float(satisfactions(cfg, 0.0, 0.0, k, a, 0.0)[2])                                   # noqa: E731
    say = (f"After {d} days, half of the gain feels ordinary. If a home goes from {num(a0)} to {num(k)} in possessions, comfort jumps to "
           f"{num(s(a0))} on the first day and slides back to {num(s(k))}.")
    return {"answer": d, "say": say,
            "board": board(x, [("used to it", used)], "days since the change", "% of the gain you are used to", xint=True, ymax=100,
                           lines=[{"y": 50, "label": "half"}, *with_guess(guess, d, x[-1], " days", digits=0)])}


def try_weakest(cfg, settings, v, guess) -> dict:
    z, s = (min(max(S(v, k, d), 0.0), 1.0) for k, d in (("z", 0.1), ("s", 0.8)))
    x = np.linspace(0, 1, 101)
    both = np.array([felt(cfg, at, s) for at in x])
    answer, plain = felt(cfg, z, s)
    say = f"Happiness is {num(answer, 0)} out of 100. A plain average would have said {num(plain, 0)}: "
    say += "but an empty plate cannot be made up for by a soft chair." if answer < plain - 1 else "here the needs are met almost alike, so the two agree."
    return {"answer": answer, "say": say,
            "board": board(100 * x, [("happiness", both[:, 0]), ("dashed: a plain average", both[:, 1])], "how well one eats, out of 100", "happiness, out of 100", xint=True, ymax=100,
                           lines=[{"x": 100 * z, "label": ""}, *with_guess(guess, answer, 100, axis="y", digits=0)])}


def comforts(run_dir, burn: float) -> dict:
    """Possessions per member and what one is used to, one row per home and year (from its first member)."""
    y = kit.late(kit.yearly(run_dir, ["year", "hh", "K_pc", "aspiration"]), burn)
    if not y["hh"].size:
        return {"k": np.zeros(0), "a": np.zeros(0)}
    first = np.unique(y["year"].astype(np.int64) * (int(y["hh"].max()) + 1) + y["hh"], return_index=True)[1]
    return {"k": y["K_pc"][first].astype(float), "a": y["aspiration"][first].astype(float)}


def check(cfg, runs, settings, burn: float) -> dict:
    """Comfort satisfaction by possessions per member, over the 1/2 of someone used to what they have (C9.7)."""
    seeds, missing = kit.gather(runs, lambda run_dir: comforts(run_dir, burn))
    k, a = (np.concatenate([h[c] for h in seeds]) for c in ("k", "a"))
    least = int(settings["min_homes"])
    if k.size < least:
        raise LookupError("This run is too short: too few homes after the burn-in.")
    comfort = lambda k, a: satisfactions(cfg, 0.0, 0.0, k, a, 0.0)[2]                                 # noqa: E731
    seen = kit.binned(settings["bins"], [(h["k"], comfort(h["k"], h["a"])) for h in seeds], least)
    usual = float(np.median(a))
    never = kit.binned(settings["bins"], [(h["k"], comfort(h["k"], usual)) for h in seeds], least)["y"]
    lo, hi = np.quantile(k, [0.1, 0.9])
    c = comfort(k, a)
    say = (f"The tenth of homes that own the most have {num(k[k >= hi].mean() / max(k[k <= lo].mean(), 1e-9), 0)} times more than the tenth that own the least. "
           f"Their comfort: {num(c[k >= hi].mean())} against {num(c[k <= lo].mean())}.")
    note = (f"{kit.counted(k.size, 'home-years', seeds, burn)} The formula says one half for whoever is used to what they have. The dashed line is the comfort they would "
            f"feel if everyone were used to what the middle home owns ({num(usual)}). {kit.WHISKERS}{missing}")
    out = board(seen["x"], [], "possessions per member", "comfort", xint=True, ymax=1.0, lines=[{"y": 0.5, "label": "the formula: one half"}])
    return {"board": out | {"series": [kit.measured("the homes", seen, dots=True), kit.formula(never, "dashed: if nobody got used to it")]},
            "say": say, "note": note, "n": seen["n"]}


HAPPINESS = Lesson(
    settings="happiness", look=look, build=build, check=check, derivations=["happiness.habit", "happiness.weakest"],
    tries=[
        Try("Overnight, a home owns twice as much, for good. At first it is wonderful. "
            "After how many days is half of the gain simply what they are used to?",
            {"lo": 1, "hi": 1000, "value": 500, "unit": "days"},
            [{"key": "A", "label": "Ambition", "lo": 0, "hi": 1, "step": 0.05, "value": 0.5}], try_habit),
        Try("Someone is well rested, comfortable and safe: 80 out of 100 for each. But they hardly eat: 10 out of 100. "
            "How happy are they, out of 100?",
            {"lo": 0, "hi": 100, "value": 60, "unit": "of 100"},
            [{"key": "z", "label": "How well they eat", "lo": 0, "hi": 1, "step": 0.05, "value": 0.1, "percent": True},
             {"key": "s", "label": "All the rest", "lo": 0, "hi": 1, "step": 0.05, "value": 0.8, "percent": True}], try_weakest)])
