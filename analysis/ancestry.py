"""Ancestry: pedigree slots, hair-root bundles, founder shares and a gene's thread (M8).

The math is in docs/ANALYSIS.md, "The people: ancestry, roots and gene threads". Everything here
is a pure function of the parent arrays (and, for the thread, the genes):

    a = Ancestry(mother, father, n0, birth=..., genes=...)   # arrays indexed by person id
    a.slots(pid, 3)        pedigree slots (g, s): s in {0 = mother, 1 = father}^g read as a binary
                           number, first step = most significant bit (so the mother is on the left)
    a.bundles(pid, 3)      one bundle per slot of generation 4: B_b = {b} U ancestors(b), n_b = |B_b|
    a.founder_shares(pid)  a_f(i) = 1/2 a_f(mother) + 1/2 a_f(father), a_f(f') = [f' = f] for founders
    a.gene_thread(pid, k)  where i's copy of gene k came from, generation by generation

Founders are the ids below n0. In the stable start some founders are children of other founders
(born before year 0); their parents are recorded, but every rule here stops at a founder: a founder
has no parents in the story.
"""
from __future__ import annotations

import numpy as np

MOTHER, FATHER = 0, 1
SIDES = ("mother", "father")


def slot_x(g: int, s: int) -> float:
    """Where slot (g, s) stands in a balanced binary tree: -1 (left edge) .. 1 (right edge), the
    person in focus (g = 0) at 0. A slot's two parents split its interval in two, mother left."""
    return (2 * s + 1) / 2 ** g - 1


