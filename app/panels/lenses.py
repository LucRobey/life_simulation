"""The years through a lens (M7b, docs/APP.md 8.3 B10, LAYOUT.md 4.3, docs/ANALYSIS.md "Lenses").

Reads the digest's lens tables (analysis/lenses.py) and tells the page where everything stands:
- `homes(...)`: the followed households of every year, each drawn by its state (condition, smoke,
  members with their happiness, posture and need), and `people(...)`: who is who;
- `block(...)`: one lens: the islets' head counts, arrivals, departures and bridge crossings per
  year, and every home (household lenses, the Village) or person (person lenses) with its class and
  a stable slot on its islet (`assign`: a forward pass with a free list, so nobody jumps around);
- `story(...)`: a followed person's life in the sample, in plain sentences, in the current lens.
The page only draws and animates: it never computes a class, a line or a count.
"""
from __future__ import annotations

import heapq
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from ..scenes import happy_words

TRAITS = ["I", "D", "A", "W", "P", "C", "G"]
TRAIT_NAMES = {"I": "intelligence", "D": "discipline", "A": "ambition", "W": "warmth", "P": "patience",
               "C": "contentment", "G": "engagement"}
CONDS = ["a ruin", "a shack", "a house", "a nice house", "a manor"]
CHIPS = [("village", "Village"), ("money", "Money"), ("happiness", "Happiness"), ("hunger", "Hunger"),
         ("genes", "Genes"), ("education", "Education"), ("age", "Age"), ("family", "Family"), ("wage", "Wage")]
HOME_LENSES = ("money", "happiness", "hunger")
MOODS = {"money": ["dry", "plain", "lush"], "happiness": ["dry", "plain", "lush"],
         "hunger": ["lush", "plain", "dry"], "wage": ["dry", "plain", "lush"]}
QUESTIONS = {"village": "Who lives here, and how?", "money": "Who is poor, who is rich, and who crosses?",
             "happiness": "Who is happy, and does it last?", "hunger": "Who goes hungry, and for how long?",
             "genes": "Which genes spread?", "education": "Who studied, and does it pass on?",
             "age": "How old is the village?", "family": "Who has children, and how many?",
             "wage": "Who earns what, and does it climb?"}
BRIDGE_NOTE = (" A bridge counts everyone (not only the sample) who crossed it since last year: → toward the "
               "islet on the right, ← back.")


def f2(v) -> str:
    return f"{v:.2f}"


def lens_key(lens: str, gene: str | None) -> str:
    """The digest's name of a lens: 'genes' + a trait -> 'gene_D'."""
    if lens == "genes":
        if gene not in TRAITS:
            raise KeyError(gene)
        return f"gene_{gene}"
    if lens not in dict(CHIPS):
        raise KeyError(lens)
    return lens


def has_lenses(run_dir) -> bool:
    return (Path(run_dir) / "digest" / "lenses_members.parquet").exists()


def _read(path: Path) -> dict[str, np.ndarray]:
    t = pq.read_table(path)
    return {c: t.column(c).to_numpy(zero_copy_only=False) for c in t.column_names}


@lru_cache(maxsize=4)
def _tables(run_dir: str, stamp: float) -> dict:
    d = Path(run_dir) / "digest"
    return {name: _read(d / f"{name}.parquet") for name in ("lenses", "lenses_members", "lenses_homes", "lenses_people")}


def tables(run_dir) -> dict:
    if not has_lenses(run_dir):
        raise LookupError("This run's digest has no lenses yet (it is older than M7b): compute it again.")
    p = Path(run_dir) / "digest" / "lenses_members.parquet"
    return _tables(str(Path(run_dir).resolve()), p.stat().st_mtime)


# ---------------------------------------------------------------- what each lens means, in words
def lines(t: dict, key: str) -> tuple[float, float]:
    m = t["lenses"]["lens"] == key
    return float(t["lenses"]["c1"][m][0]), float(t["lenses"]["c2"][m][0])


