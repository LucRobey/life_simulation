"""The people (M8, docs/APP.md 9.3, LAYOUT.md 4 "The people"): Z3, Z4, Z7, Z8, Z9.

Everything is computed on request from yearly.parquet, events.parquet and the digest's lens
tables, and kept in memory per run (`base`, keyed by the yearly file's time stamp):
- `scene(...)`: the sample of every year (the lenses' homes, the Village's stable slots, so the
  homes stand where they stand in The years), who is who (`sample`), the casting chips and, for the
  asked year, the spec's `people` list;
- `person(...)`: a life (Z4): name, dates, traits in words, the yearly path, the three needs,
  events, the told story and its board;
- `family(...)`: the family river (Z3): one strand per person of the founder's family;
- `casting(...)` (Z7), `fates(...)` (Z8, analysis/fates.py), `search(...)` (Z9).
The page only draws: every number, class and sentence comes from here.
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

import numpy as np

from ..scenes import context, headline, marks, n_, pick_year, villages

YEARLY = ["year", "id", "sex", "age", "hh", "n_hh", "partner", "mother", "father", "money_pc", "K_pc", "aspiration",
          "skill", "effort_mean", "H_mean", "hunger_mean", "wage_mean", "edu", "n_children",
          "I", "D", "A", "W", "P", "C", "G", "g_I", "g_D", "g_A", "g_W", "g_P", "g_C", "g_G"]
EDU = ["no school", "basic school", "advanced school"]
FIFTH = ["the poorest fifth", "the lower-middle fifth", "the middle fifth", "the upper-middle fifth", "the richest fifth"]
CAUSE = {"old_age": "of old age", "starvation": "of hunger"}


# ---------------------------------------------------------------- the run, once
class Base:
    """One run's people: the Run (needed columns), kin (stories.Kin), names, the casting cards."""

    def __init__(self, run_dir: Path, settings: dict):
        import names
        import stories
        from load import Run, within_group_rank
        import pyarrow.parquet as pq
        cols = [c for c in YEARLY if c in pq.read_schema(Path(run_dir) / "yearly.parquet").names]
        self.run = Run(str(run_dir), yearly_columns=cols)
        y = self.run.yearly
        mob, pe = settings["mobility"], settings["people"]
        self.adult_ages = tuple(int(a) for a in mob["adult_ages"])
        self.kin = stories.kin(self.run, self.adult_ages)
        self.names = names.for_run(self.run)
        self.cards = stories.casting(self.run, self.adult_ages, int(pe["casting"]["min_members"]),
                                     float(settings["digest"]["gen_years"]))
        self.cast_of: dict[int, list[str]] = {}
        for c in self.cards:
            for i in c["members"]:
                self.cast_of.setdefault(int(i), []).append(c["id"])
        self.rank = self.run.wealth_rank
        self._wealth_rank = None
        self.within_group_rank = within_group_rank
        self.death = self.run.death_of
        self.years = np.unique(y["year"]).astype(int)
        self.settings = settings

    def wealth_rank(self) -> np.ndarray:
        """Within-year rank of money_pc + K_pc (the river's option)."""
        if self._wealth_rank is None:
            y = self.run.yearly
            self._wealth_rank = self.within_group_rank(y["money_pc"] + y.get("K_pc", 0.0), y["year"])
        return self._wealth_rank

    def cfg(self):
        """The run's own config (the model's functions need it), else the default one."""
        if getattr(self, "_cfg", None) is None:
            from lifesim.config import load
            from .. import ROOT
            p = Path(self.run.path) / "config.yaml"
            cfg = load(p) if p.exists() else None
            self._cfg = cfg if cfg is not None and "needs" in cfg else load(ROOT / "config" / "default.yaml")
        return self._cfg

    def name(self, pid: int) -> str:
        return self.names.of(int(pid))

    def known(self, pid: int) -> bool:
        return int(pid) in self.run.rows_by_id or int(pid) in self.run.parents

    def rows(self, pid: int) -> np.ndarray:
        r = self.run.rows_by_id.get(int(pid))
        if r is None:
            raise KeyError(pid)
        return r


