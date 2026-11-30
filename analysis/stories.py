"""Find notable people automatically.

Each finder returns ``(person_id, caption)`` or ``None`` when the run has no candidate.

    python analysis/stories.py runs/<run>      # lists the notable people
"""
from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from load import Run, group_mean, mobility_pairs  # noqa: E402


def rags_to_riches(run: Run):
    """Largest rise in wealth rank, preferring poorest-fifth origin -> richest-fifth adult."""
    mp = mobility_pairs(run)
    if len(mp["id"]) == 0:
        return None
    gain = mp["child_rank"] - mp["parent_rank"]
    strict = (mp["parent_q"] == 0) & (mp["child_q"] == 4)
    pool = np.flatnonzero(strict) if strict.any() else np.arange(len(gain))
    i = pool[int(np.argmax(gain[pool]))]
    label = "Rags to riches" if strict.any() else "Biggest climb (no poorest→richest case found)"
    return int(mp["id"][i]), (f"{label}: grew up at wealth percentile {mp['parent_rank'][i]*100:.0f} "
                              f"(age 10), reached percentile {mp['child_rank'][i]*100:.0f} at ages 35–45.")


def descendants(run: Run, pid: int) -> list[tuple[int, int]]:
    """[(id, generation)] of pid and all descendants (generation 0 = pid)."""
    out, frontier, seen = [(pid, 0)], [pid], {pid}
    g = 0
    while frontier:
        g += 1
        nxt = []
        for p in frontier:
            for c in run.children.get(p, []):
                if c not in seen:
                    seen.add(c)
                    nxt.append(c)
                    out.append((c, g))
        frontier = nxt
    return out


def dynasty_scores(run: Run) -> dict[int, tuple[float, int, int]]:
    """founder -> (sum of members' mean adult money_pc, n members, n generations)."""
    y = run.yearly
    if not y:
        return {}
    m = y["age"] >= 18
    ids, mean_m = group_mean(y["id"][m], y["money_pc"][m])
    wealth = dict(zip(ids.tolist(), mean_m.tolist()))
    founders = [p for p, (mo, fa) in run.parents.items() if mo < 0 and fa < 0]
    out = {}
    for f in founders:
        d = descendants(run, f)
        if len(d) < 2:
            continue
        out[f] = (sum(wealth.get(p, 0.0) for p, _ in d), len(d), max(g for _, g in d) + 1)
    return out


def richest_dynasty(run: Run):
    s = dynasty_scores(run)
    if not s:
        return None
    f = max(s, key=lambda k: s[k][0])
    tot, n, g = s[f]
    return f, (f"Richest dynasty: founder of a line of {n} people over {g} generations whose "
               f"members' mean adult money per person sums to {tot:,.0f}.")


def _lifetime_H(run: Run, died_only=True, min_years=20):
    y = run.yearly
    if not y:
        return np.array([]), np.array([])
    ids, H = group_mean(y["id"], y["H_mean"])
    _, n = np.unique(y["id"], return_counts=True)
    keep = n >= min_years
    if died_only:
        keep &= np.isin(ids, list(run.death_of.keys()))
    return ids[keep], H[keep]


def happiest_life(run: Run):
    ids, H = _lifetime_H(run)
    if len(ids) == 0:
        ids, H = _lifetime_H(run, died_only=False)
        if len(ids) == 0:
            return None
    i = int(np.argmax(H))
    return int(ids[i]), f"Happiest life: lifetime mean happiness {H[i]:.2f} (among people with ≥20 observed years who died)."


def unhappiest_life(run: Run):
    ids, H = _lifetime_H(run)
    if len(ids) == 0:
        ids, H = _lifetime_H(run, died_only=False)
        if len(ids) == 0:
            return None
    i = int(np.argmin(H))
    return int(ids[i]), f"Unhappiest life: lifetime mean happiness {H[i]:.2f} (among people with ≥20 observed years who died)."


def longest_life(run: Run):
    if run.death_of:
        p = max(run.death_of, key=lambda k: run.death_of[k][1])
        return p, f"Longest life: died at {run.death_of[p][1]:.1f}."
    y = run.yearly
    if not y:
        return None
    i = int(np.argmax(y["age"]))
    return int(y["id"][i]), f"Oldest person observed: age {int(y['age'][i])} (nobody died yet)."


FINDERS = [rags_to_riches, richest_dynasty, happiest_life, unhappiest_life, longest_life]


def notable(run) -> list[tuple[str, int, str]]:
    """[(finder_name, pid, caption)] for every finder that found someone (duplicates kept)."""
    run = run if isinstance(run, Run) else Run(run)
    out = []
    for f in FINDERS:
        try:
            r = f(run)
        except Exception as ex:  # one broken finder must not kill the report
            print(f"[stories] {f.__name__} failed: {ex}")
            r = None
        if r:
            out.append((f.__name__, r[0], r[1]))
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for fname, pid, cap in notable(sys.argv[1]):
        print(f"{pid:>7}  {cap}")