def info(t: dict, lens: str, gene: str | None, settings: dict) -> dict:
    """Names of the three islets, why (the lines), the legend and the moods of one lens."""
    L, sm = settings["lenses"], settings["summary"]
    a, r = int(sm["adult_age"]), int(sm["retire_age"])
    if lens == "village":
        return {"names": ["The village"], "why": [""], "legend": "", "person": False, "still": False}
    c1, c2 = lines(t, lens_key(lens, gene))
    if lens == "money":
        lo, hi = L["money"]
        return {"names": ["Poorest", "Middle", "Richest"],
                "why": [f"wealth per member under {lo:g} × the year's median", f"{lo:g} to {hi:g} × the median",
                        f"{hi:g} × the median and more"],
                "legend": "Money: a household lives on the islet of its wealth per member against that year's median: "
                          f"under {lo:g} ×, {lo:g} to {hi:g} ×, {hi:g} × and more. The bad islet is dry, the good one lush."}
    if lens == "happiness":
        lo, hi = L["happiness"]
        return {"names": ["Unhappy", "Content", "Happy"],
                "why": [f"members' mean happiness H under {lo:g}", f"H {lo:g} to {hi:g}", f"H {hi:g} and more"],
                "legend": "Happiness: a household lives on the islet of its members' mean happiness H of the year: "
                          f"under {lo:g}, {lo:g} to {hi:g}, {hi:g} and more. The unhappy islet is dry, the happy one lush."}
    if lens == "hunger":
        hi = L["hunger"][1]
        return {"names": ["Fed", "Short of food", "Hungry"],
                "why": ["nobody went hungry all year", f"its hungriest member's mean hunger above 0, under {hi:g}",
                        f"its hungriest member's mean hunger {hi:g} and more"],
                "legend": "Hunger: a household lives on the islet of its hungriest member (mean hunger of the year): "
                          f"none at all, some, {hi:g} and more. The fed islet is lush, the hungry one dry."}
    if lens == "genes":
        n = TRAIT_NAMES[gene]
        return {"names": ["Low third", "Middle third", "High third"], "person": True, "still": True,
                "why": [f"{n} under {f2(c1)}", f"{n} {f2(c1)} to {f2(c2)}", f"{n} {f2(c2)} and more"],
                "legend": f"Genes: each person stands on the islet of their {n} ({gene}), cut at the founders' thirds "
                          f"({f2(c1)} and {f2(c2)}). A trait does not change in a life, so nobody crosses: islets "
                          "grow by births (+) and shrink by deaths (−)."}
    if lens == "education":
        return {"names": ["No school", "Basic", "Advanced"], "person": True,
                "why": ["no diploma", "basic school finished", "advanced school finished"],
                "legend": f"Education: each adult ({a} and over) stands on the islet of the school they finished. "
                          f"Young people arrive (+) at {a}, most with their level already set; a few cross later, "
                          "from basic to advanced."}
    if lens == "age":
        return {"names": ["Children", "Working age", "Retired"], "person": True,
                "why": [f"under {a}", f"{a} to {r - 1}", f"{r} and over"],
                "legend": f"Age: children under {a}, working age {a} to {r - 1}, retired from {r}. Everyone walks one "
                          "way: the bridges only carry birthdays; babies arrive (+), the dead leave (−)."}
    if lens == "family":
        lo, hi = (int(v) for v in L["family"])
        return {"names": ["No child", f"{lo} to {hi - 1}" if hi - 1 > lo else f"{lo}", f"{hi} and more"], "person": True,
                "why": ["no living child", f"{lo} to {hi - 1} living children", f"{hi} living children and more"],
                "legend": f"Family: each adult ({a} and over) stands on the islet of their living children. A birth walks a "
                          f"parent right (→), a child's death walks them back (←); young people arrive (+) at {a}."}
    if lens == "wage":
        return {"names": ["Low wage", "Middle wage", "High wage"], "person": True,
                "why": [f"wage under {f2(c1)}", f"wage {f2(c1)} to {f2(c2)}", f"wage {f2(c2)} and more"],
                "legend": f"Wage: each person of working age ({a} to {r - 1}) stands on the islet of their wage of the "
                          f"year, cut at the founders' thirds ({f2(c1)} and {f2(c2)}), so the islets show growth, not "
                          f"only rank. They arrive at {a} (+) and leave at {r} or at death (−). The low islet is dry, "
                          "the high one lush."}
    raise KeyError(lens)


