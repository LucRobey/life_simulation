"""La Mer des λ: households as boats, depth = shadow price of money, x = life stage.

    python analysis/sea.py runs/<run> [--max-years 80]

Writes runs/<run>/sea.html (self-contained, open it in a browser).

What the picture encodes (all from the logs; nothing here feeds back into the model):
  - depth  = log10 of the household's yearly mean shadow price of money λ (MODEL.md A4):
             how much one more coin is worth in happiness. Near the surface money matters
             little; deep down every coin counts;
  - x      = age of the oldest adult of the household (its life stage); boats drift right
             as their crew ages;
  - boat size / passengers = members (children drawn small and white);
  - sail colour = mean happiness H; oar speed = mean effort of working-age members;
  - red flag = mean hunger above 0.2;
  - a child leaving home rows a new dinghy from the parents' boat; a new couple's boats
    merge; a boat whose crew is all dead sinks to the sea bed.
Households are rebuilt from the events by rebuild_households (checked against snapshots).
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from load import Run  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "sea", "template.html")
EV_CODES = {"birth": 0, "pair": 1, "leave_home": 2, "death": 3, "orphan_moved": 4,
            "inherit": 5, "estate_lost": 6}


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



def build(run_path: str, max_years: float | None):
    run = Run(run_path)
    meta = run.meta
    n0 = int(meta.get("n0", run.param("n0", 0)))
    n_days = int(round(float(meta.get("years", 0)) * 365)) or int(run.daily["day"][-1]) + 1
    if max_years:
        n_days = min(n_days, int(max_years * 365))
    adult_age = int(run.param("adult_age", 18))
    R = int(run.param("R", 65))

    moves, mismatches = rebuild_households(run, n0, n_days)
    moves = [m for m in moves if m[0] < n_days]

    y = run.yearly
    ev = run.events
    n_people = int(meta.get("n_persons_ever", 0)) or 1 + max(m[1] for m in moves)
    sex = np.zeros(n_people, dtype=np.int64)
    cause = np.zeros(n_people, dtype=np.int64)
    sex[y["id"]] = y["sex"]
    for t, a, info in zip(ev["type"], ev["person"], ev["info"]):
        if t == "death":
            cause[int(a)] = 2 if info == "starvation" else 1

    # where each household comes from (parents' boat) / goes to (partner's boat)
    origin, last_out, where = {}, {}, {}
    for d, p, h in moves:
        old = where.get(p)
        if h >= 0 and h not in origin:
            origin[h] = old if old is not None else -1
        if old is not None:
            last_out[old] = h
        if h >= 0:
            where[p] = h
        else:
            where.pop(p, None)
    successor = {h: s for h, s in last_out.items() if s >= 0}

    def r(a, k=3):
        return np.round(np.asarray(a, dtype=float), k).tolist()

    years = {}
    for yr in [int(v) for v in np.unique(y["year"]) if v * 365 < n_days]:
        m = np.flatnonzero(y["year"] == yr)
        hh = y["hh"][m]
        u, inv = np.unique(hh, return_inverse=True)
        n = np.bincount(inv)
        age = y["age_exact"][m]
        adult = age >= adult_age
        worker = adult & (age < R)
        kids = np.bincount(inv, weights=(~adult).astype(float)).astype(int)
        Hm = np.bincount(inv, weights=y["H_mean"][m]) / n
        hung = np.bincount(inv, weights=y["hunger_mean"][m]) / n
        nw = np.bincount(inv, weights=worker.astype(float))
        eff = np.where(nw > 0, np.bincount(inv, weights=y["effort_mean"][m] * worker) / np.maximum(nw, 1), -1)
        head = np.full(u.size, -1.0)
        np.maximum.at(head, inv, age)              # oldest member = life stage of the boat
        lam = np.zeros(u.size)
        mpc = np.zeros(u.size)
        lam[inv] = y["lambda_mean"][m]
        mpc[inv] = y["money_pc"][m]
        years[yr] = {
            "hh": u.tolist(), "n": n.tolist(), "kids": kids.tolist(), "age": r(head, 2),
            "lam": r(lam, 5), "H": r(Hm), "hunger": r(hung), "eff": r(eff, 2), "mpc": r(mpc, 2),
            "pid": y["id"][m].tolist(), "phh": hh.tolist(),
            "page": np.floor(age).astype(int).tolist(), "pH": r(y["H_mean"][m]),
            "phung": r(y["hunger_mean"][m]), "peff": r(y["effort_mean"][m], 2),
        }
    keep = (ev["day"] < n_days) & np.isin(ev["type"], list(EV_CODES))
    events = [[int(d), EV_CODES[t], int(p), int(o), round(float(v), 2)]
              for d, t, p, o, v in zip(ev["day"][keep], ev["type"][keep], ev["person"][keep],
                                       ev["other"][keep], ev["value"][keep])]
    return {
        "run": run.name, "seed": meta.get("seed"), "n_days": n_days, "adult_age": adult_age,
        "R": R, "hh_mismatches": mismatches,
        "people": {"sex": sex.tolist(), "cause": cause.tolist()},
        "moves": [list(m) for m in moves],
        "origin": {str(k): v for k, v in origin.items() if v >= 0},
        "successor": {str(k): v for k, v in successor.items()},
        "events": events, "years": years,
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--max-years", type=float, default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    data = build(a.run, a.max_years)
    with open(TEMPLATE, encoding="utf-8") as f:
        page = f.read()
    page = page.replace("/*__DATA__*/null", json.dumps(data, separators=(",", ":")).replace("</", "<\\/"))
    out = a.out or os.path.join(a.run, "sea.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"wrote {out} ({os.path.getsize(out) / 1e6:.1f} MB), {len(data['years'])} years, "
          f"household mismatches vs snapshots: {data['hh_mismatches']}")


if __name__ == "__main__":
    main()
