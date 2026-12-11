"""The Betting Book (G1, docs/APP.md 9.6): the questions, the bets kept in a file, the sealed worlds,
the reveal. The math is analysis/bets.py.

Every function here takes the RAW catalog (app/catalog.py). Nothing it returns holds a result of a
sealed world; `seal` makes the catalog the rest of the app may see.
"""
from __future__ import annotations

import copy
import datetime
import math
import os
import subprocess
from pathlib import Path

import yaml

from .. import ROOT
from ..catalog import _fmt, flatten
from ..scenes import context, n_, plural

WHY_MAX = 500


# ---------------------------------------------------------------- the file
def default_file(runs_dir) -> Path:
    """findings/bets.yaml for the project's own runs; beside the runs for any other folder."""
    runs_dir = Path(runs_dir).resolve()
    return ROOT / "findings" / "bets.yaml" if runs_dir == (ROOT / "runs").resolve() else runs_dir / "_bets.yaml"


def read(path) -> list[dict]:
    path = Path(path)
    if not path.exists():
        return []
    out = yaml.safe_load(path.read_text(encoding="utf-8")) or []
    if not isinstance(out, list):
        raise ValueError(f"{path.name} is not a list of bets")
    return out


def write(path, bets: list[dict]) -> None:
    path = Path(path)
    tmp = path.with_suffix(".tmp")
    head = "# The Betting Book: predictions written before the result. Written by the app; never edit a bet.\n"
    tmp.write_text(head + yaml.safe_dump(bets, sort_keys=False, allow_unicode=True, width=100), encoding="utf-8")
    os.replace(tmp, path)


def commit() -> str | None:
    try:
        r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.strip() or None if r.returncode == 0 else None


# ---------------------------------------------------------------- the questions
def question_id(knob: str, years, n0) -> str:
    """The id of the one-knob experiment, as app/catalog.py writes it."""
    return f"{knob} · {_fmt(years)} years · N0 = {_fmt(n0)}"


def _number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def questions(cat: dict, settings: dict, default_config=None) -> list[dict]:
    """[{id, knob, say, start_x, reference, worlds: {x: world id}, xs, planned}], the config's first."""
    default = flatten(yaml.safe_load(Path(default_config or ROOT / "config" / "default.yaml").read_text(encoding="utf-8")))
    out: dict[str, dict] = {}

    def add(knob, years, n0, say=None, values=(), planned=False):
        ref = next((b for b in cat["baselines"] if (cat["worlds"][b]["years"], cat["worlds"][b]["n0"]) == (years, n0)), None)
        if ref is None or not _number(default.get(knob)):
            return
        q = out.setdefault(question_id(knob, years, n0), {
            "id": question_id(knob, years, n0), "knob": knob, "start_x": float(default[knob]), "reference": ref,
            "say": say or f"What happens to the world when {knob} changes?", "planned": planned,
            "worlds": {}, "xs": set()})
        q["xs"] |= {float(v) for v in values}

    for q in settings["bets"]["questions"]:
        add(q["knob"], q["years"], q["n0"], q.get("say"), q["values"], True)
    for e in cat["experiments"]:
        if len(e["knobs"]) == 1:
            add(e["knobs"][0], e["years"], e["n0"])
            q = out.get(question_id(e["knobs"][0], e["years"], e["n0"]))
            for wid in e["worlds"] if q else []:
                x = cat["worlds"][wid]["diff"].get(q["knob"])
                if wid != e["reference"] and _number(x):
                    q["worlds"][float(x)] = wid
                    q["xs"].add(float(x))
    for q in out.values():
        q["xs"] = sorted(q["xs"] - {q["start_x"]})
    return [q for q in out.values() if q["xs"]]


def is_sealed(q: dict, bets: list[dict]) -> bool:
    mine = [b for b in bets if b["question"] == q["id"]]
    return any(not b.get("revealed") for b in mine) or (q["planned"] and not mine)


def seal(cat: dict, bets: list[dict], settings: dict) -> dict:
    """The catalog the app may see: the numbers of the sealed worlds are gone, their runs are marked."""
    hidden = [wid for q in questions(cat, settings) if is_sealed(q, bets) for wid in q["worlds"].values()]
    if not hidden:
        return cat
    out = {**cat, "worlds": dict(cat["worlds"]), "runs": dict(cat["runs"])}
    for wid in hidden:
        w = copy.copy(cat["worlds"][wid])
        w.update(sealed=True, typical=None, headline={k: None for k in w["headline"]})
        out["worlds"][wid] = w
        for rid in w["runs"]:
            out["runs"][rid] = {**cat["runs"][rid], "sealed": True, "typical": False, "summary": None}
    return out