def chips() -> list[dict]:
    return [{"id": k, "chip": c, **({"traits": [{"id": g, "name": TRAIT_NAMES[g]} for g in TRAITS]} if k == "genes" else {})}
            for k, c in CHIPS]


def village_legend(settings: dict) -> str:
    L = settings["lenses"]
    q = L["home_conditions"]
    hlo, hun = L["happiness"][0], L["hunger"][1]
    return (f"Each home is a real household (one in {L['sample_every']}, followed for its whole life): its look is its "
            f"wealth per member against that year's median (a ruin under {q[0]:g} ×, a shack under {q[1]:g} ×, a house, "
            f"a nice house from {q[2]:g} ×, a manor from {q[3]:g} ×); smoke = everyone ate enough all year. Each peg is a "
            f"member: colour = happiness H ({happy_words(settings)}), a slumped peg is unhappy (H under {hlo:g}), a bread "
            f"bubble = short of food, pale and pulsing = hungry (mean hunger {hun:g} and more).")


# ---------------------------------------------------------------- the followed households, drawn by state
def homes(run_dir, settings: dict) -> dict:
    """{year: [[hh, cond, smoke, [[id, H×100, slump×100, need, edu, kids, wage×100, hunger×1000], ...]], ...]}.
    Kept in memory (The years, The people, The findings and the cover all ask for it): read it, never change it."""
    tables(run_dir)                                    # says so when the digest has no lenses
    p = Path(run_dir) / "digest" / "lenses_members.parquet"
    return _homes(str(Path(run_dir).resolve()), p.stat().st_mtime, json.dumps(settings["lenses"], sort_keys=True))


@lru_cache(maxsize=4)
def _homes(run_dir: str, stamp: float, lens_settings: str) -> dict:
    t, L = _tables(run_dir, stamp), json.loads(lens_settings)
    q = np.asarray(L["home_conditions"], float)
    hlo, hun = float(L["happiness"][0]), float(L["hunger"][1])
    span = float(L["happiness"][1]) - hlo if L["happiness"][1] > hlo else 0.15
    m, h = t["lenses_members"], t["lenses_homes"]
    out: dict[int, list] = {}
    rows = {}
    for yr, hh, ratio, smoke in zip(h["year"].tolist(), h["hh"].tolist(), h["ratio"].tolist(), h["smoke"].tolist()):
        cond = int(np.searchsorted(q, ratio, side="right")) if np.isfinite(ratio) else 2
        row = [hh, cond, int(bool(smoke)), []]
        rows[(yr, hh)] = row
        out.setdefault(yr, []).append(row)
    order = np.lexsort((m["id"], m["year"]))
    for i in order:
        H, hunger = float(m["H"][i]), float(m["hunger"][i])
        slump = min(1.0, max(0.0, (hlo - H) / (2 * span))) if np.isfinite(H) else 0.0
        need = 2 if hunger >= hun else 1 if hunger > 0 else 0
        rows[(int(m["year"][i]), int(m["hh"][i]))][3].append(
            [int(m["id"][i]), round(H * 100) if np.isfinite(H) else 50, round(slump * 100), need, int(m["edu"][i]),
             int(m["kids"][i]), round(float(m["wage"][i]) * 100), round(hunger * 1000)])
    return out


def people(run_dir) -> dict:
    """{id: [sex, birth year, last year alive (-1 = alive at the end), I..G × 100]} for the sample."""
    p = tables(run_dir)["lenses_people"]
    traits = [g for g in TRAITS if g in p]
    return {int(i): [int(p["sex"][j]), int(p["birth"][j]), int(p["last"][j]),
                     *[round(float(p[g][j]) * 100) if np.isfinite(p[g][j]) else None for g in traits]]
            for j, i in enumerate(p["id"])}


