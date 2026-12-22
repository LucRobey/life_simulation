"""The lessons (M18, docs/APP.md 9.12): one interactive maths lesson per subject, in five steps:
look, build the rule, guess then try, work it out, check it in the world.

The maths is docs/MODEL.md C9: a derivation's lines are read from there, every curve and answer calls
the model's own functions with the run's config. LESSONS holds one entry per lesson written; the page
(static/chapters/lesson.js) draws any of them from the same payload.
"""
from __future__ import annotations

import math
import re
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np

from . import ROOT
from . import notions as N
from .notions import S, board, t

MODEL_MD = ROOT / "docs" / "MODEL.md"
EPS = 1e-9          # a sum of days rounds in the last digits: 18 debts of 0.05 make 0.9000000000000001


def derivation(key: str) -> dict:
    """{"title", "lines": [{"say", "tex"}]}: the numbered list under **Derivation (<key>):** in MODEL.md C9."""
    text = MODEL_MD.read_text(encoding="utf-8").split("\n")
    head = f"**Derivation ({key}):**"
    i = next(k for k, line in enumerate(text) if line.startswith(head))
    lines = []
    for line in text[i + 1:]:
        m = re.match(r"^\d+\. (.+?) — `(.+)`$", line)
        if not m:
            break
        lines.append({"say": m.group(1), "tex": m.group(2)})
    title = text[i][len(head):].strip()
    return {"title": title[:1].upper() + title[1:], "lines": lines}


def num(v: float, digits: int = 2) -> str:
    """A number as a sentence says it: 1,156 or 5.78 or 1."""
    return f"{v:,.0f}" if abs(v) >= 100 else f"{v:.{digits}f}".rstrip("0").rstrip(".")


def with_guess(guess: float, answer: float, hi: float, unit: str = "") -> list[dict]:
    """The two upright lines of a revealed board; one label when they would write over each other."""
    if abs(guess - answer) < 0.2 * hi:
        first, last = sorted((guess, answer))
        return [{"x": first, "label": ""}, {"x": last, "label": f"you {num(guess)}, the model {num(answer)}"}]
    return [{"x": guess, "label": f"your guess: {num(guess)}{unit}"}, {"x": answer, "label": f"the model: {num(answer)}{unit}"}]


@dataclass
class Try:
    """One question of step 3: the guess, the sliders, and the board with its answer."""
    ask: str
    guess: dict                    # {"lo", "hi", "value", "unit"}
    sliders: list                  # [{"key", "label", "lo", "hi", "step", "value"}]
    answer: Callable               # (cfg, settings, values, guess) -> {"answer", "board", "say"}


@dataclass
class Lesson:
    settings: str                  # its section of config/app.yaml "lesson"
    look: Callable                 # (cfg, run_dir, year) -> {"say", "board"}
    build: Callable                # (cfg) -> [{"title", "rule", "steps": [{"tex", "words", "say"}]}]
    tries: list
    derivations: list              # keys of MODEL.md C9, one per try
    check: Callable                # (cfg, runs, settings, burn) -> {"board", "say", "note"}


# ================================================================== food (MODEL.md C9.1)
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
    new = lambda tex: t("new", tex)                                                                  # noqa: E731
    left = r"h_{\text{tonight}} = "
    crowd = (f"Here η = {num(eta)}: twice the people, {num(2 ** eta)} times the price." if eta > 0 else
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
            "board": board(days, [("hunger after eating", np.minimum(h, 1.5 * hs))], "days since the last full plate", "hunger",
                           xint=True, ymax=1.5 * hs, lines=lines)}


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


_homes: OrderedDict = OrderedDict()          # (run folder, its time) -> the homes of the check, a few runs kept


def food_homes(run_dir) -> dict:
    """Every home-year that can be checked (MODEL.md C9.1): {"year", "n", "rho", "hungry"}.
    Kept: homes present the year before with as many members, so the income covers the whole year."""
    import digest
    import pyarrow.parquet as pq
    path = Path(run_dir) / "yearly.parquet"
    if not path.exists():
        raise LookupError("This run's yearly logs were deleted: this check needs them.")
    key = (str(path), path.stat().st_mtime_ns)
    if key in _homes:
        _homes.move_to_end(key)
        return _homes[key]
    cols = ["year", "hh", "n_hh", "hh_income_year", "hunger_mean"]
    if not set(cols) <= set(pq.read_schema(path).names):
        raise LookupError("This run was made before homes logged their income: this check needs it.")
    totals = digest.read_totals(run_dir)
    if "p_food" not in totals:
        raise LookupError("This run's digest is older than the app: compute it again.")
    y = {c: pq.read_table(path, columns=[c]).column(0).to_numpy() for c in cols}
    span = int(y["hh"].max()) + 1
    home, first, inv = np.unique(y["year"].astype(np.int64) * span + y["hh"], return_index=True, return_inverse=True)
    hunger = np.zeros(home.size)
    np.maximum.at(hunger, inv, np.nan_to_num(y["hunger_mean"]))
    n, year = y["n_hh"][first], home // span
    before = np.clip(np.searchsorted(home, home - span), 0, home.size - 1)
    price = np.interp(year, totals["year"], np.asarray(totals["p_food"], dtype=float))
    keep = (home[before] == home - span) & (n[before] == n) & (n > 0) & (price > 0)
    rho = y["hh_income_year"][first] / (365.0 * np.maximum(n, 1) * price)
    out = {"year": year[keep], "n": n[keep], "rho": rho[keep], "hungry": hunger[keep] > EPS}
    _homes[key] = out
    while len(_homes) > 8:
        _homes.popitem(last=False)
    return out


