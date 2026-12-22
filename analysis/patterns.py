"""The pattern search's math (M21, docs/ANALYSIS.md "The pattern search"). Pure functions on arrays.

lives(yearly)   one row per whole life: {"id", "birth", <fact>...}
measure(lives)  a world: {n, D, r} with r the matrix of rank correlations inside each decade of birth
search(worlds)  the links confirmed in three worlds, with their label and what explains them
fifths(...)     the lines of a card: one fact's mean place for the five equal groups of another
"""
from __future__ import annotations

from itertools import combinations
from statistics import NormalDist

import numpy as np

# Facts, in the order that decides who joins whom when two rank people the same way. stage: 0 genes, 1 childhood, 2 adult life.
ADULT = {"wealth": "money_pc+K_pc", "comfort": "hh_comfort_year/n_hh", "hunger": "hunger_mean", "effort": "effort_mean", "skill": "skill",
         "wage": "wage_mean", "happiness": "H_mean", "household": "n_hh", "coupled": "partner"}
CHILD = {"home_wealth": "money_pc+K_pc", "home_hunger": "hunger_mean"}
GENES = {"I": "I", "D": "D", "A": "A", "P": "P", "G": "G", "W": "W", "C": "C", "desire": "g_d_child", "altruism": "g_altruism"}
FACTS = [*ADULT, "children", "edu", *CHILD, "siblings", "parents_edu", *GENES]
STAGE = {f: 0 if f in GENES else 1 if f in (*CHILD, "siblings", "parents_edu") else 2 for f in FACTS}
IDLE = ("W", "C")                    # no rule reads them but likeness in love: the check on luck
COLUMNS = ["year", "id", "age", "mother", "father", "partner", "money_pc", "K_pc", "hh_comfort_year", "n_hh", "hunger_mean", "effort_mean", "skill",
           "wage_mean", "H_mean", "n_children", "edu", *(c for c in GENES.values())]

# What each rule of the registry (app/notions.py) ties together: (fact read, fact changed, direction). 0 = no single direction.
# What is not a fact here (fatigue, care, the value of money, aspiration) is passed through.
ARROWS = {
    "spending": [("wealth", "comfort", 1), ("wealth", "hunger", -1), ("household", "comfort", -1), ("household", "hunger", 0), ("A", "comfort", 1),
                 ("A", "wealth", 0), ("P", "wealth", 0), ("desire", "wealth", 0), ("A", "hunger", 0), ("P", "hunger", 0), ("desire", "hunger", 0),
                 ("household", "wealth", -1), ("home_wealth", "home_hunger", -1), ("siblings", "home_hunger", 0), ("siblings", "home_wealth", -1)],
    "wage": [("skill", "wage", 1), ("effort", "wage", 1), ("edu", "wage", 1), ("wage", "wealth", 1), ("skill", "wealth", 1), ("effort", "wealth", 1),
             ("edu", "wealth", 1)],
    "security": [], "mobility": [], "hunger": [], "mortality": [], "food_price": [],        # nothing between two facts of one person
    "fatigue": [("effort", "happiness", -1), ("children", "happiness", -1), ("D", "happiness", 1)],
    "happiness": [("hunger", "happiness", -1), ("effort", "happiness", 1), ("children", "happiness", 1), ("wealth", "happiness", 1),
                  ("comfort", "happiness", 1), ("A", "happiness", -1), ("G", "happiness", 1), ("desire", "happiness", -1)],
    "comfort": [("A", "happiness", 0)],
    "love": [("wealth", "coupled", 0), ("wage", "coupled", 0), ("happiness", "coupled", 0), ("coupled", "household", 1),
             *((g, "coupled", 0) for g in "IDAPG")],
    "children": [("coupled", "children", 1), ("wealth", "children", 1), ("skill", "children", 0), ("desire", "children", 1), ("altruism", "children", 0),
                 ("children", "household", 1), *((g, "children", 0) for g in "IDAPG")],
    "gifts": [("altruism", "wealth", -1), ("children", "wealth", -1), ("home_wealth", "wealth", 1), ("siblings", "wealth", -1)],
    "effort": [("wealth", "effort", -1), ("skill", "effort", 1), ("children", "effort", 0), ("D", "effort", 1), ("G", "effort", 1), ("I", "effort", 0),
               ("P", "effort", 0), ("A", "effort", 0), ("desire", "effort", 0)],
    "skill": [("effort", "skill", 1), ("I", "skill", 1)],
    "school": [("I", "edu", 1), ("home_wealth", "edu", 1), ("siblings", "edu", 0)],
    "genes": [],                                                                            # a parent's genes are not facts of the child's list
}


