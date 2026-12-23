"""The Dynasty Race: records real worlds and packs races from them (rules and maths: play/DRAFT.md).

  python -m play.draft_data record --seeds 101 102 --out DIR      real runs of the real engine, 2-3 min each
  python -m play.draft_data pack   --runs DIR                     writes play/static/draft/data/races.json
  python -m play.draft_data table  --runs DIR                     who wins how often (DRAFT.md, "Is it fair?")

The game itself runs no Python: everything it shows was recorded or computed here.
"""
from __future__ import annotations

import argparse
import itertools
import json
import time
from pathlib import Path

import numpy as np

from keeper import engine

N0, YEARS = 400, 130
CROP, TEAM = 8, 3
POINTS = np.array([10, 6, 4, 2, 1, 0, 0, 0])     # points of the 1st, 2nd... of the crop (DRAFT.md, "Points")
DOUBLE = 2                                       # each side doubles one runner, at 18 or at 30
STOPS = (0, 18, 30)
GOALS = {"gold": 40, "joy": 60, "line": 75, "climb": 40}      # goal -> the age at which it is decided
FIRST_YEAR = 3                                   # the founders' first years are left out
RIDGE = 5.0
OUT = Path(__file__).resolve().parent / "static" / "draft" / "data" / "races.json"

TRAIT_COLS = ("I", "D", "A", "P", "G")
FEATURES = (            # what the statistician reads: the same things as the cards. (key, plain words)
    ("bread", "price of bread at birth"), ("girl", "a girl"),
    ("I", "clever"), ("D", "disciplined"), ("A", "ambitious"), ("P", "patient"), ("G", "loves work"), ("kids_gene", "wants children"),
    ("w0", "wealth of the home at birth"), ("sibs0", "older brothers and sisters"), ("par_edu", "parents' diplomas"),
    ("w", "wealth now"), ("pct", "place among the villagers now"), ("wage", "wage"), ("skill", "skill"), ("effort", "effort at work"),
    ("edu", "diploma"), ("school", "at school now"), ("partner", "in a couple"), ("kids", "children"), ("home_n", "people at home"),
    ("H", "happiness this year"), ("m", "what the race has counted so far"), ("par_alive", "parents alive"), ("par_w", "wealth of the parents' home"),
)
KEYS = [k for k, _ in FEATURES]
CARD = KEYS.index("w")                           # the first features are the birth card, the others change with age


# ---------------------------------------------------------------- the real runs
def record(seeds, out: Path, n0: int = N0, years: int = YEARS):
    for seed in seeds:
        t0 = time.time()
        cfg = engine.config(n0)
        w = engine.world(cfg, seed)
        w.run(years)
        w.log.write(out / f"w{seed}", cfg, w.meta(time.time() - t0))
        print(f"world {seed}: {time.time() - t0:.0f} s, {w.st.alive_ids().size} people at the end", flush=True)


