"""Find notable people and families automatically.

Each person finder returns ``(person_id, caption)`` or ``None`` when the run has no candidate.
``casting(run)`` (The people, Z7, docs/APP.md 9.3) adds the family finders (the fall, the climb,
the floor, the ceiling, the biggest family, the spread gene, the extinct line, the longest couple)
and returns one card per finder: {id, chip, kind, top, pid, how, caption, numbers, n, members}.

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


# ============================================================ the casting of The people (Z7, APP.md 9.3)
class Kin:
    """The family facts of a run, indexed by person id: parents, sex, birth, line (founder through the
    father, else the mother), line generation, alive at the end, adult rank r_i (mean within-year wealth
    rank over `adult_ages`), and anc[:, f] = "f is an ancestor of i (or i itself)" for every founder f."""

    def __init__(self, run: Run, adult_ages=(35, 45)):
        import names
        y = run.yearly
        meta = run.meta
        par = run.parents
        n = max(int(meta.get("n_persons_ever", 0)), 1 + max(par, default=-1), 1 + int(y["id"].max()) if len(y["id"]) else 0)
        self.n, self.n0 = n, int(meta.get("n0", run.param("n0", 0)) or 0)
        self.mother, self.father = np.full(n, -1), np.full(n, -1)
        for pid, (m, f) in par.items():
            self.mother[pid], self.father[pid] = m, f
        self.sex = np.zeros(n, np.int64)
        self.sex[y["id"]] = y["sex"]
        self.birth = np.full(n, np.nan)
        for pid, b in run.birth_year.items():
            self.birth[pid] = b
        self.line = names.lines(self.mother, self.father, self.n0)
        self.gen = np.zeros(n, np.int64)
        for p in range(self.n0, n):
            f, m = self.father[p], self.mother[p]
            up = f if 0 <= f < p else m if 0 <= m < p else -1
            self.gen[p] = self.gen[up] + 1 if up >= 0 else 0
        self.end = int(y["year"].max())
        self.alive = np.zeros(n, bool)
        self.alive[y["id"][y["year"] == self.end]] = True
        a0, a1 = adult_ages
        m = (y["age"] >= a0) & (y["age"] <= a1)
        ids, r = group_mean(y["id"][m], run.wealth_rank[m])
        self.rank = np.full(n, np.nan)
        self.rank[ids.astype(int)] = r
        # a founder has no parents in the story (ANALYSIS.md "The people"), even when the stable
        # start recorded founder parents for it: every family starts at a founder
        anc = np.zeros((n, max(self.n0, 1)), bool)
        for p in range(n):
            if p < self.n0:
                anc[p, p] = True
                continue
            for q in (self.mother[p], self.father[p]):
                if q >= 0:
                    anc[p] |= anc[q]
        self.anc = anc


def kin(run: Run, adult_ages=(35, 45)) -> Kin:
    got = getattr(run, "_kin", None)
    if got is None or got[0] != tuple(adult_ages):
        run._kin = (tuple(adult_ages), Kin(run, adult_ages))
    return run._kin[1]


def youngest_alive(k: Kin, members: np.ndarray, top: int) -> int:
    """The person a chip opens: the youngest member alive at the end, else the top of the family."""
    alive = members[k.alive[members]]
    return int(alive[np.argmax(k.birth[alive])]) if len(alive) else int(top)


def line_ranks(k: Kin, min_members: int = 3) -> dict[int, dict[int, tuple[float, int]]]:
    """line -> {generation: (R_line(g) = mean adult rank, number of members with one)}, kept when ≥ min_members."""
    ok = np.isfinite(k.rank)
    key = k.line[ok] * 10_000 + k.gen[ok]
    u, mean = group_mean(key, k.rank[ok])
    _, cnt = np.unique(key, return_counts=True)
    out: dict[int, dict[int, tuple[float, int]]] = {}
    for kk, r, c in zip(u.tolist(), mean.tolist(), cnt.tolist()):
        if c >= min_members:
            out.setdefault(int(kk) // 10_000, {})[int(kk) % 10_000] = (r, c)
    return out


def _pct(r) -> str:
    return f"{r * 100:.0f}"


def _line_card(k: Kin, cid, chip, ell, how, caption, numbers):
    members = np.flatnonzero(k.line == ell)
    return {"id": cid, "chip": chip, "kind": "line", "top": int(ell), "pid": youngest_alive(k, members, ell),
            "how": how, "caption": caption, "numbers": numbers, "n": int(len(members)), "members": members.tolist()}


def _two_gen(k: Kin, R, sign: int):
    best = None
    for ell, gens in R.items():
        for g, (r0, c0) in gens.items():
            if g + 2 in gens:
                d = sign * (r0 - gens[g + 2][0])
                key = (d, int((k.line == ell).sum()), -ell)
                if best is None or key > best[0]:
                    best = (key, ell, g)
    return best


def the_fall(k: Kin, R) -> dict | None:
    b = _two_gen(k, R, +1)
    if b is None:
        return None
    (d, _, _), ell, g = b
    gens = R[ell]
    rows = [[f"Generation {h}: mean adult rank", f"{_pct(gens[h][0])} % ({gens[h][1]} people)"] for h in (g, g + 1, g + 2) if h in gens]
    return _line_card(k, "fall", "The fall", ell, "The line whose mean adult wealth rank dropped most over two generations.",
                      f"From percentile {_pct(gens[g][0])} in generation {g} to {_pct(gens[g + 2][0])} in generation {g + 2}.",
                      rows + [["Drop", f"{d * 100:.0f} points"]])


def the_climb(k: Kin, R) -> dict | None:
    b = _two_gen(k, R, -1)
    if b is None:
        return None
    (d, _, _), ell, g = b
    gens = R[ell]
    rows = [[f"Generation {h}: mean adult rank", f"{_pct(gens[h][0])} % ({gens[h][1]} people)"] for h in (g, g + 1, g + 2) if h in gens]
    return _line_card(k, "climb", "The climb", ell, "The line whose mean adult wealth rank rose most over two generations.",
                      f"From percentile {_pct(gens[g][0])} in generation {g} to {_pct(gens[g + 2][0])} in generation {g + 2}.",
                      rows + [["Rise", f"{d * 100:.0f} points"]])


def _stay(k: Kin, R, test, cid, chip, where):
    best = None
    for ell, gens in R.items():
        run_, top, start, prev = 0, 0, None, None
        for g in sorted(gens):
            if test(gens[g][0]):
                run_ = run_ + 1 if run_ and g == prev + 1 else 1
            else:
                run_ = 0
            prev = g
            if run_ > top:
                top, start = run_, g - run_ + 1
        if top:
            key = (top, int((k.line == ell).sum()), -ell)
            if best is None or key > best[0]:
                best = (key, ell, start, top)
    if best is None:
        return None
    _, ell, g0, top = best
    gens = R[ell]
    rows = [[f"Generation {g}: mean adult rank", f"{_pct(gens[g][0])} % ({gens[g][1]} people)"] for g in range(g0, g0 + top)]
    return _line_card(k, cid, chip, ell, f"The line with the most generations in a row whose mean adult rank stayed in {where}.",
                      f"{top} generation{'s' if top > 1 else ''} in a row in {where}.", rows)


def the_floor(k: Kin, R) -> dict | None:
    return _stay(k, R, lambda r: r < 0.2, "floor", "The floor", "the bottom fifth")


def the_ceiling(k: Kin, R) -> dict | None:
    return _stay(k, R, lambda r: r >= 0.8, "ceiling", "The ceiling", "the top fifth")


def _family_card(k: Kin, cid, chip, f, how, caption, numbers):
    members = np.flatnonzero(k.anc[:, f])
    return {"id": cid, "chip": chip, "kind": "family", "top": int(f), "pid": youngest_alive(k, members, f),
            "how": how, "caption": caption, "numbers": numbers, "n": int(len(members)), "members": members.tolist()}


def biggest_family(k: Kin) -> dict | None:
    if not k.n0:
        return None
    living = k.anc[k.alive].sum(axis=0)
    ever = k.anc.sum(axis=0) - 1
    f = int(np.lexsort((np.arange(k.n0), -ever, -living))[0])
    if living[f] == 0:
        return None
    return _family_card(k, "biggest", "The biggest family", f, "The founder with the most living descendants at the end, through sons and daughters.",
                        f"{living[f]} of the {int(k.alive.sum())} people alive in year {k.end} descend from this founder.",
                        [["Living descendants", str(int(living[f]))], ["Descendants ever", str(int(ever[f]))],
                         ["Share of the living", f"{living[f] / max(1, k.alive.sum()) * 100:.0f} %"]])


def extinct_line(k: Kin) -> dict | None:
    if not k.n0:
        return None
    living = k.anc[k.alive].sum(axis=0)
    ever = k.anc.sum(axis=0) - 1
    dead = np.flatnonzero(living == 0)
    if not len(dead):
        return None
    f = int(dead[np.lexsort((dead, -ever[dead]))[0]])
    if ever[f] == 0:
        return None
    last = np.nanmax(k.birth[k.anc[:, f]])
    return _family_card(k, "extinct", "The extinct line", f, "Among the founders with nobody left alive at the end, the one with the most descendants.",
                        f"{int(ever[f])} descendants, the last born in year {last:.0f}; nobody of them is alive in year {k.end}.",
                        [["Descendants ever", str(int(ever[f]))], ["Last birth", f"year {last:.0f}"], ["Alive at the end", "0"]])


def spread_gene(run: Run, k: Kin, gen_years: float = 30) -> dict | None:
    """The founder whose copy of a trait gene is carried exactly by most people at the end, with
    z = (c / N_end − p0) / sqrt(V), V = p0 (1 − p0) (1 − Π_t (1 − 1/N_t)) (neutral drift, APP.md 9.3)."""
    y = run.yearly
    genes = [g for g in "IDAWPCG" if f"g_{g}" in y]
    if not genes or not k.n0:
        return None
    first = {pid: int(rows[0]) for pid, rows in run.rows_by_id.items()}
    founders = [f for f in range(k.n0) if f in first]
    endm = y["year"] == k.end
    n_end = int(endm.sum())
    best = None
    for g in genes:
        col = y[f"g_{g}"]
        fv = {float(col[first[f]]): f for f in founders}
        vals, cnt = np.unique(col[endm], return_counts=True)
        for v, c in zip(vals.tolist(), cnt.tolist()):
            f = fv.get(float(v))
            if f is not None and (best is None or (c, -f) > (best[0], -best[2])):
                best = (int(c), g, f, float(v))
    if best is None:
        return None
    c, g, f, v = best
    years = np.unique(y["year"])
    pop = np.bincount(y["year"].astype(int) - int(years[0]))
    starts = np.arange(int(years[0]), k.end, gen_years).astype(int)
    N = pop[starts - int(years[0])]
    p0 = 1 / k.n0
    V = p0 * (1 - p0) * (1 - np.prod(1 - 1 / N[N > 0]))
    z = (c / n_end - p0) / np.sqrt(V) if V > 0 else float("nan")
    col = y[f"g_{g}"]
    carriers = np.unique(y["id"][col == v])
    from evolution import NAMES as GN
    trait = {"I": "intelligence", "D": "discipline", "A": "ambition", "W": "warmth", "P": "patience",
             "C": "contentment", "G": "engagement"}.get(g, GN.get(g, g))
    return {"id": "gene", "chip": "The spread gene", "kind": "gene", "top": int(f), "gene": g,
            "pid": youngest_alive(k, carriers, f),
            "how": "The founder whose exact copy of one trait gene is carried by the most people at the end, against neutral drift.",
            "caption": f"{c} of {n_end} people alive in year {k.end} carry this founder's exact copy of the {trait} gene ({g}), "
                       f"{z:.1f} drift standard deviations above one copy's expected share.",
            "numbers": [["Gene", f"{trait} ({g})"], ["Carriers at the end", f"{c} of {n_end}"],
                        ["Expected share under drift", f"{p0 * 100:.2f} % ± {np.sqrt(V) * 100:.2f}"],
                        ["z against drift", f"{z:.1f}"], ["Carriers ever", str(len(carriers))]],
            "n": int(len(carriers)), "members": carriers.astype(int).tolist()}


def longest_couple(run: Run, k: Kin) -> dict | None:
    y = run.yearly
    m = (y["sex"] == 0) & (y["partner"] >= 0)
    if not m.any():
        return None
    pairs = np.column_stack([y["id"][m], y["partner"][m]])
    u, cnt = np.unique(pairs, axis=0, return_counts=True)
    i = int(np.lexsort((u[:, 1], u[:, 0], -cnt))[0])
    w, h = int(u[i, 0]), int(u[i, 1])
    yrs = y["year"][m][(pairs[:, 0] == w) & (pairs[:, 1] == h)]
    return {"id": "couple", "chip": "The longest couple", "kind": "couple", "top": w, "pid": w,
            "how": "The woman and man who were each other's partner in the most yearly snapshots.",
            "caption": f"Together {int(cnt[i])} years, from year {int(yrs.min())} to {int(yrs.max())}.",
            "numbers": [["Years together", str(int(cnt[i]))], ["From", f"year {int(yrs.min())}"], ["To", f"year {int(yrs.max())}"]],
            "n": 2, "members": [w, h]}


def _person_card(k: Kin, cid, chip, how, found):
    if not found:
        return None
    pid, caption = found
    return {"id": cid, "chip": chip, "kind": "person", "top": int(pid), "pid": int(pid), "how": how,
            "caption": caption, "numbers": [], "n": 1, "members": [int(pid)]}


def casting(run, adult_ages=(35, 45), min_members: int = 3, gen_years: float = 30) -> list[dict]:
    """Every casting card of a run (APP.md 9.3), families first, then the notable people.
    A finder that finds nothing (or fails) is left out."""
    run = run if isinstance(run, Run) else Run(run)
    k = kin(run, adult_ages)
    R = line_ranks(k, min_members)
    makers = [lambda: the_fall(k, R), lambda: the_climb(k, R), lambda: the_floor(k, R), lambda: the_ceiling(k, R),
              lambda: biggest_family(k), lambda: spread_gene(run, k, gen_years), lambda: extinct_line(k),
              lambda: longest_couple(run, k),
              lambda: _person_card(k, "rise", "Rags to riches", "The largest rise of wealth rank from age 10 to ages 35–45.", rags_to_riches(run)),
              lambda: _richest(run, k),
              lambda: _person_card(k, "happiest", "The happiest life", "The highest lifetime mean happiness among the dead with 20 observed years.", happiest_life(run)),
              lambda: _person_card(k, "unhappiest", "The unhappiest life", "The lowest lifetime mean happiness among the dead with 20 observed years.", unhappiest_life(run)),
              lambda: _person_card(k, "longest", "The longest life", "The oldest age at death.", longest_life(run))]
    out = []
    for make in makers:
        try:
            c = make()
        except Exception as ex:  # one broken finder must not kill the casting
            print(f"[stories] a casting finder failed: {ex}")
            c = None
        if c:
            out.append(c)
    return out


def _richest(run: Run, k: Kin) -> dict | None:
    s = dynasty_scores(run)
    if not s:
        return None
    f = max(s, key=lambda key: s[key][0])                 # as richest_dynasty
    tot = s[f][0]
    n = int(k.anc[:, f].sum()) if f < k.n0 else 0
    return _family_card(k, "dynasty", "The richest dynasty", f,
                        "The founder whose descendants' mean adult money per person adds up to the most.",
                        f"{n} people descend from this founder; their mean adult money per person adds up to {tot:,.0f} coins.",
                        [["People in the family", str(n)], ["Sum of mean adult money per person", f"{tot:,.0f}"]])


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
