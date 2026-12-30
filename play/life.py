"""ONE LIFE: you are one peg on a small island; your twin lives the same life on autopilot (rules: play/LIFE.md).

The engine decides everything. A `Hand` replaces five decisions of ONE person while the day is computed, by standing
between the systems and the pure functions they call; the twin's world is stepped with nothing in between.
"""
from __future__ import annotations

import copy
from contextlib import contextmanager

import numpy as np

from keeper.engine import config, world
from lifesim import genetics
from lifesim import households as Hh
from lifesim.ledger import Ledger
from lifesim.logger import Logger
from lifesim.luck import PersonalLuck
from lifesim.state import GI, State, T
from lifesim.systems import aspiration, births, care, education, labor, needs, pairing, pension, spending, work
from lifesim.systems.happiness import satisfactions
from lifesim.systems.weights import family_satisfaction, need_weights

try:
    from analysis.names import first_name, surnames
except ImportError:                                  # a build without analysis/: a short list
    def first_name(seed, pid, sex):
        names = ("Ada", "Clara", "Elsa", "Ida", "Lena", "Mira", "Nora", "Rosa", "Tilda", "Vera", "Zoe", "Iris"), \
                ("Arlo", "Bruno", "Emil", "Felix", "Hugo", "Jonas", "Leo", "Milo", "Otto", "Remi", "Theo", "Viggo")
        return names[int(sex)][(int(seed) * 31 + int(pid) * 7) % 12]

    def surnames(seed, n0):
        return {f: ("Berg", "Lind", "Moreau", "Rossi", "Vega", "Winter", "Falk", "Hart")[(int(seed) + f) % 8] for f in range(n0)}

N0 = 70
YEAR = 365
E_GRID = np.linspace(0.0, 1.0, 11)
PURSE = {"save": 0.25, "model": 1.0, "enjoy": 4.0}   # comfort weight x f, security weight / f
CONDITIONS = (0.25, 0.5, 2.0, 3.0)                   # a home by its wealth, as in the app (config/app.yaml)
INF = float("inf")
REHEARSAL, SETTLE = 365, 30                          # days a copy of the home lives before a choice, and those left out of its mean
# (island, person): everybody of 14 to 17 on these islands whose twin dies between 62 and 92: long lives, happy or not.
DECK = ((1, 52), (1, 54), (2, 30), (2, 47), (3, 1), (3, 34), (3, 65), (4, 29), (4, 39), (4, 46),
        (5, 11), (5, 42), (5, 47), (5, 57), (5, 69), (6, 17), (6, 66), (7, 3), (7, 20), (7, 33),
        (7, 35), (7, 65), (8, 10), (8, 13), (8, 54), (9, 34), (9, 39), (10, 1), (10, 20), (10, 50),
        (11, 26), (11, 37), (11, 39), (11, 41), (12, 29), (12, 33), (12, 52), (14, 16), (14, 40), (14, 53),
        (14, 66), (22, 1), (22, 14), (22, 48), (22, 61), (23, 7), (23, 35), (23, 69), (24, 42), (24, 45),
        (24, 57), (25, 2), (25, 5), (25, 53), (26, 1), (26, 14), (26, 20), (26, 62), (26, 69), (27, 7),
        (28, 22), (28, 44), (28, 66), (29, 9), (29, 28), (29, 42), (29, 53), (30, 0), (30, 28), (30, 58),
        (31, 13), (31, 40), (31, 48), (32, 19), (33, 8), (33, 10), (33, 26), (33, 42), (33, 56), (34, 2),
        (34, 55), (34, 67))


KIN_NEVER_MEET = True        # the game's own rule, for everyone in both worlds. False: the plain engine
NO_HOLDS = {"asked": 5, "love": 3}   # years a no of the player stands: to somebody who asked, to those left at a dance
ROWS = 256                   # rows the tables start with (the engine starts at 4096 and doubles): copies are cheaper, nothing else


class KinLuck(PersonalLuck):
    """The engine's personal dice, but close kin (parent, child, brother or sister, half ones too) never meet at the
    love market (A11). The order in which i meets the others does not change: a die belongs to a pair."""

    def meet(self, i, pool, k):
        p = self.w.st.p
        mo, fa = p.mother, p.father
        kin = (pool == mo[i]) | (pool == fa[i]) | (mo[pool] == i) | (fa[pool] == i)
        kin |= ((mo[pool] == mo[i]) & (mo[i] >= 0)) | ((fa[pool] == fa[i]) & (fa[i] >= 0))
        return super().meet(i, pool[~kin], k)


class QuietLog(Logger):
    """Keeps the events only until they are read, and none of the tables: nobody writes them here."""

    def daily_row(self, w):
        pass

    def yearly_snapshot(self, w, year):
        super().yearly_snapshot(w, year)
        self.yearly = {}

    def take(self):
        e = self.events
        rows = [dict(zip(e, r)) for r in zip(*e.values())]
        for v in e.values():
            v.clear()
        return rows


class Ask(Exception):
    """A question only the player can answer today."""

    def __init__(self, question):
        self.question = question


# --------------------------------------------------------------------------- the player's hand
class Hand:
    """The standing choices of person `me`, and today's answers.
    effort None, purse 'model', child None, love None, school None: the model decides (the twin's way)."""

    def __init__(self, me):
        self.me = me
        self.effort = None          # 0..10: this level every working day (or the highest one the body allows)
        self.purse = "model"
        self.child = None           # True: try for a child, False: do not
        self.love = None            # True: ask me, False: nobody
        self.school = None          # 'ask': ask me
        self.answers = {}           # question id -> answer, for the day being computed
        self.refused = {}           # person -> the day until which your last no stands (NO_HOLDS): said again for you, quietly
        self.probe = False
        self.seen = {}              # what the model would have done (for "Why?")

    def ask(self, kind, **question):
        key = f"{kind}:{question.get('who', question.get('level', ''))}"
        if key in self.answers:
            return self.answers[key]
        if self.probe:
            raise Ask({"kind": kind, "key": key, **question})
        return None                 # a question that could not be foreseen: no

    def said_no(self, w, who):
        return w.day < self.refused.get(int(who), -1)

    @contextmanager
    def on(self, w):
        """The player's choices stand between the systems and their formulas while one day is computed."""
        me, p, real = self.me, w.st.p, {}

        def put(module, name, fn):
            real[(module, name)] = getattr(module, name)
            setattr(module, name, fn)

        # A6: effort. The model draws a level; the player's own level takes its place in that row.
        pick = work.softmax_pick

        def softmax_pick(u, U, beta):
            k = pick(u, U, beta)
            ids = w.alive
            age = w.age(ids)
            workers = ids[(age >= w.cfg.life.adult_age) & (age < w.cfg.life.R) & (p.school[ids] == 0)]
            row = np.flatnonzero(workers == me)
            if row.size:
                r = int(row[0])
                self.seen["effort"] = int(k[r])
                if self.effort is not None:
                    k[r] = min(int(self.effort), top_level(U[r]))
            return k
        put(work, "softmax_pick", softmax_pick)

        # A5: how the home splits its money between comfort and savings (the budget is still solved exactly).
        terms = spending.household_terms

        def household_terms(cfg, traits, genome, adult, hix, n):
            om_h, om_c, om_s, g_d = terms(cfg, traits, genome, adult, hix, n)
            f = PURSE[self.purse]
            if f != 1.0:
                r = 0 if np.asarray(n).size == 1 else int(np.searchsorted(w.st.alive_households(), p.hh[me]))
                om_c[r] *= f
                om_s[r] /= f
            return om_h, om_c, om_s, g_d
        put(spending, "household_terms", household_terms)

        # A12: a child or not. The daily odds of a couple that surely wants one, or none.
        rested, utility, who = births.rested, births.birth_utility, {}

        def keep_women(w_, women):
            ok = rested(w_, women)
            who["women"] = women[ok]
            return ok

        def birth_utility(*a, **k):
            dU = utility(*a, **k)
            if self.child is not None:
                r = (who["women"] == me) | (p.partner[who["women"]] == me)
                dU = np.where(r, INF if self.child else -INF, dU)
            return dU
        put(births, "rested", keep_women)
        put(births, "birth_utility", birth_utility)

        # A14: school, for a child of the player at home, or the player's own studies at 18.
        parents, enrol, kids_of = education._parents_terms, education.enrol_utility, {}

        def parents_terms(w_, kids):
            kids_of["kids"] = kids
            return parents(w_, kids)

        def enrol_utility(cfg, level, *a):
            dU = np.array(enrol(cfg, level, *a), float)
            if self.school is not None:
                for r, kid in enumerate(kids_of["kids"]):
                    mine = kid == me or (me in (p.mother[kid], p.father[kid]) and p.hh[kid] == p.hh[me])
                    if mine:
                        yes = self.ask("study" if kid == me else "school", who=int(kid), level=int(level), dU=float(dU[r]))
                        dU[r] = INF if yes else -INF
            return dU
        put(education, "_parents_terms", parents_terms)
        put(education, "enrol_utility", enrol_utility)

        # A11: love. The player's own ranking replaces A_ij > theta_i; the others still judge by the model.
        choose = pairing.choose_with

        def choose_with(tastes, i, cands, genome, age, traits, zfeat, mu, sd):
            args = (genome, age, traits, zfeat, mu, sd)
            if self.love is None or cands.size == 0 or (i != me and me not in cands):
                return choose(tastes, i, cands, *args)
            out, back = tastes
            if i == me:
                look = [love_look(w, me, int(j), *args, out[n], back[n]) for n, j in enumerate(cands) if not self.said_no(w, j)]
                got = self.ask("love", cands=look) if self.love and look else None
                return -1 if got is None else int(np.flatnonzero(cands == got)[0])
            r = int(np.flatnonzero(cands == me)[0])
            yes = back.copy()
            if self.said_no(w, i):
                yes[r] = -INF
                return choose((out, yes), i, cands, *args)
            yes[r] = INF                             # would i choose the player, if the player agreed?
            if choose((out, yes), i, cands, *args) != r:
                yes[r] = -INF
                return choose((out, yes), i, cands, *args)
            look = love_look(w, me, int(i), *args, back[r], out[r])
            if self.love and self.ask("asked", who=int(i), cands=[look]):
                return r
            yes[r] = -INF
            return choose((out, yes), i, cands, *args)
        put(pairing, "choose_with", choose_with)
        try:
            yield self
        finally:
            for (module, name), fn in real.items():
                setattr(module, name, fn)


