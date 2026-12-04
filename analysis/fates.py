"""Two fates (Z8, docs/ANALYSIS.md "The people", APP.md 9.3): two people with the same start
and different ends.

Start of person i = (birth year b_i, the parents' wealth rank at age `mobility.child_age` p_i,
the seven traits T_i = σ(g_i)); end e_i = mean wealth rank over `mobility.adult_ages` (35–45).
Two people are alike when
    |b_i − b_j| ≤ `people.fates.birth`,  |p_i − p_j| ≤ `people.fates.rank`,  ‖T_i − T_j‖₂ ≤ `people.fates.traits`.
The pair shown first is the alike pair with the largest |e_i − e_j| (ties: the smaller ids).

    starts(run, child_age, adult_ages) -> {id, birth, start, end, traits}  (one row per person with both ranks)
    alike_pairs(starts, birth, rank, traits) -> [(a, b, |Δ end|), ...] widest first
"""
from __future__ import annotations

import numpy as np

TRAITS = list("IDAWPCG")


def starts(run, child_age: int = 10, adult_ages=(35, 45)) -> dict[str, np.ndarray]:
    """The start and end of everyone who has both a rank at child_age and adult ranks (the mobility pairs)."""
    from load import mobility_pairs
    mp = mobility_pairs(run, child_age, tuple(adult_ages))
    ids = mp["id"].astype(int)
    y = run.yearly
    first = np.array([run.rows_by_id[i][0] for i in ids.tolist()], dtype=int) if len(ids) else np.array([], int)
    cols = [y[k][first] for k in TRAITS if k in y]
    traits = np.column_stack(cols) if cols else np.zeros((len(ids), 0))
    return {"id": ids, "birth": np.array([run.birth_year[i] for i in ids.tolist()], float),
            "start": np.asarray(mp["parent_rank"], float), "end": np.asarray(mp["child_rank"], float),
            "traits": np.asarray(traits, float)}


def alike_pairs(st: dict, birth: float = 10, rank: float = 0.05, traits: float = 0.15) -> list[tuple[int, int, float]]:
    """Every alike pair (a < b by id) with |Δ end|, the widest first (ties: smaller ids first).
    Sorted by birth, so only the people born within `birth` years of each other are compared."""
    ids, b, p, e, T = (np.asarray(st[k]) for k in ("id", "birth", "start", "end", "traits"))
    order = np.argsort(b, kind="mergesort")
    ids, b, p, e, T = ids[order], b[order], p[order], e[order], T[order]
    out = []
    for i in range(len(ids)):
        j1 = int(np.searchsorted(b, b[i] + birth, side="right"))
        if j1 <= i + 1:
            continue
        js = np.arange(i + 1, j1)
        ok = (np.abs(p[js] - p[i]) <= rank) & (np.linalg.norm(T[js] - T[i], axis=1) <= traits)
        for j in js[ok]:
            a, c = sorted((int(ids[i]), int(ids[j])))
            out.append((a, c, float(abs(e[i] - e[j]))))
    out.sort(key=lambda r: (-r[2], r[0], r[1]))
    return out
