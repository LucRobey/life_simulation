"""The work lesson (docs/MODEL.md C9.3): why do some people work harder?"""
from __future__ import annotations

import numpy as np

from lifesim.systems import labor
from lifesim.systems.weights import need_weights

from .. import notions as N
from ..notions import S, board
from . import kit
from .kit import Lesson, Try, new, num, with_guess

GRID = np.linspace(0, 1, 501)


def balance(cfg, lam: float, skill: float, age: float, D: float) -> dict:
    """The model's own effort utility (A6) on a fine grid: the best effort e*, and what one more bit of
    effort brings and costs at each level (their slopes; NaN beyond exhaustion)."""
    tr = N.traits(1, D=D)
    U = labor.effort_utilities(cfg, np.array([lam]), np.array([skill]), tr, np.array([float(age)]), GRID)[0]
    k = cfg.needs.k0 * (1.5 - D)
    tired = float(need_weights(cfg, tr)["F"][0]) * labor.fatigue_cost(cfg, labor.fatigue_star(cfg, k, GRID, 0.0))
    ok = np.isfinite(U)
    U_ = np.where(ok, U, np.nan)
    return {"best": float(GRID[np.nanargmax(U_)]), "gain": np.gradient(U_ - tired, GRID), "cost": -np.gradient(np.where(ok, tired, np.nan), GRID)}


def look(cfg, run_dir, year) -> dict:
    yr, mid = kit.group(run_dir, "effort_mean", "age_2")
    (_, lo), (_, hi) = (kit.group(run_dir, "effort_mean", "age_2", q) for q in ("q10", "q90"))
    say = (f"In year {int(yr[-1])}, among young adults (18 to 39), one in ten gave less than {num(100 * lo[-1], 0)} % of a full effort, "
           f"and one in ten {'gave everything' if hi[-1] > 0.995 else f'more than {num(100 * hi[-1], 0)} %'}. The middle one gave {num(100 * mid[-1], 0)} %.")
    return {"claim": "Two neighbours, the same job. One comes home early, the other stays until dark.", "say": say,
            "board": board(yr, [("the middle young adult", mid)], "year", "effort of young adults", xint=True, ymax=1.0,
                           band={"lo": N.clean(lo), "hi": N.clean(hi), "label": "8 people in 10"})}


def build(cfg) -> list[dict]:
    kS, kE, dS = float(cfg.economy.kappa_S), float(cfg.education.kappa_E), float(cfg.skill.delta_S)
    w0, top = float(cfg.economy.Phi * cfg.prices.p_food), 1.0 / float(cfg.needs.k0)
    return [
        {"title": "What work pays", "rule": "wage", "steps": [
            {"tex": "w = " + new("w_0"), "words": "a day's pay = a base pay", "say": f"Everyone who works starts from the same base: {num(w0)} coins a day."},
            {"tex": "w = w_0 " + new(r"(1 + \kappa_S S + \kappa_E E)"), "words": "a day's pay = a base pay × what you can do",
             "say": f"Skill S raises it by up to {num(100 * kS)} %, and each diploma E by {num(100 * kE)} %."},
            {"tex": r"w = w_0 (1 + \kappa_S S + \kappa_E E)" + new(r"(0.5 + 0.5\, e)"), "words": "a day's pay = a base pay × what you can do × how hard you work",
             "say": "Effort e goes from 0 to 1. Doing nothing special still earns half of the pay."}]},
        {"title": "What work costs", "rule": "fatigue", "steps": [
            {"tex": "F^* = " + new(r"k\, e"), "words": "how tired you end up = how tiring effort is for you × your effort",
             "say": f"Keep the same effort and tiredness settles at a level. For a person of average discipline, k = {num(1 / top)}."},
            {"tex": r"F^* = k\,(e " + new("+ t") + ")", "words": "how tired you end up = how tiring effort is for you × (your effort + the care you give)",
             "say": "Looking after children tires like work does. At F* = 1 one is exhausted: no one can keep that up."}]},
        {"title": "What work teaches", "rule": "skill", "steps": [
            {"tex": r"\frac{dS}{dt} = " + new(r"L\, e\,(1 - S)"), "words": "skill gained in a year = learning speed × effort × what is left to learn",
             "say": "One learns by working, quickly at first, slowly near the top. L is higher for the intelligent."},
            {"tex": r"\frac{dS}{dt} = L\, e\,(1 - S) " + new(r"-\ \delta_S\,(1 - e)\, S"),
             "words": "skill gained in a year = learning speed × effort × what is left to learn − what fades when you coast",
             "say": f"Use it or lose it: without effort, skill fades by {num(100 * dS)} % a year."}]},
        {"title": "Choosing how hard to work", "rule": "effort", "steps": [
            {"tex": "U(e) = " + new(r"\lambda\, w(e)"), "words": "how good an effort is = what its pay is worth to your home",
             "say": "The pay counts in proportion to λ, what one more coin is worth at home. It is high where money is short."},
            {"tex": r"U(e) = \lambda\, w(e) " + new(r"+\ \lambda\, \partial_S w\; \Gamma\, \Delta S(e)"),
             "words": "how good an effort is = what its pay is worth + what the skill it builds will pay later",
             "say": "Today's effort is also tomorrow's skill. Γ counts the working years left, far ones a little less."},
            {"tex": r"U(e) = \lambda\, w(e) + \lambda\, \partial_S w\, \Gamma\, \Delta S(e) " + new(r"+\ \ln(1 + j\, e)"),
             "words": "how good an effort is = its pay + the skill it builds + the joy of doing it", "say": "Some people enjoy their work. j is higher for the engaged."},
            {"tex": r"U(e) = \lambda\, w(e) + \lambda\, \partial_S w\, \Gamma\, \Delta S(e) + \ln(1 + j\, e) " + new(r"+\ \omega_F \ln(1 - F^*)"),
             "words": "how good an effort is = its pay + the skill it builds + the joy of doing it − how tired it leaves you",
             "say": "Tiredness costs little at first and very much near exhaustion. Each person takes, most of the time, the effort with the best total."}]}]