def top_level(U):
    """The highest effort the body can hold for ever (F* < 1): the model's own limit (A6)."""
    return int(np.flatnonzero(np.isfinite(U))[-1])


def love_look(w, me, j, genome, age, traits, zfeat, mu, sd, mine, theirs):
    """Everything one perceives of j (A11), and both attractions with their noise."""
    p, hh = w.st.p, w.st.hh
    a = pairing.attraction(genome[me], age[me], traits[me], zfeat[[j]], age[[j]], traits[[j]], mu, sd, np.array([mine]))[0]
    b = pairing.attraction(genome[j], age[j], traits[j], zfeat[[me]], age[[me]], traits[[me]], mu, sd, np.array([theirs]))[0]
    c = 1.0 - float(np.abs(traits[me] - traits[j]).mean())
    g = genome[me]
    home = Hh.members(w.st, int(p.hh[j]))
    return {"id": j, "age": float(age[j]), "wage": float(p.wage[j]), "H": float(p.H[j]), "similar": (c - mu) / sd,
            "wealth": float((hh.m[p.hh[j]] + w.cfg.prices.p_comfort * hh.K[p.hh[j]]) / max(home.size, 1)),
            "kids": int((w.age(home) < w.cfg.life.adult_age).sum()), "coins": float(hh.m[p.hh[j]]), "things": float(w.cfg.prices.p_comfort * hh.K[p.hh[j]]), "spark": float(mine),
            "yes": bool(b > genome[j, GI["theta"]]), "a": float(a), "theta": float(g[GI["theta"]]),
            "terms": {"age": float(g[GI["b_age"]] * zfeat[j, 0]), "gap": float(g[GI["b_gap"]] * abs(age[me] - age[j]) / 10),
                      "wealth": float(g[GI["b_wealth"]] * zfeat[j, 1]), "wage": float(g[GI["b_wage"]] * zfeat[j, 2]),
                      "happy": float(g[GI["b_happy"]] * zfeat[j, 3]), "similar": float(g[GI["b_similar"]] * (c - mu) / sd),
                      "spark": float(mine)}}


# --------------------------------------------------------------------------- one world with one life in it
class Life:
    """A world followed through the eyes of person `me`. hand None: the twin, the engine untouched."""

    def __init__(self, w, me, hand=None):
        self.w, self.me, self.hand = w, me, hand
        self.recent = []            # fatigue of the last 60 evenings: one day alone says little (the care swings)
        self.happy = 0.0            # the score: sum of H over the adult days lived, in years

    def copy(self):
        return copy.deepcopy(self)

    @property
    def alive(self):
        return bool(self.w.st.p.alive[self.me])

    @property
    def age(self):
        return (self.w.day - int(self.w.st.p.birth_day[self.me])) / YEAR

    def age_dead(self):
        p = self.w.st.p
        return (int(p.death_day[self.me]) - int(p.birth_day[self.me])) / YEAR

    def _may_ask(self):
        """Could today bring a question? (cheap and generous: such days are computed once more, on a copy)"""
        w, h, me = self.w, self.hand, self.me
        p, cfg = w.st.p, w.cfg
        if h.school is not None:
            own = p.home[me] and w.day - p.birth_day[me] == cfg.education.age2 * YEAR
            kids = np.flatnonzero(((p.mother[: p.n] == me) | (p.father[: p.n] == me)) & p.alive[: p.n] & p.home[: p.n])
            old = w.day - p.birth_day[kids]
            if own or np.isin(old, (cfg.education.age1 * YEAR, cfg.education.age2 * YEAR)).any():
                return True
        if h.love and not p.home[me] and p.partner[me] < 0:
            ids = w.st.alive_ids()
            ids = ids[(p.partner[ids] < 0) & ((p.sex[ids] != p.sex[me]) | (ids == me))]
            return bool((w.luck.chance("search", ids) < cfg.love.p_search / YEAR).any())
        return False

    def foresee(self):
        """Today's question, or None. The world does not move."""
        if not self.alive or not self._may_ask():
            return None
        twin = self.copy()
        twin.hand.probe = True
        try:
            with twin.hand.on(twin.w):
                twin.w.step()
        except Ask as ask:
            return ask.question
        return None

    def step(self):
        w = self.w
        if self.hand is None or not self.alive:
            w.step()
        else:
            with self.hand.on(w):
                w.step()
            self.hand.answers = {}
        p = w.st.p
        if self.alive and p.birth_day[self.me] + w.cfg.life.adult_age * YEAR <= w.day - 1:
            self.happy += float(p.H[self.me]) / YEAR
            self.recent = self.recent[-59:] + [float(p.F[self.me])]


def found(seed):
    w = world(config(N0), seed)
    w.log = QuietLog()
    if KIN_NEVER_MEET:
        w.luck.__class__ = KinLuck
    for t in (w.st.p, w.st.hh):
        if t.n <= ROWS < t.cap:
            for name in t._fields:
                setattr(t, name, getattr(t, name)[:ROWS].copy())
            t.cap = ROWS
    return w


def to_eighteen(w, me):
    """The childhood: the model decides, up to the morning of the 18th birthday."""
    while w.day - w.st.p.birth_day[me] < w.cfg.life.adult_age * YEAR and w.st.p.alive[me]:
        w.step()
    return w


# --------------------------------------------------------------------------- words
CHARACTER = (   # (what, trait or gene, high words, low words): only traits the rules of the model use
    ("I", "learns fast", "learns slowly", "Skill grows with work, and skill raises your pay."),
    ("D", "never seems to tire", "tires easily", "How much rest a day of work costs you."),
    ("A", "loves beautiful things", "needs very little", "How much comfort matters, and how quickly you get used to it."),
    ("P", "patient", "lives for today", "How much tomorrow counts when your home splits its money."),
    ("G", "happy at work", "finds no joy in work", "Work itself adds to your happiness, or not."),
    ("d_child", "dreams of a big family", "never dreamed of children", "How much a family matters to your happiness."),
    ("altruism", "gives easily", "keeps a tight hand", "How much of the home goes to the children who leave it."),
)


def character(p, i):
    """The three things most true of a person, in words. Strength = distance of the trait from the middle."""
    val = {"d_child": float(genetics.desire(p.genome[[i]])[0]), "altruism": float(genetics.altruism(p.genome[[i]])[0])}
    val.update({k: float(p.traits[i, n]) for k, n in T.items()})
    rows = [{"key": k, "text": hi if val[k] >= 0.5 else lo, "why": why, "v": val[k], "far": abs(val[k] - 0.5)}
            for k, hi, lo, why in CHARACTER]
    keep = sorted((r for r in rows if r["key"] not in ("d_child",)), key=lambda r: -r["far"])[:2]
    fam = next(r for r in rows if r["key"] == "d_child")        # always said: it weighs the most
    if fam["far"] < 0.12:
        fam["text"] = "would like a child or two"
    return [fam] + keep


