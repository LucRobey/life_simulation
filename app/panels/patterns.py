"""The pattern search's room (M21, docs/APP.md 9.14): which worlds are compared, their lives measured once, the links in words.
The math is analysis/patterns.py. A request reads digest/lives.parquet, never a run's yearly table: a world without that file
is measured by one background thread, and the room says how far it is."""
from __future__ import annotations

import threading
from itertools import combinations
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from .. import notions as N
from .. import subjects as SB
from ..scenes import n_, plural
from .seeds import world_of

WORD = {"emerged": "emerged", "tug": "tug of war", "against": "against the rule", "written": "written in the rules"}
ANSWERS = [{"id": "up", "label": "Rise together"}, {"id": "down", "label": "Move apart"}, {"id": "none", "label": "No link"}]


def _math():
    import patterns  # analysis/patterns.py
    return patterns


def _digest():
    import digest  # analysis/digest.py
    return digest


# ---------------------------------------------------------------- the worlds
class Lives:
    """The lives of the worlds asked for, kept in memory, and the thread that measures those without a file yet."""

    def __init__(self, settings: dict):
        self.settings, self.p = settings, settings["patterns"]
        self.lock = threading.Lock()
        self.kept: dict[Path, tuple] = {}          # folder -> (time of its file, lives, measure)
        self.found: dict[tuple, dict] = {}         # the worlds compared -> the search
        self.bad: set[Path] = set()                # cannot be measured (a very old or unreadable table)
        self.todo: list[Path] = []
        self.thread = None

    def file(self, folder: Path) -> Path:
        return folder / "digest" / "lives.parquet"

    def there(self, folder: Path) -> bool:
        kept = self.kept.get(folder)
        try:
            if kept and kept[0] == self.file(folder).stat().st_mtime_ns:
                return True
        except OSError:
            return False
        return _digest().has_lives(folder, self.settings)

    def usable(self, folder: Path) -> bool:
        return folder not in self.bad and (self.there(folder) or (folder / "yearly.parquet").exists())

    def measure_later(self, folders: list[Path]) -> None:
        with self.lock:
            self.todo += [f for f in folders if f not in self.todo]
            if self.thread is None or not self.thread.is_alive():
                self.thread = threading.Thread(target=self._work, daemon=True)
                self.thread.start()

    def _work(self):
        while True:
            with self.lock:
                if not self.todo:
                    self.thread = None
                    return
                folder = self.todo[0]
            try:
                ok = self.there(folder) or _digest().write_lives(folder, self.settings)
            except Exception:  # noqa: BLE001 (a run deleted or damaged meanwhile: the room goes on with the others)
                ok = False
            with self.lock:
                if not ok:
                    self.bad.add(folder)
                self.todo.remove(folder)

    def get(self, folder: Path) -> tuple:
        """(time, lives, measure) of a measured world."""
        t = self.file(folder).stat().st_mtime_ns
        kept = self.kept.get(folder)
        if kept is None or kept[0] != t:
            table = pq.read_table(self.file(folder))
            lives = {c: table.column(c).to_numpy() for c in table.column_names}
            kept = self.kept[folder] = (t, lives, _math().measure(lives, self.p["decade"]))
        return kept

    def search(self, folders: list[Path]) -> dict:
        got = [self.get(f) for f in folders]
        key = tuple((f, g[0]) for f, g in zip(folders, got))
        if key not in self.found:
            p = self.p
            self.found[key] = _math().search([g[2] for g in got], p["alpha"], p["same"], p["floor"], p["explains"])
        return self.found[key]


def worlds(cat: dict, run: dict, runs_dir, lives: Lives) -> list[tuple[int, Path]]:
    """[(seed, folder)] of the finished runs with the current run's settings and version, one per seed, lowest first."""
    w, out = world_of(cat, run["id"]), {}
    for r in (cat["runs"][i] for i in (w["runs"] if w else [run["id"]])):
        folder = Path(runs_dir) / r["id"]
        if r["seed"] is None or r["seed"] in out or r["failed"] or r.get("sealed") or (r["years"] or 0) < lives.p["min_years"] or not lives.usable(folder):
            continue
        out[r["seed"]] = folder
    return sorted(out.items())


# ---------------------------------------------------------------- words
class Words:
    """The sentences of one search. `facts` = config/app.yaml patterns.facts, in the order of a life."""

    def __init__(self, facts: dict, merged: dict):
        self.facts, self.order, self.merged = facts, list(facts), merged

    def with_(self, f: str) -> list[str]:
        """A fact and those that count as it."""
        return [f, *(g for g in self.order if self.merged.get(g) == f)]

    def subjects(self, f: str) -> list[str]:
        return list(dict.fromkeys(s for g in self.with_(f) for s in self.facts[g]["subjects"]))

    def pair(self, x: str, y: str) -> tuple[str, str]:
        return (x, y) if self.order.index(x) < self.order.index(y) else (y, x)

    def name(self, f: str) -> str:
        return self.facts[f]["name"]

    def say(self, x: str, y: str, r: float) -> str:
        return f"{self.facts[x]['who']} {self.facts[y]['more' if r > 0 else 'less']}."