class Ancestry:
    """The parent arrays of a run (index = person id, -1 = unknown) and what follows from them."""

    def __init__(self, mother, father, n0: int, birth=None, genes=None, gene_names=None, observed=None):
        self.mother = np.asarray(mother, dtype=np.int64).copy()
        self.father = np.asarray(father, dtype=np.int64).copy()
        self.n0 = int(n0)
        self.mother[: self.n0] = -1                    # a founder has no parents in the story
        self.father[: self.n0] = -1
        self.N = len(self.mother)
        self.birth = None if birth is None else np.asarray(birth, dtype=float)
        self.genes = None if genes is None else np.asarray(genes, dtype=float)   # N x K, NaN = never observed
        self.gene_names = list(gene_names or [])
        self.observed = (np.ones(self.N, bool) if observed is None else np.asarray(observed, bool))
        self._anc: dict[int, frozenset] = {}

    # ---------------------------------------------------------------- basics
    def known(self, i) -> bool:
        return i is not None and 0 <= int(i) < self.N

    def parents(self, i: int) -> tuple[int, int]:
        """(mother, father) of i, -1 when unknown or when i is a founder."""
        if not self.known(i):
            return -1, -1
        return int(self.mother[i]), int(self.father[i])

    def is_founder(self, i: int) -> bool:
        return 0 <= int(i) < self.n0

    def ancestors(self, i: int) -> frozenset:
        """Every ancestor of i (i excluded), each once however many paths lead to them."""
        i = int(i)
        if i in self._anc:
            return self._anc[i]
        out, stack = set(), [p for p in self.parents(i) if p >= 0]
        while stack:
            p = stack.pop()
            if p in out:
                continue
            out.add(p)
            if p in self._anc:                            # reuse what is already known
                out |= self._anc[p]
                continue
            stack.extend(q for q in self.parents(p) if q >= 0 and q not in out)
        self._anc[i] = frozenset(out)
        return self._anc[i]

    # ---------------------------------------------------------------- slots and bundles
    def slot_people(self, pid: int, g: int) -> list[int]:
        """The 2^g slots of generation g, left to right (mother first): the id in each, -1 if empty."""
        row = [int(pid)]
        for _ in range(g):
            nxt = []
            for c in row:
                nxt.extend(self.parents(c) if c >= 0 else (-1, -1))
            row = nxt
        return row

    def slots(self, pid: int, depth: int) -> list[dict]:
        """The ancestors in the slots of generations 1..depth, each person once with every slot it
        fills: [{id, slots: [(g, s), ...]}], in the order of their first slot (generation, then left
        to right). A folded line (cousins marrying) puts one person in several slots."""
        out: dict[int, dict] = {}
        for g in range(1, depth + 1):
            for s, a in enumerate(self.slot_people(pid, g)):
                if a >= 0:
                    out.setdefault(a, {"id": a, "slots": []})["slots"].append((g, s))
        return list(out.values())

    def bundles(self, pid: int, depth: int) -> list[dict]:
        """One bundle per filled slot of generation depth + 1: B_b = {b} U ancestors(b), n = |B_b|.
        -> [{b, slot: (g, s), n}]. Bundles of a folded line overlap (see union_size)."""
        g = depth + 1
        return [{"b": b, "slot": (g, s), "n": 1 + len(self.ancestors(b))}
                for s, b in enumerate(self.slot_people(pid, g)) if b >= 0]

    def union_size(self, pid: int, depth: int) -> int:
        """|U_b B_b|: the people in all the bundles together, each counted once."""
        u = set()
        for bd in self.bundles(pid, depth):
            u.add(bd["b"])
            u |= self.ancestors(bd["b"])
        return len(u)

    # ---------------------------------------------------------------- founder shares
    def founder_shares(self, pid: int) -> dict:
        """a_f(pid) for every founder f with a share > 0 (ANALYSIS.md): each parent passes on half.
        Computed by pushing weights up the ancestry in topological order (children before parents).
        -> {n, shares: {f: a_f}, top: [(f, a_f)] x 5 (largest first, ties by id), lost}; lost is the
        weight that reached an unknown parent (0 when every non-founder's parents are known)."""
        pid = int(pid)
        anc = self.ancestors(pid) | {pid}
        order = self._topological(anc)
        w = {pid: 1.0}
        shares: dict[int, float] = {}
        lost = 0.0
        for i in order:
            wi = w.pop(i, 0.0)
            if wi == 0.0:
                continue
            if self.is_founder(i):
                shares[i] = shares.get(i, 0.0) + wi
                continue
            for p in self.parents(i):
                if p >= 0:
                    w[p] = w.get(p, 0.0) + wi / 2
                else:
                    lost += wi / 2
        top = sorted(shares.items(), key=lambda kv: (-kv[1], kv[0]))[:5]
        return {"n": len(shares), "shares": shares, "top": top, "lost": lost}

    def _topological(self, nodes: set) -> list[int]:
        """nodes ordered so that every child comes before its parents (Kahn on the child counts)."""
        kids = {i: 0 for i in nodes}
        for i in nodes:
            for p in self.parents(i):
                if p in kids:
                    kids[p] += 1
        ready = sorted((i for i, k in kids.items() if k == 0), reverse=True)
        out = []
        while ready:
            i = ready.pop()
            out.append(i)
            for p in self.parents(i):
                if p in kids:
                    kids[p] -= 1
                    if kids[p] == 0:
                        ready.append(p)
        return out

    # ---------------------------------------------------------------- a gene's thread
    def gene_index(self, k) -> int:
        if isinstance(k, (int, np.integer)):
            return int(k)
        name = str(k)
        name = name[2:] if name.startswith("g_") else name
        if name not in self.gene_names:
            raise KeyError(k)
        return self.gene_names.index(name)

    def gene_source(self, i: int, k: int) -> tuple[int, bool] | None:
        """Where i's copy of gene k came from: (side, knot). side 0 = mother, 1 = father.
        Exact equality with a parent's value = an unmutated copy (the mother when both carry the
        same value: it is the same copy); otherwise a mutation (a knot) from the nearer parent.
        A parent never observed has no value: if the other parent's value is not i's, the copy is
        said to come from the unobserved one. None for a founder or a person never observed."""
        if self.is_founder(i) or self.genes is None or not self.observed[i]:
            return None
        m, f = self.parents(i)
        if m < 0 and f < 0:
            return None
        v = self.genes[i, k]
        vm = self.genes[m, k] if m >= 0 and self.observed[m] else np.nan
        vf = self.genes[f, k] if f >= 0 and self.observed[f] else np.nan
        if v == vm:
            return MOTHER, False
        if v == vf:
            return FATHER, False
        if np.isnan(vm) and np.isnan(vf):
            return (MOTHER if m >= 0 else FATHER), False
        if np.isnan(vm):
            return (MOTHER, False) if m >= 0 else (FATHER, True)
        if np.isnan(vf):
            return (FATHER, False) if f >= 0 else (MOTHER, True)
        return (MOTHER if abs(v - vm) <= abs(v - vf) else FATHER), True

    def gene_thread(self, pid: int, k) -> dict:
        """Follow gene k's copy from pid up to where it entered the story.
        -> {gene, value, steps: [{id, g, s, from, knot}], end: 'founder' | 'unobserved' | 'unknown'}
        Each step is the ancestor the copy came from (g generations up, slot s), reached through
        `from` (mother | father) of the step below; knot = it mutated on the way down to that child."""
        k = self.gene_index(k)
        pid = int(pid)
        steps, cur, g, s = [], pid, 0, 0
        end = "founder" if self.is_founder(pid) else "unknown"
        while True:
            src = self.gene_source(cur, k)
            if src is None:
                if self.is_founder(cur):
                    end = "founder"
                elif not self.observed[cur]:
                    end = "unobserved"
                break
            side, knot = src
            cur = self.parents(cur)[side]
            g, s = g + 1, 2 * s + side
            steps.append({"id": cur, "g": g, "s": s, "from": SIDES[side], "knot": bool(knot)})
        value = float(self.genes[pid, k]) if self.genes is not None and self.observed[pid] else None
        return {"gene": self.gene_names[k] if self.gene_names else k, "value": value, "steps": steps, "end": end}

    def exact_share(self, k=None) -> dict:
        """Over every person born in the run with both parents observed: the share of gene copies
        equal to the mother's, to the father's (not the mother's) and to neither. k = one gene or all."""
        ks = range(self.genes.shape[1]) if k is None else [self.gene_index(k)]
        ids = np.arange(self.n0, self.N)
        m, f = self.mother[ids], self.father[ids]
        ok = (m >= 0) & (f >= 0)
        ids, m, f = ids[ok], m[ok], f[ok]
        ok = self.observed[ids] & self.observed[m] & self.observed[f]
        ids, m, f = ids[ok], m[ok], f[ok]
        G = self.genes[:, list(ks)]
        em = G[ids] == G[m]
        ef = (G[ids] == G[f]) & ~em
        n = em.size
        return {"copies": int(n), "mother": float(em.sum() / n) if n else float("nan"),
                "father": float(ef.sum() / n) if n else float("nan"),
                "neither": float(1 - (em.sum() + ef.sum()) / n) if n else float("nan"),
                "both_equal": float((G[m] == G[f]).sum() / n) if n else float("nan")}