class Names:
    def __init__(self, seed):
        self.seed, self.sur, self.known = seed, surnames(seed, N0), {}

    def first(self, p, i):
        i = int(i)
        if i not in self.known:
            near = {self.first(p, j) for j in elders(p, i)}
            tries = (first_name(self.seed, i + 100_000 * k, int(p.sex[i])) for k in range(20))
            self.known[i] = next((name for name in tries if name not in near), None) or first_name(self.seed, i, int(p.sex[i]))
        return self.known[i]

    def full(self, p, i):
        top = int(i)
        while p.father[top] >= 0 or p.mother[top] >= 0:
            top = int(p.father[top]) if p.father[top] >= 0 else int(p.mother[top])
        return f"{self.first(p, i)} {self.sur.get(top, '')}".strip()


def elders(p, i):
    """Parents, grandparents, uncles, aunts, and brothers and sisters born before i: nobody is named after them."""
    mo, fa = p.mother[: p.n], p.father[: p.n]

    def before(j):
        return [int(x) for x in np.flatnonzero(((mo == mo[j]) & (mo[j] >= 0)) | ((fa == fa[j]) & (fa[j] >= 0))) if x < j]
    up = [int(x) for x in (mo[i], fa[i]) if x >= 0]
    out = set(up + before(i))
    for q in up:
        out |= {int(x) for x in (mo[q], fa[q]) if x >= 0} | {int(x) for x in np.flatnonzero(((mo == mo[q]) & (mo[q] >= 0)) | ((fa == fa[q]) & (fa[q] >= 0))) if x < i}
    return out - {i}


def relation(p, me, i, ex=()):
    """Who i is for me, or None."""
    f = p.sex[i] == 0
    if i == me:
        return "you"
    if p.partner[me] == i:
        return "wife" if f else "husband"
    if me in (p.mother[i], p.father[i]):
        return "daughter" if f else "son"
    if i in (p.mother[me], p.father[me]) and i >= 0:
        return "mother" if f else "father"
    if p.mother[i] >= 0 and p.mother[i] == p.mother[me]:
        return "sister" if f else "brother"
    for q in (p.mother[i], p.father[i]):
        if q >= 0 and me in (p.mother[q], p.father[q]):
            return "granddaughter" if f else "grandson"
    if i in ex:
        return "wife" if f else "husband"
    return None


def descendants(p, me):
    """Ids of everybody born of me, however far (parents always have smaller ids)."""
    line = np.zeros(p.n, bool)
    line[me] = True
    for i in range(me + 1, p.n):
        m, f = p.mother[i], p.father[i]
        line[i] = (m >= 0 and line[m]) or (f >= 0 and line[f])
    line[me] = False
    return np.flatnonzero(line)


# --------------------------------------------------------------------------- what one person feels and faces now
def needs_of(w, me):
    """The five needs of H (A4): weight omega, satisfaction s, and the joy of work."""
    p, hh, cfg = w.st.p, w.st.hh, w.cfg
    i = np.array([me])
    hid = p.hh[me]
    n = float(Hh.members(w.st, hid).size)
    s_h, s_F, s_c, s_s = satisfactions(cfg, p.h[i], p.F[i], hh.K[[hid]] / n, hh.a[[hid]], hh.m[[hid]] / n, w.p_food)
    adult = w.age(i) >= cfg.life.adult_age
    s_f = family_satisfaction(cfg, Hh.living_children(w.st)[i])
    om = need_weights(cfg, p.traits[i], genetics.desire(p.genome[i]), adult)
    s = {"h": s_h, "F": s_F, "c": s_c, "s": s_s, "fam": s_f}
    eps = cfg.needs.eps
    return {"om": {k: float(om[k][0]) for k in s}, "s": {k: float(v[0]) for k, v in s.items()},
            "part": {k: float((v[0] + eps) ** om[k][0]) for k, v in s.items()},      # the five factors of the product
            "joy": float(1.0 + cfg.effort.j0 * p.traits[me, T["G"]] * p.e[me]), "H": float(p.H[me]), "eps": float(cfg.needs.eps)}


def lately(L):
    """needs_of, with the rest of the last two months: what a card says of your rest and of your twin's."""
    n = needs_of(L.w, L.me)
    if L.recent:
        n["s"]["F"] = 1.0 - float(np.mean(L.recent))
        n["part"]["F"] = (max(n["s"]["F"], 0.0) + n["eps"]) ** n["om"]["F"]
    return n


def working(w, me):
    p = w.st.p
    a = float(w.age(np.array([me]))[0])
    return bool(p.alive[me] and w.cfg.life.adult_age <= a < w.cfg.life.R and p.school[me] == 0)


@contextmanager
def tomorrow(w):
    """The care load (A12) as the engine will share it tomorrow morning: a baby born today, or a home joined today,
    already counts in what is shown. The world is left as it was."""
    p, was, alive = w.st.p, w.st.p.care.copy(), w.alive
    w.alive = w.st.alive_ids()
    try:
        care.run(w)
        yield
    finally:
        p.care[:], w.alive = was, alive


def table_of(w, me):
    """What the home of `me` eats and earns today, in coins (one meal a day each: A3; fees: A14)."""
    p, hh, cfg = w.st.p, w.st.hh, w.cfg
    hid = int(p.hh[me])
    mem = Hh.members(w.st, hid)
    ed = cfg.education
    fees = cfg.prices.p_food * float((p.school[mem] == 1).sum() * ed.c1 + (p.school[mem] == 2).sum() * ed.c2)
    need, money, earns = mem.size * w.p_food + fees, float(hh.m[hid]), income(w, mem)
    return {"need": need, "fees": fees, "earns": earns, "money": money, "lasts": money / need, "hunger": float(p.h[mem].max()),
            "left": runway(money, need - earns, need)}


def runway(money, gap, need):
    """Days until the coins are gone when the home eats more than it earns; None when it does not."""
    return None if gap <= 0 else money / gap


def income(w, mem):
    """What a home earns today: wages and pensions (A6)."""
    p, cfg = w.st.p, w.cfg
    price = w.p_food if cfg.economy.pension_indexed else cfg.prices.p_food
    return float(p.wage[mem].sum()) + float((w.age(mem) >= cfg.life.R).sum()) * cfg.economy.pension * cfg.economy.Phi * price


def rehearse(w, me, purse="model", days=REHEARSAL):
    """The home of `me` alone, copied 22 times (11 levels of work, as it is and with one more baby), lives `days` more days
    by the engine's own systems: needs, care, work, pensions, spending, aspiration. The care split of A12 goes nearly all to
    one parent or the other, and may swing from day to day with the price of money, so no single day tells what is to come.
    -> {"rest": [2][11], "care": [2][11], "work": [2][11]}: means over the days once fatigue has settled (it forgets in 10);
    "most": [2][11]: the highest level really worked on some day."""
    p, hh, cfg = w.st.p, w.st.hh, w.cfg
    hid, mem = int(p.hh[me]), Hh.members(w.st, int(p.hh[me]))
    k, n_e = mem.size, E_GRID.size
    homes, size = 2 * n_e, k + 1
    t = copy.copy(w)                                    # the same rules, price and day; its own people, money and books
    t.st, t.log, t.ledger, t.today = State(homes * size, homes), QuietLog(), Ledger(), {}
    q, home = t.st.p, t.st.hh
    home.add(homes)
    q.add(homes * size)
    for name in home._fields:
        getattr(home, name)[:] = getattr(hh, name)[hid]
    rows = np.concatenate([mem, [me]])                  # the last row of each home is the baby
    where = {int(i): r for r, i in enumerate(mem)}
    base = np.repeat(np.arange(homes) * size, size)
    for name in q._fields:
        getattr(q, name)[:] = np.tile(getattr(p, name)[rows], (homes,) + (1,) * (getattr(p, name).ndim - 1))
    for name in ("partner", "mother", "father"):
        col = np.array([where.get(int(x), -1) for x in getattr(p, name)[rows]])
        getattr(q, name)[:] = np.where(np.tile(col, homes) >= 0, np.tile(col, homes) + base, -1)
    q.hh[:] = np.repeat(np.arange(homes), size)
    kid = np.arange(homes) * size + k
    q.alive[kid] = np.arange(homes) >= n_e
    q.birth_day[kid], q.h[kid], q.F[kid], q.school[kid], q.partner[kid], q.home[kid] = w.day, 0.0, 0.0, 0, -1, True
    t.luck = PersonalLuck.__new__(PersonalLuck)
    t.luck.w, t.luck.base, t.luck.key = t, w.luck.base, np.tile(w.luck.key[rows], homes)
    mine = np.arange(homes) * size + where[me]
    level = np.arange(homes) % n_e
    ed = cfg.education
    fees = cfg.prices.p_food * float((p.school[mem] == 1).sum() * ed.c1 + (p.school[mem] == 2).sum() * ed.c2)
    f, pick, terms, sums = PURSE[purse], work.softmax_pick, spending.household_terms, np.zeros((3, homes))
    most = np.zeros(homes)

    def softmax_pick(u, U, beta):
        got = pick(u, U, beta)
        age = t.age(t.alive)
        at = {int(i): r for r, i in enumerate(t.alive[(age >= cfg.life.adult_age) & (age < cfg.life.R) & (q.school[t.alive] == 0)])}
        for i, e in zip(mine, level):
            if int(i) in at:
                got[at[int(i)]] = min(int(e), top_level(U[at[int(i)]]))
        return got

    def household_terms(*a):
        om_h, om_c, om_s, g_d = terms(*a)
        return om_h, om_c * f, om_s / f, g_d
    work.softmax_pick, spending.household_terms = softmax_pick, household_terms
    try:
        for d in range(days):
            t.alive = t.st.alive_ids()
            for system in (needs, care, work, pension):
                system.run(t)
            home.m[:] = np.maximum(home.m - fees, 0.0)
            spending.run(t)
            aspiration.run(t)
            t.day += 1
            if d >= SETTLE:
                sums += q.F[mine], q.care[mine], q.e[mine]
                most = np.maximum(most, q.e[mine])
    finally:
        work.softmax_pick, spending.household_terms = pick, terms
    F, load, e = (x.reshape(2, n_e) / (days - SETTLE) for x in sums)
    return {"rest": np.maximum(0.0, 1.0 - F).tolist(), "care": load.tolist(), "work": (10 * e).tolist(), "most": np.rint(10 * most).reshape(2, n_e).tolist()}