def listed(words: list[str]) -> str:
    return " and ".join([", ".join(words[:-1])] * (len(words) > 1) + words[-1:])


def capital(s: str) -> str:
    return s[:1].upper() + s[1:]


def signed(v: float) -> str:
    a = f"{abs(v):.2f}"
    return a if a == "0.00" else ("−" if v < 0 else "+") + a


def rules_between(P, head, x: str, y: str) -> list[dict]:
    """The rules with an arrow between two facts: [{id, title, signs}], in the registry's order."""
    title, out = {n.id: n.title for n in N.NOTIONS}, []
    for rule, arrows in P.ARROWS.items():
        s = {s for a, b, s in arrows if {head(a), head(b)} == {x, y}}
        if s:
            out.append({"id": rule, "title": title[rule], "signs": sorted(s)})
    return out


def why(label: str, rules: list[dict]) -> str:
    def of(*signs):
        return listed([f"\"{r['title']}\"" for r in rules if set(signs) & set(r["signs"])])
    if label == "emerged":
        return "No rule ties these two facts: this comes from many rules acting together."
    if label == "tug":
        return f"Rules pull both ways: up through {of(1)}, down through {of(-1)}. No rule says which one wins."
    if label == "against":
        return f"{of(1, -1)} pushes the other way: something else is stronger."
    return f"Written in {of(1, 0, -1)}."


# ---------------------------------------------------------------- the room
def card(P, W: Words, link: dict, rs: list, subject: str | None) -> dict:
    x, y = W.pair(link["x"], link["y"])
    rules = rules_between(P, lambda f: W.merged.get(f, f), x, y)
    own = W.subjects(y)
    test = subject if subject in own else own[0]
    out = {"x": x, "y": y, "say": W.say(x, y, link["mean"]), "r": link["r"], "mean": link["mean"], "label": link["label"], "word": WORD[link["label"]],
           "why": why(link["label"], rules), "rules": [{"id": r["id"], "title": r["title"]} for r in rules], "by": None, "under": [],
           "test": {"subject": test, "title": SB.find(test)["title"]},
           "notes": [f"{capital(W.name(f))} stands for {listed([W.name(g) for g in W.with_(f)[1:]])} too: they rank people almost the same way."
                     for f in (x, y) if len(W.with_(f)) > 1]}
    if link["by"]:
        q = link["by"]["q"]
        i, j, k = (P.FACTS.index(f) for f in (x, y, q))
        left, mean = float(np.mean([P.partial(r[i, j], r[i, k], r[j, k]) for r in rs])), link["mean"]
        ends = "all but disappears" if abs(left) < 0.05 else "turns around" if left * mean < 0 else "shrinks"
        out["by"] = {"q": q, "name": W.name(q), "left": left,
                     "say": f"It passes through {W.name(q)}: among people alike in {W.name(q)}, the link {ends}, from {signed(mean)} to {signed(left)}."}
    return out


def fold(cards: list[dict]) -> list[dict]:
    """A card explained by q goes under the strongest card of a link with q; the others stay in front, strongest first."""
    front = [c for c in cards if not c["by"]]
    for c in (c for c in cards if c["by"]):
        q = c["by"]["q"]
        home = next((o for o in front if q in (o["x"], o["y"]) and {c["x"], c["y"]} & {o["x"], o["y"]}), None)
        if home:
            home["under"].append(c)
        else:
            front.append(c)
    return sorted(front, key=lambda c: -abs(c["mean"]))


def guesses(P, W: Words, S: dict, rs: list, mine, cards: list[dict]) -> list[dict]:
    """Three pairs to guess: the strongest that rise together and that move apart, and the one closest to no link at all."""
    linked = {frozenset((c["x"], c["y"])) for c in cards}
    cards = sorted(cards, key=lambda c: c["label"] == "written")                # what no rule says is the better question
    out = [next((c for c in cards if c["mean"] > 0), None), next((c for c in cards if c["mean"] < 0), None)]
    out = [c for c in out if c]
    far = []
    for a, b in combinations([f for f in S["facts"] if f not in P.IDLE], 2):
        if (P.STAGE[a] or P.STAGE[b]) and (mine(a) or mine(b)) and frozenset((a, b)) not in linked:
            v = [float(r[P.FACTS.index(a), P.FACTS.index(b)]) for r in rs]
            far.append((max(map(abs, v)), *W.pair(a, b), v))
    if far:
        top, x, y, v = min(far)
        if top < S["weakest"]:
            out.append({"x": x, "y": y, "r": v, "mean": 0.0, "say": "These worlds show no link between them."})
    out += [c for c in cards if all(c is not o for o in out)][:max(0, 3 - len(out))]
    turn = sum(map(ord, out[0]["x"])) % len(out) if out else 0                 # not always in the same order
    return [{"x": c["x"], "y": c["y"], "ask": f"{capital(W.name(c['x']))} and {W.name(c['y'])}", "answer": "up" if c["mean"] > 0 else "down" if c["mean"] < 0 else "none",
             "say": c["say"], "r": c["r"][:3]} for c in out[turn:] + out[:turn]]


