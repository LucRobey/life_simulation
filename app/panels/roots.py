"""The family roots under the lifted island (M8, docs/APP.md 9.3 "Roots layout", LAYOUT.md 4 The people).

The server lays the family out; the page only scales and draws:
- `roots(...)`: the person in focus, the faces of the last `people.roots_thick` generations (each
  person once, with every pedigree slot they fill), the roots between them, one hair-root bundle per
  great-great-grandparent, the children on the island's edge (folded past `people.roots_children`),
  the soil lines every `people.soil_years`, the founder shares and the gene chips;
- `thread(...)`: one gene's copy followed from the person to where it entered the story.
x is a slot's place in a balanced binary tree (-1 .. 1, mother left, the person at 0); depth is
the birth year. The math is in docs/ANALYSIS.md ("The people: ancestry, roots and gene threads").
"""
from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

import numpy as np

import ancestry as A
import biography  # noqa: F401  (kept for callers)
import names
from load import TRAIT_NAMES, TRAITS, Run

COLS = ["year", "id", "age", "sex", "mother", "father", "partner"]
GENE_LABELS = {k: TRAIT_NAMES[k].lower() for k in TRAITS}
GEN_WORDS = ["", "parent", "grandparent", "great-grandparent", "great-great-grandparent"]


class Family:
    """One run's parents, births, genes and founder lines, loaded once."""

    def __init__(self, run_dir):
        p = Path(run_dir)
        import pyarrow.parquet as pq
        have = pq.read_schema(p / "yearly.parquet").names
        genes = [c for c in have if c.startswith("g_")]
        self.run = Run(str(p), yearly_columns=[c for c in COLS if c in have] + genes)
        self.anc = A.from_run(self.run, genes)
        self.line = A.lineage(self.anc)
        y = self.run.yearly
        self.partner: dict[int, int] = {}
        if "partner" in y and len(y["id"]):
            order = np.lexsort((y["year"], y["id"]))
            for i, q in zip(y["id"][order], y["partner"][order]):
                if q >= 0:
                    self.partner[int(i)] = int(q)          # the last partner seen
        self.years: dict[int, tuple[int, int]] = {
            pid: (int(y["year"][rows[0]]), int(y["year"][rows[-1]])) for pid, rows in self.run.rows_by_id.items()}

    def exists(self, pid: int) -> bool:
        return 0 <= pid < self.anc.N and (pid in self.run.parents or pid in self.run.birth_year
                                          or pid in self.run.death_of)

    def birth(self, pid: int) -> float | None:
        b = self.anc.birth[pid] if 0 <= pid < self.anc.N else np.nan
        return None if np.isnan(b) else round(float(b), 1)

    def who(self, pid: int) -> dict:
        """What the page shows of anybody: name, dates, sex, founder line and its colour."""
        d = self.run.death_of.get(pid)
        rows = self.run.rows_by_id.get(pid)
        sex = None if rows is None else ("f" if int(self.run.yearly["sex"][rows[0]]) == 0 else "m")
        fam = int(self.line[pid])
        return {"id": pid, "name": names.for_run(self.run).of(pid), "sex": sex, "birth": self.birth(pid),
                "death": None if d is None else round(d[0], 1), "family": fam, "colour": fam % 8,
                "founder": self.anc.is_founder(pid)}


@lru_cache(maxsize=3)
def _family(run_dir: str, stamp: float) -> Family:
    return Family(run_dir)


def family(run_dir) -> Family:
    p = Path(run_dir) / "yearly.parquet"
    return _family(str(Path(run_dir).resolve()), p.stat().st_mtime)


def _person(fam: Family, pid) -> int:
    pid = int(pid)                                       # ValueError -> 400
    if not fam.exists(pid):
        raise KeyError(pid)
    return pid


