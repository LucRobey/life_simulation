"""Twin worlds (G3, docs/APP.md 9.8): the mirror on the island of The next bet and its room.
The math is analysis/twins.py. Only worlds of the sealed catalog are read: a sealed world is in no pair."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np

from ..catalog import _fmt, flatten

OUTCOMES = [("pop", "People alive"), ("mean_H", "Mean happiness"), ("mean_skill", "Mean skill of workers")]
COLUMNS = ["id", "year", "sex", "age", "mother", "father", "money_pc", "K_pc", "H_mean"]
MEASURES = [{"id": "wealth", "label": "Wealth", "topic": "money", "unit": "coins per member, possessions included"},
            {"id": "happy", "label": "Happiness", "topic": "mind", "unit": "mean happiness of the year, 0 to 1"}]


# ---------------------------------------------------------------- which worlds are twins
def sets(cat: dict) -> list[dict]:
    """[{id, knob, value, years, n0, base, twin, stranger, seeds}]: one per twin world that has a base."""
    base, strangers, twins = {}, {}, []
    for wid, w in cat["worlds"].items():
        if w.get("sealed") or w.get("scratch") or not w.get("comparable"):
            continue
        knobs = {k: v for k, v in w["diff"].items() if k not in ("sim.years", "sim.n0")}
        if knobs.pop("sim.luck", None) != "personal":
            continue
        key, dice = (w["version"], w["years"], w["n0"]), knobs.pop("sim.dice", 0)
        runs = {}
        for rid in w["runs"]:
            r = cat["runs"][rid]
            if not (r.get("sealed") or r["failed"] or r["logs_deleted"]):
                runs.setdefault(r["seed"], rid)
        if not knobs:
            (strangers if dice else base).setdefault(key, runs)
        elif len(knobs) == 1 and not dice:
            twins.append((key, *next(iter(knobs.items())), runs))
    out = []
    for key, knob, value, runs in twins:
        seeds = sorted(set(runs) & set(base.get(key, {})))
        if seeds:
            _, years, n0 = key
            out.append({"id": f"{knob} = {value:g}" if isinstance(value, float) else f"{knob} = {value}", "knob": knob, "value": value,
                        "years": years, "n0": n0, "seeds": seeds, "base": base[key], "twin": runs,
                        "stranger": strangers.get(key, {})})
    names = [s["id"] for s in out]
    for s in out:
        if names.count(s["id"]) > 1:
            s["id"] += f" · {s['years']:g} years · N0 = {s['n0']}"
    return sorted(out, key=lambda s: s["id"])


# ---------------------------------------------------------------- one world
class World:
    def __init__(self, path: str):
        import names
        import twins as TW
        from load import Run
        self.run = r = Run(path, COLUMNS)
        self.n0, self.years = int(r.meta["n0"]), len(r.years)
        self.names = names.for_run(r)
        b, par = r.ev("birth"), r.parents
        births = list(zip(b["person"].tolist(), b["other"].tolist())) if b else []
        self.line = TW.lines(births, {i: par.get(i, (-1, -1))[0] for i in range(self.n0)}, self.n0)
        self.pid = {v: k for k, v in self.line.items()}
        e = r.events
        self.lives = TW.lives(list(zip(*(e[k].tolist() for k in ("day", "type", "person", "other", "value", "info")))),
                              self.line, self.n0)
        self.means = {k: float(np.mean(r.daily[k])) for k, _ in OUTCOMES}


@lru_cache(maxsize=24)
def _world(path: str, stamp: float) -> World:
    return World(path)


def world(runs_dir, rid: str) -> World:
    p = Path(runs_dir) / rid
    return _world(str(p), (p / "events.parquet").stat().st_mtime)


# ---------------------------------------------------------------- the room
def room(cat: dict, runs_dir, set_id=None, seed=None, founder=None) -> dict:
    """KeyError: no such twin, seed or founder."""
    all_ = sets(cat)
    if not all_:
        raise LookupError("There are no twin worlds yet: they need personal luck (sim.luck) and one other rule changed.")
    s = next((x for x in all_ if x["id"] == set_id), None) if set_id else all_[0]
    if s is None:
        raise KeyError(set_id)
    seed = int(seed) if seed not in (None, "") else s["seeds"][0]
    if seed not in s["seeds"]:
        raise KeyError(seed)
    a, b = world(runs_dir, s["base"][seed]), world(runs_dir, s["twin"][seed])
    return {"sets": [x["id"] for x in all_], "set": s["id"], "knob": s["knob"], "years": a.years, "n0": s["n0"],
            "seeds": s["seeds"], "seed": seed, "measures": MEASURES,
            "labels": {"base": f"{s['knob']} = {_fmt(flatten(a.run.config).get(s['knob']))}", "twin": s["id"].split(" · ")[0]},
            "founders": founders(a, b), "life": life(a, b, founder), **conclusion(s, runs_dir)}


def founders(a: World, b: World) -> list[dict]:
    import twins as TW
    age = _ages(a)
    out = []
    for i in range(a.n0):
        d = TW.parting(a.lives[i], b.lives[i])
        out.append({"id": i, "name": a.names.of(i), "age": age.get(i), "parts": None if np.isinf(d) else d / TW.DAYS,
                    "n": len(a.lives[i]) + len(b.lives[i])})
    return out


def _ages(a: World) -> dict[int, int]:
    """The founders' ages in year 0 (those still alive at its end)."""
    y = a.run.yearly
    m = y["year"] == 0
    return dict(zip(y["id"][m].tolist(), y["age"][m].tolist()))