def settled(L):
    """Rest, care and work at each level, as it is and with one more baby: from the rehearsal when two adults share the
    care (A12), else straight from F* = k (e + care) (A3). Kept for the evening: every number of a card comes from here."""
    w, me, day = L.w, L.me, L.w.day
    p, cfg = w.st.p, w.cfg
    mem = Hh.members(w.st, int(p.hh[me]))
    age = w.age(mem)
    key = (day, mem.size)
    if L.flags.get("settled", (None,))[0] == key:
        return L.flags["settled"][1]
    if (age >= cfg.life.adult_age).sum() == 2 and ((age < cfg.care.a_care).any() or can_have_child(w, me)):
        out = rehearse(w, me, L.hand.purse if L.hand else "model")
    else:
        k = cfg.needs.k0 * (1.5 - p.traits[me, T["D"]])
        out = {"rest": [], "care": [], "work": [], "most": []}
        for more in (0.0, cfg.care.c0 / 2):
            load = float(p.care[me]) + more
            F = np.array([float(labor.fatigue_star(cfg, k, e, load)) for e in E_GRID])
            top = max([n for n in range(E_GRID.size) if F[n] < 1.0], default=0)
            done = np.minimum(np.arange(E_GRID.size), top)
            out["rest"].append(np.maximum(0.0, 1.0 - F[done]).tolist())
            out["care"].append([load] * E_GRID.size)
            out["work"].append(done.astype(float).tolist())
            out["most"].append(done.astype(float).tolist())
    L.flags["settled"] = (key, out)
    return out


def effort_board(w, me, sett):
    """Every level of work and where it leads (A3, A6): pay, fatigue, skill in five years. Never the total.
    sett: where rest, care and the effort really done settle (settled)."""
    p, cfg = w.st.p, w.cfg
    S, edu, I = float(p.S[me]), int(p.edu[me]), float(p.traits[me, T["I"]])
    mem = Hh.members(w.st, int(p.hh[me]))
    others = income(w, mem) - float(p.wage[me])
    home = table_of(w, me)
    rows = []
    load = cfg.care.c0 * ((w.age(mem) < cfg.care.a_care).sum() + np.arange(2))        # the care of the home, now and with a baby
    for n in range(E_GRID.size):
        e = sett["work"][0][n] / 10                     # on the days the children fall to you the body may stop you lower
        S5 = S
        for _ in range(20):
            S5 = min(1.0, max(0.0, S5 + float(labor.skill_rate(cfg, S5, e, I)) / 4))
        pay = float(labor.wage(cfg, S, edu, e))
        rows.append({"e": n, "ok": bool(sett["most"][0][n] >= n), "rest": sett["rest"][0][n], "babyrest": sett["rest"][1][n],
                     "work": sett["work"][0][n], "share": sett["care"][0][n] / load[0] if load[0] else None,
                     "babyshare": sett["care"][1][n] / load[1], "pay": pay,
                     "left": runway(home["money"], home["need"] - others - pay, home["need"]), "feeds": (others + pay) / w.p_food,
                     "pay5": float(labor.wage(cfg, S5, edu, e)), "skill5": S5, "joy": float(cfg.effort.j0 * p.traits[me, T["G"]] * e)})
    return rows


def effort_terms(w, me):
    """U(e) of A6 for this person now, what the model's own people compare every day, and its three parts: the same
    formula with money worth nothing (lambda = 0) or fatigue weighing nothing (omega_F = 0)."""
    p, cfg, i = w.st.p, w.cfg, np.array([me])
    lam = w.st.hh.lam[p.hh[i]]
    om = need_weights(cfg, p.traits[i], genetics.desire(p.genome[i]), np.ones(1, bool))["F"]

    def U(lam_, om_):
        return labor.effort_utilities(cfg, lam_, p.S[i], p.traits[i], w.age(i), E_GRID, care=p.care[i], omega_F=om_, edu=p.edu[i])[0]
    ok = np.isfinite(U(lam, om))
    tidy = lambda v: [round(float(x), 5) if g else None for x, g in zip(v, ok)]  # noqa: E731
    with np.errstate(invalid="ignore"):
        return {"U": tidy(U(lam, om)), "money": tidy(U(lam, 0 * om) - U(0 * lam, 0 * om)), "joy": tidy(U(0 * lam, 0 * om)),
                "rest": tidy(U(0 * lam, om) - U(0 * lam, 0 * om)), "lam": float(lam[0])}


def purse_board(w, me, rows):
    """One day's money of the home, split the three ways (A5), for each level of work: [level][purse]."""
    p, hh, cfg = w.st.p, w.st.hh, w.cfg
    hid = int(p.hh[me])
    mem = Hh.members(w.st, hid)
    adult = w.age(mem) >= cfg.life.adult_age
    n, zero, home = float(mem.size), np.zeros(mem.size, int), table_of(w, me)
    others = income(w, mem) - float(p.wage[me])
    m_mem, beq = spending.altruism_terms(w, mem, np.array([hid]), zero, np.array([n]))
    om_h, om_c, om_s, g_d = spending.household_terms(cfg, p.traits[mem], p.genome[mem], adult, zero, np.array([n]))
    out = []
    for pay in [r["pay"] for r in rows] if rows else [float(p.wage[me])]:
        M, day = max(0.0, home["money"] + others + pay - home["fees"]), {}
        for name, f in PURSE.items():
            lam, food, comf, keep, _ = spending.solve(np.array([M]), np.array([n]), hh.K[[hid]], hh.a[[hid]], om_h, om_c * f, om_s / f, g_d,
                                                      needs.hunger_rise(cfg, p.h[mem]), zero, cfg, p_food=w.p_food,
                                                      m_mem=m_mem, bequest=beq)
            day[name] = {"food": float(food[0]), "comfort": float(comf[0] * cfg.prices.p_comfort), "saved": float(keep[0]) - home["money"]}
        out.append(day)
    return out


def can_have_child(w, me):
    """A couple, and she is of the age (A12)."""
    p, fc, mate = w.st.p, w.cfg.family, int(w.st.p.partner[me])
    if mate < 0:
        return False
    mo = me if p.sex[me] == 0 else mate
    return bool(fc.birth_age_min <= float(w.age(np.array([mo]))[0]) <= fc.birth_age_max)


def child_board(w, me, sett=None):
    """One more child: what it brings and costs (A12), or None when it cannot come."""
    p, cfg, fc = w.st.p, w.cfg, w.cfg.family
    if not can_have_child(w, me):
        return None
    mate = int(p.partner[me])
    mo, fa = (me, mate) if p.sex[me] == 0 else (mate, me)
    par = np.array([[mo], [fa]])
    n_c = Hh.living_children(w.st)
    joy, food, care = births.birth_utility_terms(cfg, w.st.hh.lam[p.hh[[mo]]], w.p_food, n_c[par], genetics.desire(p.genome[par.ravel()]).reshape(2, 1),
                                                 p.traits[par], p.S[par], w.age(par.ravel()).reshape(2, 1), p.care[par], p.edu[par])
    dU = float((joy - food + care)[0])
    top, feeds = 0.0, 0.0                               # the most one can really work with a baby, and what it feeds
    if sett:
        top = max(sett["work"][1])
        mem = Hh.members(w.st, int(p.hh[me]))
        feeds = (income(w, mem) - float(p.wage[me]) + float(labor.wage(cfg, float(p.S[me]), int(p.edu[me]), top / 10))) / w.p_food
    n = float(n_c[me])
    return {"n": int(n), "s0": float(family_satisfaction(cfg, n)), "s1": float(family_satisfaction(cfg, n + 1)),
            "top": top, "feeds": feeds, "food": float(w.p_food), "years": int(cfg.life.adult_age), "care_years": int(cfg.care.a_care),
            "until": float(fc.birth_age_max - w.age(np.array([mo]))[0]), "odds": float(fc.p_max),
            "why": {"joy": float(joy[0]), "food": float(food[0]), "care": float(care[0]), "dU": dU,
                    "p": float(births.birth_probability(cfg, np.array([dU]))[0] * YEAR / fc.p_max)}}


