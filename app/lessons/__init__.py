"""The lessons (M18, docs/APP.md 9.12): one interactive maths lesson per subject, in five steps:
look, build the rule, guess then try, work it out, check it in the world.

The maths is docs/MODEL.md C9: a derivation's lines are read from there, every curve and answer calls
the model's own functions with the run's config. One module per subject, one entry of LESSONS each; the
page (static/chapters/lesson.js) draws any of them from the same payload.
"""
from __future__ import annotations

import math

from .. import notions as N
from .ageing import AGEING
from .children import CHILDREN
from .food import FOOD
from .genes import GENES
from .happiness import HAPPINESS
from .kit import derivation, num
from .love import LOVE
from .money import MONEY
from .school import SCHOOL
from .work import WORK

LESSONS = {"food": FOOD, "money": MONEY, "work": WORK, "school": SCHOOL, "love": LOVE, "children": CHILDREN,
           "happiness": HAPPINESS, "ageing": AGEING, "genes": GENES}


# ------------------------------------------------------------------ what the routes answer
def sliders(cfg, q) -> list[dict]:
    """A question's sliders; one that names a config key starts at the run's own value."""
    out = []
    for s in q.sliders:
        s = dict(s)
        if "config" in s:
            s["value"] = min(max(float(N.config_value(cfg, s.pop("config"))), s["lo"]), s["hi"])
        out.append(s)
    return out


def look(les, cfg, run_dir, year) -> dict:
    """Step 1, or why this run has nothing to show yet: the rest of the lesson does not need it."""
    try:
        return les.look(cfg, run_dir, year)
    except LookupError as e:
        return {"claim": "", "say": str(e), "board": None}


def lesson(subject: dict, run_dir, settings: dict, year=None) -> dict:
    from ..rules import base_config
    les, cfg = LESSONS[subject["id"]], base_config(run_dir)
    change = settings["lesson"][les.settings]["change"]
    key, value = change["key"], N.config_value(cfg, change["key"]) * change["times"]
    return {
        "id": subject["id"], "title": subject["title"], "question": subject["question"], "topic": subject["topic"],
        "look": look(les, cfg, run_dir, year),
        "build": les.build(cfg),
        "tries": [{"ask": q.ask(cfg) if callable(q.ask) else q.ask, "guess": q.guess, "sliders": sliders(cfg, q)} for q in les.tries],
        "derivations": [derivation(k) for k in les.derivations],
        "source": "docs/MODEL.md, C9",
        "change": {"key": key, "value": value, "say": f"{key}: {num(N.config_value(cfg, key))} → {num(value)}"}}


def answer(subject: dict, k: int, run_dir, settings: dict, query: dict) -> dict:
    """The board of question k, only for a guess (ValueError: no guess, or not a number)."""
    from ..rules import base_config
    les = LESSONS[subject["id"]]
    q = les.tries[k]
    guess = float(query.get("guess") or "nan")
    values = {s["key"]: float(query[s["key"]]) for s in q.sliders if s["key"] in query}
    if not all(math.isfinite(v) for v in (guess, *values.values())) or not 0 <= guess <= 10 * q.guess["hi"]:
        raise ValueError
    cfg = base_config(run_dir)
    values = {s["key"]: s["value"] for s in sliders(cfg, q)} | values
    return q.answer(cfg, settings["lesson"][les.settings], values, guess)


def check(subject: dict, runs, run_dir, settings: dict, burn: float) -> dict:
    from ..rules import base_config
    les = LESSONS[subject["id"]]
    return les.check(base_config(run_dir), runs, settings["lesson"][les.settings] | {"app": settings}, burn)