def pick(a: World, b: World) -> int:
    """The founder shown first: of those who start at 15 to 30, the one whose two lives hold the most events and part."""
    import twins as TW
    young = [i for i, g in _ages(a).items() if 15 <= g <= 30 and i < a.n0] or range(a.n0)
    return max(young, key=lambda i: (np.isfinite(TW.parting(a.lives[i], b.lives[i])), len(a.lives[i]) + len(b.lives[i]), -i))


def life(a: World, b: World, founder=None) -> dict:
    import twins as TW
    i = int(founder) if founder not in (None, "") else pick(a, b)
    if not 0 <= i < a.n0:
        raise KeyError(i)
    la, lb = a.lives[i], b.lives[i]
    day, flags, two = TW.parting(la, lb), TW.own(la, lb), []

    def name(w, pid):                      # the same line keeps the base world's name in both
        line = w.line[pid]
        return a.names.of(a.pid[line]) if line in a.pid else b.names.of(pid)

    for w, evs, mine in ((a, la, flags[0]), (b, lb, flags[1])):
        rows = w.run.rows_by_id.get(i, np.array([], int))
        y = w.run.yearly
        events = []
        for (d, kind, _, other), alone in zip(evs, mine):
            text = {"pair": f"marries {name(w, other)}", "birth": f"has a child, {name(w, other)}", "death": "dies"}[kind]
            events.append({"t": d / TW.DAYS, "kind": kind, "text": text, "alone": alone})
        two.append({"t": (y["year"][rows] + 1).tolist(), "wealth": (y["money_pc"][rows] + y["K_pc"][rows]).tolist(),
                    "happy": y["H_mean"][rows].tolist(), "events": events})
    return {"id": i, "name": a.names.of(i), "sex": int(a.names.sex[i]), "age": _ages(a).get(i),
            "parts": None if np.isinf(day) else day / TW.DAYS, "lives": two}


_done: dict = {}


def conclusion(s: dict, runs_dir) -> dict:
    """S(t) of the twins and of the strangers, and what the rule did (kept in memory per set of runs)."""
    import twins as TW
    key = (str(runs_dir), *(tuple(sorted(s[k].items())) for k in ("base", "twin", "stranger")))
    if key in _done:
        return _done[key]
    curves, diffs = {}, {}
    for kind in ("twin", "stranger"):
        C, D = [], {k: [] for k, _ in OUTCOMES}
        for seed in s["seeds"]:
            if seed not in s[kind]:
                continue
            a, t = world(runs_dir, s["base"][seed]), world(runs_dir, s["twin"][seed])
            x = t if kind == "twin" else world(runs_dir, s["stranger"][seed])
            C.append(TW.together([TW.parting(a.lives[i], x.lives[i]) for i in range(a.n0)], int(s["years"])))
            for k in D:                    # the rule's effect, measured against the base or against the stranger
                D[k].append(t.means[k] - (a if kind == "twin" else x).means[k])
        if C:
            C = np.array(C)
            sd = C.std(axis=0, ddof=1) if len(C) > 1 else np.zeros(C.shape[1])
            curves[kind] = {"n": len(C), "mean": C.mean(axis=0).tolist(), "lo": np.maximum(0, C.mean(axis=0) - sd).tolist(),
                            "hi": np.minimum(1, C.mean(axis=0) + sd).tolist()}
            diffs[kind] = {k: TW.mean_sd(v) for k, v in D.items()}
    effects = []
    for k, label in OUTCOMES:
        (m, sd), other = diffs["twin"][k], diffs.get("stranger", {}).get(k, (None, None))[1]
        enough = sd and other and min(curves[x]["n"] for x in curves) >= 3
        effects.append({"label": label, "mean": m, "sd": sd, "sd_strangers": other,
                        "fewer": (other / sd) ** 2 if enough else None})
    out = {"part": {"x": list(range(int(s["years"]) + 1)), **curves}, "effects": effects}
    if len(_done) > 8:
        _done.clear()
    _done[key] = out
    return out


# ---------------------------------------------------------------- the island
def mirror(cat: dict) -> dict | None:
    """The mirror's scene object, if there is a pair to look at."""
    from ..scenes import plural
    ss = sets(cat)
    if not ss:
        return None
    return {"id": "mirror", "kind": "mirror", "label": "The mirror", "tip": "twin worlds",
            "sheet": {"title": "Twin worlds", "claim": "The same people, the same dice, one rule changed.",
                      "rows": [[s["id"], plural(len(s["seeds"]), "pair")] for s in ss],
                      "note": "Walk in to follow one founder through both worlds."},
            "opens": {"depth": "room"}}