def school_board(w, kid, level, dU):
    p, hh, cfg, ed = w.st.p, w.st.hh, w.cfg, w.cfg.education
    years = ed.T1 if level == 1 else ed.T2
    fee = (ed.c1 if level == 1 else ed.c2) * cfg.prices.p_food
    ok = float(education.pass_probability(cfg, p.traits[kid, T["I"]]))
    S = cfg.skill.S0
    return {"level": level, "years": int(years), "fee": fee, "purse": float(hh.m[p.hh[kid]]), "pass": ok ** years,
            "pay0": float(labor.wage(cfg, S + ed.s_E * (level - 1), level - 1, 0.6)), "pay1": float(labor.wage(cfg, S + ed.s_E * level, level, 0.6)),
            "why": {"dU": dU, "p": float(1.0 / (1.0 + np.exp(np.clip(-dU / ed.s_e, -50, 50))))}}


# --------------------------------------------------------------------------- the picture of the island
def scene(L):
    """Homes with their condition, and people with their mood: the island as it is this evening."""
    w = L.w
    p, hh, cfg = w.st.p, w.st.hh, w.cfg
    ids, hids = w.st.alive_ids(), w.st.alive_households()
    size = np.bincount(p.hh[ids], minlength=hh.n).astype(float)
    pc = (hh.m[hids] + cfg.prices.p_comfort * hh.K[hids]) / np.maximum(size[hids], 1)
    med = max(float(np.median(np.repeat(pc, size[hids].astype(int)))) if ids.size else 1.0, 1e-9)
    cond = np.searchsorted(CONDITIONS, pc / med, side="right")
    age = w.age(ids)
    ate = np.bincount(p.hh[ids], weights=p.h[ids] >= 0.5, minlength=hh.n) == 0
    folk = [[int(i), int(p.hh[i]), int(p.sex[i]), round(float(a), 1), round(float(p.H[i]), 3), 2 if p.h[i] >= 0.9 else 1 if p.h[i] >= 0.5 else 0,
             relation(p, L.me, i), L.names.first(p, i)] for i, a in zip(ids, age)]
    return {"homes": [[int(h), int(c), bool(ate[h])] for h, c in zip(hids, cond)], "folk": folk, "day": int(w.day),
            "dead": int(p.n - ids.size), "pop": int(ids.size), "food": float(w.p_food)}


def me_now(L):
    w, me = L.w, L.me
    p, hh, cfg = w.st.p, w.st.hh, w.cfg
    if not p.alive[me]:
        return {"alive": False, "age": round((int(p.death_day[me]) - int(p.birth_day[me])) / YEAR, 1), "happy": L.happy}
    hid = int(p.hh[me])
    n = Hh.members(w.st, hid).size
    kids = np.flatnonzero((p.mother[: p.n] == me) | (p.father[: p.n] == me))
    mate = int(p.partner[me])
    age = float(w.age(np.array([me]))[0])
    out = {"alive": True, "age": age, "happy": L.happy, "needs": needs_of(w, me), "money": float(hh.m[hid]), "K": float(hh.K[hid]) / n,
           "wish": float(hh.a[hid]), "food": float(w.p_food), "n": int(n), "wage": float(p.wage[me]), "S": float(p.S[me]), "F": float(p.F[me]),
           "e": int(round(float(p.e[me]) * 10)), "care": float(p.care[me]), "edu": int(p.edu[me]), "school": int(p.school[me]),
           "works": working(w, me), "home": bool(p.home[me]), "retired": age >= cfg.life.R,
           "mate": None if mate < 0 else {"id": mate, "name": L.names.first(p, mate), "age": float(w.age(np.array([mate]))[0]),
                                          "e": int(round(float(p.e[mate]) * 10)), "wage": float(p.wage[mate]), "H": float(p.H[mate])},
           "kids": [{"id": int(k), "name": L.names.first(p, k), "sex": int(p.sex[k]), "alive": bool(p.alive[k]), "home": bool(p.hh[k] == hid),
                     "age": float(((w.day if p.alive[k] else p.death_day[k]) - p.birth_day[k]) / YEAR), "H": float(p.H[k])} for k in kids]}
    if not p.home[me]:
        out["table"] = table_of(w, me)
    return out


def boards(L):
    """Everything a crossroads shows, computed by the engine's own functions."""
    w, me = L.w, L.me
    with tomorrow(w):
        home = table_of(w, me)
        sett = settled(L) if working(w, me) else None
        rows = effort_board(w, me, sett) if sett else None
        out = {"effort": rows, "purse": purse_board(w, me, rows), "child": child_board(w, me, sett),
               "meals": home["need"] / w.p_food}
    rows = out["effort"] or []
    fed = [r["e"] for r in rows if r["ok"] and r["left"] is None]
    safe = [e for e in fed if rows[e]["feeds"] >= 1.05 * out["meals"]]      # a little over: prices and the others' work move
    out["least"] = (safe or fed or [None])[0]                               # the lowest effort that feeds everyone
    return out


# --------------------------------------------------------------------------- the news and the story
def sentence(L, e):
    """One event of the engine in words: {text, who, mine, kind} or None when nobody would tell it."""
    p, me, N, guest = L.w.st.p, L.me, L.names, False
    who, other, kind, v = e["person"], e["other"], e["type"], e["value"]
    rel = relation(p, me, who, L.exes)
    name = N.first(p, who)
    their = f"your {rel} {name}" if rel and rel != "you" else name
    if kind == "death":
        age = int(v)
        hungry = " of hunger" if e["info"] == "starvation" else ""
        text = f"you die at {age}{hungry}" if rel == "you" else f"{their} dies at {age}{hungry}"
    elif kind == "birth":
        baby = "a girl" if p.sex[who] == 0 else "a boy"
        text = f"{baby}, {name}, is born to you" if rel in ("son", "daughter") else f"{their} is born"
    elif kind == "pair":
        if me in (who, other):
            mate = other if who == me else who
            text, rel = f"you and {N.first(p, mate)} say yes", "you"
        else:
            r2 = relation(p, me, other, L.exes)
            if r2 and not rel:
                who, other, rel = other, who, r2
            text = (f"your {rel} {N.first(p, who)}" if rel else N.first(p, who)) + f" and {N.first(p, other)} say yes"
    elif kind == "orphan_moved":
        if rel == "you":
            text = "you are an orphan now, and another home takes you in"
        elif int(v) == p.hh[me]:
            text, guest = f"an orphan, {name}, {int((e['day'] - p.birth_day[who]) / YEAR)}, comes to live with you" if not rel else \
                f"your {rel} {name}, {int((e['day'] - p.birth_day[who]) / YEAR)}, an orphan now, comes to live with you", True
        else:
            text = f"{their} is an orphan now, and another home takes {'her' if p.sex[who] == 0 else 'him'} in"
    elif kind == "leave_home" and rel in ("wife", "husband"):
        return None                                     # the same morning, before the yes: it is told by "you and X say yes"
    elif kind == "leave_home":
        text = "you leave your parents' home" if rel == "you" else f"{their} leaves home"
    elif kind == "gift":
        text = f"your parents give you {v:.0f} coins to start with" if rel == "you" and v >= 0.5 else None
    elif kind == "inherit":
        text = f"you inherit {v:.0f} coins from {N.first(p, other)}" if rel == "you" and v >= 0.5 else None
    elif kind == "retire":
        text = "you stop working, and live on a pension" if rel == "you" else f"{their} stops working"
    elif kind.startswith("school"):
        where = "school" if v == 1 else "university"
        text = {"school_start": f"starts {where}", "school_done": f"finishes {where}", "school_fail": f"fails a year and leaves {where}",
                "school_dropout": f"leaves {where}: no money for the fees"}[kind]
        if rel == "you":
            text = "you " + text.replace("starts", "start").replace("finishes", "finish").replace("fails", "fail").replace("leaves", "leave")
        else:
            text = f"{their} {text}"
    else:
        return None
    if text is None or (not rel and not guest and kind not in ("birth", "death", "pair")):
        return None
    return {"day": e["day"], "kind": kind, "who": int(who), "mine": bool(rel) or guest, "guest": guest, "rel": rel, "text": text[0].upper() + text[1:],
            "age": round((e["day"] - int(p.birth_day[me])) / YEAR, 1)}


