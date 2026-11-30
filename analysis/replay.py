"""Village replay: a playful view of a run, built from its logs, one year at a time.

    python analysis/replay.py runs/<run> [--max-years 80]

Writes runs/<run>/replay.html (self-contained: data embedded, open it in a browser).

What the picture encodes (all from the logs; the model itself has no geography):
  - quarter (x position) = wealth quintile of the household that year: within-year
    percentile rank of money per head, weighted by people (0 = 20 % poorest people);
  - house size = number of members (area proportional to n); small dots = children;
  - house colour = mean happiness H / hunger / lineage / money per head (selectable);
  - a house keeps its plot while it stays in its quarter and moves only when it changes
    quintile, so every movement on screen is a real change of rank;
  - new households (a child leaving home) start next to their parents' house; merged
    households (a new couple) slide into their partner's house; extinct ones fade.
Households are rebuilt day by day from the events and checked against the snapshots.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from load import Run  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "replay", "template.html")
EV_CODES = {"birth": 0, "pair": 1, "leave_home": 2, "death": 3, "orphan_moved": 4,
            "inherit": 5, "estate_lost": 6}
NQ = 5                                   # quarters = wealth quintiles

# decorative world geometry (units of the page's canvas)
W, H = 1500, 950
TOP, BOTTOM, MARGIN, STREET = 150, 90, 20, 34


def rebuild_households(run: Run, n0: int, n_days: int):
    """Replay the household bookkeeping from the event log (same order as the engine).

    Returns moves = list of (day, person, hh) with hh = -1 for death, and the number of
    mismatches against the yearly snapshots (should be 0)."""
    e = run.events
    hh_of: dict[int, int] = {i: i for i in range(n0)}          # founder i lives in household i
    members: dict[int, set] = {i: {i} for i in range(n0)}
    moves = [(0, i, i) for i in range(n0)]
    snap = run.yearly
    snap_rows = {}
    if snap:
        for y in np.unique(snap["year"]):
            m = snap["year"] == y
            snap_rows[int(y)] = dict(zip(snap["id"][m].tolist(), snap["hh"][m].tolist()))
    mismatches = 0
    checked_year = -1

    def move(day, person, new):
        old = hh_of.get(person)
        if old is not None:
            members[old].discard(person)
            if not members[old]:
                del members[old]
        if new >= 0:
            hh_of[person] = new
            members.setdefault(new, set()).add(person)
        else:
            hh_of.pop(person, None)
        moves.append((day, person, new))

    def check_until(day):
        nonlocal mismatches, checked_year
        # snapshot of year y is taken at the end of day 365*y + 364
        while (checked_year + 1) * 365 + 364 < day and (checked_year + 1) in snap_rows:
            checked_year += 1
            for pid, h in snap_rows[checked_year].items():
                if hh_of.get(pid) != h:
                    mismatches += 1

    days, types = e["day"], e["type"]
    persons, others, values = e["person"], e["other"], e["value"]
    for k in range(len(days)):
        d, t = int(days[k]), types[k]
        check_until(d)
        a = int(persons[k])
        if t == "birth":
            move(d, a, hh_of[int(others[k])])                    # child joins mother's household
        elif t == "pair":
            b = int(others[k])
            ha, hb = hh_of[a], hh_of[b]
            if ha != hb:
                for m in list(members.get(hb, ())):              # b's household merges into a's
                    move(d, m, ha)
        elif t in ("leave_home", "orphan_moved"):
            move(d, a, int(values[k]))
        elif t == "death":
            move(d, a, -1)
    check_until(n_days + 400)
    return moves, mismatches


def quarter_rects():
    qw = (W - 2 * MARGIN - (NQ - 1) * STREET) / NQ
    return [(MARGIN + q * (qw + STREET), TOP, qw, H - TOP - BOTTOM) for q in range(NQ)]


def make_slots(capacity: int, seed: int = 1):
    """Fixed plots in each quarter: a jittered grid with room for `capacity` houses."""
    rng = np.random.default_rng(seed)
    slots, cell = [], None
    for q, (x0, y0, w, h) in enumerate(quarter_rects()):
        cols = max(1, math.ceil(math.sqrt(capacity * w / h)))
        rows = max(1, math.ceil(capacity / cols))
        cw, ch = w / cols, h / rows
        cell = min(cw, ch)
        for r in range(rows):
            for c in range(cols):
                jx, jy = rng.uniform(-0.1, 0.1, 2) * cell
                slots.append((q, x0 + (c + 0.5) * cw + jx, y0 + (r + 0.5) * ch + jy))
    return slots, cell


def build(run_path: str, max_years: float | None):
    run = Run(run_path)
    meta = run.meta
    n0 = int(meta.get("n0", run.param("n0", 0)))
    n_days = int(round(float(meta.get("years", 0)) * 365)) or int(run.daily["day"][-1]) + 1
    if max_years:
        n_days = min(n_days, int(max_years * 365))
    adult_age = int(run.param("adult_age", 18))

    moves, mismatches = rebuild_households(run, n0, n_days)
    moves = [m for m in moves if m[0] < n_days]

    # ---- people (static facts)
    n_people = int(meta.get("n_persons_ever", 0)) or 1 + max(m[1] for m in moves)
    birth = np.zeros(n_people)
    death = np.full(n_people, -1, dtype=np.int64)
    cause = np.zeros(n_people, dtype=np.int64)     # 0 alive, 1 old age, 2 starvation
    sex = np.zeros(n_people, dtype=np.int64)
    mother = np.full(n_people, -1, dtype=np.int64)
    father = np.full(n_people, -1, dtype=np.int64)
    y = run.yearly
    first = {}
    for i in range(len(y["id"]) - 1, -1, -1):
        first[int(y["id"][i])] = i
    for pid, r in first.items():
        sex[pid] = y["sex"][r]
        mother[pid], father[pid] = y["mother"][r], y["father"][r]
        birth[pid] = 365 * y["year"][r] + 364 - 365 * y["age_exact"][r]
    ev = run.events
    for (d, t, a, o, v, info) in zip(ev["day"], ev["type"], ev["person"], ev["other"],
                                     ev["value"], ev["info"]):
        a = int(a)
        if t == "birth":
            birth[a] = d
            mother[a], father[a] = int(o), int(v)
        elif t == "death":
            death[a] = d
            cause[a] = 2 if info == "starvation" else 1
            if a < n0 and a not in first:   # founder who died before the first snapshot
                birth[a] = d - 365 * v
    # lineage = founder ancestor through the father (else the mother)
    lineage = np.arange(n_people)
    for p in range(n0, n_people):
        f, m = father[p], mother[p]
        lineage[p] = lineage[f] if 0 <= f < p else (lineage[m] if 0 <= m < p else p)

    # ---- where each household comes from / goes to (for the animation)
    origin, last_out, where = {}, {}, {}
    for d, p, h in moves:
        old = where.get(p)
        if h >= 0 and h not in origin:
            origin[h] = old if old is not None else -1          # parents' house for a leaver
        if old is not None:
            last_out[old] = h                                     # where its last member went
        if h >= 0:
            where[p] = h
        else:
            where.pop(p, None)
    successor = {h: s for h, s in last_out.items() if s >= 0}

    # ---- yearly households: quintile, size, colours
    years = [int(v) for v in np.unique(y["year"]) if v * 365 < n_days]
    rank = run.wealth_rank
    snaps = {}
    for yr in years:
        m = np.flatnonzero(y["year"] == yr)
        hh = y["hh"][m]
        u, inv = np.unique(hh, return_inverse=True)
        n = np.bincount(inv)
        age = y["age_exact"][m]
        kids = np.bincount(inv, weights=(age < adult_age).astype(float)).astype(int)
        Hm = np.bincount(inv, weights=y["H_mean"][m]) / n
        hung = np.bincount(inv, weights=y["hunger_mean"][m]) / n
        mpc = np.zeros(u.size)
        rk = np.zeros(u.size)
        lin = np.zeros(u.size, dtype=int)
        oldest = np.full(u.size, -1.0)
        for j, row in enumerate(m):
            k = inv[j]
            mpc[k] = y["money_pc"][row]
            rk[k] = rank[row]
            if age[j] > oldest[k]:
                oldest[k] = age[j]
                lin[k] = lineage[int(y["id"][row])]
        q = np.minimum((rk * NQ).astype(int), NQ - 1)
        snaps[yr] = {"hh": u, "q": q, "n": n, "kids": kids, "H": Hm, "hunger": hung,
                     "mpc": mpc, "rank": rk, "lin": lin,
                     "pid": y["id"][m], "phh": hh, "page": age,
                     "pH": y["H_mean"][m], "phung": y["hunger_mean"][m]}

    # ---- fixed plots; a house keeps its plot while it stays in its quarter
    cap = max((int(np.sum(s["q"] == q)) for s in snaps.values() for q in range(NQ)), default=1)
    slots, cell = make_slots(int(cap * 1.08) + 3)
    sx = np.array([s[1] for s in slots])
    sy = np.array([s[2] for s in slots])
    sq = np.array([s[0] for s in slots])
    rects = quarter_rects()
    prev_slot, prev_q = {}, {}
    for yr in years:
        s = snaps[yr]
        used = np.zeros(len(slots), dtype=bool)
        slot = np.full(s["hh"].size, -1)
        entrants = []
        for k, (h, q) in enumerate(zip(s["hh"].tolist(), s["q"].tolist())):
            if h in prev_slot and prev_q[h] == q:
                slot[k] = prev_slot[h]
                used[slot[k]] = True
            else:
                entrants.append(k)
        # entrants pick the free plot nearest to where they come from
        for k in sorted(entrants, key=lambda k: s["rank"][k]):
            h, q = int(s["hh"][k]), int(s["q"][k])
            x0, y0, w, hgt = rects[q]
            if h in prev_slot:                       # changed quintile: enter from that side
                tx = x0 if prev_q[h] < q else x0 + w
                ty = sy[prev_slot[h]]
            elif origin.get(h, -1) in prev_slot:     # new household: next to the parents
                o = prev_slot[origin[h]]
                tx, ty = min(max(sx[o], x0), x0 + w), sy[o]
            else:                                    # founders: x follows the rank
                tx, ty = x0 + (s["rank"][k] * NQ - q) * w, y0 + hgt / 2
            free = np.flatnonzero((sq == q) & ~used)
            j = free[np.argmin((sx[free] - tx) ** 2 + (sy[free] - ty) ** 2)]
            slot[k] = j
            used[j] = True
        s["slot"] = slot
        prev_slot = dict(zip(s["hh"].tolist(), slot.tolist()))
        prev_q = dict(zip(s["hh"].tolist(), s["q"].tolist()))

    def r3(a):
        return np.round(np.asarray(a, dtype=float), 3).tolist()

    out_years = {}
    for yr in years:
        s = snaps[yr]
        out_years[yr] = {
            "hh": s["hh"].tolist(), "slot": s["slot"].tolist(), "q": s["q"].tolist(),
            "n": s["n"].tolist(), "kids": s["kids"].tolist(), "H": r3(s["H"]),
            "hunger": r3(s["hunger"]), "mpc": np.round(s["mpc"], 2).tolist(),
            "rank": r3(s["rank"]), "lin": s["lin"].tolist(),
            "pid": s["pid"].tolist(), "phh": s["phh"].tolist(),
            "page": np.floor(s["page"]).astype(int).tolist(),
            "pH": r3(s["pH"]), "phung": r3(s["phung"]),
        }
    keep = (ev["day"] < n_days) & np.isin(ev["type"], list(EV_CODES))
    events = [[int(d), EV_CODES[t], int(p), int(o), round(float(v), 2)]
              for d, t, p, o, v in zip(ev["day"][keep], ev["type"][keep], ev["person"][keep],
                                       ev["other"][keep], ev["value"][keep])]
    return {
        "run": run.name, "seed": meta.get("seed"), "n0": n0, "n_days": n_days,
        "adult_age": adult_age, "hh_mismatches": mismatches,
        "world": {"W": W, "H": H, "top": TOP, "bottom": BOTTOM, "cell": cell,
                  "rects": [list(r) for r in rects]},
        "slots": {"x": np.round(sx, 1).tolist(), "y": np.round(sy, 1).tolist()},
        "people": {"sex": sex.tolist(), "birth": np.round(birth).astype(int).tolist(),
                   "death": death.tolist(), "cause": cause.tolist(),
                   "mother": mother.tolist(), "father": father.tolist(),
                   "lineage": lineage.tolist()},
        "moves": [list(m) for m in moves],
        "origin": {str(k): v for k, v in origin.items() if v >= 0},
        "successor": {str(k): v for k, v in successor.items()},
        "events": events,
        "years": out_years,
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--max-years", type=float, default=None, help="cut the replay (file size)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    data = build(a.run, a.max_years)
    with open(TEMPLATE, encoding="utf-8") as f:
        page = f.read()
    blob = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    page = page.replace("/*__DATA__*/null", blob)
    out = a.out or os.path.join(a.run, "replay.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"wrote {out} ({os.path.getsize(out) / 1e6:.1f} MB), {len(data['years'])} years, "
          f"{len(data['people']['sex'])} people, household mismatches vs snapshots: "
          f"{data['hh_mismatches']}")


if __name__ == "__main__":
    main()