def food_check(cfg, runs, settings, burn: float) -> dict:
    """The share of hungry homes against rho, one point per bin: the seeds together, whiskers from the
    lowest to the highest seed (a seed counts in a bin where it has min_homes homes)."""
    edges, least = np.array(settings["bins"], dtype=float), int(settings["min_homes"])
    seeds, missing = [], []
    for seed, run_dir in runs:
        try:
            h = food_homes(run_dir)
        except LookupError as e:
            missing.append((seed, str(e)))
            continue
        late = h["year"] >= burn
        seeds.append({k: v[late] for k, v in h.items()})
    if not seeds:
        raise LookupError(missing[0][1] if missing else "There is no digested run in this world to check.")
    rho, hungry, n = (np.concatenate([h[k] for h in seeds]) for k in ("rho", "hungry", "n"))
    if not rho.size:
        raise LookupError("This run is too short: no home has lived a whole year after the burn-in.")

    def count(r, w=None):
        return np.histogram(r, edges, weights=w)[0]

    total, bad = count(rho), count(rho, hungry.astype(float))
    share = np.where(total >= least, bad / np.maximum(total, 1), np.nan)
    each = np.array([np.where(count(h["rho"]) >= least, count(h["rho"], h["hungry"].astype(float)) / np.maximum(count(h["rho"]), 1), np.nan)
                     for h in seeds])
    some = np.isfinite(each).any(axis=0) & np.isfinite(share)
    lo, hi = np.full(share.size, np.nan), np.full(share.size, np.nan)
    lo[some], hi[some] = np.nanmin(each[:, some], axis=0), np.nanmax(each[:, some], axis=0)
    lo, hi = np.fmin(lo, share), np.fmax(hi, share)
    below, above = rho < 1, rho >= 1.1
    pct = lambda m: num(100 * float(hungry[m].mean()), 1) if m.sum() >= least else None              # noqa: E731
    few = f"fewer than {least} homes to count"
    say = (f"Homes whose income buys less than one day of food per member: {pct(below) + ' % had someone hungry' if pct(below) else few}. "
           f"Homes that can buy at least 1.1 days: {pct(above) + ' %' if pct(above) else few}.")
    rare = 100 * float(n[below].sum() / n.sum())
    note = (f"{num(rho.size)} home-years of {len(seeds)} seed{'s' if len(seeds) > 1 else ''} of this world, after year {num(burn)}. "
            f"{'Fewer than 0.1' if rare < 0.1 else num(rare, 1)} % of people live below 1. "
            "The edge is soft because the formula leaves things out: a home below 1 can eat its savings, and a year's mean can hide the bad "
            "months of a home just above it. Whiskers go from the lowest seed to the highest."
            + (f" {len(missing)} seed{'s' if len(missing) > 1 else ''} could not be read: {missing[0][1]}" if missing else ""))
    point = {"label": "hungry homes", "role": "main", "y": N.clean(share), "lo": N.clean(lo), "hi": N.clean(hi)}
    out = board((edges[:-1] + edges[1:]) / 2, [], "days of food the home's income buys, per member and day", "share of homes with someone hungry",
                ymax=1.0, lines=[{"x": 1.0, "label": "exactly one day of food"}])
    return {"board": out | {"series": [point]}, "say": say, "note": note, "n": total.tolist()}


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

LESSONS = {"food": FOOD}


# ------------------------------------------------------------------ what the routes answer
def lesson(subject: dict, run_dir, settings: dict, year=None) -> dict:
    from .rules import base_config
    les, cfg = LESSONS[subject["id"]], base_config(run_dir)
    change = settings["lesson"][les.settings]["change"]
    key, value = change["key"], N.config_value(cfg, change["key"]) * change["times"]
    return {
        "id": subject["id"], "title": subject["title"], "question": subject["question"], "topic": subject["topic"],
        "look": les.look(cfg, run_dir, year),
        "build": les.build(cfg),
        "tries": [{"ask": q.ask, "guess": q.guess, "sliders": q.sliders} for q in les.tries],
        "derivations": [derivation(k) for k in les.derivations],
        "source": "docs/MODEL.md, C9",
        "change": {"key": key, "value": value, "say": f"{key}: {num(N.config_value(cfg, key))} → {num(value)}"}}


def answer(subject: dict, k: int, run_dir, settings: dict, query: dict) -> dict:
    """The board of question k, only for a guess (ValueError: no guess, or not a number)."""
    from .rules import base_config
    les = LESSONS[subject["id"]]
    q = les.tries[k]
    guess = float(query.get("guess") or "nan")
    values = {s["key"]: float(query[s["key"]]) for s in q.sliders if s["key"] in query}
    if not all(math.isfinite(v) for v in (guess, *values.values())) or not 0 <= guess <= 10 * q.guess["hi"]:
        raise ValueError
    return q.answer(base_config(run_dir), settings["lesson"][les.settings], values, guess)


def check(subject: dict, runs, run_dir, settings: dict, burn: float) -> dict:
    from .rules import base_config
    les = LESSONS[subject["id"]]
    return les.check(base_config(run_dir), runs, settings["lesson"][les.settings], burn)