def read_news(L):
    out = []
    p = L.w.st.p
    for e in L.w.log.take():
        if e["type"] == "pair" and L.me in (e["person"], e["other"]):
            L.exes = L.exes + (e["other"] if e["person"] == L.me else e["person"],)
            if L.hand:
                L.hand.refused = {}                     # a life together changes how one looks at everybody
        row = sentence(L, e)
        if row:
            out.append(row)
            if row["mine"]:
                L.story.append({k: row[k] for k in ("age", "text", "kind", "rel")})
    return out


# --------------------------------------------------------------------------- the games
GAMES, NURSERY = {}, {}
COUNT = [0]
KEEP = 4                      # evenings one can go back to when a choice changes the year already computed


class Baby:
    """What does not depend on the player: the childhood, then the twin's life. Computed once per person, a little at a
    time, and kept: the same dice again cost nothing."""

    def __init__(self, seed, me):
        w = found(seed)
        if not 0 <= me < w.st.p.n:
            raise ValueError("nobody of that number lives on this island")
        L = self.child = Life(w, me)
        L.names, L.story, L.exes, L.journal, L.years, L.flags, L.track = Names(seed), [], (), [], [], {}, {}
        p = w.st.p
        self.hello = {"name": L.names.full(p, me), "first": L.names.first(p, me), "sex": int(p.sex[me]), "words": character(p, me),
                      "scene": scene(L), "age": L.age, "eighteen": int(w.cfg.life.adult_age)}
        self.childhood, self.ready = [], False
        self.twin, self.rows, self.sum, self.line = None, [], [0.0, 0.0, 0], []

    def grow(self):
        """Up to a year of childhood."""
        L, w, n = self.child, self.child.w, 0
        birth, grown = w.st.p.birth_day[L.me], w.cfg.life.adult_age * YEAR
        while n < YEAR and w.day - birth < grown and L.alive:
            w.step()
            n += 1
        news = read_news(L)
        self.ready = bool(w.day - birth >= grown)
        self.childhood.append({"ready": self.ready, "scene": scene(L), "news": news, "age": L.age, "me": me_now(L)})
        if self.ready:
            self.twin = L.copy()

    def live(self, days):
        """Some days of the twin: the engine alone. A row is written on each birthday, and at the end."""
        L, sums = self.twin, self.sum
        w, p, me = L.w, L.w.st.p, L.me
        for _ in range(days):
            L.step()
            if L.alive:
                sums[0] += float(p.H[me])
                sums[1] += float(p.e[me])
                sums[2] += 1
            if L.alive and (w.day - p.birth_day[me]) % YEAR:
                continue
            news = [e for e in read_news(L) if e["mine"]]
            age, n = L.age if L.alive else L.age_dead(), max(sums[2], 1)
            if sums[2]:
                L.years.append([round(age, 1), sums[0] / n])
                L.flags["work"] = L.flags.get("work", []) + [round(10 * sums[1] / n, 1)] * (age < w.cfg.life.R)
            self.rows.append({"age": age, "happy": L.happy, "H": sums[0] / n if sums[2] else None, "work": 10 * sums[1] / n, "dead": not L.alive,
                              "mate": bool(L.alive and p.partner[me] >= 0), "kids": int(((p.mother[: p.n] == me) | (p.father[: p.n] == me)).sum()),
                              "needs": lately(L) if L.alive else None, "news": [[e["age"], e["text"]] for e in news if e["kind"] != "retire" or e["rel"] == "you"]})
            self.sum = sums = [0.0, 0.0, 0]
            if not L.alive:
                self.facts = life_facts(L)
                return

    def later(self, years):
        """Who is left of the twin's line, that many years after its death."""
        while len(self.line) < years:
            self.line.append(one_more_year(self.twin))
        return self.line[years - 1]


def baby(seed, me):
    key = (int(seed), int(me))
    if key not in NURSERY:
        while len(NURSERY) >= 5:                        # the three on the cards, and the lives just played
            NURSERY.pop(next(iter(NURSERY)))
        NURSERY[key] = Baby(*key)
    NURSERY[key] = NURSERY.pop(key)                     # the last one asked for stays the longest
    return NURSERY[key]


def nurse(args):
    """A little of a childhood ahead of time, while the player still reads the cards."""
    B = baby(args["seed"], args["me"])
    if not B.ready:
        B.grow()
    return {"ready": B.ready}


def deal(args):
    """Three young people of three islands, each described by what is most true of them."""
    deck = DECK
    rng = np.random.default_rng(int(args.get("deal", 0)))
    order = rng.permutation(len(deck))
    out, moods = [], set()
    for k in order:                                    # three different islands, three different characters
        seed, me = deck[k]
        w = found(seed)
        p = w.st.p
        words = character(p, me)
        mood = words[0]["text"]
        if mood in moods or any(o["seed"] == seed for o in out):
            continue
        moods.add(mood)
        names = Names(seed)
        par = [int(x) for x in (p.mother[me], p.father[me]) if x >= 0]
        sib = np.flatnonzero((p.mother[: p.n] == p.mother[me]) & (p.mother[: p.n] >= 0)).size - 1 if p.mother[me] >= 0 else 0
        born = f"{'child of ' + ' and '.join(names.first(p, x) for x in par) if par else 'raised by neighbours'}"
        out.append({"seed": seed, "me": int(me), "name": names.full(p, me), "first": names.first(p, me), "sex": int(p.sex[me]),
                    "age": float(w.age(np.array([me]))[0]), "fam": int(me) % 8, "family": born + (f", {sib} brother{'s' if sib > 1 else ''} or sister{'s' if sib > 1 else ''}" if sib > 0 else ""),
                    "words": [{k2: r[k2] for k2 in ("text", "why", "v")} for r in words]})
        if len(out) == 3:
            break
    return {"cards": out}


def new(args):
    B = baby(args["seed"], args["me"])
    COUNT[0] += 1
    gid = f"{args['seed']}-{args['me']}-{COUNT[0]}"
    while len(GAMES) >= 2:                              # one player: this life and the last
        GAMES.pop(next(iter(GAMES)))
    GAMES[gid] = {"baby": B, "marks": {}, "grown": 0}
    return {"game": gid, **B.hello}


def grow(args):
    """The next year of the childhood: the model decides, and it is the same for you and your twin."""
    G = GAMES[args["game"]]
    B, i = G["baby"], G["grown"]
    if i >= len(B.childhood):
        B.grow()
    G["grown"] += 1
    if B.childhood[i]["ready"]:
        me = B.child.copy()
        me.hand = Hand(me.me)
        me.hand.love, me.hand.school, me.hand.child, me.hand.effort = True, "ask", False, None
        G["marks"] = {0: me}
    return B.childhood[i]


def take_hand(hand, want):
    if "effort" in want:
        hand.effort = None if want["effort"] is None else max(0, min(10, int(want["effort"])))
    if want.get("purse") in PURSE:
        hand.purse = want["purse"]
    for k in ("child", "love"):
        if k in want:
            setattr(hand, k, bool(want[k]))


def go(args):
    """The next stretch of life: up to the next birthday, or to a question. tick = the evening it starts from (an earlier
    one starts that year again, when a choice changed). -> {tick, samples, news, scene, me, ask}"""
    G = GAMES[args["game"]]
    tick = int(args["tick"])
    if tick not in G["marks"]:
        raise ValueError("that evening is too long ago")
    L = G["marks"][tick].copy()
    h, w, p = L.hand, L.w, L.w.st.p
    take_hand(h, args.get("hand", {}))
    if args.get("gift"):
        give(L, int(args["gift"]["to"]), float(args["gift"]["coins"]))
    if args.get("crossroads"):
        note_crossroads(L)
    for key, value in (args.get("answers") or {}).items():
        h.answers[key] = value
        note_answer(L, key, value)
    day0, age0 = w.day, L.age
    samples, ask, why = [], None, None
    news = []
    while L.alive:
        q = L.foresee()
        if q:
            ask = open_question(L, q)
            break
        L.step()
        if not L.alive:
            break
        if (w.day - day0) % 30 == 1:
            n = needs_of(w, L.me)
            samples.append({"day": w.day, "H": n["H"], "s": n["s"], "money": float(w.st.hh.m[p.hh[L.me]]), "happy": L.happy})
        L.flags["sum"] = L.flags.get("sum", 0.0) + float(p.H[L.me])
        L.flags["n"] = L.flags.get("n", 0) + 1
        if working(w, L.me):
            L.flags["e"], L.flags["e_n"] = L.flags.get("e", 0.0) + float(p.e[L.me]), L.flags.get("e_n", 0) + 1
        fresh = read_news(L)
        news += fresh
        why = reason(L, fresh) or hungry(L) or lean(L) or first_child(L) or why
        if (w.day - p.birth_day[L.me]) % YEAR == 0:
            L.years.append([round(L.age), L.flags["sum"] / L.flags["n"]])
            L.flags["sum"], L.flags["n"] = 0.0, 0
            L.track[round(L.age)] = {"happy": L.happy, "needs": lately(L), "e": L.hand.effort}
            why = why or yearly_reason(L)
            break
        if why and why["now"]:
            break
        ask = relative_in_need(L)
        if ask:
            break
    news += read_news(L)
    if not L.alive and L.flags.get("n"):
        L.years.append([round(L.age_dead(), 1), L.flags["sum"] / L.flags["n"]])
        L.flags["n"] = 0
    if why and ask is None and L.alive and not p.home[L.me]:
        if why.get("cost"):
            why["text"] = arrival(L, why)
        L.flags["last"] = L.age
        ask = {"kind": "path", "why": why["text"], "title": why["title"], "about": why.get("about"), "board": boards(L)}
    G["marks"][tick + 1] = L
    for old in [k for k in G["marks"] if k > tick + 1 or k < tick + 2 - KEEP]:
        del G["marks"][old]
    return {"tick": tick + 1, "day0": day0, "day1": w.day, "age0": age0, "age1": L.age if L.alive else L.age_dead(), "samples": samples,
            "news": news, "scene": scene(L), "me": me_now(L), "ask": ask, "dead": not L.alive, "years": L.years}