@lru_cache(maxsize=2)
def _base(run_dir: str, stamp: float, key: str) -> Base:
    import json
    return Base(Path(run_dir), json.loads(key))


def base(run_dir, settings: dict) -> Base:
    import json
    p = Path(run_dir).resolve()
    key = json.dumps({k: settings[k] for k in ("mobility", "people", "digest", "lenses")}, sort_keys=True)
    return _base(str(p), (p / "yearly.parquet").stat().st_mtime, key)


def surname_line(b: Base, pid: int) -> dict:
    top = int(b.kin.line[pid]) if 0 <= pid < b.kin.n else int(pid)
    return {"line": top, "surname": b.names.surname(pid)}


def who(b: Base, pid: int) -> dict:
    """{id, name, born, died} of anyone (a link in a sheet)."""
    pid = int(pid)
    d = b.death.get(pid)
    by = b.run.birth_year.get(pid)
    return {"id": pid, "name": b.name(pid), "born": None if by is None else round(by),
            "died": None if not d else round(d[0])}


# ---------------------------------------------------------------- the scene (the island)
def scene(run_dir, run: dict, world: dict | None, settings: dict, year=None) -> dict:
    """The people (APP.md 9.3 "Scene people"): the sample of every year with the Village's slots."""
    from . import household as HO
    from . import lenses as LN
    if not LN.has_lenses(run_dir):
        raise LookupError(f"The run '{run['id']}' has a digest from an older version of the app: compute it again.")
    b = base(run_dir, settings)
    vs = villages(run_dir, settings)
    years = [v["year"] for v in vs]
    y = pick_year(np.array(years), year)
    every = int(settings["lenses"]["sample_every"])
    hm = LN.homes(run_dir, settings)
    homes = [hm.get(yr, []) for yr in years]
    block = LN.block(run_dir, settings, "village", None, years)
    lp = LN.tables(run_dir)["lenses_people"]
    sample = {}
    for j, i in enumerate(lp["id"].tolist()):
        sample[int(i)] = [int(lp["sex"][j]), int(lp["birth"][j]), int(lp["last"][j]), b.name(i),
                          int(b.kin.line[i]) if i < b.kin.n else int(i), b.cast_of.get(int(i), [])]
    timeline = []
    events = LN.events(homes, sample, years)               # "Live it": the same events as in The years
    for v, hs, ev, head in zip(vs, homes, events, headline(run_dir, vs)):
        k = sum(len(h[3]) for h in hs)
        did = ev["say"].partition(": ")[2]
        timeline.append({"year": v["year"], "pop": v["pop"], **marks(v, settings), **head, "n": k,
                         "say": f"{n_(k)} people of {n_(v['pop'])} · 1 in {every} households" + (f" · {did}" if did else "")})
    yi = years.index(y)
    people = []
    for h in homes[yi]:
        for m in h[3]:
            s = sample[m[0]]
            people.append({"id": m[0], "name": s[3], "sex": s[0], "age": y - s[1], "hh": h[0], "family": s[4],
                           "H": m[1] / 100, "hunger": m[7] / 1000, "cast": s[5]})
    chips = [{k: c[k] for k in ("id", "chip", "kind", "how", "caption", "pid", "n")} | {"in_sample": sum(1 for i in c["members"] if i in sample)}
             for c in b.cards]
    legend = (LN.village_legend(settings) + " A peg's colour is its happiness; a ring on the island = a person the "
              "chosen chip lights; the rest fade. Pick someone up: three bubbles over the head are their needs that year "
              "(food = hunger, work = effort, comfort = what their possessions leave wanting against their aspiration), "
              "the fuller the stronger. Click a house to walk in: where its money went that year.")
    board = {"id": "board", "kind": "board", "label": "The notice board",
             "tip": "Everyone on the island this year and every casting card, as a plain list",
             "sheet": {"topic": "family", "title": "The notice board",
                       "claim": f"The {n_(len(people))} people of the followed households alive in year {y} (1 in {every} "
                                f"households, the homes of The years), and the {len(chips)} casting cards of this run."},
             "opens": {"depth": "sheet"}}
    return {"context": context(run, world, y), "status": timeline[yi]["say"], "legend": legend,
            "objects": [board], "timeline": timeline, "homes": homes, "saved": HO.saved(run_dir, years, homes),
            "lens": block, "sample": sample, "events": events,
            "people": people, "casting": chips, "sample_every": every,
            "lists": [{"title": "Casting", "topic": "family",
                       "items": [{"label": c["chip"], "value": c["how"], "open": "cast:" + c["id"]} for c in chips]}]}


