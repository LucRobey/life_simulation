"""The rules chapter (M3, docs/APP.md 8.5, LAYOUT.md 4.1): the meadow scene, a rule's schoolroom,
its live curve and a real person of the run put on the board.

Everything structured comes from the notion registry (app/notions.py); the words come from the
docs (each rule's MODEL.md section and its Terms list); curves come from the model's functions.
Sliders are "what if" only: a curve is computed on a copy of the run's config, never written.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from . import notions as N
from .catalog import read_yaml
from .scenes import context, n_, plural

# Who can stand on a rule's board: a person to whom the rule applies this year.
ELIGIBLE = {
    "fatigue": lambda r: (r["age"] >= 18) & (r["age"] < 65) & (r["effort_mean"] > 0),
    "effort": lambda r: (r["age"] >= 18) & (r["age"] < 65) & (r["effort_mean"] > 0),
    "children": lambda r: (r["partner"] >= 0) & (r["sex"] == 0) & (r["age"] >= 18) & (r["age"] <= 45),
    "love": lambda r: r["age"] >= 18,
    "school": lambda r: r["age"] <= 25,
    "wage": lambda r: (r["age"] >= 18) & (r["age"] < 65) & (r["wage_mean"] > 0),
    "skill": lambda r: (r["age"] >= 18) & (r["age"] < 65) & (r["effort_mean"] > 0),
    "gifts": lambda r: (r["age"] >= 36) & (r["age"] < 65) & (r["n_hh"] >= 3),
}
COLUMNS = ["year", "id", "sex", "age", "partner", "money_pc", "K_pc", "aspiration", "skill", "effort_mean",
           "hunger_mean", "lambda_mean", "care_mean", "n_children", "edu", "I", "D", "G", "P",
           "g_I", "g_b_wealth", "g_theta", "g_d_child", "g_altruism", "wage_mean", "n_hh", "money_hh",
           "hh_income_year"]

# The mechanisms a run may have or not (an absent key = the run predates the mechanism): moved from
# the name on a hut's tag, where the full title is too long to stand on the island
SHORT = {"spending": "Spending", "security": "Security", "mobility": "Mobility", "hunger": "Hunger", "fatigue": "Fatigue",
         "comfort": "Comfort", "love": "Love market", "children": "Children", "gifts": "Gifts", "genes": "Genome"}

# the report's model page (section 1) to the meadow's notice board. (label, key, value before the key existed, on?)
MECHANISMS = [
    ("Food price that rises with the population (A10)", "malthus.eta", 0.0, lambda v: float(v) > 0),
    ("Love market with preference genes (A11)", "love.mode", "random", lambda v: v == "market"),
    ("Births decided by the couple (A12)", "family.birth_mode", "random", lambda v: v == "decision"),
    ("A gap between a mother's births (D-021)", "family.birth_gap", 0, lambda v: float(v) > 0),
    ("Altruism: sacrifice, gift, bequest (A13)", "altruism.enabled", False, bool),
    ("Education bought by the parents (A14)", "education.enabled", False, bool),
    ("Pension indexed on the food price (D-013)", "economy.pension_indexed", False, bool),
]


def base_config(run_dir: Path | None):
    """The config the run was made with (the world's), else config/default.yaml."""
    from lifesim.config import load
    path = Path(run_dir) / "config.yaml" if run_dir else None
    return load(path if path and path.exists() else N.DEFAULT_CONFIG)


def mechanisms(run_dir) -> tuple[list[list[str]], str]:
    """The mechanisms present in a run (rows [mechanism, in this run]) and a note on the config keys
    of today's model that the run's config.yaml lacks."""
    path = Path(run_dir) / "config.yaml" if run_dir else None
    raw = read_yaml(path.read_text(encoding="utf-8")) or {} if path and path.exists() else None
    default = read_yaml(N.DEFAULT_CONFIG.read_text(encoding="utf-8")) or {}
    raw = default if raw is None else raw

    def value(key, old):
        sec, leaf = key.split(".")
        return (raw.get(sec) or {}).get(leaf, old)

    rows = []
    for label, key, old, on in MECHANISMS:
        v = value(key, old)
        rows.append([label, ("yes" if on(v) else "no") + (f" (η = {float(v):g})" if key == "malthus.eta" and on(v) else "")])
    care = "care" in raw and value("family.birth_mode", "random") == "decision"
    rows.insert(3, ["Child care tires the parents (A12)", "yes" if care else "no"])
    missing = sorted(f"{sec}.{k}" for sec, d in default.items() if isinstance(d, dict)
                     for k in d if k not in (raw.get(sec) or {}))
    note = ("" if not missing else
            f"This run was made by an older version of the model: its config lacks {len(missing)} of today's "
            f"parameters ({', '.join(missing[:6])}{', …' if len(missing) > 6 else ''}). A mechanism marked no did "
            "not exist yet or was off; a missing parameter takes the value of config/default.yaml.")
    return rows, note


def via_words(via: list[str]) -> str:
    return ", ".join(N.VAR_TITLES.get(v, v) for v in via)


# ---------------------------------------------------------------- the meadow
def meadow(run=None, world=None, year=None, run_dir=None, levers=None) -> dict:
    """levers: the lever rack of T9 (app/panels/screen.rack), or None when the screen has no world yet."""
    edges = N.edges()
    objects = []
    for n in N.NOTIONS:
        fed = [e for e in edges if e["to"] == n.id]
        feeds = [e for e in edges if e["from"] == n.id]
        built = bool(n.curves or n.board)
        objects.append({
            "id": n.id, "kind": "hut", "topic": n.topic, "built": built, "label": n.title, "short": SHORT.get(n.id, n.title),
            "tip": f"{n.title} · {N.TOPIC_TITLES[n.topic]}" + ("" if built else " · under scaffolding"),
            "sheet": {"topic": n.topic, "title": n.title, "claim": n.line, "tex": n.equation,
                      "rows": [["Fed by", plural(len(fed), "rule")], ["Feeds", plural(len(feeds), "rule")],
                               ["Curve", "live" if built else "not yet"]],
                      "list": [{"label": f"← {N.BY_ID[e['from']].title}", "value": f"through {via_words(e['via'])}",
                                "open": e["from"]} for e in fed]
                              + [{"label": f"→ {N.BY_ID[e['to']].title}", "value": f"through {via_words(e['via'])}",
                                  "open": e["to"]} for e in feeds],
                      "note": (f"From {n.section[0]}, section {n.section[1].lstrip('# ')}."
                               + ("" if built else f" No curve yet: {n.later}."))},
            "opens": {"depth": "room", "room": n.id}})
    for topic in N.TOPICS:
        mine = [n for n in N.NOTIONS if n.topic == topic]
        objects.append({
            "id": f"sign-{topic}", "kind": "sign", "topic": topic, "label": N.TOPIC_TITLES[topic],
            "tip": f"{N.TOPIC_TITLES[topic]}: {len(mine)} rules",
            "sheet": {"topic": topic, "title": N.TOPIC_TITLES[topic],
                      "claim": f"The rules about {N.TOPIC_TITLES[topic].lower()}.",
                      "list": [{"label": n.title, "value": n.line, "open": n.id} for n in mine]},
            "opens": {"depth": "sheet"}})
    objects.append({                                    # T6 (M12): one house at the meadow's edge
        "id": "testtube", "kind": "tube", "label": "The test tube",
        "tip": "The test tube · one household alone under the real rules",
        "sheet": {"title": "The test tube",
                  "claim": "Build a family: its adults, children, traits and money. The real engine runs it alone for a few "
                           "years at this world's food price, and you watch its days.",
                  "rows": [["What runs", "every rule of the model, unchanged, except the love market (nobody to meet)"],
                           ["Food price", "frozen at this world's, from its population in the shown year"]],
                  "note": "From docs/MODEL.md, section C8."},
        "opens": {"depth": "room", "room": "testtube"}})
    items = [{"label": n.title, "value": f"{N.TOPIC_TITLES[n.topic]} · {n.line}", "open": n.id} for n in N.NOTIONS]
    items.append({"label": "The test tube", "value": "One household alone under the real rules, day by day", "open": "testtube"})
    if levers:                                          # T9 (M17): the lever rack at the meadow's edge
        objects.append(levers)
        items.append({"label": levers["label"], "value": "Each knob at half and double: how far it moves the world", "open": "levers"})
    n_built = sum(bool(n.curves or n.board) for n in N.NOTIONS)
    mech, mech_note = mechanisms(run_dir)
    objects.append({
        "id": "board", "kind": "board", "label": "The notice board",
        "tip": "Every rule, as a plain list",
        "sheet": {"title": "The notice board", "claim": f"The {len(N.NOTIONS)} rules of the model, by topic.",
                  "list": items,
                  "tables": [{"title": "What feeds what", "columns": ["From", "To", "Through"],
                              "rows": [[N.BY_ID[e["from"]].title, N.BY_ID[e["to"]].title, via_words(e["via"])]
                                       for e in edges]},
                             {"title": "Mechanisms in this run", "columns": ["Mechanism", "In this run"], "rows": mech}],
                  "note": mech_note or "This run has every parameter of today's model."},
        "opens": {"depth": "sheet"}})
    return {"context": context(run, world, year),
            "status": f"{len(N.NOTIONS)} rules · {n_built} curves",
            "legend": ("One hut per rule, its roof in the colour of its topic. Point at a hut: a coloured path runs to each rule that "
                       "reads something this one changes, a white path comes from each rule whose changes it reads. A hut under scaffolding has no curve yet. The little house "
                       "under a glass bell at the edge is the test tube: one household alone under the real rules."
                       + (" The rack of levers is which knobs matter." if levers else "")),
            "objects": objects, "edges": [{"from": e["from"], "to": e["to"], "via": via_words(e["via"])} for e in edges],
            "lists": [{"title": "Every rule", "items": items}]}


# ---------------------------------------------------------------- a rule's room
def rule(notion_id: str, run_dir=None) -> dict:
    n = N.BY_ID[notion_id]
    cfg = base_config(run_dir)
    edges = N.edges()
    door = lambda e, side: {"id": e[side], "title": N.BY_ID[e[side]].title, "topic": N.BY_ID[e[side]].topic,  # noqa: E731
                            "via": via_words(e["via"])}
    return {
        "id": n.id, "title": n.title, "topic": n.topic, "topic_title": N.TOPIC_TITLES[n.topic],
        "line": n.line, "tex": n.equation, "terms": N.terms(n),
        "params": [{"key": p.key, "symbol": p.symbol, "lo": p.lo, "hi": p.hi, "log": p.log,
                    "value": N.config_value(cfg, p.key)} for p in n.params],
        "states": [{"key": s.key, "symbol": s.symbol, "label": s.label, "value": s.value, "lo": s.lo, "hi": s.hi,
                    "log": s.log} for s in n.states],
        "views": [{"id": v, "title": N.VIEW_TITLES.get(v, v)} for v in n.curves],
        "board": n.board,
        "person": n.person is not None,
        "prediction": n.prediction is not None,
        "ripple": n.ripple is not None and bool(n.params),
        "fed_by": [door(e, "from") for e in edges if e["to"] == n.id],
        "feeds": [door(e, "to") for e in edges if e["from"] == n.id],
        "later": n.later, "source": f"{n.section[0]}, {n.section[1].lstrip('# ')}",
        "section": markdown_html(N.section_text(n)),
    }


def rule_curve(notion_id: str, query: dict, run_dir=None) -> dict:
    n = N.BY_ID[notion_id]
    allowed = {p.key for p in n.params} | {s.key for s in n.states}
    values = {k: float(v) for k, v in query.items() if k in allowed}
    return N.curve(n, query.get("view"), values, base_config(run_dir))


def rule_theory(notion_id: str, runs, run_dir, settings: dict) -> dict:
    """T7 (MODEL.md C6): the rule's prediction under the world's runs. runs = [(seed, folder)];
    the current run's config gives the parameters (a world's seeds share one config)."""
    n = N.BY_ID[notion_id]
    if n.prediction is None:
        raise KeyError(f"{n.title} has no closed-form prediction to put the runs against.")
    if not runs:
        raise LookupError("There is no digested run in this world to put on the board.")
    out = n.prediction(base_config(run_dir), runs, settings)
    out["view"] = "theory"
    return out


def rule_matrix(run_dir) -> dict:
    """The mobility matrix of a run (B5): digest/mobility.json, per era and for the whole run."""
    if run_dir is None:
        raise LookupError("There is no run yet to measure mobility in.")
    path = Path(run_dir) / "digest" / "mobility.json"
    if not path.exists():
        raise LookupError("This run's digest has no mobility matrix yet: compute the digest again from the world chip.")
    m = json.loads(path.read_text(encoding="utf-8"))
    ages = m.get("adult_ages", [35, 45])
    m["rows"] = f"parents' fifth (child aged {m.get('child_age', 10)})"
    m["cols"] = f"child's fifth at {ages[0]}–{ages[1]}"
    return m


def rule_person(notion_id: str, run_dir: Path, year, k: int = 0) -> dict:
    """A real person of the run, in a year, put on the rule's board (picked by k, not at random)."""
    n = N.BY_ID[notion_id]
    if n.person is None:
        raise KeyError(f"{n.title} has no one to put on the board yet")
    path = Path(run_dir) / "yearly.parquet"
    years = pq.read_table(path, columns=["year"]).column("year").to_numpy()
    ys = np.unique(years)
    y = int(ys[-1]) if year in (None, "") else int(ys[np.argmin(np.abs(ys - int(float(year))))])
    t = pq.read_table(path, columns=COLUMNS, filters=[("year", "=", y)])
    r = {c: t.column(c).to_numpy(zero_copy_only=False) for c in t.column_names}
    ok = ELIGIBLE.get(n.id, lambda r: np.ones(len(r["id"]), bool))(r)
    idx = np.flatnonzero(ok)
    if not idx.size:
        raise LookupError(f"Nobody in year {y} fits {n.title}.")
    idx = idx[np.argsort(r["id"][idx])]
    i = int(idx[(int(k) * 7919 + y) % idx.size])          # a fixed walk through the eligible people
    row = {c: float(r[c][i]) for c in r}
    out = n.person(row, base_config(run_dir))
    view = out.get("view") or next(iter(n.curves))
    states = {key: float(v) for key, v in out["states"].items()}
    return {"id": int(row["id"]), "year": y, "k": int(k), "eligible": int(idx.size), "label": f"Person {int(row['id'])}",
            "say": out["say"], "states": states, "x": out["x"], "view": view,
            "curve": N.curve(n, view, states, base_config(run_dir))}


# ---------------------------------------------------------------- markdown -> html (the doc's own words)
def inline(s: str) -> str:
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1", s)                 # links: their text only
    return s


def markdown_html(md: str) -> str:
    """A small markdown subset (headings, paragraphs, nested lists, tables, code spans, bold)."""
    out, para, lists, table, item = [], [], [], [], []

    def flush_para():
        if para:
            out.append(f"<p>{inline(' '.join(para))}</p>")
            para.clear()

    def flush_item():
        if item:
            out.append(inline(" ".join(item)))
            item.clear()

    def close_lists(level=0):
        flush_item()
        while len(lists) > level:
            out.append("</li></ul>")
            lists.pop()

    def flush_table():
        if table:
            rows = [[c.strip() for c in r.strip().strip("|").split("|")] for r in table
                    if not re.match(r"^\|[\s:|-]+\|?$", r.strip())]
            head, body = rows[0], rows[1:]
            out.append('<table class="plain"><thead><tr>' + "".join(f"<th>{inline(c)}</th>" for c in head)
                       + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>"
                                                          for r in body) + "</tbody></table>")
            table.clear()

    for line in md.split("\n"):
        if line.strip().startswith("|"):
            flush_para(); close_lists()
            table.append(line)
            continue
        flush_table()
        m = re.match(r"^(#{1,4}) (.+)$", line)
        bullet = re.match(r"^(\s*)[-*] (.+)$", line)
        if m:
            flush_para(); close_lists()
            level = min(6, len(m.group(1)) + 2)
            out.append(f"<h{level}>{inline(m.group(2))}</h{level}>")
        elif bullet:
            flush_para(); flush_item()
            depth = len(bullet.group(1)) // 2 + 1
            if depth > len(lists):
                while len(lists) < depth:
                    out.append("<ul><li>")
                    lists.append(1)
            else:
                close_lists(depth)
                out.append("</li><li>")
            item.append(bullet.group(2))
        elif not line.strip():
            flush_para(); close_lists()
        elif lists:
            item.append(line.strip())
        else:
            para.append(line.strip())
    flush_para(); flush_table(); close_lists()
    return "".join(out)
