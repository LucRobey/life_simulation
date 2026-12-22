"""What the server tells the island (docs/APP.md 8.6): the chapters and their scenes.

The server says what exists and what it means; the page decides how it stands and moves.
A scene is {context, status, legend, objects, lists}. Every object carries its own tooltip and
sheet (title, one sentence, rows of numbers), so the page never computes or words a number.

Milestone M2: the chapters (config/chapters.yaml), the cover (the current run's village in a
year, from summary + digest only) and the "being built" scene of the chapters not built yet.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from . import ROOT
from .catalog import read_yaml

CHAPTERS_FILE = ROOT / "config" / "chapters.yaml"
FIFTHS = ["the poorest fifth", "the second fifth", "the middle fifth", "the fourth fifth", "the richest fifth"]
SIZES = ["hut", "house", "manor"]


def load_chapters(path=CHAPTERS_FILE) -> list[dict]:
    return read_yaml(Path(path).read_text(encoding="utf-8"))["chapters"]


# ---------------------------------------------------------------- formatting (plain English)
def n_(v) -> str:
    """An integer with a thin space between thousands: 1 609."""
    return f"{int(round(v)):,}".replace(",", " ")


def happy_words(settings: dict) -> str:
    """The five happiness colours in words, with their cuts (config `look.happiness`)."""
    lo, hi = settings["look"]["happiness"]
    a, b, c, d = (f"{lo + (hi - lo) * k / 5:.2f}" for k in range(1, 5))
    return f"five colours from blue, H under {a}, by {b} and {c}, to coral, H {d} and more"


def x_(v, digits=2) -> str:
    if v is None or not np.isfinite(v):
        return "–"
    return n_(v) if abs(v) >= 100 else f"{v:.{digits}f}"


def plural(k, word, many=None) -> str:
    return f"{n_(k)} {word if k == 1 else (many or word + 's')}"


# ---------------------------------------------------------------- reading the digest
def _quantiles(run_dir, year=None, columns=None, group=None):
    path = Path(run_dir) / "digest" / "yearly_quantiles.parquet"
    f = []
    if year is not None:
        f.append(("year", "=", int(year)))
    if group is not None:
        f.append(("group", "=", group))
    if columns is not None:
        f.append(("column", "in", list(columns)))
    t = pq.read_table(path, filters=f or None)
    return {c: t.column(c).to_numpy(zero_copy_only=False) for c in t.column_names}


def digest_years(run_dir) -> np.ndarray:
    """The years of the digest (one yearly snapshot each)."""
    q = _quantiles(run_dir, columns=["age"], group="all")
    return np.unique(q["year"]).astype(int)


def has_digest(run_dir) -> bool:
    return (Path(run_dir) / "digest" / "yearly_quantiles.parquet").exists()


def pick_year(years: np.ndarray, year) -> int:
    """The asked year if the digest has it, else the nearest one; no year = the last."""
    if year is None or year == "":
        return int(years[-1])
    y = int(float(year))
    return int(years[np.argmin(np.abs(years - y))])


VILLAGE_COLUMNS = ["age", "money_pc", "K_pc", "H_mean"]


def _village(q: dict, t: dict, year: int, settings: dict) -> dict:
    """The numbers of the village in one year from quantile rows q (that year) and totals t."""
    k = int(settings["digest"]["wealth_groups"])

    def get(col, group, field="mean"):
        m = (q["column"] == col) & (q["group"] == group)
        return float(q[field][m][0]) if m.any() else 0.0

    pop = int(get("age", "all", "n"))
    fifths = []
    for g in range(1, k + 1):
        name = f"wealth_{g}"
        fifths.append({"group": g, "n": int(get("age", name, "n")),
                       "wealth": get("money_pc", name) + get("K_pc", name),
                       "H": get("H_mean", name)})
    total = sum(f["n"] * f["wealth"] for f in fifths)
    for f in fifths:
        f["share"] = f["n"] * f["wealth"] / total if total > 0 else float("nan")
    span = int(settings["scene"]["grave_years"])
    win = (t["year"] > year - span) & (t["year"] <= year)
    return {"year": year, "pop": pop, "fifths": fifths,
            "wealth": get("money_pc", "all") + get("K_pc", "all"), "H": get("H_mean", "all"),
            "deaths": int(t["deaths"][win].sum()), "starved": int(t["deaths_starvation"][win].sum()),
            "births": int(t["births"][win].sum()), "span": span,
            "first_year": int(max(t["year"][win].min(), year - span + 1)) if win.any() else year}


def village(run_dir, year: int, settings: dict) -> dict:
    """The numbers of the cover for one year: population, wealth and happiness by fifth, deaths."""
    import digest  # analysis/digest.py
    return _village(_quantiles(run_dir, year=year, columns=VILLAGE_COLUMNS), digest.read_totals(run_dir), year, settings)


def villages(run_dir, settings: dict) -> list[dict]:
    """village() for every year of the digest (The years' timeline). Kept in memory: read it, never change it."""
    p = Path(run_dir).resolve()
    files = [f for f in (p / "digest" / "yearly_quantiles.parquet", p / "digest" / "yearly_totals.parquet") if f.exists()]
    return _villages(str(p), tuple(f.stat().st_mtime_ns for f in files), json.dumps({k: settings[k] for k in ("scene", "digest")}, sort_keys=True))


@lru_cache(maxsize=4)
def _villages(run_dir: str, stamps: tuple, used: str) -> list[dict]:
    import digest
    settings = json.loads(used)
    q, t = _quantiles(run_dir, columns=VILLAGE_COLUMNS), digest.read_totals(run_dir)
    years = q["year"].astype(int)
    order = np.argsort(years, kind="mergesort")
    cut = np.flatnonzero(np.diff(years[order])) + 1
    out = []
    for rows in np.split(order, cut):
        out.append(_village({c: v[rows] for c, v in q.items()}, t, int(years[rows[0]]), settings))
    return out


def headline(run_dir, vs: list[dict]) -> list[dict]:
    """The four numbers of the year bar for each village of vs: people alive (pop, already there),
    mean happiness, Gini of wealth and food price; None where the digest has no value."""
    import digest
    t = digest.read_totals(run_dir)
    at = {int(y): i for i, y in enumerate(t["year"])}

    def num(x):
        return float(x) if np.isfinite(x) else None
    out = []
    for v in vs:
        i = at.get(v["year"])
        out.append({"happiness": num(v["H"]), "gini": num(t["gini_wealth"][i]) if i is not None else None,
                    "food": num(t["p_food"][i]) if i is not None else None})
    return out


def marks(v: dict, settings: dict) -> dict:
    """What the island draws for a village: houses and pegs per fifth, graves, trees."""
    s = settings["scene"]
    lo, hi = s["house_sizes"]
    pph, ppp, dpg = int(s["people_per_house"]), int(s["people_per_peg"]), int(s["deaths_per_grave"])
    houses, pegs = [], []
    for f in v["fifths"]:
        ratio = f["wealth"] / v["wealth"] if v["wealth"] > 0 else 1.0
        houses.append({"group": f["group"], "count": max(1, round(f["n"] / pph)) if f["n"] else 0,
                       "size": 0 if ratio < lo else 2 if ratio > hi else 1, "ratio": ratio})
        pegs.append({"group": f["group"], "count": max(1, round(f["n"] / ppp)) if f["n"] else 0, "H": f["H"]})
    return {"houses": houses, "pegs": pegs, "graves": round(v["deaths"] / dpg),
            "trees": round(float(s["trees_max"]) * v["H"])}


# ---------------------------------------------------------------- scenes
def context(run: dict | None, world: dict | None, year) -> dict:
    if not run:
        return {"world": None, "run": None, "seed": None, "year": None, "years": None}
    return {"world": world["label"] if world else run.get("world"), "run": run["id"],
            "seed": run.get("seed"), "year": year, "years": run.get("years")}


def night(run_dir, settings: dict, years, y: int) -> dict | None:
    """The followed homes of one year for the cover, each on the spot it has in The years: {homes, at, slots,
    sample_every, lit}; lit = the homes whose people all ate enough (a lit window). None: a digest from an older app."""
    from .panels import lenses as LN
    if not LN.has_lenses(run_dir):
        return None
    years = [int(a) for a in years]
    hm = LN.homes(run_dir, settings)
    at, used = LN.assign([[(h[0], 0) for h in hm.get(a, [])] for a in years])
    hs = hm.get(y, [])
    return {"homes": hs, "at": at[years.index(y)], "slots": max((u[0] for u in used), default=6),
            "sample_every": int(settings["lenses"]["sample_every"]), "lit": sum(h[2] for h in hs)}


def cover(run_dir, run: dict, world: dict | None, settings: dict, year=None) -> dict:
    years = digest_years(run_dir)
    y = pick_year(years, year)
    v = village(run_dir, y, settings)
    s = settings["scene"]
    lo, hi = s["house_sizes"]
    pph, ppp, dpg = int(s["people_per_house"]), int(s["people_per_peg"]), int(s["deaths_per_grave"])
    mk = marks(v, settings)
    lamp = night(run_dir, settings, years, y)
    objects = []
    for f, h in zip(v["fifths"], mk["houses"]):
        g, who = f["group"], FIFTHS[f["group"] - 1]
        ratio, size, count = h["ratio"], h["size"], h["count"]
        objects.append({
            "id": f"houses-{g}", "kind": "houses", "group": g, "count": count, "value": size,
            "label": f"Houses of {who}",
            "tip": f"{plural(count, SIZES[size])} · {n_(f['n'])} people · mean wealth {x_(f['wealth'])}",
            "sheet": {"topic": "money", "title": f"The houses of {who}",
                      "claim": f"{who.capitalize()} owns {f['share'] * 100:.1f} % of all wealth in year {y}.",
                      "rows": [["People", n_(f["n"])],
                               ["Mean wealth (money + possessions, per person)", x_(f["wealth"])],
                               ["Against everyone's mean", f"{ratio:.2f} ×"],
                               ["Share of all wealth", f"{f['share'] * 100:.1f} %"],
                               ["As houses", f"{plural(count, SIZES[size])}"]],
                      "note": f"Counted as one house per {pph} people. A fifth below {lo} × the mean wealth counts as huts, "
                              f"above {hi} × as manors."},
            "opens": {"depth": "sheet", "go": "years"}})
    for f, pg in zip(v["fifths"], mk["pegs"]):
        g, who = f["group"], FIFTHS[f["group"] - 1]
        count = pg["count"]
        objects.append({
            "id": f"people-{g}", "kind": "people", "group": g, "count": count, "value": f["H"],
            "label": f"People of {who}",
            "tip": f"{who.capitalize()}: mean happiness {x_(f['H'])}",
            "sheet": {"topic": "mind", "title": f"The people of {who}",
                      "claim": f"In year {y}, {who} has a mean happiness of {x_(f['H'])} (everyone: {x_(v['H'])}).",
                      "rows": [["People", n_(f["n"])], ["Mean happiness H (0 to 1)", x_(f["H"])],
                               ["As pegs", plural(count, "peg")]],
                      "note": f"Counted as one peg per {ppp} people."},
            "opens": {"depth": "sheet", "go": "people"}})
    graves = mk["graves"]
    span = f"years {v['first_year']} to {y}"
    objects.append({
        "id": "graveyard", "kind": "graveyard", "count": graves, "value": v["deaths"],
        "label": "The graveyard",
        "tip": f"{plural(v['deaths'], 'death')} in {span}",
        "sheet": {"topic": "body", "title": "The graveyard",
                  "claim": f"{plural(v['deaths'], 'person', 'people')} died in {span}, "
                           f"{n_(v['starved'])} of them from hunger; {plural(v['births'], 'child', 'children')} were born.",
                  "rows": [["Deaths", n_(v["deaths"])], ["Of hunger", n_(v["starved"])],
                           ["Births", n_(v["births"])], ["Drawn as", plural(graves, "grave")]],
                  "note": f"One grave per {dpg} deaths over the last {v['span']} years."},
        "opens": {"depth": "sheet", "go": "years"}})
    trees = mk["trees"]
    objects.append({
        "id": "trees", "kind": "trees", "count": trees, "value": v["H"],
        "label": "The trees",
        "tip": f"Mean happiness {x_(v['H'])}",
        "sheet": {"topic": "mind", "title": "The trees",
                  "claim": f"Mean happiness in year {y} is {x_(v['H'])}, on a scale from 0 to 1.",
                  "rows": [["Mean happiness H", x_(v["H"])], ["Drawn as", plural(trees, "tree")]],
                  "note": f"Trees = {s['trees_max']} × mean happiness, rounded. Point at a tree to shake it."},
        "opens": {"depth": "sheet", "go": "years"}})
    items = [{"label": o["label"], "value": o["tip"], "open": o["id"]} for o in objects]
    houses = {o["group"]: o for o in objects if o["kind"] == "houses"}
    pegs = {o["group"]: o for o in objects if o["kind"] == "people"}
    fifth_rows = [[FIFTHS[f["group"] - 1].removeprefix("the ").capitalize(), n_(f["n"]), x_(f["wealth"]),
                   f"{f['wealth'] / v['wealth']:.2f}" if v["wealth"] > 0 else "–", f"{f['share'] * 100:.1f} %",
                   x_(f["H"]), plural(houses[f["group"]]["count"], SIZES[houses[f["group"]]["value"]]),
                   n_(pegs[f["group"]]["count"])] for f in v["fifths"]]
    tables = [
        {"title": f"Wealth fifths in year {y}",
         "columns": ["Fifth", "People", "Mean wealth", "× mean", "Share of wealth", "Mean happiness", "As houses", "As pegs"],
         "rows": fifth_rows},
        {"title": f"The village in year {y}", "columns": ["", "Value"],
         "rows": [["People alive", n_(v["pop"])], ["Mean wealth (money + possessions, per person)", x_(v["wealth"])],
                  ["Mean happiness H", x_(v["H"])], [f"Deaths, {span}", n_(v["deaths"])],
                  ["Of them, of hunger", n_(v["starved"])], [f"Births, {span}", n_(v["births"])],
                  ["Graves drawn", n_(graves)], ["Trees drawn", n_(trees)]]}]
    objects.append({
        "id": "board", "kind": "board", "label": "The notice board",
        "tip": "Everything on this island, as a plain list",
        "sheet": {"title": "The notice board", "claim": f"Everything the cover shows for year {y}, in one list.",
                  "list": items, "tables": tables},
        "opens": {"depth": "sheet"}})
    every = settings["lenses"]["sample_every"]
    legend = (f"The homes of year {y}, 1 in {every} households, each where it stands in The years; its look is its wealth that year. "
              f"A lit window: everyone in it ate enough that year; a dark one: someone went short. "
              + (f"Tonight {lamp['lit']} of {len(lamp['homes'])} windows are lit. " if lamp else "")
              + f"One grave per {dpg} deaths of the last {v['span']} years; trees follow mean happiness.")
    return {"context": context(run, world, y), "status": cover_status(v),
            "legend": legend, "objects": objects, "night": lamp, "lists": [{"title": "Everything here", "items": items}]}


def cover_status(v: dict) -> str:
    return f"year {v['year']} · {n_(v['pop'])} alive"


def building(chapter: dict, chapters: list[dict], run=None, world=None, year=None) -> dict:
    """A chapter not built yet: an empty island with a house going up and a builder (honest)."""
    num = lambda m: int(str(m).lstrip("M"))  # noqa: E731
    done = max(num(c["milestone"]) for c in chapters if c.get("built"))
    target = num(chapter["milestone"])
    p = min(0.9, done / target) if target else 0.5
    site = {"id": "site", "kind": "site", "value": p, "label": "The building site",
            "tip": f"Built in milestone {chapter['milestone']}",
            "sheet": {"title": f"{chapter['title']}: being built",
                      "claim": f"This chapter is built in milestone {chapter['milestone']}. "
                               f"It will hold {chapter.get('soon', 'more of the story.')}",
                      "rows": [["Built in", chapter["milestone"]],
                               ["Walls", f"M{done} of {chapter['milestone']} ({p * 100:.0f} %)"]],
                      "note": "The walls rise with the milestones done so far; nothing on this island is data yet."},
            "opens": {"depth": "sheet"}}
    return {"context": context(run, world, year), "status": f"built in {chapter['milestone']}",
            "legend": "Nothing here is data yet: the house rises with the milestones built so far.",
            "objects": [site], "lists": [{"title": "Being built", "items": [
                {"label": site["label"], "value": site["tip"], "open": "site"}]}]}


def workbench(run=None, world=None, year=None) -> dict:
    """My workbench (M4, LAYOUT.md 4): no island, a plain grid. The pins live in the browser
    (localStorage), so the scene only says which run and year are current."""
    return {"context": context(run, world, year), "status": "", "objects": [], "lists": [],
            "legend": "Each board is a copy of one pinned in a chapter; its peg stands at the shared year."}


def years_scene(run_dir, run: dict, world: dict | None, settings: dict, year=None, lens=None, gene=None) -> dict:
    """The years (M4, LAYOUT.md 4.3): the village of every year as a timeline the time bar plays,
    the seven places and the notice board of every series. M7b: the lenses (B10): the followed
    households of every year (`homes`, aligned with the timeline), who they are (`people`), the
    lens chips and the asked lens (`lens`, app/panels/lenses.py)."""
    import digest
    from .panels import lenses as LN
    from .panels import years as P
    if digest.version(run_dir) < 3 or not LN.has_lenses(run_dir):
        raise LookupError(f"The run '{run['id']}' has a digest from an older version of the app: compute it again.")
    vs = villages(run_dir, settings)
    timeline = []
    for v, h in zip(vs, headline(run_dir, vs)):
        price, gini = (x_(float("nan") if h[k] is None else h[k]) for k in ("food", "gini"))
        timeline.append({"year": v["year"], "pop": v["pop"], **marks(v, settings), **h,
                         "say": f"{n_(v['pop'])} alive · food {price} coins a day · "
                                f"Gini of wealth {gini} · happiness {x_(v['H'])}"})
    y = pick_year(np.array([r["year"] for r in timeline]), year)
    objects = []
    for pid, label, sids, text in P.PLACES:
        title, topic, _ = P.title_of(sids[0])
        sheet = {"topic": topic, "title": label, "claim": text, "series": sids, "titles": [P.title_of(x)[0] for x in sids]}
        if pid == "manor":          # B5 (M10): the mobility of the era of the shown year, /api/rules/mobility/matrix
            sheet["also"] = ["B5"]
        objects.append({"id": pid, "kind": pid, "label": label, "tip": f"{title}, year after year",
                        "sheet": sheet, "opens": {"depth": "sheet"}})
    groups = P.notice_board(P.meta_columns(run_dir))
    n_series = sum(len(g["items"]) for g in groups)
    objects.append({"id": "board", "kind": "board", "label": "The notice board",
                    "tip": f"Every series of this run ({n_series}), by topic",
                    "sheet": {"title": "The notice board", "claim": f"Everything this run recorded, year after year: "
                              f"{n_series} series by topic. The places on the island are shortcuts to some of them.",
                              "groups": groups},
                    "opens": {"depth": "sheet"}})
    gz = settings["gazette"]
    objects.append({"id": "stand", "kind": "stand", "label": "The newspaper stand",
                    "tip": f"The Island Gazette: one front page every {gz['years_per_issue']} years",
                    "sheet": {"title": "The front page", "wide": True, "gazette": True,
                              "claim": f"A front page every {gz['years_per_issue']} years about the people of this run. "
                                       f"Every name, number and year comes from the logs."},
                    "opens": {"depth": "sheet"}})
    s = settings["scene"]
    legend = (f"One grave per {s['deaths_per_grave']} deaths of the last {s['grave_years']} years, trees for mean "
              f"happiness; the houses with a picture sign are places (bakery, school, market, nursery, the richest house): "
              f"click one for its series. The pile on the newspaper stand is one paper per issue printed so far "
              f"(one every {gz['years_per_issue']} years); while Play runs, the paper boy carries each new front page.")
    years = [r["year"] for r in timeline]
    lens = lens if lens in dict(LN.CHIPS) else "village"
    block = LN.block(run_dir, settings, lens, gene, years)
    return {"context": context(run, world, y), "status": f"{len(timeline)} years", "legend": legend,
            "objects": objects, "timeline": timeline, "lenses": LN.chips(), "lens": block,
            **LN.village_life(run_dir, settings, years),
            "gazette": {"years_per_issue": int(gz["years_per_issue"]), "boy_seconds": float(gz["boy_seconds"]),
                        "flip_seconds": float(gz["flip_seconds"])},
            "lists": [{"title": g["title"], "topic": g["topic"], "items": g["items"]} for g in groups]}

