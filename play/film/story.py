"""Find the life the film will follow, and every fact the film says about it.

The search (written before looking at any run's names): a child who lost a parent or a brother or sister young,
who was later the richest person of the island, had children after that, and died. Among them we keep
the one with the largest

    score = fall_to + climb + 0.5 * losses + 0.5 * return + 0.02 * living

    losses  = parents and siblings dead before the child was 18 (hunger counts double)
    climb   = 1 - the lowest wealth rank before 20           (how low they started)
    fall_to = the best rank ever reached                      (1 = the richest)
    return  = 1 - the wealth rank in the last year of life    (a circle is a better story than a line)
    living  = descendants alive at the end, at most 50

Nothing is changed in the run: it only chooses where the camera looks.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from world import World

MONTHS = "January February March April May June July August September October November December".split()


def month(t: float) -> str:
    return MONTHS[int((t % 1) * 12)]


def place(w: World, p: int, year: int) -> tuple[int, int]:
    """(position from the richest, number of people) of p in the snapshot of `year`."""
    r, n = w.row(p, year), int((w.y["year"] == year).sum())
    return int((w.wealth[w.y["year"] == year] > w.wealth[r] + 1e-9).sum()) + 1, n


def losses(w: World, p: int) -> list[int]:
    b, (mo, fa) = w.birth[p], w.parents[p]
    sib = [s for s in w.kids.get(mo, []) if s in w.kids.get(fa, []) and s != p]
    return sorted((q for q in (mo, fa, *sib) if q in w.death and b < w.death[q][0] < b + 18), key=lambda q: w.death[q][0])


def candidates(w: World) -> list[tuple[float, int]]:
    out, y = [], w.y
    for p, rows in w.rows.items():
        if p < w.n0 or p not in w.death or w.parents[p][0] < 0:
            continue
        age, rk, yr = y["age"][rows], w.rank[rows], y["year"][rows]
        lost = losses(w, p)
        if not lost or len(rows) < 45 or age[0] > 1:
            continue
        top = [int(t) for t, r in zip(yr, rk) if r > 0.995 and place(w, p, int(t))[0] == 1]
        kids = w.kids.get(p, [])
        if not top or not kids or not any(w.birth[k] > top[0] for k in kids):
            continue
        sad = sum(2 if w.cause(q) == "starvation" else 1 for q in lost)
        s = rk.max() + (1 - rk[age < 20].min()) + 0.5 * sad + 0.5 * (1 - rk[-1]) + 0.02 * min(50, len(w.living_below(p)))
        out.append((round(float(s), 3), p))
    return sorted(out, reverse=True)


def budget(w: World, t0: float, p: int, parent: int, others: list[int]) -> dict | None:
    """Replay the run (same seed, same config: the engine is deterministic) and read the home's daily accounts
    just after t0: what the parent left alone earns, and what bread for everyone costs."""
    from lifesim.config import load
    from lifesim.sim import World as Engine

    cfg = load(str(Path(w.run.path) / "config.yaml"))
    e = Engine(cfg)
    while e.day < int(t0 * 365) + 14:
        e.step()
    P, H = e.st.p, e.st.hh
    if not (P.alive[parent] and P.alive[p]) or int(P.hh[parent]) != int(P.hh[p]):
        return None
    home = int(P.hh[p])
    n = int((P.alive[: P.n] & (P.hh[: P.n] == home)).sum())
    out = {"day": e.day, "earns": round(float(P.wage[parent]), 2), "bread": round(n * float(e.p_food), 2), "mouths": n, "effort": float(P.e[parent]),
           "care": round(float(P.care[parent]), 2), "savings": round(float(H.m[home]), 1)}
    watch, end, hungry = [q for q in {p, parent, *others}], max(w.death[q][0] for q in (parent, *others)) + 0.1, {}
    out["from"] = round(e.day / 365, 4)
    while e.day < end * 365:                                            # each one's hunger at the end of every day, for the bread bubbles
        e.step()
        if "broke" not in out and float(H.m[home]) < 0.01:
            out["broke"] = round(e.day / 365, 2)
        for q in watch:
            hungry.setdefault(q, []).append(round(float(P.h[q]), 2) if P.alive[q] else 0)
    out["hunger"] = hungry
    return out


def mate(w: World, p: int, year: int) -> dict | None:
    """The partner who died in `year`, just before p became the richest: half of the jump in p's wealth is then an inheritance,
    not work, and the film must say so. None when nobody did."""
    r, y, ev = w.row(p, year - 1), w.y, w.ev
    q = int(y["partner"][r]) if r is not None else -1
    if q < 0 or q not in w.death or int(w.death[q][0]) != year:
        return None
    pairs = [(float(t), int(a), int(b)) for t, k, a, b in zip(ev["year"], ev["type"], ev["person"], ev["other"]) if k == "pair" and q in (a, b)]
    since = max(t for t, a, b in pairs if p in (a, b))
    past = [b if a == q else a for t, a, b in pairs if t < since]
    return {"id": q, "name": w.first(q), "woman": int(w.names.sex[q]) == 0, "from": round(since, 2), "to": round(w.death[q][0], 2),
            "widowed": any(x in w.death and w.death[x][0] < since for x in past)}


def find(w: World, who: int | None = None, replay: bool = True) -> dict:
    c = candidates(w)
    if who is None:
        if not c:
            raise SystemExit("No such life in this run (an orphan who became the richest, then had children). Try another seed.")
        who = c[0][1]
    y, p = w.y, who
    rows = w.rows[p]
    yr, age, rk, we = y["year"][rows], y["age"][rows], w.rank[rows], w.wealth[rows]
    by = {int(t): i for i, t in enumerate(yr)}
    H, K, A, E = (y[k][rows].astype(float) for k in ("H_mean", "K_pc", "aspiration", "effort_mean"))
    he = int(w.names.sex[p]) == 1
    lost = losses(w, p)
    ev = w.ev
    left = [(float(a), float(v), str(i)) for a, k, q, v, i in zip(ev["year"], ev["type"], ev["person"], ev["value"], ev["info"]) if k == "gift" and q == p]
    top = [int(t) for t in yr if rk[by[int(t)]] > 0.995 and place(w, p, int(t))[0] == 1]
    kids = w.kids.get(p, [])
    later = [k for k in kids if w.birth[k] > top[0]]
    y0 = int(left[0][0]) - 1 if left else int(w.birth[p]) + 17          # the last year in the family's or guardians' home
    t_top, t_kids = top[0], int(w.birth[later[0]])
    second = next((t for t in range(y0, t_top) if place(w, p, t)[0] <= 2), None)
    low = t_kids + 4                                                    # four years after the first of the later children
    last = int(yr[-1])
    adults = (y["year"] == t_top) & (y["age"] >= 18)
    ps = w.d["p_food"]
    price = w.daily_year("p_food")
    starved = np.array([t for t, k, i in zip(ev["year"], ev["type"], ev["info"]) if k == "death" and i == "starvation"], float)
    full = np.flatnonzero(w.d["pop"] >= w.nref)

    def mid(q):                                                         # mean wealth rank at ages 35 to 45, as analysis/mobility.py
        r = w.rows.get(q)
        m = (y["age"][r] >= 35) & (y["age"][r] <= 45) if r is not None else np.array([False])
        return round(float(w.rank[r][m].mean()), 3) if m.any() else None

    gk = sorted({c for k in kids for c in w.kids.get(k, [])})
    living = w.living_below(p)
    end = w.years - 1
    par = [q for q in w.parents[p]]
    f = {
        "candidates": c[:8], "hero": p, "name": w.first(p), "he": he, "born": round(w.birth[p], 2), "died": round(w.death[p][0], 2), "age_died": round(w.death[p][1], 1),
        "lost": [{"id": q, "name": w.first(q), "role": "mother" if q == par[0] else "father" if q == par[1] else ("brother" if w.names.sex[q] == 1 else "sister"),
                  "t": round(w.death[q][0], 2), "age": int(w.death[q][1]), "hunger": w.cause(q) == "starvation"} for q in lost],
        "start": {"year": y0, "age": int(age[by[y0]]), "pos": place(w, p, y0), "wealth": float(we[by[y0]]), "H": float(H[by[y0]]), "K": float(K[by[y0]]), "a": float(A[by[y0]])},
        "leave": {"t": round(left[0][0], 2), "coins": left[0][1], "goods": left[0][2]} if left else None,
        "second": {"year": second, "age": int(age[by[second]]), "pos": place(w, p, second)} if second and second < t_top - 3 else None,
        "effort": float(E[by[y0] + 2: by[t_top]].mean()),
        "top": {"year": t_top, "years": len(top), "age": int(age[by[t_top]]), "pos": place(w, p, t_top), "wealth": float(we[by[t_top]]), "H": float(H[by[t_top]]), "K": float(K[by[t_top]]), "a": float(A[by[t_top]]),
                "happier": float((y["H_mean"][adults] > H[by[t_top]]).mean()), "alone": int(y["n_hh"][rows[by[t_top]]]) == 1},
        "mate": mate(w, p, t_top), "crowd": {"levels": [round(float(v), 3) for v in np.quantile(y["H_mean"][adults], (np.arange(100) + 0.5) / 100)], "n": int(adults.sum())},
        "lowestH": float(H.min()),
        "kids": [{"id": k, "name": w.first(k), "t": round(w.birth[k], 2), "girl": int(w.names.sex[k]) == 0} for k in later], "all_kids": len(kids),
        "before": {"year": t_kids - 1, "wealth": float(we[by[t_kids - 1]]), "H": float(H[by[t_kids - 1]])},
        "after": {"year": low, "wealth": float(we[by[low]]), "H": float(H[by[low]]), "pos": place(w, p, low), "home": int(y["n_hh"][rows[by[low]]])},
        "happier_than_since": int(next((t for t in range(low - 1, int(yr[0]), -1) if t < t_kids and H[by[t]] >= H[by[low]]), yr[0])),
        "last": {"year": last, "pos": place(w, p, last), "wealth": float(we[-1]), "H": float(H[-1])},
        "series": {"years": [int(t) for t in range(y0, t_kids)], "own": [round(float(we[by[t]]), 1) for t in range(y0, t_kids)], "feel": [round(float(H[by[t]]), 3) for t in range(y0, t_kids)],
                   "K": [round(float(K[by[t]]), 1) for t in range(y0, t_kids)], "a": [round(float(A[by[t]]), 1) for t in range(y0, t_kids)]},
        "price": {"start": float(ps[0]), "end": float(ps[-1]), "max": float(ps.max()), "born": float(price[int(w.birth[p])]), "died": float(price[int(w.death[p][0])]),
                  "error": float(np.abs(ps[1:] - w.d["pop"][:-1] / w.nref).max())},
        "pop": {"n0": w.n0, "start": int(w.d["pop"][0]), "end": int(w.d["pop"][-1]), "max": int(w.d["pop"].max()), "full": round(float(w.d["year"][full[0]]), 1) if len(full) else None},
        "starved": {"all": len(starved), "half": w.years // 2, "first": int((starved < w.years / 2).sum()), "second": int((starved >= w.years / 2).sum()),
                    "rate": [round(float(1000 * ((starved >= a) & (starved < b)).sum() / (w.d["pop"][(w.d["year"] >= a) & (w.d["year"] < b)].sum() / 365)), 2) for a, b in ((0, w.years // 2), (w.years // 2, w.years))]},      # a year, per 1,000 people alive
        "ranks": {"hero": mid(p), "kids": [[mid(k), int(w.names.sex[k])] for k in kids if mid(k) is not None], "grand": [[mid(k), int(w.names.sex[k])] for k in gk if mid(k) is not None], "n_grand": len(gk),
                  "living": [[round(float(w.rank[w.row(q, end)]), 3), int(w.names.sex[q])] for q in living]},
        "living": living, "people_end": len(w.alive_end), "nref": w.nref, "eta": w.eta, "seed": w.seed, "years": w.years,
    }
    b0 = next((q for q in lost if q in par), None)
    alone = next((q for q in par if q != b0), None)
    if replay and b0 is not None and alone in lost and w.cause(alone) == "starvation" and w.death[alone][0] - w.death[b0][0] < 1:
        f["budget"] = budget(w, w.death[b0][0], p, alone, [q for q in lost if q not in (b0, alone)])
    homes = {int(q): int(v) for q, k, v in zip(ev["person"], ev["type"], ev["value"]) if k == "orphan_moved"}
    for d in f["lost"]:                                                  # did a grown-up of the new home die just before the child did?
        if d["id"] in homes and d["role"] in ("sister", "brother") and d["hunger"]:
            t = int(d["t"]) - 1
            near = [int(q) for q in y["id"][(y["year"] == t) & (y["hh"] == homes[d["id"]]) & (y["age"] >= 18)] if int(q) in w.death and d["t"] - 0.17 < w.death[int(q)][0] < d["t"]]
            if near:
                d["guardian"] = {"t": round(w.death[near[0]][0], 3), "woman": int(w.names.sex[near[0]]) == 0, "id": near[0]}
    f["split"] = len({homes[q] for q in (p, *lost) if q in homes}) > 1
    return f