# ---------------------------------------------------------------------------- from a run
def from_run(run, gene_cols=None) -> Ancestry:
    """An Ancestry from a load.Run: parents and births from yearly rows and birth events, genes
    from each person's first yearly row (genes never change). Persons never seen in a snapshot (a
    baby dead within its first year) have parents and a birth but no genes (observed = False)."""
    parents, births = run.parents, run.birth_year
    n0 = int(run.meta.get("n0") or 0)
    N = max([n0, *(i + 1 for i in parents), *(i + 1 for i in births), *(int(p) + 1 for p in run.death_of)])
    mother, father = np.full(N, -1, np.int64), np.full(N, -1, np.int64)
    for c, (m, f) in parents.items():
        mother[c], father[c] = m, f
    birth = np.full(N, np.nan)
    for c, b in births.items():
        birth[c] = b
    for c, (yr, age, _) in run.death_of.items():          # a founder dead before the first snapshot
        if np.isnan(birth[c]):
            birth[c] = yr - age
    y = run.yearly
    cols = gene_cols or [c for c in y if c.startswith("g_")]
    observed = np.zeros(N, bool)
    genes = np.full((N, len(cols)), np.nan)
    if len(y.get("id", [])):
        ids, first = np.unique(y["id"], return_index=True)
        observed[ids] = True
        for j, c in enumerate(cols):
            genes[ids, j] = y[c][first]
    return Ancestry(mother, father, n0, birth=birth, genes=genes,
                    gene_names=[c[2:] for c in cols], observed=observed)


def lineage(a: Ancestry) -> np.ndarray:
    """The founder line of everyone (analysis/replay.py): the father's line, else the mother's;
    a founder is their own line. Used for the colour of a root (a marriage = another colour joining)."""
    lin = np.arange(a.N)
    for p in range(a.n0, a.N):
        f, m = a.father[p], a.mother[p]
        lin[p] = lin[f] if 0 <= f < p else (lin[m] if 0 <= m < p else p)
    return lin