def events(homes_by_year: list[list], who: dict, years: list[int]) -> list[dict]:
    """What happened in the followed homes, one year against the year before (LIVING_ISLAND.md 3.2): per year
    {born, died, moved, came, left: person ids; built, closed, richer, poorer: households; say: the year in words}.
    born = first here, born since the year before; died = no longer here and dead; moved = in another followed home;
    came / left = from or to a home that is not followed. The first year has none."""
    KEYS = ("born", "died", "moved", "came", "left", "built", "closed", "richer", "poorer")
    out, was, look = [], None, None
    for y, before, hs in zip(years, [None, *years], homes_by_year):
        live = {m[0]: h[0] for h in hs for m in h[3]}
        cond = {h[0]: h[1] for h in hs}
        e = {k: [] for k in KEYS}
        if was is not None:
            for p, hh in live.items():
                if p not in was:
                    e["born" if who[p][1] >= before else "came"].append(p)
                elif was[p] != hh:
                    e["moved"].append(p)
            for p in was:
                if p not in live:
                    e["died" if 0 <= who[p][2] < y else "left"].append(p)
            for hh, c in cond.items():
                if hh not in look:
                    e["built"].append(hh)
                elif c != look[hh]:
                    e["richer" if c > look[hh] else "poorer"].append(hh)
            e["closed"] = [hh for hh in look if hh not in cond]
        words = [f"{len(e[k])} {w}" for k, w in (("born", "born"), ("died", "died"), ("moved", "moved house"),
                                                 ("came", "joined"), ("left", "left")) if e[k]]
        n = len(hs)
        out.append({**{k: sorted(v) for k, v in e.items()},
                    "say": f"{n} followed home{'' if n == 1 else 's'}" + (": " + ", ".join(words) if words else "")})
        was, look = live, cond
    return out


def village_life(run_dir, settings: dict, years: list[int]) -> dict:
    """The followed homes for the living village (The years, The findings): `homes` of every year, `people` (who they
    are), `names`, `events` of every year and `slots`, the most homes at once: it decides how many streets there are."""
    from . import people as PE
    hm, who = homes(run_dir, settings), people(run_dir)
    try:
        b = PE.base(run_dir, settings)
        names = {i: b.name(i) for i in who}
    except KeyError:                                   # a run that did not log who is who: the page says "Someone"
        names = {}
    hs = [hm.get(y, []) for y in years]
    _, used = assign([[(h[0], 0) for h in row] for row in hs])
    return {"homes": hs, "people": who, "names": names, "events": events(hs, who, years),
            "slots": max((u[0] for u in used), default=6), "sample_every": int(settings["lenses"]["sample_every"])}


# ---------------------------------------------------------------- stable slots
def assign(per_year: list[list[tuple[int, int]]]) -> tuple[list[list[list[int]]], list[list[int]]]:
    """A forward pass with a free list: per_year[t] = [(key, class), ...] ->
    at[t] = [[key, class, slot], ...] and used[t] = slots in use per class (at least 6).
    Whoever keeps their class keeps their slot; a freed slot (death, crossing) is given to the
    next newcomer of that class, smallest first."""
    now: dict[int, tuple[int, int]] = {}
    free: list[list[int]] = [[], [], []]
    top = [0, 0, 0]
    at, used = [], []
    for rows in per_year:
        here = dict(rows)
        for key in [k for k, (c, _) in now.items() if here.get(k) != c]:
            c, i = now.pop(key)
            heapq.heappush(free[c], i)
        for key, c in sorted(rows):
            if key not in now:
                if free[c]:
                    slot = heapq.heappop(free[c])
                else:
                    slot, top[c] = top[c], top[c] + 1
                now[key] = (c, slot)
        at.append([[k, c, i] for k, (c, i) in sorted(now.items())])
        u = [6, 6, 6]
        for c, i in now.values():
            u[c] = max(u[c], i + 1)
        used.append(u)
    return at, used


def members_by_year(t: dict, years: list[int], key: str | None) -> list[list[tuple[int, int]]]:
    """Per year, (key, class) of everyone placed: households (Village, household lenses) or people."""
    if key is None or key in HOME_LENSES:
        h = t["lenses_homes"]
        k = h[f"k_{key}"] if key else np.zeros(len(h["hh"]), np.int64)
        src = zip(h["year"].tolist(), h["hh"].tolist(), k.tolist())
    else:
        m = t["lenses_members"]
        sel = m[f"k_{key}"] >= 0
        src = zip(m["year"][sel].tolist(), m["id"][sel].tolist(), m[f"k_{key}"][sel].tolist())
    per = {y: [] for y in years}
    for yr, k, c in src:
        if yr in per:
            per[yr].append((int(k), int(c)))
    return [per[y] for y in years]