def reason(L, fresh):
    """Is this a day to stop and choose again? Something big happened to you."""
    for e in fresh:
        if e["kind"] == "pair" and e["rel"] == "you":
            return {"now": True, "title": "A home for two", "text": "You share a home, its money and its work now."}
        if e["kind"] == "birth" and e["rel"] in ("son", "daughter"):
            return {"now": True, "title": e["text"], "text": "", "cost": True}
        if e["guest"] and own_home(L):
            return {"now": True, "about": "table", "title": e["text"], "text": "", "cost": True, "guest": e["who"]}
        if e["kind"] == "death" and e["rel"] in ("wife", "husband"):
            return {"now": True, "title": "You are alone again", "text": e["text"] + ". The home is yours to run."}
        if e["kind"] == "leave_home" and e["rel"] == "you":
            return {"now": True, "title": "Your own front door", "text": "You start alone, with little. How do you want to live?"}
        if e["kind"] == "retire" and e["rel"] == "you":
            return {"now": True, "title": "The last day of work", "text": "A pension feeds you now, and your time is yours."}
    return None


def arrival(L, why):
    """What a newborn, or an orphan taken in, changes for you at the effort you had: mouths, care and rest."""
    w, p = L.w, L.w.st.p
    text = f"One more at the table: {w.p_food:.1f} coins a day."
    who = why.get("guest")
    behind = 0 if who is None else int(round(float(p.h[who]) / w.cfg.needs.r_h))
    if behind >= 2:                                     # hunger is a stock (A3): it is fed from the same pot first (A5)
        text += f" {L.names.first(p, who)} comes hungry, {behind} meals behind, and is fed first: {behind * w.p_food:.0f} coins, and you have {float(w.st.hh.m[p.hh[L.me]]):.0f}."
    if who is not None and w.age(np.array([who]))[0] >= w.cfg.care.a_care:
        return text + " Old enough to need no care."
    if not working(w, L.me):
        return text
    with tomorrow(w):
        s = settled(L)
    n = L.hand.effort if L.hand.effort is not None else int(round(10 * float(p.e[L.me])))
    load = w.cfg.care.c0 * float((w.age(Hh.members(w.st, int(p.hh[L.me]))) < w.cfg.care.a_care).sum())
    before, after = round(100 * (1 - float(np.mean(L.recent)))), round(100 * s["rest"][0][n])
    share = round(100 * s["care"][0][n] / load) if load else 0
    text += f" Care tires like work, and {'all' if share >= 98 else f'about {share} %'} of it falls to you." if share >= 1 else " The care falls to the others of the home."
    return text + (f" If you go on working {n}, your rest goes from {before} to {after} %." if before != after else f" If you go on working {n}, your rest stays at {after} %.")


def own_home(L):
    return L.alive and not L.w.st.p.home[L.me]


def hungry(L):
    """Somebody of the home went two days without a meal: stop, and again after 30, 60, then 120 days if it lasts (hunger kills: A7)."""
    since = L.w.day - L.flags.get("hungry", -9999)
    if not own_home(L) or since < L.flags.get("hungry_wait", 30):
        return None
    w, p, f = L.w, L.w.st.p, L.flags
    home, mem = table_of(w, L.me), Hh.members(w.st, int(p.hh[L.me]))
    short = mem[p.h[mem] >= 0.5]
    if not short.size or home["money"] >= home["need"]:      # coins for tomorrow's meals are there: who came in hungry eats now
        return None
    if home["earns"] >= home["need"] and home["hunger"] < w.cfg.needs.h_starve:
        return None                                     # what comes in feeds everybody: it is over by itself
    f["hungry"], f["hungry_wait"] = w.day, 30 if since > YEAR else min(120, 2 * f.get("hungry_wait", 30))
    names = ["you" if i == L.me else L.names.first(p, i) for i in short]
    who = "Everybody here" if short.size == mem.size > 1 else " and ".join(filter(None, [", ".join(names[:-1]), names[-1]]))
    return {"now": True, "about": "table", "title": "Nothing to eat" if short.size == mem.size else "Not enough to eat",
            "text": f"{who[0].upper() + who[1:]} went two days without a meal, and {'no coins are' if home['money'] < 1 else 'not a day of food is'} left. After a few more, each day can kill."}


def lean(L):
    """The coins run out: stop when under 90 days are left, and again under 15. A choice made knowing it is not asked twice."""
    if not own_home(L):
        return None
    f, left = L.flags, table_of(L.w, L.me)["left"]
    if left is None or left >= 120:
        f["short"] = 0
        f["safe"] = f.get("safe", 0) + 1
        if f["safe"] >= 30:
            f["lean"] = 0
        return None
    f["safe"], f["short"] = 0, f.get("short", 0) + 1
    level = lean_level(left)
    if level <= f.get("lean", 0) or f["short"] < 5:      # five days in a row: not one odd day of somebody's work
        return None
    f["lean"] = level
    days = int(left)
    return {"now": True, "about": "table", "title": "The coins are running out" if level == 1 else "The last coins",
            "text": f"This home eats more than it earns. In {days} day{'s' * (days != 1)} there is nothing left, and then hunger."
            if days else "This home eats more than it earns, and no coins are left to fill the gap."}


def lean_level(left):
    return 0 if left is None or left >= 90 else 1 if left >= 15 else 2


def first_child(L):
    """The day a child becomes possible for a couple formed earlier: she turns 20 (A12)."""
    w, p, fc, me = L.w, L.w.st.p, L.w.cfg.family, L.me
    mate = int(p.partner[me])
    if mate < 0 or L.hand.child:
        return None
    mo, fa = (me, mate) if p.sex[me] == 0 else (mate, me)
    if w.day - p.birth_day[mo] != fc.birth_age_min * YEAR:
        return None
    who = "You are" if mo == me else f"{L.names.first(p, mo)} is"
    return {"now": True, "about": "child", "title": "A child?", "text": f"{who} {fc.birth_age_min} today: from now on a child is possible."}


def relative_in_need(L):
    """A close relative of another home goes hungry while yours has coins to spare: would you help? Once a year each."""
    w, p, me, f = L.w, L.w.st.p, L.me, L.flags
    if not own_home(L) or w.day % 5:
        return None
    ids = w.st.alive_ids()
    ids = ids[(p.h[ids] >= 0.5) & (p.hh[ids] != p.hh[me]) & ~p.home[ids]]
    home = None
    for i in ids:
        rel = relation(p, me, int(i))
        asked = f.setdefault("helped", {})
        if not rel or w.day - asked.get(int(i), -YEAR) < YEAR:
            continue
        home = home or table_of(w, me)
        spare = home["money"] - 30 * home["need"]
        theirs = table_of(w, int(i))
        gap = max(theirs["need"] - theirs["earns"], 0.25 * theirs["need"])
        offers = [{"days": d, "coins": round(d * gap, 1)} for d in (30, 90, 365) if d * gap <= spare]
        if offers:
            asked[int(i)] = w.day
            return {"kind": "gift", "who": int(i), "name": L.names.first(p, i), "rel": rel, "n": int(Hh.members(w.st, int(p.hh[i])).size),
                    "money": home["money"], "lasts": home["lasts"], "their": theirs["money"], "offers": offers}
    return None


def give(L, to, coins):
    """A gift between two homes, booked as the engine books the one to a child who leaves (A13, A9.1): nothing is created."""
    hh, p = L.w.st.hh, L.w.st.p
    a, b = int(p.hh[L.me]), int(p.hh[to])
    if not p.alive[to] or a == b or not 0 < coins <= hh.m[a]:
        return
    hh.m[a] -= coins
    hh.acc_given[a] += coins
    hh.m[b] += coins
    hh.acc_brought[b] += coins
    L.story.append({"age": round(L.age, 1), "text": f"You send {coins:.0f} coins to your {relation(p, L.me, to)} {L.names.first(p, to)}", "kind": "gift", "rel": "you"})