# ---------------------------------------------------------------- values, read only to reveal or to start
def _values(cat: dict, wid: str | None, key: str) -> list[float]:
    """The number's value per finished seed of a world."""
    out = []
    for rid in (cat["worlds"][wid]["runs"] if wid else []):
        r = cat["runs"][rid]
        v = (r["summary"] or {}).get(key)
        if not r["failed"] and _number(v) and math.isfinite(v):
            out.append(float(v))
    return out


def _done(cat: dict, q: dict, x: float) -> int:
    wid = q["worlds"].get(x)
    return sum(1 for rid in (cat["worlds"][wid]["runs"] if wid else [])
               if cat["runs"][rid]["summary"] and not cat["runs"][rid]["failed"])


def progress(cat: dict, q: dict, xs, settings: dict) -> dict:
    """How many of the runs a reveal needs are there: counts only."""
    need = int(settings["compare"]["min_seeds"])
    done = [min(need, _done(cat, q, x)) for x in xs]
    return {"done": sum(done), "need": need * len(done), "missing": [x for x, n in zip(xs, done) if n < need]}


def _find(cat, settings, qid) -> dict:
    q = next((q for q in questions(cat, settings) if q["id"] == qid), None)
    if q is None:
        raise KeyError(qid)
    return q


def _public(b: dict, cat: dict, q: dict | None, settings: dict) -> dict:
    p = progress(cat, q, b["x"], settings) if q else {"done": 0, "need": 0, "missing": list(b["x"])}
    return b | p | {"ready": q is not None and not b.get("revealed") and not p["missing"]}


def question(cat: dict, bets: list[dict], settings: dict, qid: str) -> dict:
    q = _find(cat, settings, qid)
    outcomes = []
    for o in settings["bets"]["outcomes"]:
        v = _values(cat, q["reference"], o["key"])
        if v:
            outcomes.append(o | {"start": sum(v) / len(v)})
    return {"id": q["id"], "knob": q["knob"], "say": q["say"], "xs": q["xs"], "start_x": q["start_x"], "outcomes": outcomes,
            "sealed": is_sealed(q, bets), **progress(cat, q, q["xs"], settings),
            "bets": [_public(b, cat, q, settings) for b in bets if b["question"] == qid]}


# ---------------------------------------------------------------- placing and revealing
def place(cat: dict, bets: list[dict], settings: dict, body: dict, now=None) -> list[dict]:
    """The bets with a new one at the end. KeyError / ValueError on a bad body, LookupError when it must wait."""
    q = _find(cat, settings, body["question"])
    o = next((o for o in settings["bets"]["outcomes"] if o["key"] == body["outcome"]), None)
    guess, why = body["guess"], body.get("why") or ""
    if o is None or not isinstance(guess, list) or len(guess) != len(q["xs"]) or not isinstance(why, str):
        raise ValueError("bet")
    if not all(_number(g) and math.isfinite(g) and o["lo"] <= g <= o["hi"] for g in guess):
        raise ValueError("guess")
    start = _values(cat, q["reference"], o["key"])
    if not start:
        raise ValueError("outcome")
    if any(b["question"] == q["id"] and b["outcome"] == o["key"] and not b.get("revealed") for b in bets):
        raise Waiting("A bet on this question is already waiting: reveal it first.")
    nums = [int(b["id"].split("-")[1]) for b in bets]
    return bets + [{
        "id": f"B-{max(nums, default=0) + 1:03d}", "date": (now or datetime.datetime.now()).isoformat(timespec="seconds"),
        "question": q["id"], "knob": q["knob"], "outcome": o["key"],
        "start": {"x": q["start_x"], "y": sum(start) / len(start)}, "x": list(q["xs"]), "guess": [float(g) for g in guess],
        "why": why.strip()[:WHY_MAX], "version": cat["version"], "commit": commit(),
        "worlds_open": not is_sealed(q, bets) and bool(q["worlds"]), "revealed": None}]


class Waiting(Exception):
    """The bet cannot be placed or revealed yet (a plain sentence)."""