# ---------------------------------------------------------------- one life, one point
def lives(y: dict, adult=(25, 60), child=(8, 18)) -> dict:
    """The facts of everyone born in the run to known parents and alive in every yearly row from child[0] to adult[1] - 1."""
    pid = np.asarray(y["id"]).astype(np.int64)
    size, age, year = int(pid.max()) + 1, np.asarray(y["age"], float), np.asarray(y["year"], float)
    col = {"money_pc+K_pc": np.asarray(y["money_pc"], float) + y["K_pc"], "hh_comfort_year/n_hh": np.asarray(y["hh_comfort_year"], float) / y["n_hh"],
           "partner": (np.asarray(y["partner"]) >= 0).astype(float)}

    def mean(name, m, n):
        v = col[name] if name in col else np.asarray(y[name], float)
        return np.bincount(pid[m], weights=v[m], minlength=size) / np.maximum(n, 1)

    grown, young = (age >= adult[0]) & (age < adult[1]), (age >= child[0]) & (age < child[1])
    n_grown, n_young = np.bincount(pid[grown], minlength=size), np.bincount(pid[young], minlength=size)
    last = np.full(size, -1)
    order = np.argsort(year, kind="stable")
    last[pid[order]] = order                                                  # each person's last yearly row
    seen = last >= 0

    def final(name):
        return np.where(seen, np.asarray(y[name], float)[last], np.nan)

    mother, father, birth = final("mother"), final("father"), np.floor(np.where(seen, (year - age)[last], np.nan))
    ok = seen & (mother >= 0) & (father >= 0) & (birth >= 0) & (n_grown >= adult[1] - adult[0]) & (n_young >= child[1] - child[0])
    ids = np.nonzero(ok)[0]
    ma, pa, edu, kids = mother[ids].astype(int), father[ids].astype(int), final("edu"), final("n_children")
    out = {"id": ids, "birth": birth[ids].astype(int)}
    for f in FACTS:
        out[f] = (mean(ADULT[f], grown, n_grown)[ids] if f in ADULT else mean(CHILD[f], young, n_young)[ids] if f in CHILD
                  else kids[ids] if f == "children" else edu[ids] if f == "edu" else kids[ma] if f == "siblings"
                  else (edu[ma] + edu[pa]) / 2 if f == "parents_edu" else final(GENES[f])[ids])
    return out


# ---------------------------------------------------------------- ranks inside a decade
def _rank(v) -> np.ndarray:
    """Ranks 1..n, ties at their mean."""
    _, inv, n = np.unique(v, return_inverse=True, return_counts=True)
    return (np.cumsum(n) - (n - 1) / 2)[np.asarray(inv).ravel()]


def places(v, decade) -> np.ndarray:
    """u: the rank among the same decade, minus its mean, over its size (between -1/2 and 1/2)."""
    v, decade, u = np.asarray(v, float), np.asarray(decade), np.empty(len(v))
    for d in np.unique(decade):
        m = decade == d
        k = _rank(v[m])
        u[m] = (k - k.mean()) / m.sum()
    return u