# ---------------------------------------------------------------- a life (Z4)
def needs(b: Base, rows: np.ndarray) -> dict[str, list]:
    """The three bubbles per yearly row (APP.md 9.3): food = hunger (clipped to 1), work = effort,
    comfort = 1 − s_c(κ = K_pc, a) by the model's own function (happiness.satisfactions)."""
    from lifesim.systems.happiness import satisfactions
    y = b.run.yearly
    hunger = np.clip(np.nan_to_num(y["hunger_mean"][rows]), 0, 1) if "hunger_mean" in y else np.zeros(len(rows))
    effort = np.clip(np.nan_to_num(y["effort_mean"][rows]), 0, 1) if "effort_mean" in y else np.zeros(len(rows))
    if "K_pc" in y and "aspiration" in y:
        z = np.zeros(len(rows))
        comfort = 1 - satisfactions(b.cfg(), z, z, y["K_pc"][rows], y["aspiration"][rows], y["money_pc"][rows])[2]
    else:
        comfort = np.zeros(len(rows))
    return {"food": [round(float(v), 3) for v in hunger], "work": [round(float(v), 3) for v in effort],
            "comfort": [round(float(v), 3) for v in comfort]}


def _f(v, d=3):
    return None if v is None or not np.isfinite(v) else round(float(v), d)


def _events(b: Base, pid: int) -> list[list]:
    """[[year, sentence], ...] of one life, from events.parquet (in the storyteller's voice)."""
    e = b.run.events
    if not e:
        return []
    by = b.run.birth_year.get(pid)
    age = lambda yr: "" if by is None else f" at {yr - by:.0f}"  # noqa: E731
    out = []
    mine = np.flatnonzero((e["person"] == pid) | (e["other"] == pid))
    for i in mine[np.argsort(e["day"][mine], kind="stable")].tolist():
        t, p, o, yr = str(e["type"][i]), int(e["person"][i]), int(e["other"][i]), float(e["year"][i])
        v = float(e["value"][i])
        if t == "birth" and p == pid:
            text = "born"
        elif t == "birth" and o == pid:
            text = f"a child is born: {b.name(p)}"
        elif t == "pair" and str(e["info"][i]) == "founder":
            text = f"already lives with {b.name(o if p == pid else p)} when the world begins"
        elif t == "pair":
            text = f"pairs with {b.name(o if p == pid else p)}{age(yr)}"
        elif t == "leave_home" and p == pid:
            text = f"leaves home{age(yr)}"
        elif t == "school_done" and p == pid:
            text = f"finishes {EDU[min(2, int(v))]}" if v >= 1 else "finishes school"
        elif t == "school_fail" and p == pid:
            text = "fails a school year"
        elif t == "retire" and p == pid:
            text = f"retires{age(yr)}"
        elif t == "orphan_moved" and p == pid:
            text = "orphaned, taken in by another household"
        elif t == "inherit" and p == pid:
            text = f"inherits {v:,.0f} coins from {b.name(o)}"
        elif t == "estate_lost" and p == pid:
            text = f"leaves {v:,.0f} coins and nobody to inherit them"
        elif t == "death" and p == pid:
            text = f"dies {CAUSE.get(str(e['info'][i]), '(' + str(e['info'][i]) + ')')} at {v:.0f}"
        else:
            continue
        out.append([int(yr), text])
    return out


