"""The experiment room (M20, docs/APP.md 9.13): what can be asked, the pairs of twin worlds a question needs, the answer.
The math is analysis/experiment.py. An experiment is written down before its first world starts, and nothing here gives a
number of its worlds while a pair is missing."""
from __future__ import annotations

import datetime
import math
import os
import re
from pathlib import Path

import yaml

from .. import ROOT, launch
from .. import notions as N
from .. import subjects as SB
from ..scenes import n_, plural
from .atlas import TOPIC_OF
from .bets import commit, read
from .seeds import SUMMARY_LABELS

LUCK = {"sim.luck": "personal"}
MIN_PAIRS = 3                                  # a spread needs three differences (as compare.min_seeds)
PENDING = ("queued", "running", "digesting")


class Waiting(Exception):
    """The room cannot do this now (a plain sentence)."""


# ---------------------------------------------------------------- the file
def default_file(runs_dir) -> Path:
    """findings/experiments.yaml for the project's own runs; beside the runs for any other folder."""
    runs_dir = Path(runs_dir).resolve()
    return ROOT / "findings" / "experiments.yaml" if runs_dir == (ROOT / "runs").resolve() else runs_dir / "_experiments.yaml"


def write(path, book: list[dict]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    head = "# The experiment room: questions written before their worlds. Written by the app; never edit one.\n"
    tmp.write_text(head + yaml.safe_dump(book, sort_keys=False, allow_unicode=True, width=100), encoding="utf-8")
    os.replace(tmp, path)


# ---------------------------------------------------------------- numbers in words
def change_words(o: dict, v: float, base: float | None = None, sign: bool = True) -> str:
    """A change of an outcome: '+453 (+44 %)' for a count, '-0.033' for a number between 0 and 1."""
    def signed(x, text):
        return ("+" if x > 0 else "−" if x < 0 else "") + text if sign else text
    text = signed(v, n_(round(abs(v))) if o["digits"] == 0 else f"{abs(v):.{o['digits']}f}")
    if o.get("share") and base:
        text += f" ({signed(v, f'{100 * abs(v / base):.0f} %')})"
    return text


def value_words(v) -> str:
    return f"{v:g}" if isinstance(v, float) else str(v)


# ---------------------------------------------------------------- what can be asked
def outcomes(settings: dict) -> list[dict]:
    return [o | {"label": SUMMARY_LABELS[o["key"]], "topic": TOPIC_OF.get(o["key"], "money")} for o in settings["experiment"]["outcomes"]]


def outcome(settings: dict, key: str) -> dict:
    return next(o for o in outcomes(settings) if o["key"] == key)


def knobs(subject: dict, settings: dict) -> list[dict]:
    """The numeric parameters of the subject: the ready question's first, its rules' sliders, then those of `more`."""
    q = settings["experiment"]["questions"][subject["id"]]
    fields = {f["key"]: f for s in launch.form() for f in s["fields"]}
    keys = [q["knob"]] + [p.key for r in subject["rules"] for p in N.BY_ID[r].params] + list(q["more"])
    return [{k: fields[key][k] for k in ("key", "default", "help", "type")} for key in dict.fromkeys(keys)
            if fields[key]["type"] in ("int", "float")]


def same(a, b) -> bool:
    return a == b and isinstance(a, bool) == isinstance(b, bool)


def runs_of(cat: dict, extra: dict, years, n0) -> dict[int, dict]:
    """seed -> the first finished, not failed run of the personal-luck world with exactly these other changes."""
    want = LUCK | extra
    for w in cat["worlds"].values():
        if w.get("sealed") or w["scratch"] or not w["comparable"] or (w["years"], w["n0"]) != (years, n0):
            continue
        diff = {k: v for k, v in w["diff"].items() if k not in ("sim.years", "sim.n0")}
        if diff.keys() == want.keys() and all(same(diff[k], want[k]) for k in want):
            out: dict[int, dict] = {}
            for rid in w["runs"]:
                r = cat["runs"][rid]
                if r["summary"] and not r["failed"]:
                    out.setdefault(r["seed"], r)
            return out
    return {}


def pending(jobs: list[dict], extra: dict, years, n0, states=PENDING) -> set[int]:
    """The seeds of this world that the queue will make, or is making."""
    want = LUCK | extra
    return {j["seed"] for j in jobs if j["state"] in states and (j["years"], j["n0"]) == (years, n0) and j["set"] == want}


def bodies(cat: dict, jobs: list[dict], x: dict) -> list[dict]:
    """The launch requests (app/jobs.py) for the worlds that are missing: neither finished nor in the queue."""
    out = []
    for extra in ({}, {x["knob"]: x["to"]}):
        have = set(runs_of(cat, extra, x["years"], x["n0"])) | pending(jobs, extra, x["years"], x["n0"])
        seeds = [s for s in range(1, x["pairs"] + 1) if s not in have]
        if seeds:
            out.append({"seeds": seeds, "years": x["years"], "n0": x["n0"], "set": LUCK | extra})
    return out


def pairs_of(value, settings: dict, more_than: int = MIN_PAIRS - 1) -> int:
    top = settings["experiment"]["pairs_max"]
    if isinstance(value, bool) or not isinstance(value, int) or not more_than < value <= top:
        raise ValueError(f"The number of pairs is a whole number from {more_than + 1} to {top}.")
    return value


def draft(body: dict, settings: dict) -> dict:
    """{knob, from, to, years, n0, pairs} of a request; ValueError (a plain sentence) when it is not one."""
    e = settings["experiment"]
    defaults = launch.default_flat()
    knob = body.get("knob")
    if not isinstance(knob, str) or knob.startswith("sim."):
        raise ValueError("Choose the rule to change.")
    to = launch.coerce(knob, body.get("value"), defaults)
    if isinstance(to, bool) or not isinstance(to, (int, float)) or not math.isfinite(to):
        raise ValueError(f"{knob} needs a number.")
    if to == defaults[knob]:
        raise ValueError(f"{knob} is already {value_words(to)}: choose another value.")
    return {"knob": knob, "from": defaults[knob], "to": to, "years": e["years"], "n0": e["n0"], "pairs": pairs_of(body.get("pairs", e["pairs"]), settings)}


def cost(cat: dict, jobs: list[dict], x: dict, settings: dict) -> dict:
    make = sum(len(b["seeds"]) for b in bodies(cat, jobs, x))
    est = launch.estimate(make, x["years"], x["n0"], settings, launch.rates(cat))
    return {"make": make, "reused": 2 * x["pairs"] - make, "seconds": est["seconds"], "bytes": est["bytes"], "parallel": est["parallel"],
            "pairs": x["pairs"], "years": x["years"], "n0": x["n0"]}


def level(cat: dict, key: str, settings: dict) -> float | None:
    """What the number is about in an unchanged world: the room's base world if it exists, else the default world nearest in length."""
    e = settings["experiment"]
    worlds = [list(runs_of(cat, {}, e["years"], e["n0"]).values())]
    for b in sorted(cat["baselines"], key=lambda b: abs(cat["worlds"][b]["years"] - e["years"]) + abs(cat["worlds"][b]["n0"] - e["n0"])):
        worlds.append([cat["runs"][r] for r in cat["worlds"][b]["runs"]])
    for runs in worlds:
        v = [r["summary"][key] for r in runs if r["summary"] and not r["failed"] and r["summary"].get(key) is not None]
        if v:
            return sum(v) / len(v)
    return None


def ask(subject_id: str, cat: dict, jobs: list[dict], book: list[dict], settings: dict) -> dict:
    """GET /api/experiments?subject=: the first step of the room."""
    s, e = SB.find(subject_id), settings["experiment"]
    q = e["questions"][subject_id]
    return {"subject": {k: s[k] for k in ("id", "title", "topic")}, "ready": {k: q[k] for k in ("ask", "knob", "value", "outcome")},
            "knobs": knobs(s, settings), "outcomes": [o | {"level": level(cat, o["key"], settings)} for o in outcomes(settings)],
            "years": e["years"], "pairs": e["pairs"], "pairs_min": MIN_PAIRS, "pairs_max": e["pairs_max"],
            "asked": [{"id": x["id"], "ask": x["ask"], "say": line(cat, jobs, x)} for x in reversed(book) if x["subject"] == subject_id]}


# ---------------------------------------------------------------- asking
def create(body: dict, book: list[dict], cat: dict, settings: dict, now=None) -> dict:
    """The new entry of the book. ValueError / KeyError / StopIteration on a bad body."""
    s = SB.find(body["subject"])
    x = draft(body, settings)
    o = outcome(settings, body["outcome"])
    guess = body.get("guess")
    if isinstance(guess, bool) or not isinstance(guess, (int, float)) or not math.isfinite(guess) or abs(guess) > o["reach"]:
        raise ValueError("Make a guess first: a change on the slider.")
    q = settings["experiment"]["questions"][s["id"]]
    ready = x["knob"] == q["knob"] and x["to"] == q["value"]
    number = max([int(b["id"].split("-")[1]) for b in book], default=0) + 1
    return {"id": f"X-{number:03d}", "date": (now or datetime.datetime.now()).isoformat(timespec="seconds"), "subject": s["id"],
            "ask": q["ask"] if ready else f"What if {x['knob']} went from {value_words(x['from'])} to {value_words(x['to'])}?",
            "knob": x["knob"], "from": x["from"], "to": x["to"], "outcome": o["key"], "m": o["m"], "guess": float(guess),
            "years": x["years"], "n0": x["n0"], "pairs": x["pairs"], "version": cat["version"], "commit": commit(), "looks": []}


def find(book: list[dict], xid: str) -> dict:
    return next(x for x in book if x["id"] == xid)


# ---------------------------------------------------------------- the pairs, then the answer
def worlds(cat: dict, x: dict) -> tuple[dict, dict]:
    if x["version"] != cat["version"]:
        return {}, {}
    return runs_of(cat, {}, x["years"], x["n0"]), runs_of(cat, {x["knob"]: x["to"]}, x["years"], x["n0"])


def progress(cat: dict, jobs: list[dict], x: dict) -> dict:
    """Counts only: finished pairs, the worlds still being made, those nobody is making."""
    base, twin = worlds(cat, x)
    seeds = range(1, x["pairs"] + 1)
    busy = 0
    for extra, have in (({}, base), ({x["knob"]: x["to"]}, twin)):
        busy += len({s for s in pending(jobs, extra, x["years"], x["n0"]) if s in seeds and s not in have})
    made = sum((s in base) + (s in twin) for s in seeds)
    return {"pairs": x["pairs"], "done": sum(s in base and s in twin for s in seeds), "worlds": 2 * x["pairs"], "made": made,
            "busy": busy, "missing": 2 * x["pairs"] - made - busy}


def latest(x: dict) -> dict | None:
    """The answer for the number of pairs asked now, if it was read."""
    return next((k for k in x["looks"] if k["pairs"] == x["pairs"]), None)


def look(cat: dict, x: dict, settings: dict, now=None) -> dict | None:
    """The answer, once every pair is there; None before."""
    from experiment import judge
    base, twin = worlds(cat, x)
    seeds = range(1, x["pairs"] + 1)
    if not all(s in base and s in twin for s in seeds):
        return None
    e = settings["experiment"]

    def verdict(o, m):
        b, t = ([r[s]["summary"].get(o["key"]) for s in seeds] for r in (base, twin))
        if any(v is None for v in b + t):
            return None
        level = sum(b) / len(b)
        return judge(b, t, m * abs(level) if o.get("share") else m, e["beyond"], e["tell"]) | {"base": level}
    o = outcome(settings, x["outcome"])
    r = verdict(o, x["m"])
    if r is None:
        raise Waiting(f"These worlds are too small to measure {o['say']}.")
    others = []
    for p in outcomes(settings):
        v = verdict(p, p["m"]) if p["key"] != x["outcome"] else None
        if v and v["answer"] == "moved":
            others.append({"key": p["key"], "change": change_words(p, v["mean"], v["base"])})
    return {"date": (now or datetime.datetime.now()).isoformat(timespec="seconds")} | r | {"others": others}


def sentence(o: dict, x: dict, r: dict) -> str:
    change, up = change_words(o, r["mean"], r["base"], sign=False), r["mean"] > 0
    return {"moved": f"Yes: it {'raised' if up else 'lowered'} {o['say']} by {change}, more than luck does.",
            "little": f"It {'raises' if up else 'lowers'} {o['say']}, but by very little: {change}.",
            "nothing": f"Nothing worth noticing: if it does anything to {o['say']}, it is less than {change_words(o, r['most'], r['base'], sign=False)}.",
            "unclear": f"These {r['pairs']} pairs cannot tell. " + (f"About {r['need']} would." if r["need"] else "A few more might.")}[r["answer"]]


def guess_sentence(o: dict, x: dict, r: dict) -> str:
    from experiment import guess_word
    g = x["guess"] * (abs(r["base"]) if o.get("share") else 1)
    word = {"allowed": "The runs allow it.", "big": "The runs rule it out: too big.", "small": "The runs rule it out: too small.",
            "direction": "The runs rule it out: it went the other way."}[guess_word(g, r["lo"], r["hi"])]
    if g == 0 and not r["lo"] <= 0 <= r["hi"]:
        word = "The runs rule it out: something did change."
    return f"Your guess was {change_words(o, g, r['base'])}. {word}"


def line(cat: dict, jobs: list[dict], x: dict) -> str:
    """An experiment in the list of those already asked."""
    r = latest(x)
    if r:
        return {"moved": "moved, more than luck", "little": "moves it very little", "nothing": "nothing worth noticing",
                "unclear": "these runs cannot tell"}[r["answer"]] + f" · {plural(r['pairs'], 'pair')}"
    p = progress(cat, jobs, x)
    return f"{p['done']} of {p['pairs']} pairs finished"


def room(x: dict, cat: dict, jobs: list[dict], settings: dict) -> dict:
    """GET /api/experiments/<id>: where it is; its answer once read (`latest`)."""
    from .twins import sets
    s, o, r = SB.find(x["subject"]), outcome(settings, x["outcome"]), latest(x)
    out = {k: x[k] for k in ("id", "date", "ask", "knob", "from", "to", "outcome", "guess", "years", "n0", "pairs")} | {
        "subject": {k: s[k] for k in ("id", "title", "topic")}, "say": o["say"], "label": o["label"], "topic": o["topic"],
        "change": f"{x['knob']}: {value_words(x['from'])} → {value_words(x['to'])}", "progress": progress(cat, jobs, x), "answer": None,
        "version_note": None if x["version"] == cat["version"] else f"This experiment is about model {x['version']}; the model is now {cat['version']}."}
    if r is None:
        return out
    base, twin = worlds(cat, x)
    open_ = [t for t in twin.values() if not t["logs_deleted"]]
    pair = next((t["id"] for t in sets(cat) if t["knob"] == x["knob"] and same(t["value"], x["to"]) and (t["years"], t["n0"]) == (x["years"], x["n0"])), None)
    pct = f"{100 * r['false_alarm']:.1f} %"
    note = (f"{r['pairs']} pairs of worlds: the same founders and the same dice, one rule changed. The bar holds every change these runs still allow. "
            f"If the rule did nothing, luck alone would look like an effect in {pct} of such experiments.")
    if len(x["looks"]) > 1:
        note += " This is not the first look, which gives luck a little more chance than that."
    out["answer"] = {
        "word": r["answer"], "say": sentence(o, x, r), "guess": guess_sentence(o, x, r), "note": note, "others": [
            f"{SUMMARY_LABELS[k['key']]}: {k['change']}" for k in r["others"]],
        "board": {"title": f"Change of {o['say']}", "d": r["d"], "mean": r["mean"], "lo": r["lo"], "hi": r["hi"], "m": r["m"],
                  "guess": x["guess"] * (abs(r["base"]) if o.get("share") else 1), "digits": o["digits"]},
        "enter": next((t["id"] for t in sorted(open_, key=lambda t: (not t["typical"], t["seed"]))), None), "twins": pair,
        "more": sorted({n for n in (r["pairs"] + 5, r["need"] or 0 if r["answer"] == "unclear" else 0) if r["pairs"] < n <= settings["experiment"]["pairs_max"]})}
    return out