def try_skill(cfg, settings, v, guess) -> dict:
    e, I, S0 = S(v, "e", 0.7), S(v, "I", 0.5), S(v, "S0", 0.1)
    ages, path = N.skill_path(cfg, e, I, S0)
    if float(cfg.skill.alpha) == 0:
        L = cfg.skill.L0 * (0.5 + I) * e
        answer = 100 * float(labor.skill_star(cfg, e, I)) if L + cfg.skill.delta_S * (1 - e) > 0 else 100 * S0
    else:
        answer = 100 * float(path[-1])
    say = f"Starting at {num(100 * S0)}, it settles at {num(answer, 0)}. Move the starting skill: the end does not change."
    return {"answer": answer, "say": say,
            "board": board(ages, [("skill", 100 * path)], "age", "skill, out of 100", xint=True, ymax=100,
                           lines=with_guess(guess, answer, 100, axis="y", digits=0))}


def try_effort(cfg, settings, v, guess) -> dict:
    lam = max(1e-4, S(v, "lam", 0.07))
    b = balance(cfg, lam, S(v, "S", 0.7), float(settings["age"]), S(v, "D", 0.5))
    answer, top = 100 * b["best"], 2.5 * float(np.nanmax(b["gain"]))
    say = (f"When a coin is worth {num(lam)} at home, the best effort is {num(answer, 0)} %: one more bit would tire as much as it brings."
           if answer > 0 else f"When a coin is only worth {num(lam)} at home, rest wins: no extra effort is worth its tiredness.")
    return {"answer": answer, "say": say,
            "board": board(100 * GRID, [("what a bit more effort brings", b["gain"]), ("dashed: what it costs in tiredness", kit.below(b["cost"], top))],
                           "effort, % of a full one", "what one more bit of effort brings", xint=True, ymax=top,
                           lines=with_guess(guess, answer, 100, " %", digits=0))}


def workers(run_dir, cfg, settings) -> dict:
    """Worker-years of the check: this year's effort gives S*, next to the real skill."""
    y = kit.yearly(run_dir, ["year", "age", "effort_mean", "I", "skill"])
    lo, hi = settings["ages"]
    ok = (y["age"] >= lo) & (y["age"] < min(hi, cfg.life.R) - 1)
    return {"year": y["year"][ok], "star": labor.skill_star(cfg, y["effort_mean"][ok], y["I"][ok]), "skill": y["skill"][ok]}


def check(cfg, runs, settings, burn: float) -> dict:
    """Mean real skill against S* (C9.3), over the line skill = S*."""
    if float(cfg.skill.alpha) != 0:
        raise LookupError("In this world skill feeds on itself (α > 0): it has no settling level to compare with.")
    seeds, missing = kit.gather(runs, lambda run_dir: kit.late(workers(run_dir, cfg, settings), burn))
    pairs = [(h["star"], h["skill"]) for h in seeds]
    total, least = sum(x.size for x, _ in pairs), int(settings["min_people"])
    if total < least:
        raise LookupError("This run is too short: too few workers after the burn-in.")
    seen = kit.binned(settings["bins"], pairs, least)
    line = kit.binned(settings["bins"], [(x, x) for x, _ in pairs], least)["y"]
    star, skill = (np.concatenate([p[k] for p in pairs]) for k in (0, 1))
    near = 100 * float(np.mean(np.abs(star - skill) <= 0.1))
    say = f"{num(near, 0)} % of the workers stand within 0.1 of the level the formula gives for this year's effort."
    note = (f"{kit.counted(total, 'worker-years', seeds, burn)} Those who just changed their effort are still on their way: "
            f"skill needs a few years to follow. {kit.WHISKERS}{missing}")
    out = board(seen["x"], [], "where the formula says skill settles (S*)", "real skill", ymax=1.0)
    return {"board": out | {"series": [kit.measured("the workers", seen, dots=True), kit.formula(line)]}, "say": say, "note": note, "n": seen["n"]}


WORK = Lesson(
    settings="work", look=look, build=build, check=check, derivations=["work.skill", "work.effort"],
    tries=[
        Try("Someone of average intelligence starts work with a skill of 10 out of 100, and gives 70 % of a full effort every day. "
            "Where does their skill end up?",
            {"lo": 0, "hi": 100, "value": 40, "unit": "out of 100"},
            [{"key": "e", "label": "Effort", "lo": 0, "hi": 1, "step": 0.05, "value": 0.7, "percent": True},
             {"key": "I", "label": "Intelligence", "lo": 0, "hi": 1, "step": 0.05, "value": 0.5},
             {"key": "S0", "label": "Skill at the start", "lo": 0, "hi": 1, "step": 0.05, "value": 0.1}], try_skill),
        Try("Someone of 35, average in character and good at their job (skill 0.7). At home one more coin is worth 0.07, an ordinary value. "
            "What effort do they choose, in % of a full one?",
            {"lo": 0, "hi": 100, "value": 40, "unit": "%"},
            [{"key": "lam", "label": "What a coin is worth at home", "lo": 0.01, "hi": 0.3, "step": 0.01, "value": 0.07},
             {"key": "S", "label": "Skill", "lo": 0, "hi": 1, "step": 0.05, "value": 0.7},
             {"key": "D", "label": "Discipline", "lo": 0, "hi": 1, "step": 0.05, "value": 0.5}], try_effort)])
