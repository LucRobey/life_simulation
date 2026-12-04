"""Readable life story of one person, built from events + yearly snapshots.

    python analysis/biography.py runs/<run> <person_id>

``story(run, pid) -> str`` is also used by report.py. ``run`` may be a path or a load.Run.
"""
from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import names  # noqa: E402
from load import TRAITS, Run, rank_to_quintile  # noqa: E402

QUINTILE_WORDS = ["poorest fifth", "lower-middle fifth", "middle fifth", "upper-middle fifth",
                  "richest fifth"]
TRAIT_ADJ = {"I": "intelligent", "D": "disciplined", "A": "ambitious", "W": "warm",
             "P": "patient", "C": "content with what they have", "G": "engaged by work"}


def traits_in_words(t: dict[str, float]) -> str:
    """Only the traits that stand out: >0.8 'very X', >0.65 'X', <0.35 'not X', <0.2 'not at all X'."""
    parts = []
    for k in TRAITS:
        v = t.get(k)
        if v is None or not np.isfinite(v):
            continue
        a = TRAIT_ADJ[k]
        if v >= 0.8:
            parts.append(f"very {a}")
        elif v >= 0.65:
            parts.append(a)
        elif v < 0.2:
            parts.append(f"not at all {a}")
        elif v < 0.35:
            parts.append(f"not {a}")
    return ", ".join(parts) if parts else "unremarkable on every trait (all near average)"


def _fmt_year(y):
    return f"year {y:.1f}" if y is not None else "?"


def _money(x):
    return f"{x:,.0f}"


def _row_at(run: Run, pid: int, year: int):
    rows = run.rows_by_id.get(pid)
    if rows is None:
        return None
    ys = run.yearly["year"][rows]
    m = np.flatnonzero(ys == year)
    return int(rows[m[0]]) if len(m) else None


def parent_quintile_at_birth(run: Run, pid: int):
    """Wealth quintile (within-year rank of money_pc) of the household the person was born into."""
    by = run.birth_year.get(pid)
    if by is None or not run.yearly:
        return None
    rows = run.rows_by_id.get(pid)
    if rows is None:
        return None
    # first snapshot of the person = parents' household right after birth (or at run start)
    r = int(rows[0])
    return rank_to_quintile(run.wealth_rank[r]), float(run.yearly["money_pc"][r]), int(run.yearly["year"][r])


def name(run: Run, pid: int) -> str:
    if pid is None or pid < 0:
        return "unknown"
    by = run.birth_year.get(pid)
    d = run.death_of.get(pid)
    span = f"{by:.0f}" if by is not None else "?"
    span += f"–{d[0]:.0f}" if d else ("–" if by is not None else "")
    rows = run.rows_by_id.get(pid)
    sex = ""
    if rows is not None:
        sex = "♀" if run.yearly["sex"][rows[0]] == 0 else "♂"
    return f"{names.for_run(run).of(pid)} #{pid}{sex} ({span})"