# ---------------------------------------------------------------- one world, by person and age
class Lives:
    """Every person born in one recorded world: arrays [person, k], k = the year they turn k (snapshot of year birth + k)."""

    def __init__(self, folder: Path):
        import pandas as pd
        from analysis.names import Names
        meta = json.loads((folder / "meta.json").read_text())
        self.seed = meta["seed"]
        y = pd.read_parquet(folder / "yearly.parquet")
        ev = pd.read_parquet(folder / "events.parquet")
        daily = pd.read_parquet(folder / "daily.parquet", columns=["day", "p_food"])
        self.bread = daily.p_food.to_numpy()[::365]
        n = int(max(y.id.max(), ev.person.max())) + 1
        self.n, K = n, max(GOALS.values()) + 1
        born = ev[ev.type == "birth"]
        self.day = np.full(n, -10**9)
        self.day[born.person] = born.day
        self.by = np.where(self.day >= 0, self.day // 365, -10**6)        # year of birth
        self.mother, self.father, self.sex = np.full(n, -1), np.full(n, -1), np.zeros(n, int)
        for col in ("mother", "father", "sex"):
            getattr(self, col)[y.id] = y[col]
        self.mother[born.person], self.father[born.person] = born.other, born.value.astype(int)
        names = Names(self.seed, self.sex, self.mother, self.father, meta["n0"])
        self.first, self.surname = names.first, names.surname
        self.death = np.full(n, 10**9)
        self.cause = {}
        for e in ev[ev.type == "death"].itertuples():
            self.death[e.person], self.cause[e.person] = e.day, e.info

        wealth = (y.money_pc + y.K_pc).to_numpy()                         # money and goods per person at home
        order = np.zeros(len(y))
        for _, idx in y.groupby("year").indices.items():                  # how many of 100 villagers are poorer
            w = wealth[idx]
            order[idx] = 100.0 * (np.searchsorted(np.sort(w), w, "left") + np.searchsorted(np.sort(w), w, "right")) / 2 / len(w)
        ny = int(y.year.max()) + 1
        by_year = np.full((n, ny), np.nan)
        by_year[y.id, y.year] = wealth
        ids, year = y.id.to_numpy(), y.year.to_numpy()
        k = year - self.by[ids]
        keep = (self.by[ids] >= 0) & (k < K)
        a, b = ids[keep], k[keep]

        def table(v):
            out = np.full((n, K), np.nan)
            out[a, b] = np.asarray(v, float)[keep]
            return out
        self.w, self.pct, self.H = table(wealth), table(order), table(y.H_mean)
        self.alive = ~np.isnan(self.w)
        self.x = {"wage": table(y.wage_mean), "skill": table(y.skill), "effort": table(y.effort_mean), "edu": table(y.edu),
                  "school": table(y.school > 0), "partner": table(y.partner >= 0), "home_n": table(y.n_hh)}
        self.traits = np.full((n, len(TRAIT_COLS) + 1), np.nan)
        self.traits[y.id] = np.column_stack([y[list(TRAIT_COLS)].to_numpy(), 1 / (1 + np.exp(-y.g_d_child.to_numpy()))])
        edu = np.zeros(n)
        np.maximum.at(edu, y.id.to_numpy(), y.edu.to_numpy())
        kids = born.person.to_numpy()
        self.kids_of = {}
        for c in kids:
            for q in (self.mother[c], self.father[c]):
                self.kids_of.setdefault(int(q), []).append(int(c))
        self.ev = ev
        # parents, year by year
        self.par_alive, self.par_w = np.zeros((n, K)), np.zeros((n, K))
        self.kids, self.grand = np.zeros((n, K)), np.zeros((n, K))
        self.sibs0, self.par_edu = np.zeros(n), np.zeros(n)
        for i in np.flatnonzero(self.by >= 0):
            years = self.by[i] + np.arange(K)
            ok = years < ny
            for q in (self.mother[i], self.father[i]):
                v = by_year[q, np.minimum(years, ny - 1)] * np.where(ok, 1, np.nan)
                self.par_alive[i] += ~np.isnan(v)
                self.par_w[i] = np.fmax(self.par_w[i], np.nan_to_num(v))
            self.sibs0[i] = sum(self.day[c] < self.day[i] and self.death[c] > self.day[i] for c in self.kids_of.get(int(self.mother[i]), []))
            self.par_edu[i] = edu[self.mother[i]] + edu[self.father[i]]
            for c in self.kids_of.get(int(i), []):
                self.kids[i, max(0, self.by[c] - self.by[i]):] += 1
                for g in self.kids_of.get(c, []):
                    if self.by[g] - self.by[i] < K:
                        self.grand[i, self.by[g] - self.by[i]:] += 1
        self.last = ny

    def measure(self, goal):
        """What the race counts, by age; after a death it stops where it was (nan where unknown)."""
        if goal == "gold":
            return self.w
        if goal == "climb":
            return self.pct - self.pct[:, :1]
        if goal == "joy":
            return np.cumsum(np.nan_to_num(self.H), axis=1)
        return self.grand + self.kids / 10.0

    def final(self, goal):
        """The result of everyone, higher = better; who died before 40 in a race to 40 comes last."""
        m = self.measure(goal)[:, GOALS[goal]]
        return np.where(np.isnan(m), -1e6 + np.minimum(self.death - self.day, 10**5) / 1e5, m) if goal in ("gold", "climb") else m

    def eligible(self, goal):
        """Born late enough to be past the founding, early enough to be seen to the end, alive at the first snapshot."""
        return np.flatnonzero((self.by >= FIRST_YEAR) & (self.by + GOALS[goal] < self.last) & self.alive[:, 0])

    def features(self, ids, k, goal):
        """The cards of these people at age k, as numbers (rows of FEATURES)."""
        g = lambda a: np.nan_to_num(a[ids, k])
        own = [self.bread[self.by[ids]], self.sex[ids] == 0, *self.traits[ids].T, np.log1p(self.w[ids, 0]), self.sibs0[ids], self.par_edu[ids]]
        now = [np.log1p(g(self.w)), g(self.pct), g(self.x["wage"]), g(self.x["skill"]), g(self.x["effort"]), g(self.x["edu"]), g(self.x["school"]),
               g(self.x["partner"]), self.kids[ids, k], g(self.x["home_n"]), g(self.H), 0 * g(self.w) if goal == "gold" else g(self.measure(goal)), self.par_alive[ids, k], np.log1p(self.par_w[ids, k])]
        X = np.column_stack([np.asarray(c, float) for c in own + now])
        if k == 0:
            X[:, CARD:] = 0.0                                             # at birth there is only the birth card
        return X


def places(v):
    """0-100: how many of 100 lives did worse (ties share)."""
    s = np.sort(v)
    return 50.0 * (np.searchsorted(s, v, "left") + np.searchsorted(s, v, "right")) / len(v)


# ---------------------------------------------------------------- the statistician
class Statistician:
    """A linear regression of the final place (0-100) on the card, one per age; fitted on every world except one."""

    def __init__(self, worlds, goal, k, ids=None):
        X, y = [], []
        for w in worlds:
            e = w.eligible(goal)
            t = places(w.final(goal)[e])
            live = w.alive[e, k]
            X.append(w.features(e[live], k, goal)); y.append(t[live])
        X, y = np.vstack(X), np.concatenate(y)
        self.mu, sd = X.mean(0), X.std(0)
        self.sd = np.where(sd > 1e-9, sd, np.inf)                         # a column that never moves says nothing
        Z = (X - self.mu) / self.sd
        self.y0 = y.mean()
        self.b = np.linalg.solve(Z.T @ Z + RIDGE * np.eye(Z.shape[1]), Z.T @ (y - self.y0))
        self.res = y - self.predict(X)
        self.finals = np.sort(np.concatenate([w.final(goal)[w.eligible(goal)] for w in worlds]))

    def terms(self, X):
        return (X - self.mu) / self.sd * self.b

    def predict(self, X):
        return self.y0 + self.terms(X).sum(1)

    def of(self, world, goal, ids, k):
        """(prediction, is it already settled) of these people at age k: a finished life is known."""
        p = self.predict(world.features(ids, k, goal))
        gone = ~world.alive[ids, k]
        known = 100.0 * np.searchsorted(self.finals, world.final(goal)[ids]) / len(self.finals)
        return np.where(gone, known, p), gone

    def expected(self, pred, gone, rng, draws=4000):
        """Expected points of each runner: draw the errors the regression really makes, rank, average."""
        s = pred + np.where(gone, 0, 1) * rng.choice(self.res, (draws, len(pred))) + rng.random((draws, len(pred))) * 1e-6
        rank = np.argsort(np.argsort(-s, axis=1), axis=1)
        return POINTS[rank].mean(0)


def r2(worlds, stats, goal, k):
    """Out of sample: each world is predicted by the regression fitted on the others."""
    num = den = 0.0
    for w in worlds:
        e = w.eligible(goal)
        t = places(w.final(goal)[e])
        live = w.alive[e, k]
        p = stats[w.seed, goal, k].predict(w.features(e[live], k, goal))
        num += ((t[live] - p) ** 2).sum(); den += ((t[live] - t[live].mean()) ** 2).sum()
    return 1 - num / den


# ---------------------------------------------------------------- crops
def order_of(world, goal, ids):
    """The arrival order (indices into ids), best first. Equal grandchildren and children: who had the last one first."""
    f, reach = result(world, goal, ids)
    lived = np.minimum(world.death[ids] - world.day[ids], 10**7)
    return np.lexsort((ids, -lived, reach, -f))


def result(world, goal, ids):
    """What the ranks compare: the final count, then (grandchildren only) the age at which it was reached."""
    f = world.final(goal)[ids]
    m = world.measure(goal)[ids]
    reach = np.array([np.argmax(np.nan_to_num(m[i], nan=-1e9) >= f[i] - 1e-9) if goal == "line" else 0 for i in range(len(ids))])
    return np.round(f, 6), reach


def shared_places(world, goal, ids):
    """The place of each runner, 0 = first. The same result means the same place and the same points (1, 2, 2, 4...):
    a couple born the same year has one purse, or the same children."""
    f, reach = result(world, goal, ids)
    return np.array([int(((f > f[i]) | ((f == f[i]) & (reach < reach[i]))).sum()) for i in range(len(ids))])


def crops(world, goal, step=1):
    """Every group of 8 children born one after the other."""
    e = world.eligible(goal)
    e = e[np.argsort(world.day[e], kind="stable")]
    return [e[i:i + CROP] for i in range(0, len(e) - CROP + 1, step)]


def leaders(world, goal, ids):
    """Who leads, year by year, from 19 to the end: a leader stays until someone does strictly better."""
    m = np.nan_to_num(world.measure(goal)[ids, :GOALS[goal] + 1], nan=-1e9)
    if goal in ("gold", "climb"):
        m[~world.alive[ids, :GOALS[goal] + 1]] = -1e9
    lead, out = int(np.argmax(m[:, 18])), []
    for k in range(19, GOALS[goal] + 1):
        if m[:, k].max() > m[lead, k] + 1e-9:
            lead = int(np.argmax(m[:, k]))
        out.append(lead)
    return out


def excitement(world, goal, ids):
    lead = leaders(world, goal, ids)
    return sum(a != b for a, b in zip(lead, lead[1:])), len(set(lead)), int((world.death[ids] < world.day[ids] + GOALS[goal] * 365).sum())


# ---------------------------------------------------------------- playing a round without a page (the fairness table)
ORDER = "ABBAAB"                                 # who picks when: a snake, so that the first pick is paid back


def card_of(world, stats, goal, ids, rng):
    """pred[stop][runner], expected points[stop][runner], points really won[runner] (cards() adds the home and who is alive)."""
    pred, exp = [], []
    for k in STOPS:
        s = stats[world.seed, goal, k]
        p, gone = s.of(world, goal, ids, k)
        pred.append(p); exp.append(s.expected(p, gone, rng))
    won = POINTS[shared_places(world, goal, ids)].astype(float)
    return np.array(pred), np.array(exp), won


def best_swap(team, free, e):
    """(gain, who leaves, who comes) of the best exchange with a runner nobody has."""
    out, inn = min(team, key=lambda i: e[i]), max(free, key=lambda i: e[i])
    return e[inn] - e[out], out, inn


def statistician_move(team, free, dbl, e, age, alive=None):
    """The rival's rule, the same in draft.js: at 18 it swaps if that gains more than SWAP_18 points on average,
    otherwise it doubles; at 30 it doubles if it still can, or swaps. Nobody takes in or doubles the dead."""
    lives = lambda i: alive is None or alive[i]
    free, can = [i for i in free if lives(i)], [i for i in team if lives(i)]
    gain, out, inn = best_swap([i for i in team if i != dbl], free, e) if free else (0.0, None, None)
    if dbl is None and can and not (age == 18 and gain > SWAP_18):
        return "double", max(can, key=lambda i: e[i]), None
    return ("swap", out, inn) if gain >= SWAP_MIN else ("pass", None, None)


SWAP_18 = 1.0
SWAP_MIN = 0.05                                  # less than this would be printed "0.0 points": not worth a move


def play(first, picks, moves, card, rng):
    """One round. picks[side](available, card) -> runner; moves[side](team, free, dbl, card, stop) -> move. Points of A and B."""
    won = card[2]
    team = {"A": [], "B": []}
    for turn in ORDER:
        side = turn if first == "A" else "AB"["BA".index(turn)]
        free = [i for i in range(CROP) if i not in team["A"] + team["B"]]
        team[side].append(int(picks[side](free, card)))
    dbl, times = {"A": None, "B": None}, {"A": 1, "B": 1}
    for s, age in ((1, 18), (2, 30)):
        for side in "AB":                        # the player moves first
            free = [i for i in range(CROP) if i not in team["A"] + team["B"]]
            what, a, b = moves[side](team[side], free, dbl[side], card, s, age)
            if what == "double":
                dbl[side], times[side] = a, DOUBLE
            elif what == "swap":
                team[side][team[side].index(a)] = b
    return [sum(won[i] * (times[s] if i == dbl[s] else 1) for i in team[s]) for s in "AB"]


# ---------------------------------------------------------------- who wins how often
def policies(rng):
    """The players compared: how they pick, how they move. 'random' and 'richest' double their first pick at 18."""
    stat_pick = lambda free, c: max(free, key=lambda i: c[0][0][i])
    stat_move = lambda team, free, dbl, c, s, age: statistician_move(team, free, dbl, c[1][s], age, c[4][s])
    first_dbl = lambda team, free, dbl, c, s, age: next((("double", i, None) for i in team if c[4][s][i]), ("pass", None, None)) if dbl is None else ("pass", None, None)
    keep = lambda *a: ("pass", None, None)
    return {
        "statistician": (stat_pick, stat_move),
        "random": (lambda free, c: rng.choice(free), first_dbl),
        "richest": (lambda free, c: max(free, key=lambda i: c[3][i]), first_dbl),
        "poorest": (lambda free, c: min(free, key=lambda i: c[3][i]), first_dbl),
        "random picks, statistician's moves": (lambda free, c: rng.choice(free), stat_move),
        "statistician's picks, no moves": (stat_pick, keep),
        "perfect foresight": (lambda free, c: max(free, key=lambda i: c[2][i]), lambda team, free, dbl, c, s, age: statistician_move(team, free, dbl, c[2], age, c[4][s])),
    }


def contest(rounds, name, rng, times=4):
    """name against the statistician: (share won, share drawn, mean points, mean points of the statistician)."""
    P = policies(rng)
    out = []
    for card in rounds:
        for t in range(times if "random" in name else 2):
            a, b = play("AB"[t % 2], {"A": P[name][0], "B": P["statistician"][0]}, {"A": P[name][1], "B": P["statistician"][1]}, card, rng)
            out.append((a > b, a == b, a, b))
    return np.mean(np.array(out, float), 0)


def team_place(won, team):
    """How many of the 100 other possible teams this one beats (ties half)."""
    pts = [won[list(t)].sum() for t in itertools.combinations(range(CROP), TEAM)]
    mine = won[list(team)].sum()
    return 100 * (np.sum(np.array(pts) < mine) + 0.5 * (np.sum(np.array(pts) == mine) - 1)) / (len(pts) - 1)


def load(runs: Path):
    return [Lives(p.parent) for p in sorted(runs.glob("w*/meta.json"))]


def fit(worlds, ages=STOPS):
    """stats[world, goal, age]: fitted on every world but this one."""
    return {(w.seed, g, k): Statistician([v for v in worlds if v is not w], g, k)
            for w in worlds for g in GOALS for k in ages if k < GOALS[g]}


def cards(world, stats, goal, groups, rng):
    return [(*card_of(world, stats, goal, ids, rng), world.w[ids, 0], world.alive[ids][:, STOPS].T) for ids in groups]


def choose(worlds, rng, per_goal):
    """The packed rounds: among all separate crops, those whose leader changes most (the top quarter), then drawn at random."""
    out = []
    for g in GOALS:
        pool = [(w, ids, *excitement(w, g, ids)) for w in worlds for ids in crops(w, g, CROP)]
        ok = [c for c in pool if c[3] >= 2 and c[4] <= (3 if g in ("gold", "climb") else 6)]
        cut = np.quantile([c[2] for c in ok], 0.75)
        best = [c for c in ok if c[2] >= max(cut, 2)]
        out += [(g, *best[i]) for i in rng.permutation(len(best))[:per_goal]]
    return out


def table(worlds):
    rng = np.random.default_rng(1)
    stats = fit(worlds)
    packed = choose(worlds, np.random.default_rng(7), PER_GOAL)
    for g in GOALS:
        every = [c for w in worlds for c in cards(w, stats, g, crops(w, g, CROP), rng)]
        kept = [c for gg, w, ids, *_ in packed if gg == g for c in cards(w, stats, g, [ids], rng)]
        print(f"\n{g}: {len(every)} crops, none seen by the regression that plays them; {len(kept)} packed. R2 at 0, 18, 30: "
              + ", ".join(f"{r2(worlds, stats, g, k):.2f}" for k in STOPS))
        for name in policies(rng):
            a, b = contest(every, name, rng), contest(kept, name, rng)
            print(f"  {name:36s} wins {a[0]:4.0%} draws {a[1]:3.0%}  points {a[2]:5.1f} v {a[3]:5.1f}   | packed: wins {b[0]:4.0%} points {b[2]:5.1f} v {b[3]:5.1f}")
        for label, group in (("all", every), ("packed", kept)):
            pick = {"statistician": lambda c: np.argsort(-c[0][0])[:3], "richest": lambda c: np.argsort(-c[3])[:3], "poorest": lambda c: np.argsort(c[3])[:3]}
            print(f"  top-3 team, share of the other 55 teams beaten ({label}): " + ", ".join(f"{n} {np.mean([team_place(c[2], f(c)) for c in group]):.0f}" for n, f in pick.items()))


PER_GOAL = 15


# ---------------------------------------------------------------- packing
SCALE = {"gold": 1, "joy": 100, "line": 10, "climb": 10}      # the race measure is stored as whole numbers
CURVE = {"gold": range(0, 40, 2), "climb": range(0, 40, 2), "joy": range(0, 60, 3), "line": range(0, 75, 3)}


def story(w, i, end, crop=()):
    """What happened to i, in order: [age, what, detail]; a wedding with another runner also gives his place in the crop. Ages count as the snapshots do (event of year k: between k-1 and k)."""
    at = lambda day: round(max(0.0, (day - w.by[i] * 365) / 365 - 1), 2)
    out = []
    mine = w.ev[(w.ev.person == i) | ((w.ev.type == "pair") & (w.ev.other == i))]
    for e in mine.itertuples():
        if e.type == "pair":
            q = int(e.other if e.person == i else e.person)
            out.append([at(e.day), "wed", w.first(q), *np.flatnonzero(np.asarray(crop) == q).tolist()])
            if w.death[q] < w.death[i]:
                out.append([at(w.death[q]), "widow", w.first(q)])
        elif e.type == "school_done":
            out.append([at(e.day), "pass", int(e.value)])
        elif e.type in ("school_fail", "school_dropout"):
            out.append([at(e.day), {"school_fail": "fail", "school_dropout": "drop"}[e.type], int(e.value)])
        elif e.type == "inherit" and e.value >= 5:
            out.append([at(e.day), "inherit", int(round(e.value))])
        elif e.type == "death":
            out.append([at(e.day), "die", [int(e.value), e.info]])
    for q, who in ((w.mother[i], "mother"), (w.father[i], "father")):
        if w.death[q] < w.death[i]:
            out.append([at(w.death[q]), "orphan", who])
    for c in w.kids_of.get(int(i), []):
        out.append([at(w.day[c]), "child", w.first(c)])
        out += [[at(w.day[g]), "grand", w.first(g)] for g in w.kids_of.get(c, [])]
    return sorted((e for e in out if e[0] <= end), key=lambda e: e[0])


def runner(w, goal, i, names, crop):
    end = GOALS[goal]
    m, alive = w.measure(goal)[i, :end + 1], w.alive[i, :end + 1]
    stop = end + 1 if goal in ("joy", "line") or alive.all() else int(np.argmin(alive))
    g = lambda a, k: float(np.nan_to_num(a[i, k]))
    card = lambda k: {"pct": round(g(w.pct, k)), "w": round(g(w.w, k)), "H": round(g(w.H, k), 2), "alive": bool(w.alive[i, k]),
                      "edu": int(g(w.x["edu"], k)), "school": int(g(w.x["school"], k)), "par": int(w.par_alive[i, k]), "kids": int(w.kids[i, k]),
                      "wage": round(g(w.x["wage"], k), 1), "skill": round(100 * g(w.x["skill"], k)), "effort": round(100 * g(w.x["effort"], k)),
                      "couple": int(g(w.x["partner"], k))}
    return {"id": int(i), "n": names[i], "s": w.surname(i), "girl": bool(w.sex[i] == 0), "year": int(w.by[i]),
            "traits": [round(100 * float(t)) for t in w.traits[i]], "sibs": int(w.sibs0[i]), "paredu": int(w.par_edu[i]),
            "mo": w.first(w.mother[i]), "fa": w.first(w.father[i]), "cards": [card(k) for k in STOPS],
            "m": [int(round(v * SCALE[goal])) for v in m[:stop]], "home": "".join(str(min(4, int(v // 20))) for v in w.pct[i, :end + 1] if v == v),
            "ev": story(w, i, end, crop)}


def turning(w, goal, ids):
    """The age at which the winner took the lead for good (None: led from 18 on)."""
    lead = leaders(w, goal, ids)
    first = set(np.flatnonzero(shared_places(world=w, goal=goal, ids=ids) == 0).tolist())      # one winner, or a couple
    if lead[-1] not in first:
        return GOALS[goal]                       # equal at the line, separated by the tie rule
    k = len(lead) - 1
    while k > 0 and lead[k - 1] in first:
        k -= 1
    return None if k == 0 else 19 + k


WORD = 0.62                                      # from here a card says "clever", below 1 - WORD "slow learner" (words.js, character)


def facts(worlds):
    """The numbers behind the badges: shares (%) over every eligible newborn of every world."""
    def pool(goal):
        rows = []
        for w in worlds:
            e = w.eligible(goal)
            rows.append(np.column_stack([places(w.final(goal)[e]), w.traits[e], places(w.w[e, 0]), np.nan_to_num(w.pct[e, min(30, GOALS[goal])], nan=-1), w.sex[e] == 0]))
        return np.vstack(rows)
    top = lambda t, ok: round(100 * float((t[ok, 0] >= 200 / 3).mean()))
    I, D, A, P, G, C, W0, P30 = 1, 2, 3, 4, 5, 6, 7, 8
    t = {g: pool(g) for g in GOALS}
    hi, lo = lambda g, c: top(t[g], t[g][:, c] >= WORD), lambda g, c: top(t[g], t[g][:, c] <= 1 - WORD)      # the people a card would call so
    poor, rich = t["gold"][:, W0] < 100 / 3, t["gold"][:, W0] > 200 / 3
    gone = [w.death[ids[order_of(w, "line", ids)[0]]] < w.day[ids[order_of(w, "line", ids)[0]]] + 75 * 365 for w in worlds for ids in crops(w, "line", CROP)]
    climb = t["climb"]
    return {
        "lives": int(len(t["gold"])),
        "clever": {g: [top(v, (v[:, W0] < 100 / 3) & (v[:, I] >= WORD)), top(v, (v[:, W0] < 100 / 3) & (v[:, I] <= 1 - WORD))] for g, v in t.items()},
        "spoon": [top(t["gold"], rich), top(t["gold"], poor)],
        "disciplined": {g: [hi(g, D), lo(g, D)] for g in GOALS},
        "ambition": [hi("gold", A), lo("gold", A), hi("joy", A), lo("joy", A)],
        "worklove": [hi("joy", G), lo("joy", G)],
        "patient": [hi("gold", P), lo("gold", P)],
        "wants": [hi("line", C), lo("line", C), hi("gold", C), lo("gold", C)],
        "late": [top(t["gold"], t["gold"][:, P30] < 50), top(t["gold"], t["gold"][:, P30] >= 50)],
        "ties": {g: round(100 * float(np.mean([len(set(shared_places(w, g, ids).tolist())) < CROP for w in worlds for ids in crops(w, g, CROP)]))) for g in GOALS},
        "fall": [top(climb, climb[:, W0] < 100 / 3), top(climb, climb[:, W0] > 200 / 3)],
        "grave": round(100 * float(np.mean(gone))),
    }


def pack(worlds):
    stats = fit(worlds, sorted({*STOPS, *itertools.chain(*CURVE.values())}))
    rng = np.random.default_rng(11)
    rounds = []
    for goal, w, ids, changes, n_lead, _ in choose(worlds, np.random.default_rng(7), PER_GOAL):
        pred, exp, _ = card_of(w, stats, goal, ids, rng)
        order = [int(i) for i in order_of(w, goal, ids)]
        names = {}
        for i in ids:                            # two of the same first name: the initial, then a number
            n = w.first(i)
            options = [n, f"{n} {w.surname(i)[0]}.", f"{n} II", f"{n} III"]
            names[i] = next(o for o in options if o not in names.values())
        runs = [runner(w, goal, i, names, ids) for i in ids]
        for s, k in enumerate(STOPS):
            X = w.features(ids, k, goal)
            terms, above = stats[w.seed, goal, k].terms(X), X > stats[w.seed, goal, k].mu
            for r, t, p, e, hi in zip(runs, terms, pred[s], exp[s], above):
                big = np.argsort(-np.abs(t))[:5]
                r.setdefault("guess", []).append({"p": round(float(np.clip(p, 0, 100))), "e": round(float(e), 2), "mean": round(float(stats[w.seed, goal, k].y0)),
                                                  "why": [[int(j), round(float(t[j]), 1), int(hi[j])] for j in big if abs(t[j]) >= .5]})
        rounds.append({"goal": goal, "end": GOALS[goal], "world": w.seed, "bread": round(float(w.bread[w.by[ids[0]]]), 2), "order": order,
                       "place": shared_places(w, goal, ids).tolist(), "turn": turning(w, goal, ids), "changes": changes, "runners": runs})
    r2s = {g: [[k, round(float(r2(worlds, stats, g, k)), 3)] for k in sorted({*CURVE[g], *STOPS})] for g in GOALS}
    data = {"about": {"worlds": len(worlds), "founders": N0, "years": YEARS, "crops": {g: sum(len(crops(w, g, CROP)) for w in worlds) for g in GOALS}},
            "points": POINTS.tolist(), "double": DOUBLE, "swap18": SWAP_18, "swapmin": SWAP_MIN, "order": ORDER, "scale": SCALE, "features": [n for _, n in FEATURES],
            "r2": r2s, "facts": facts(worlds), "rounds": rounds}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    print(f"{OUT}: {len(rounds)} rounds, {OUT.stat().st_size / 1e6:.2f} MB")
    print(json.dumps(data["facts"])); print(json.dumps(r2s))


def main():
    ap = argparse.ArgumentParser(prog="play.draft_data")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("record")
    r.add_argument("--seeds", type=int, nargs="+", required=True)
    r.add_argument("--out", type=Path, required=True)
    for name in ("pack", "table"):
        sub.add_parser(name).add_argument("--runs", type=Path, required=True)
    a = ap.parse_args()
    if a.cmd == "record":
        return record(a.seeds, a.out)
    worlds = load(a.runs)
    if a.cmd == "table":
        return table(worlds)
    pack(worlds)


if __name__ == "__main__":
    main()