def measure(table: dict, decade: int = 10) -> dict:
    """A world: {n people, D decades, r[i, j] between FACTS, w = sqrt(n - D - 3)}. A fact that never varies has r = 0."""
    dec = np.asarray(table["birth"]) // decade
    n, D = dec.size, np.unique(dec).size
    U = np.array([places(table[f], dec) for f in FACTS]) if n else np.zeros((len(FACTS), 0))
    size = np.sqrt((U ** 2).sum(1))
    U = U / np.where(size > 0, size, 1)[:, None]
    return {"n": n, "D": D, "w": float(np.sqrt(max(n - D - 3, 0))), "r": np.clip(U @ U.T, -1, 1)}


# ---------------------------------------------------------------- luck
def kappa(a, w) -> float:
    """a[s, pair] = artanh r in world s, w[s]: how many times wider than for independent people the worlds spread. Never below 1."""
    a, w2 = np.asarray(a, float), np.asarray(w, float)[:, None] ** 2
    if len(a) < 2 or a.shape[1] == 0:
        return 1.0
    mean = (w2 * a).sum(0) / w2.sum()
    return max(1.0, float(np.sqrt((w2 * (a - mean) ** 2).sum() / (a.shape[1] * (len(a) - 1)))))


def chance(z) -> np.ndarray:
    """The two-sided chance of a normal number beyond |z|."""
    n = NormalDist()
    return np.array([2 * n.cdf(-abs(float(v))) for v in np.ravel(z)]).reshape(np.shape(z))


def discoveries(p, alpha: float = 0.05) -> np.ndarray:
    """Benjamini-Hochberg: the k smallest, k the largest with p_(k) <= alpha k / Q."""
    p = np.asarray(p, float)
    order, out = np.argsort(p, kind="stable"), np.zeros(p.size, bool)
    under = np.nonzero(p[order] <= alpha * np.arange(1, p.size + 1) / max(p.size, 1))[0]
    if under.size:
        out[order[:under[-1] + 1]] = True
    return out


# ---------------------------------------------------------------- what we wrote, what explains
def groups(r, same: float = 0.8) -> dict[str, str]:
    """{life fact: the fact it counts as}: a later one joins the first earlier one of its age with a mean |r| above `same`."""
    head: dict[str, str] = {}
    for j, f in enumerate(FACTS):
        if STAGE[f]:
            head[f] = next((h for h in FACTS[:j] if head.get(h) == h and STAGE[h] == STAGE[f] and abs(r[FACTS.index(h), j]) > same), f)
        else:
            head[f] = f
    return head


def signs(head: dict) -> dict[frozenset, set]:
    """{pair of heads: the directions of the arrows between them}. An arrow inside a group is dropped."""
    out: dict[frozenset, set] = {}
    for arrows in ARROWS.values():
        for a, b, s in arrows:
            if head[a] != head[b]:
                out.setdefault(frozenset((head[a], head[b])), set()).add(s)
    return out


def label(directions: set | None, r: float) -> str:
    """emerged | tug | against | written."""
    if not directions:
        return "emerged"
    if {1, -1} <= directions:
        return "tug"
    if len(directions) == 1 and 0 not in directions and np.sign(r) == -next(iter(directions)):
        return "against"
    return "written"


def partial(xy, xq, yq):
    """The correlation of x and y among people alike in q."""
    return (xy - xq * yq) / np.sqrt((1 - xq ** 2) * (1 - yq ** 2))


def explained(rs, x: str, y: str, facts) -> list[tuple[str, float]]:
    """[(q, E)], largest first: the share of the link that goes when q is held, mean over the worlds' matrices rs."""
    i, j, out = FACTS.index(x), FACTS.index(y), []
    for q in facts:
        if q in (x, y) or STAGE[q] > max(STAGE[x], STAGE[y]):
            continue
        k = FACTS.index(q)
        out.append((q, float(np.mean([1 - partial(r[i, j], r[i, k], r[j, k]) / r[i, j] for r in rs]))))
    return sorted(out, key=lambda t: -t[1])