# ---------------------------------------------------------------- one lens
def counts(t: dict, key: str, years: list[int]) -> dict[str, np.ndarray]:
    """n (year x 3), M (year x 3 x 3), arrivals, departures for the years asked."""
    c = t["lenses"]
    m = c["lens"] == key
    yr, k = c["year"][m].astype(int), c["k"][m].astype(int)
    idx = {y: i for i, y in enumerate(years)}
    out = {"n": np.zeros((len(years), 3), int), "arrivals": np.zeros((len(years), 3), int),
           "departures": np.zeros((len(years), 3), int), "M": np.zeros((len(years), 3, 3), int)}
    for j, (y, kk) in enumerate(zip(yr, k)):
        i = idx.get(int(y))
        if i is None:
            continue
        for f in ("n", "arrivals", "departures"):
            out[f][i, kk] = c[f][m][j]
        out["M"][i, kk] = [c["to_0"][m][j], c["to_1"][m][j], c["to_2"][m][j]]
    return out


def stays(M: np.ndarray, window: int) -> list[list[float | None]]:
    """Per year and class, the expected stay 1 / (1 - P_kk) in years, with P_kk pooled over the last
    `window` years (sum of M_kk over sum of the row); None when nobody left (or nobody was there)."""
    out = []
    for i in range(len(M)):
        W = M[max(0, i - window + 1): i + 1].sum(axis=0)
        row = []
        for k in range(3):
            tot = W[k].sum()
            p = W[k, k] / tot if tot else None
            row.append(None if p is None or p >= 1 else round(1 / (1 - p), 1))
        out.append(row)
    return out


def block(run_dir, settings: dict, lens: str, gene: str | None, years: list[int]) -> dict:
    """Everything the page needs to draw one lens over the years (module doc)."""
    t = tables(run_dir)
    gene = gene if gene in TRAITS else "D"
    key = None if lens == "village" else lens_key(lens, gene)
    I = info(t, lens, gene, settings)
    at, used = assign(members_by_year(t, years, key))
    out = {"id": lens, "gene": gene, "q": QUESTIONS[lens] + (f" Here: {TRAIT_NAMES[gene]} ({gene})." if lens == "genes" else ""),
           "names": I["names"], "why": I["why"], "person": bool(I.get("person")), "still": bool(I.get("still")),
           "moods": MOODS.get(lens, ["plain", "plain", "plain"]), "at": at, "used": used,
           "legend": village_legend(settings) + ("" if lens == "village" else " " + I["legend"] + ("" if I.get("still") else BRIDGE_NOTE))}
    if lens == "village":
        return out
    c = counts(t, key, years)
    st = stays(c["M"], int(settings["lenses"]["stay_window"]))
    rows = []
    for i, y in enumerate(years):
        n, M = c["n"][i], c["M"][i]
        tot = int(n.sum())
        share = [round(100 * v / tot) if tot else 0 for v in n]
        rows.append({"year": y, "n": n.tolist(), "share": share, "in": c["arrivals"][i].tolist(),
                     "out": c["departures"][i].tolist(),
                     "bridges": [[int(M[0, 1] + M[0, 2]), int(M[1, 0] + M[2, 0])],
                                 [int(M[0, 2] + M[1, 2]), int(M[2, 1] + M[2, 0])]],
                     "stay": st[i],
                     "say": f"all {tot} people: " + " · ".join(f"{s} % {nm.lower()}" for s, nm in zip(share, I["names"]))})
    out["years"] = rows
    out["islets"] = islets(c, I, years, settings)
    return out