def person(run_dir, settings: dict, pid: int) -> dict:
    """A life (Z4, APP.md 5 and 9.3)."""
    import biography
    from load import rank_to_quintile
    b = base(run_dir, settings)
    pid = int(pid)
    rows = b.rows(pid)
    y = b.run.yearly
    first = int(rows[0])
    sex = int(y["sex"][first])
    d = b.death.get(pid)
    by = b.run.birth_year.get(pid)
    m, f = b.run.parents.get(pid, (-1, -1))
    partners = []
    for p in y["partner"][rows].tolist():
        if p >= 0 and p not in partners:
            partners.append(int(p))
    traits = {k: float(y[k][first]) for k in "IDAWPCG" if k in y}
    q = b.run.quintile_of(pid)
    years = y["year"][rows].astype(int)
    rank = b.rank[rows]
    path = {"year": years.tolist(), "age": y["age"][rows].astype(int).tolist(),
            "rank": [_f(v) for v in rank], "H": [_f(v) for v in y["H_mean"][rows]],
            "effort": [_f(v) for v in y["effort_mean"][rows]] if "effort_mean" in y else None,
            "skill": [_f(v) for v in y["skill"][rows]] if "skill" in y else None,
            "edu": y["edu"][rows].astype(int).tolist() if "edu" in y else None,
            "hh": y["hh"][rows].astype(int).tolist(), **needs(b, rows)}
    return {
        "id": pid, "name": b.name(pid), "sex": sex, "family": surname_line(b, pid),
        "born": None if by is None else round(by), "died": None if not d else round(d[0]),
        "death": None if not d else {"year": round(d[0]), "age": round(d[1]), "cause": CAUSE.get(d[2], d[2])},
        "founder": pid < b.kin.n0, "first_year": int(years[0]), "last_year": int(years[-1]),
        "parents": [who(b, p) for p in (m, f) if p >= 0], "partners": [who(b, p) for p in partners],
        "children": [who(b, c) for c in b.run.children.get(pid, [])],
        "traits": traits, "traits_words": biography.traits_in_words(traits),
        "start": FIFTH[rank_to_quintile(float(rank[0]))] if np.isfinite(rank[0]) else None,
        "end": FIFTH[q] if q is not None else None,
        "cast": b.cast_of.get(pid, []), "founders": founders(b, pid),
        "path": path, "events": _events(b, pid), "story": biography.story(b.run, pid).split("\n"),
        "board": {"x": years.tolist(), "xlabel": "year", "ylabel": "wealth rank (0 the poorest, 1 the richest)",
                  "topic": "money", "ymin": 0, "ymax": 1,
                  "series": [{"label": "wealth rank", "y": path["rank"], "role": "main"},
                             {"label": "happiness H", "y": path["H"], "role": "also"}],
                  "note": "The solid line is the wealth rank of their household's money per member among everyone alive "
                          "that year; the dashed line is their happiness H (0 to 1). The peg stands at the shared year."},
    }


def founders(b: Base, pid: int):
    """The founder shares of ANALYSIS.md ("descends from n of N0 founders", the five largest) when
    analysis/ancestry.py (the roots, built on its own branch) is there; None until then."""
    try:
        import ancestry
        if getattr(b, "_ancestry", None) is None:
            b._ancestry = ancestry.Ancestry(b.kin.mother, b.kin.father, b.kin.n0)
        r = b._ancestry.founder_shares(int(pid))
    except Exception:  # noqa: BLE001 — not merged yet, or another shape: the sheet says nothing
        return None
    return {"n": int(r["n"]), "of": int(b.kin.n0),
            "top": [{"id": int(f), "name": b.name(int(f)), "share": round(float(a), 4)} for f, a in r["top"]]}