def roots(run_dir, settings: dict, pid) -> dict:
    fam = family(run_dir)
    pid = _person(fam, pid)
    ps = settings.get("people", {})
    depth, n_kids, soil = int(ps.get("roots_thick", 3)), int(ps.get("roots_children", 8)), int(ps.get("soil_years", 50))
    a = fam.anc

    # faces: each ancestor once, at the mean x of their slots
    focus = fam.who(pid) | {"x": 0.0}
    m, f = a.parents(pid)
    kids = fam.run.children.get(pid, [])
    focus |= {"mother": m if m >= 0 else None, "father": f if f >= 0 else None,
              "partner": fam.partner.get(pid), "first_child": kids[0] if kids else None,
              "years": list(fam.years[pid]) if pid in fam.years else None}
    pos = {pid: 0.0}
    faces = []
    for s in a.slots(pid, depth):
        x = sum(A.slot_x(g, k) for g, k in s["slots"]) / len(s["slots"])
        pos[s["id"]] = x
        faces.append(fam.who(s["id"]) | {"slots": [list(t) for t in s["slots"]], "x": round(x, 4),
                                         "g": min(g for g, _ in s["slots"])})

    # bundles: one per great-great-grandparent b (merged when the line folds), B_b = {b} U ancestors(b)
    by_b: dict[int, dict] = {}
    for bd in a.bundles(pid, depth):
        by_b.setdefault(bd["b"], {"b": bd["b"], "n": bd["n"], "slots": []})["slots"].append(list(bd["slot"]))
    bundles = []
    for b, bd in by_b.items():
        x = sum(A.slot_x(g, k) for g, k in bd["slots"]) / len(bd["slots"])
        pos[b] = x
        members = a.ancestors(b) | {b}
        births = [fam.birth(i) for i in members]
        births = [y for y in births if y is not None]
        w = fam.who(b)
        bundles.append({"b": b, "name": w["name"], "n": bd["n"], "x": round(x, 4), "birth": w["birth"],
                        "oldest": min(births) if births else w["birth"], "family": w["family"],
                        "colour": w["colour"], "founders": sum(1 for i in members if a.is_founder(i)),
                        "slots": bd["slots"]})

    # roots: one per (child, parent) link of a slot, from the child down to the parent
    links, seen = [], set()
    for g in range(1, depth + 2):
        row, up = a.slot_people(pid, g - 1), a.slot_people(pid, g)
        for s, p in enumerate(up):
            c = row[s >> 1]
            if p < 0 or c < 0 or (c, p) in seen or p not in pos:
                continue
            seen.add((c, p))
            links.append({"child": c, "parent": p, "g": g, "side": A.SIDES[s & 1],
                          "x0": round(pos[c], 4), "y0": fam.birth(c), "x1": round(pos[p], 4), "y1": fam.birth(p),
                          "colour": int(fam.line[p]) % 8, "bundle": g == depth + 1})

    # children on the island's edge: the person's own, folded past roots_children
    children = [fam.who(k) | {"kids": len(fam.run.children.get(k, []))} for k in kids[:n_kids]]

    # soil lines from the person's birth down to the oldest drawn ancestor
    top = focus["birth"] if focus["birth"] is not None else 0.0
    lows = [top] + [x["birth"] for x in faces if x["birth"] is not None] + [b["oldest"] for b in bundles if b["oldest"] is not None]
    bottom = min(lows)
    lines = list(range(int(math.floor(top / soil)) * soil, int(math.floor(bottom / soil)) * soil - 1, -soil))
    lines = [y for y in lines if bottom <= y <= top]

    sh = a.founder_shares(pid)
    n_anc = len(a.ancestors(pid))
    sum_n = sum(b["n"] for b in bundles for _ in b["slots"])
    return {
        "person": focus, "faces": faces, "bundles": bundles, "links": links,
        "children": children, "more": max(0, len(kids) - n_kids),
        "depth": {"top": top, "bottom": bottom}, "soil": lines, "soil_years": soil,
        "ancestors": n_anc, "in_bundles": a.union_size(pid, depth), "bundle_sum": sum_n,
        "founders": {"n": sh["n"], "of": a.n0,
                     "top": [{"id": i, "name": names.for_run(fam.run).of(i), "share": round(v, 6)} for i, v in sh["top"]]},
        "genes": [{"id": k, "label": GENE_LABELS[k]} for k in TRAITS if k in a.gene_names],
        "sentence": sentence(focus, sh["n"], a.n0, n_anc, len(faces), len(bundles)),
    }


def sentence(p: dict, n: int, n0: int, n_anc: int, n_faces: int, n_bundles: int) -> str:
    """The storyteller's line of the sheet (LAYOUT.md 5)."""
    if p["founder"]:
        return f"{p['name']} is one of the {n0:,} founders: the story starts with them."
    return (f"{p['name']} descends from {n:,} of {n0:,} founders, through {n_anc:,} distinct ancestors: "
            f"{n_faces} drawn one by one, the others in {n_bundles} bundles of hair roots.")


def thread(run_dir, settings: dict, pid, gene) -> dict:
    fam = family(run_dir)
    pid = _person(fam, pid)
    a = fam.anc
    if not gene:
        raise LookupError("Choose a gene: ?gene=I (or D, A, W, P, C, G).")
    t = a.gene_thread(pid, gene)                         # KeyError for an unknown gene
    steps = [{"id": s["id"], "name": names.for_run(fam.run).of(s["id"]), "year": fam.birth(s["id"]),
              "from": s["from"], "knot": s["knot"], "g": s["g"], "s": s["s"],
              "x": round(A.slot_x(s["g"], s["s"]), 4), "colour": int(fam.line[s["id"]]) % 8} for s in t["steps"]]
    knots = sum(s["knot"] for s in steps)
    last = steps[-1] if steps else None
    end = {"founder": "a founder", "unobserved": "an ancestor never seen in a yearly snapshot (their genes are not logged)",
           "unknown": "an ancestor whose parents are unknown"}[t["end"]]
    label = GENE_LABELS.get(t["gene"], t["gene"])
    say = (f"This copy of {label} ({t['value']:.3f}) goes back {len(steps)} generation{'s' if len(steps) != 1 else ''} "
           f"to {last['name'] if last else 'this person'}, {end}; it mutated {knots} time{'s' if knots != 1 else ''} on the way."
           if t["value"] is not None else "This person was never seen in a yearly snapshot: their genes are not logged.")
    return {"pid": pid, "gene": t["gene"], "label": label, "value": t["value"], "end": t["end"],
            "steps": steps, "knots": knots, "say": say}