def islets(c: dict, I: dict, years: list[int], settings: dict) -> list[dict]:
    """One sheet per islet over the whole run: head counts, moves and the expected stay (pooled)."""
    out = []
    n, M = c["n"], c["M"]
    tot = n.sum(axis=1)
    alive = tot > 0
    for k, name in enumerate(I["names"]):
        row = M[:, k].sum(axis=0)
        p = row[k] / row.sum() if row.sum() else None
        stay = "never left" if p is not None and p >= 1 else "–" if p is None else f"{1 / (1 - p):.1f} years"
        mean_share = float(np.mean(n[alive, k] / tot[alive])) * 100 if alive.any() else 0.0
        out.append({"id": f"islet-{k}", "label": name, "tip": I["why"][k],
                    "sheet": {"title": name, "claim": f"{name}: {I['why'][k]}.",
                              "rows": [["Mean share over the run", f"{mean_share:.0f} %"],
                                       ["People-years here", f"{int(n[:, k].sum()):,}".replace(",", " ")],
                                       ["Arrivals (born, came of age)", f"{int(c['arrivals'][:, k].sum()):,}".replace(",", " ")],
                                       ["Departures (died, left the band)", f"{int(c['departures'][:, k].sum()):,}".replace(",", " ")],
                                       ["Crossed out to another islet", f"{int(row.sum() - row[k]):,}".replace(",", " ")],
                                       ["Stayed one more year (P_kk, whole run)", "–" if p is None else f"{p:.3f}"],
                                       ["Expected stay 1 / (1 − P_kk)", stay]],
                              "note": "Counts are over everyone alive, not only the homes shown. P_kk = M_kk / Σ_l M_kl: "
                                      "of those here one year, the share still here the next (docs/ANALYSIS.md, Lenses). "
                                      f"The board below pools the last {settings['lenses']['stay_window']} years."}})
    return out


# ---------------------------------------------------------------- a followed person's story
def story(run_dir, settings: dict, pid: int, lens: str, gene: str | None) -> dict:
    """A person of the sample, year by year, in plain sentences (module doc). Events: [[year, text]]."""
    t = tables(run_dir)
    p, m = t["lenses_people"], t["lenses_members"]
    j = np.flatnonzero(p["id"] == pid)
    if not j.size:
        raise KeyError(pid)
    j = int(j[0])
    sex, birth, last = int(p["sex"][j]), int(p["birth"][j]), int(p["last"][j])
    gene = gene if gene in TRAITS else "D"
    key = None if lens == "village" else lens_key(lens, gene)
    names = None if key is None else info(t, lens, gene, settings)["names"]
    rows = np.flatnonzero(m["id"] == pid)
    rows = rows[np.argsort(m["year"][rows], kind="stable")]
    home_k = {}
    if key in HOME_LENSES:
        h = t["lenses_homes"]
        home_k = dict(zip(zip(h["year"].tolist(), h["hh"].tolist()), h[f"k_{key}"].tolist()))
    first_year = int(m["year"].min()) if len(m["year"]) else 0
    ev, hh, cl, kids, short, prev_y = [], None, None, None, False, None
    for i in rows:
        y, h_, age = int(m["year"][i]), int(m["hh"][i]), int(m["age"][i])
        if prev_y is not None and y > prev_y + 1:
            ev.append([prev_y + 1, "leaves the followed households for a while"])
        if prev_y is None:
            ev.append([y, f"a founder, {age} years old, in household {h_}" if y == first_year
                       else "born" + f" in household {h_}" if age <= 1 else f"joins household {h_}, {age} years old"])
        elif h_ != hh:
            ev.append([y, f"moves to household {h_}, {age} years old"])
        if key is not None:
            c = home_k.get((y, h_)) if key in HOME_LENSES else int(m[f"k_{key}"][i])
            c = None if c is None or c < 0 else int(c)
            if c is not None and c != cl:
                ev.append([y, (f"stands on {names[c]}" if prev_y is None or (cl is None and y == first_year)
                               else f"arrives on {names[c]}" if cl is None else f"crosses from {names[cl]} to {names[c]}")])
            elif c is None and cl is not None:
                ev.append([y, f"leaves this lens at {age}"])
            cl = c
        k_ = int(m["kids"][i])
        if kids is not None and k_ != kids:
            ev.append([y, f"living children {kids} → {k_}"])
        if float(m["hunger"][i]) > 0 and not short:
            ev.append([y, "goes short of food for the first time"])
            short = True
        hh, kids, prev_y = h_, k_, y
    end = int(m["year"].max()) if len(m["year"]) else 0
    if last >= 0:
        ev.append([last, f"last year alive, at {last - birth}"])
    elif prev_y is not None and prev_y < end:
        ev.append([prev_y + 1, "moves out of the followed households (alive at the end)"])
    return {"id": pid, "title": f"{'A man' if sex else 'A woman'} born in year {birth}", "events": ev,
            "last": last, "note": "Their whole life opens in The people (chapter 4)."}