# ---------------------------------------------------------------- the family river (Z3)
def family(run_dir, settings: dict, pid: int, depth: int = 3, measure: str = "money") -> dict:
    """The river of the founder's family containing pid (APP.md 9.3): x = year, y = wealth rank,
    colour = H, a dot at death, a ring where a partner joins. The `river_strands` people nearest pid
    (ancestors and descendants within `depth` generations, nearest first) in full, the rest thin."""
    import stories
    b = base(run_dir, settings)
    pid = int(pid)
    b.rows(pid)
    top = int(b.kin.line[pid])
    members = (np.flatnonzero(b.kin.anc[:, top]).tolist() if top < b.kin.n0      # a founder's family (founders stop it)
               else [p for p, _ in stories.descendants(b.run, top)])
    inside = set(members)
    cap = int(settings["people"]["river_strands"])
    near, seen, frontier = [pid], {pid}, [pid]
    for _ in range(max(1, int(depth))):                       # ring by ring: parents and children
        nxt = []
        for p in frontier:
            for q in [*b.run.parents.get(p, (-1, -1)), *b.run.children.get(p, [])]:
                if q >= 0 and q in inside and q not in seen:
                    seen.add(q)
                    nxt.append(q)
        near += sorted(nxt)
        frontier = nxt
    full = set(near[:cap])
    y = b.run.yearly
    rank = b.wealth_rank() if measure == "wealth" else b.rank
    strands = []
    for p in members:
        rows = b.run.rows_by_id.get(p)
        if rows is None:
            continue
        on = p in full
        keep = rows if on or len(rows) <= 3 else rows[::3]
        if keep[-1] != rows[-1]:
            keep = np.r_[keep, rows[-1]]
        d = b.death.get(p)
        s = {"id": int(p), "full": on, "years": y["year"][keep].astype(int).tolist(),
             "rank": [_f(v) for v in rank[keep]], "died": None if not d else round(d[0])}
        if on:
            s["name"] = b.name(p)
            s["H"] = [_f(v, 2) for v in y["H_mean"][keep]]
            rings, prev = [], -1
            for yr, q in zip(y["year"][rows].astype(int).tolist(), y["partner"][rows].tolist()):
                if q >= 0 and q != prev:
                    rings.append({"year": yr, "id": int(q), "name": b.name(q), "surname": b.names.surname(q),
                                  "line": int(b.kin.line[q]) if q < b.kin.n else int(q), "same": q in inside})
                prev = q
            s["partners"] = rings
        strands.append(s)
    strands.sort(key=lambda s: (s["full"], s["id"]))           # thin ones first: the full ones are drawn on top
    first = min((s["years"][0] for s in strands), default=0)
    what = "money + possessions" if measure == "wealth" else "money"
    return {"pid": pid, "name": b.name(pid), "measure": measure, "depth": int(depth),
            "family": {"top": top, "name": b.name(top), "surname": b.names.surname(top), "n": len(members),
                       "drawn": len(strands), "full": len(full)},
            "years": [int(first), int(b.kin.end)], "strands": strands,
            "legend": f"One strand per person of the family of {b.name(top)} (the founder and every descendant, through sons "
                      f"and daughters): x = year, height = the wealth rank ({what} per member of their household among everyone "
                      f"alive that year), colour = happiness H. A child's strand starts inside its parents' household, so it "
                      f"leaves the parent's strand when the child leaves home. A dot = a death; a ring = a partner joins. "
                      f"The {len(full)} people nearest {b.name(pid)} ({int(depth)} generations up and down, at most {cap}) "
                      f"are drawn in full, the rest thin and grey.",
            "note": f"{n_(len(members))} people in this family, {n_(len(strands))} seen in the yearly snapshots."}


# ---------------------------------------------------------------- casting (Z7), two fates (Z8), search (Z9)
def casting(run_dir, settings: dict) -> dict:
    b = base(run_dir, settings)
    return {"cards": [{k: v for k, v in c.items() if k != "members"} | {"name": b.name(c["top"]), "pid_name": b.name(c["pid"])}
                      for c in b.cards]}


def _fates(b: Base) -> tuple[dict, list]:
    if getattr(b, "_fates", None) is None:
        import fates as F
        fs, mob = b.settings["people"]["fates"], b.settings["mobility"]
        st = F.starts(b.run, int(mob["child_age"]), b.adult_ages)
        b._fates = (st, F.alike_pairs(st, float(fs["birth"]), float(fs["rank"]), float(fs["traits"])))
    return b._fates