def few(cat: dict, run: dict, seeds: list, p: dict) -> dict:
    """What is missing: how many worlds, and the launch form's years and seeds."""
    w, short = world_of(cat, run["id"]), (run["years"] or 0) < p["min_years"]
    used = set() if short else {cat["runs"][i]["seed"] for i in (w["runs"] if w else [])}
    need = p["seeds"] if short else p["seeds"] - len(seeds)
    new = [s for s in range(1, need + len(used) + 1) if s not in used][:need]
    have = (f"This world is {n_(run['years'] or 0)} years long, too short for whole lives." if short else
            f"This world has {plural(len(seeds), 'history', 'histories')} that can be read." if seeds else "No history of this world can be read any more: its yearly tables are gone.")
    return {"state": "few", "say": f"{have} A pattern counts when three worlds with the same rules and different dice all show it, each at least {n_(p['min_years'])} years long.",
            "launch": {"years": int(max(run["years"] or 0, p["min_years"])), "seeds": new}, "need": need}


def room(cat: dict, run: dict, runs_dir, lives: Lives, subject: dict | None) -> dict:
    """GET /api/patterns."""
    P, p, sid = _math(), lives.p, subject["id"] if subject else None
    head = {"subject": subject and {k: subject[k] for k in ("id", "title", "topic")}, "subjects": [{"id": s["id"], "title": s["title"]} for s in SB.listing()["subjects"]]}
    ws = worlds(cat, run, runs_dir, lives)
    if len(ws) < p["seeds"]:
        return head | few(cat, run, ws, p)
    todo = [f for _, f in ws if not lives.there(f)]
    if todo:
        lives.measure_later(todo)
        return head | {"state": "measuring", "done": len(ws) - len(todo), "total": len(ws)}
    folders = [f for _, f in ws]
    S, n = lives.search(folders), [lives.get(f)[2]["n"] for f in folders]
    rs = [lives.get(f)[2]["r"] for f in folders[:3]]
    W = Words(p["facts"], S["merged"])

    def mine(f):
        return sid is None or sid in W.subjects(f)
    cards = [card(P, W, k, rs, sid) for k in S["links"] if mine(k["x"]) or mine(k["y"])]
    written = [c for c in cards if c["label"] == "written"]
    about = any(mine(f) for f in S["facts"] if f not in P.IDLE)
    return head | {
        "state": "ready", "answers": ANSWERS, "guesses": guesses(P, W, S, rs, mine, cards), "cards": fold([c for c in cards if c["label"] != "written"]), "written": written,
        "nothing": None if len(cards) > len(written) else (
            f"Nothing emerged around {subject['title'].lower()} in these worlds." if subject and about else
            f"The search has no fact about {subject['title'].lower()}: it follows people who reach {p['adult_ages'][1]}." if subject else "Nothing emerged in these worlds."),
        "seeds": [s for s, _ in ws], "pairs": S["pairs"], "kept": S["kept"], "confirmed": len(S["links"]), "weakest": S["weakest"],
        "say": f"{plural(len(ws), 'world')} with the same rules and different dice, about {n_(float(np.mean(n)))} whole lives in each. {S['pairs']} pairs of facts were compared: "
               f"{S['kept']} stood out in the first world, and {len(S['links'])} of them came back in the next two, strong enough to show.",
        "note": f"r goes from −1 to +1; 0 is no link. These worlds cannot confirm a link weaker than about {S['weakest']:.2f}. People who die before {p['adult_ages'][1]} are left out."}


def board(cat: dict, run: dict, runs_dir, lives: Lives, x: str, y: str, q: str | None) -> dict:
    """GET /api/patterns/board: y's mean place for the five equal groups of x, one line per world; with q, among people alike in q."""
    P, p = _math(), lives.p
    if any(f not in P.FACTS for f in (x, y, *([q] if q else []))) or len({x, y, q}) < 3:
        raise KeyError("fact")
    ws = worlds(cat, run, runs_dir, lives)
    if len(ws) < p["seeds"] or not all(lives.there(f) for _, f in ws):
        raise LookupError("These worlds are not measured yet.")
    i, j, k = (P.FACTS.index(f) if f else None for f in (x, y, q))
    W, lines = Words(p["facts"], {}), []
    for seed, f in ws:
        _, table, m = lives.get(f)
        r = m["r"]
        lines.append({"seed": seed, "y": P.fifths(table, x, y, q, p["decade"]), "r": float(r[i, j] if k is None else P.partial(r[i, j], r[i, k], r[j, k]))})
    return {"title": f"{capital(W.name(y))}" + (f", among people alike in {W.name(q)}" if q else ""), "x": W.name(x), "y": W.name(y), "lines": lines}