def story(run, pid: int) -> str:
    run = run if isinstance(run, Run) else Run(run)
    pid = int(pid)
    y = run.yearly
    rows = run.rows_by_id.get(pid)
    if rows is None:
        return f"Person #{pid} never appears in the yearly snapshots of run '{run.name}'."
    e = run.events
    L = []
    first = int(rows[0])
    sex = "woman" if y["sex"][first] == 0 else "man"
    she, her = ("She", "her") if y["sex"][first] == 0 else ("He", "his")
    by = run.birth_year.get(pid)
    mother, father = run.parents.get(pid, (-1, -1))
    founder = not (e and np.any((e["type"] == "birth") & (e["person"] == pid)))

    # --- birth and family of origin
    head = f"{names.for_run(run).of(pid)} (#{pid}), a {sex}"
    if founder:
        head += f", was already {int(y['age'][first])} years old when the world began (founder; born ~year {by:.0f})."
    else:
        head += f", was born in {_fmt_year(by)}."
    L.append(head)
    if mother >= 0 or father >= 0:
        pq_ = parent_quintile_at_birth(run, pid)
        s = f"Parents: mother {name(run, mother)}, father {name(run, father)}."
        if pq_:
            s += (f" The family was in the {QUINTILE_WORDS[pq_[0]]} by money per person "
                  f"({_money(pq_[1])} each, year {pq_[2]}).")
        L.append(s)
    t = {k: float(y[k][first]) for k in TRAITS if k in y}
    if t:
        L.append(f"Personality: {traits_in_words(t)}. "
                 f"[{' '.join(f'{k}={v:.2f}' for k, v in t.items())}]")

    def evs(mask):
        idx = np.flatnonzero(mask)
        return idx[np.argsort(e["day"][idx])]

    if e:
        # --- leaving home
        for i in evs((e["type"] == "leave_home") & (e["person"] == pid)):
            age = e["year"][i] - by if by is not None else np.nan
            L.append(f"{she} left home at age {age:.0f} ({_fmt_year(e['year'][i])}).")
        for i in evs((e["type"] == "orphan_moved") & (e["person"] == pid)):
            L.append(f"Orphaned, {she.lower()} was taken in by household {int(e['value'][i])} "
                     f"({_fmt_year(e['year'][i])}).")
        # --- partners
        for i in evs((e["type"] == "pair") & ((e["person"] == pid) | (e["other"] == pid))):
            o = int(e["other"][i] if e["person"][i] == pid else e["person"][i])
            age = e["year"][i] - by if by is not None else np.nan
            q = run.quintile_of(o)
            qs = f", adult wealth: {QUINTILE_WORDS[q]}" if q is not None else ""
            L.append(f"At {age:.0f} {she.lower()} paired with {name(run, o)}{qs}.")
        paired_logged = np.any((e["type"] == "pair") & ((e["person"] == pid) | (e["other"] == pid)))
        if founder and y["partner"][first] >= 0 and not paired_logged:
            L.append(f"At the start {she.lower()} already lived with partner {name(run, int(y['partner'][first]))}.")
        # --- children
        kids = run.children.get(pid, [])
        if kids:
            desc = ", ".join(name(run, c) for c in kids[:12]) + (" …" if len(kids) > 12 else "")
            L.append(f"Children ({len(kids)}): {desc}.")
        else:
            L.append("No children.")
        if kids:
            g = [c for k in kids for c in run.children.get(k, [])]
            if g:
                L.append(f"Grandchildren: {len(g)}.")

    # --- trajectory
    traj = []
    ages = y["age"][rows]
    for a in (20, 30, 40, 50, 60, 70, 80):
        m = np.flatnonzero(ages == a)
        if not len(m):
            continue
        r = int(rows[m[0]])
        traj.append(f"  age {a:>2} (year {int(y['year'][r])}): money/person {_money(y['money_pc'][r]):>8}"
                    f" [{QUINTILE_WORDS[rank_to_quintile(run.wealth_rank[r])]}], skill {y['skill'][r]:.2f},"
                    f" wage {y['wage_mean'][r]:.2f}/day, effort {y['effort_mean'][r]:.2f},"
                    f" happiness {y['H_mean'][r]:.2f}, household of {int(y['n_hh'][r])}")
    if traj:
        L.append("Life at a glance:")
        L.extend(traj)
    H = y["H_mean"][rows]
    imax, imin = int(np.argmax(H)), int(np.argmin(H))
    L.append(f"Happiness: lifetime mean {H.mean():.2f}; happiest at age {int(ages[imax])} ({H[imax]:.2f}),"
             f" unhappiest at age {int(ages[imin])} ({H[imin]:.2f}).")
    mp = y["money_pc"][rows]
    L.append(f"Money per person: peak {_money(mp.max())} at age {int(ages[int(np.argmax(mp))])}.")
    q = run.quintile_of(pid)
    if q is not None:
        L.append(f"As an adult (25–64) {she.lower()} ranked on average in the {QUINTILE_WORDS[q]}.")

    # --- inheritance
    if e:
        rec = evs((e["type"] == "inherit") & (e["person"] == pid))
        for i in rec:
            age = e["year"][i] - by if by is not None else np.nan
            L.append(f"At {age:.0f} {she.lower()} inherited {_money(e['value'][i])} from {name(run, int(e['other'][i]))}.")
        giv = evs((e["type"] == "inherit") & (e["other"] == pid))
        if len(giv):
            tot = e["value"][giv].sum()
            heirs = ", ".join(name(run, int(e["person"][i])) for i in giv)
            L.append(f"{her.capitalize()} estate of {_money(tot)} went to {heirs}.")
        lost = evs((e["type"] == "estate_lost") & (e["person"] == pid))
        for i in lost:
            L.append(f"With no heirs, {her} estate of {_money(e['value'][i])} was lost.")

    # --- death
    d = run.death_of.get(pid)
    if d:
        cause = {"old_age": "of old age", "starvation": "of starvation"}.get(d[2], f"({d[2]})")
        L.append(f"{she} died {cause} at age {d[1]:.1f} ({_fmt_year(d[0])}).")
    else:
        L.append(f"{she} was still alive at the end of the run (age {int(ages[-1])}).")
    return "\n".join(L)


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    sys.stdout.reconfigure(encoding="utf-8")
    print(story(sys.argv[1], int(sys.argv[2])))


if __name__ == "__main__":
    main()