# ---------------------------------------------------------------- the search
def search(worlds: list[dict], alpha=0.05, same=0.8, floor=0.1, explains=0.5) -> dict:
    """worlds = measure() of each seed, lowest seed first: the first is searched, the next two confirm, the others only sharpen kappa.
    -> {pairs Q, kept M, kappa, weakest, facts, merged: {fact: head}, links, idle: {"pairs", "beyond", "confirmed"}}, strongest link first.
    A link: {x, y, r: [one per world], mean, label, by: {q, share} | None}."""
    if len(worlds) < 3:
        raise ValueError("at least three worlds")
    rs, w = np.array([o["r"] for o in worlds]), np.array([o["w"] for o in worlds])
    head = groups(np.abs(rs[:3]).mean(0), same)
    facts = [f for f in FACTS if head[f] == f]
    pairs = [(a, b) for a, b in combinations(facts, 2) if STAGE[a] or STAGE[b]]
    i, j = (np.array([FACTS.index(p[k]) for p in pairs]) for k in (0, 1))
    idle = np.array([a in IDLE or b in IDLE for a, b in pairs])
    r = rs[:, i, j]
    a = np.arctanh(np.clip(r, -0.999999, 0.999999))
    k = kappa(a[:, ~idle], w)
    p = chance(a * w[:, None] / k)
    kept = np.zeros(len(pairs), bool)
    kept[~idle] = discoveries(p[0, ~idle], alpha)
    M = int(kept.sum())
    again = np.all((np.sign(r[1:3]) == np.sign(r[0])) & (p[1:3] < alpha / max(M, 1)), axis=0)
    mean, arrows = r[:3].mean(0), signs(head)
    links = []
    for c in np.nonzero(kept & again & (np.abs(mean) >= floor))[0]:
        x, y = pairs[c]
        best = explained(rs[:3], x, y, [f for f in facts if f not in IDLE])[:1]
        links.append({"x": x, "y": y, "r": [float(v) for v in r[:, c]], "mean": float(mean[c]), "label": label(arrows.get(frozenset((x, y))), mean[c]),
                      "by": {"q": best[0][0], "share": best[0][1]} if best and best[0][1] >= explains else None})
    level = p[0, kept].max() if M else 0.0                                    # an idle link as strong as the weakest one kept
    z = NormalDist().inv_cdf(1 - alpha / max(M, 1) / 2)
    return {"pairs": int((~idle).sum()), "kept": M, "kappa": k, "weakest": float(np.tanh(z * k / w[:3].min())) if w[:3].min() > 0 else 1.0,
            "facts": facts, "merged": {f: h for f, h in head.items() if f != h}, "links": sorted(links, key=lambda o: -abs(o["mean"])),
            "idle": {"pairs": int(idle.sum()), "beyond": float((p[:3, idle] < alpha).mean()) if idle.any() else 0.0,
                     "confirmed": int((idle & (p[0] <= level) & again).sum())}}


# ---------------------------------------------------------------- the lines of a card
def fifths(table: dict, x: str, y: str, q: str | None = None, decade: int = 10, parts: int = 5) -> list[float]:
    """y's mean place (0 to 100, 50 = the middle of their decade) in `parts` equal groups of x, lowest first.
    With q, both places first lose the part that follows q's: what is left has the partial correlation of `partial`."""
    dec = np.asarray(table["birth"]) // decade
    u, v = places(table[x], dec), places(table[y], dec)
    if q is not None:
        o = places(table[q], dec)
        u, v = (s - o * (o @ s) / (o @ o) for s in (u, v)) if o @ o > 0 else (u, v)
    group = np.minimum((_rank(u) - 0.5) * parts // u.size, parts - 1).astype(int)
    return [float(50 + 100 * v[group == g].mean()) if (group == g).any() else 50.0 for g in range(parts)]