def fates(run_dir, settings: dict, a=None, b_=None) -> dict:
    """Two fates (Z8): two lives aligned by age; no ids = the first alike pair (the widest)."""
    import biography
    b = base(run_dir, settings)
    st, pairs = _fates(b)
    if a in (None, "") or b_ in (None, ""):
        if not pairs:
            raise LookupError("This run has no two alike people (born close, same start, same traits).")
        a, b_ = pairs[0][0], pairs[0][1]
    a, b_ = int(a), int(b_)
    b.rows(a), b.rows(b_)
    at = {int(i): j for j, i in enumerate(st["id"].tolist())}
    y = b.run.yearly
    fs = b.settings["people"]["fates"]

    def side(pid):
        rows = b.rows(pid)
        j = at.get(pid)
        tr = {k: float(y[k][rows[0]]) for k in "IDAWPCG" if k in y}
        return {**who(b, pid), "sex": int(y["sex"][rows[0]]), "family": surname_line(b, pid),
                "start": None if j is None else _f(st["start"][j]), "end": None if j is None else _f(st["end"][j]),
                "traits_words": biography.traits_in_words(tr),
                "ages": y["age"][rows].astype(int).tolist(), "rank": [_f(v) for v in b.rank[rows]],
                "H": [_f(v, 2) for v in y["H_mean"][rows]], "events": _events(b, pid)}

    A, B = side(a), side(b_)
    ages = list(range(0, max(A["ages"][-1], B["ages"][-1]) + 1))

    def by_age(s, key):
        m = dict(zip(s["ages"], s[key]))
        return [m.get(x) for x in ages]

    ja, jb = at.get(a), at.get(b_)
    alike = None
    if ja is not None and jb is not None:
        db = abs(float(st["birth"][ja] - st["birth"][jb]))
        dr = abs(float(st["start"][ja] - st["start"][jb]))
        dt = float(np.linalg.norm(st["traits"][ja] - st["traits"][jb])) if st["traits"].shape[1] else 0.0
        alike = {"birth": round(db, 1), "rank": round(dr, 3), "traits": round(dt, 3),
                 "yes": db <= float(fs["birth"]) and dr <= float(fs["rank"]) and dt <= float(fs["traits"])}
    boards = [{"x": ages, "xlabel": "age", "ylabel": "wealth rank (0 the poorest, 1 the richest)", "topic": "money",
               "ymin": 0, "ymax": 1, "xint": True,
               "series": [{"label": A["name"], "y": by_age(A, "rank"), "role": "main"},
                          {"label": B["name"], "y": by_age(B, "rank"), "role": "also"}]},
              {"x": ages, "xlabel": "age", "ylabel": "happiness H", "topic": "mind", "ymin": 0, "xint": True,
               "series": [{"label": A["name"], "y": by_age(A, "H"), "role": "main"},
                          {"label": B["name"], "y": by_age(B, "H"), "role": "also"}]}]
    return {"a": A, "b": B, "alike": alike, "n_pairs": len(pairs), "boards": boards,
            "pairs": [{"a": p, "b": q, "gap": round(g, 3), "names": [b.name(p), b.name(q)]} for p, q, g in pairs[:12]],
            "rule": f"Alike = born at most {fs['birth']:g} years apart, their parents' wealth rank at age "
                    f"{b.settings['mobility']['child_age']} at most {fs['rank']:g} apart, and their seven traits at most "
                    f"{fs['traits']:g} apart (Euclidean). End = the mean wealth rank at ages {b.adult_ages[0]}–{b.adult_ages[1]}. "
                    f"This run has {len(pairs)} alike pairs; the first shown is the one whose ends are furthest apart."}


def search(run_dir, settings: dict, q: str) -> dict:
    """Anyone by name prefix (first name, surname or the full name) or by id, at most `people.search_max`."""
    from . import lenses as LN
    b = base(run_dir, settings)
    q = (q or "").strip()
    cap = int(settings["people"]["search_max"])
    sample = set(LN.tables(run_dir)["lenses_people"]["id"].tolist()) if LN.has_lenses(run_dir) else set()
    hits: list[int] = []
    if re.fullmatch(r"#?\d+", q):
        i = int(q.lstrip("#"))
        hits = [i] if i in b.run.rows_by_id else []
    elif q:
        if getattr(b, "_all_names", None) is None:
            b._all_names = [(i, b.name(i).lower()) for i in sorted(b.run.rows_by_id)]
        ql = q.lower()
        hits = [i for i, nm in b._all_names if nm.startswith(ql) or nm.split(" ", 1)[-1].startswith(ql)]
        hits.sort(key=lambda i: (i not in sample, b.name(i), i))
    return {"q": q, "n": len(hits), "results": [who(b, i) | {"sample": i in sample} for i in hits[:cap]]}