def yearly_reason(L):
    """On a birthday: hunger, exhaustion, an empty purse, or simply five quiet years."""
    p = L.w.st.p
    since = L.age - L.flags.get("last", 0.0)
    if since < 2.5 or p.home[L.me]:
        return None
    if p.F[L.me] > 0.8:
        return {"now": False, "about": "twin", "title": "You are worn out", "text": "You wake up tired and go to bed more tired."}
    if since >= (5 if working(L.w, L.me) else 8) and not L.w.cfg.life.R - 2.5 < L.age < L.w.cfg.life.R:
        round_ = int(round(L.age))
        return {"now": False, "title": f"You are {round_}", "text": "Quiet years.", "about": "twin"}
    return None


def open_question(L, q):
    """A question of today, dressed for the page."""
    w, p, N = L.w, L.w.st.p, L.names
    out = {"kind": q["kind"], "key": q["key"]}
    if q["kind"] in ("love", "asked"):
        out["cands"] = [{**{k: c[k] for k in ("id", "age", "wage", "H", "similar", "coins", "things", "kids", "yes")}, "name": N.first(p, c["id"]),
                         "sex": int(p.sex[c["id"]]), "fertile": float(w.cfg.family.birth_age_max - (c["age"] if p.sex[c["id"]] == 0 else L.age))}
                        for c in q["cands"]]
    else:
        kid = q["who"]
        out.update(school_board(w, kid, q["level"], q["dU"]), name=N.first(p, kid), who=kid)
    L.flags["q"] = q
    return out


def note_answer(L, key, value):
    """The journal: what you chose, and what the model would have chosen in your place."""
    q = L.flags.pop("q", None)
    if not q or q["key"] != key:
        return
    N, p = L.names, L.w.st.p
    if q["kind"] in NO_HOLDS and not (value if q["kind"] == "asked" else value is not None):
        for c in q["cands"]:
            L.hand.refused[c["id"]] = L.w.day + NO_HOLDS[q["kind"]] * YEAR
    row = {"age": round(L.age, 1), "kind": q["kind"]}
    if q["kind"] in ("love", "asked"):
        ok = [c for c in q["cands"] if c["yes"] and c["a"] > c["theta"]]
        best = max(ok, key=lambda c: c["a"]) if ok else None
        mine = q["cands"][0]["id"] if q["kind"] == "asked" and value else value if q["kind"] == "love" else None
        row.update(you=N.first(p, mine) if mine is not None and mine is not False else "nobody", model=N.first(p, best["id"]) if best else "nobody",
                   theta=q["cands"][0]["theta"], cands=[{"name": N.first(p, c["id"]), "a": c["a"], "yes": c["yes"], "terms": c["terms"]} for c in q["cands"]])
    else:
        why = school_board(L.w, q["who"], q["level"], q["dU"])["why"]
        row.update(you="yes" if value else "no", model="yes" if why["p"] >= 0.5 else "no", why=why, name=N.first(p, q["who"]), level=q["level"])
    L.journal.append(row)


def note_crossroads(L):
    w, me = L.w, L.me
    if not own_home(L):
        return
    row = {"age": round(L.age, 1), "kind": "path", "purse": L.hand.purse}
    with tomorrow(w):
        if working(w, me):
            terms = effort_terms(w, me)
            U = terms["U"]
            top = max(n for n, u in enumerate(U) if u is not None)
            row.update(terms, you=L.hand.effort, model=int(np.argmax([-INF if u is None else u for u in U])), top=top)
            if L.hand.effort is not None:               # the slider said how long the coins last: the same warning is not given twice
                L.flags["lean"] = lean_level(effort_board(w, me, settled(L))[min(L.hand.effort, top)]["left"])
        child = child_board(w, me)
    if child:
        row.update(child=bool(L.hand.child), why=child["why"])
    if len(row) > 3:                                    # with neither work nor a child to decide, there is nothing to compare
        L.journal.append(row)


def twin(args):
    """The twin's life, year by year: row i, or {"part": true} after `days` more days when it is not reached yet."""
    B, i = GAMES[args["game"]]["baby"], int(args["i"])
    if i >= len(B.rows) and not (B.rows and B.rows[-1]["dead"]):
        B.live(max(1, min(YEAR, int(args.get("days", YEAR)))))
    return B.rows[i] if i < len(B.rows) else {"part": True}


NEED_WORDS = {"h": "food", "F": "rest", "c": "comfort", "s": "savings", "fam": "family"}


def compare(args):
    """You and your twin at the last birthday both have lived: who leads, and what makes the biggest difference today."""
    G = GAMES[args["game"]]
    L, B = G["marks"][int(args["tick"])], G["baby"]
    rows = {round(r["age"]): r for r in B.rows if r["needs"]}
    ages = [a for a in L.track if a in rows]
    if not ages:
        return {}
    a = max(ages)
    you, tw = L.track[a], rows[a]
    gap = {k: float(np.log(you["needs"]["part"][k] / tw["needs"]["part"][k])) for k in NEED_WORDS}
    gap["joy"] = float(np.log(you["needs"]["joy"] / tw["needs"]["joy"]))
    k = max(gap, key=lambda q: abs(gap[q]))
    p = L.w.st.p
    kids = int(((p.mother[: p.n] == L.me) | (p.father[: p.n] == L.me)).sum())
    return {"age": a, "you": you["happy"], "twin": tw["happy"], "need": "joy of work" if k == "joy" else NEED_WORDS[k], "better": gap[k] > 0,
            "same": abs(gap[k]) < 0.01, "full": None if k == "joy" else [you["needs"]["s"][k], tw["needs"]["s"][k]], "key": k,
            "kids": [kids, tw["kids"]], "work": [you["e"], tw["work"]]}


def life_facts(L):
    p, me = L.w.st.p, L.me
    kids = np.flatnonzero((p.mother[: p.n] == me) | (p.father[: p.n] == me))
    return {"happy": L.happy, "age": round(L.age if L.alive else L.age_dead(), 1), "years": L.years, "kids": [L.names.first(p, k) for k in kids],
            "mates": [L.names.first(p, m) for m in dict.fromkeys(L.exes)], "edu": int(p.edu[me]), "story": L.story,
            "cause": next((s["text"] for s in reversed(L.story) if s["rel"] == "you" and s["kind"] == "death"), "")}


def end(args):
    """Your life is over: the two lives side by side. The twin's is what is known of it so far (over = false)."""
    G = GAMES[args["game"]]
    L, B = G["marks"][max(G["marks"])], G["baby"]
    if L.alive:
        raise ValueError("this life is not over")
    over = bool(B.rows and B.rows[-1]["dead"])
    you, tw = life_facts(L), B.facts if over else life_facts(B.twin)
    years = B.twin.flags.get("work", [])
    tw = {**tw, "work": sum(years) / len(years) if years else None}
    you["work"] = 10 * L.flags["e"] / L.flags["e_n"] if L.flags.get("e_n") else None
    if "after" not in G:
        G["after"], G["years"] = L.copy(), 0
    return {"you": you, "twin": tw, "over": over, "edge": you["happy"] - tw["happy"]}


def one_more_year(L):
    """A year of the island without L.me, and who is alive of the line."""
    p = L.w.st.p
    for _ in range(YEAR):
        L.w.step()
    read_news(L)
    line = descendants(p, L.me)
    alive = line[p.alive[line]] if line.size else line
    return {"alive": int(alive.size), "ever": int(line.size), "names": [L.names.first(p, i) for i in alive[:12]]}


def after(args):
    """The island goes on: one more year of your world, and once the twin is dead too, who is left of each line."""
    G = GAMES[args["game"]]
    L, B = G["after"], G["baby"]
    you = one_more_year(L)
    G["years"] += 1
    return {"since": G["years"], "you": you, "twin": B.later(G["years"]), "scene": scene(L)}


def board(args):
    """The crossroads the player asked for."""
    L = GAMES[args["game"]]["marks"][int(args["tick"])]
    return boards(L) if own_home(L) else {}


def journal(args):
    G = GAMES[args["game"]]
    return {"journal": G["marks"][min(int(args.get("tick", 10**9)), max(G["marks"]))].journal}


CALLS = {"deal": deal, "new": new, "grow": grow, "go": go, "twin": twin, "end": end, "after": after, "journal": journal, "nurse": nurse, "board": board, "compare": compare,
         "ping": lambda args: {"ok": True}}


def call(method, args):
    if method not in CALLS:
        raise ValueError(f"unknown call '{method}'")
    return CALLS[method](args or {})