def reveal(cat: dict, bets: list[dict], settings: dict, bid: str, now=None) -> list[dict]:
    """The bets with one of them revealed. A bet already revealed is left as it is."""
    from bets import judge
    b = next((b for b in bets if b["id"] == bid), None)
    if b is None:
        raise KeyError(bid)
    if b.get("revealed"):
        return bets
    if b["version"] != cat["version"]:
        raise Waiting(f"This bet is about model {b['version']}; the model is now {cat['version']}.")
    try:
        q = _find(cat, settings, b["question"])
    except KeyError:
        raise Waiting("The worlds of this bet do not exist yet.") from None
    worlds = [_values(cat, q["reference"], b["outcome"])] + [_values(cat, q["worlds"].get(x), b["outcome"]) for x in b["x"]]
    need = int(settings["compare"]["min_seeds"])
    missing = [x for x, w in zip([b["start"]["x"], *b["x"]], worlds) if len(w) < need]
    if missing:
        raise Waiting(f"Not yet: {need} finished seeds are needed at {b['knob'].split('.')[-1]} = {', '.join(map(_fmt, missing))}.")
    r = {"date": (now or datetime.datetime.now()).isoformat(timespec="seconds"), **judge(b["guess"], worlds)}
    return [c | {"revealed": r} if c["id"] == bid else c for c in bets]


# ---------------------------------------------------------------- the island
def _state(q: dict) -> str:
    """The sign of a question's easel."""
    waiting = [b for b in q["bets"] if not b.get("revealed")]
    if any(b["ready"] for b in waiting):
        return "ready to reveal"
    if waiting:
        return f"your bet is in · {q['done']} of {q['need']} runs"
    return "revealed" if q["bets"] else "place your bet"


def record(bets: list[dict]) -> dict:
    """Over the bets with a score: how many, how many beat "nothing changes"."""
    sc = [b["revealed"] for b in bets if b.get("revealed") and b["revealed"]["score"] is not None]
    return {"n": len(sc), "won": sum(r["score"] < r["nothing"] for r in sc)}


def scene(cat: dict, bets: list[dict], settings: dict, run=None, world=None, year=None, mirror=None) -> dict:
    """mirror = the twin worlds' scene object (app/panels/twins.py), when there are some."""
    qs = [question(cat, bets, settings, q["id"]) for q in questions(cat, settings)]
    name = {o["key"]: o["label"] for o in settings["bets"]["outcomes"]}
    objects = []
    for q in qs:
        s = _state(q)
        objects.append({"id": f"question:{q['id']}", "kind": "easel", "label": q["id"], "tip": s, "state": s,
                        "question": q["id"], "knob": q["knob"],
                        "sheet": {"title": q["knob"], "claim": q["say"],
                                  "rows": [["Runs finished", f"{q['done']} of {q['need']}"], ["Bets", n_(len(q["bets"]))]],
                                  "note": "Its worlds are sealed: nothing shows their results until you reveal a bet." if q["sealed"]
                                          else "Its worlds are open: you may already have seen their results."},
                        "opens": {"depth": "room"}})
    rec, rows = record(bets), []
    f2 = lambda v: "–" if v is None else f"{v:.2f}"  # noqa: E731
    for b in reversed(bets):
        r = b.get("revealed")
        rows.append([b["id"], b["date"][:10], f"{name.get(b['outcome'], b['outcome'])}, {b['knob']}"
                     + (" (worlds open)" if b["worlds_open"] else ""),
                     f2(r["score"]) if r else "waiting", f2(r["nothing"]) if r else ""])
    won = f"{rec['won']} of {plural(rec['n'], 'bet')} beat \"nothing changes\"" if rec["n"] else "no bet revealed yet"
    objects.append({"id": "book", "kind": "board", "label": "The betting book", "tip": plural(len(bets), "bet"),
                    "sheet": {"title": "The betting book", "claim": won[0].upper() + won[1:] + ".",
                              "table": {"columns": ["Bet", "Date", "About", "Your score", "Nothing changes"], "rows": rows},
                              "note": "A score is the mean miss, in seed spreads (lower is better). Even a perfect guess "
                                      "scores about 0.46 with 3 seeds: the results themselves are noisy."},
                    "opens": {"depth": "sheet"}})
    if mirror:
        objects.append(mirror)
    ready = sum(b["ready"] for q in qs for b in q["bets"])
    status = f"{n_(ready)} ready to reveal" if ready else plural(len(bets), "bet") if bets else "place your bet"
    return {"context": context(run, world, year), "status": status, "objects": objects,
            "legend": "one easel per question: walk in to draw your guess. A coral flag: a bet is ready to reveal. "
                      "The book on the notice board keeps every bet and its score."
                      + (" In the mirror, two worlds that share their dice." if mirror else ""),
            "lists": [{"title": "Everything here", "items": [{"label": o["label"], "value": o["tip"], "open": o["id"]} for o in objects]}]}
