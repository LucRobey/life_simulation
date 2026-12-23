"""THE KEEPER: every ten years you play one card, a card moves one rule of the island (rules and score: play/KEEPER.md).

The engine decides everything. A card writes a few numbers of the island's own config (cfg), which the systems read
every day; nothing else is touched. Three islands run on the same dice (MODEL A15):
  now    your island, with every card you played
  ghost  its twin for this season: the same island on the day you chose, without this season's card
  wild   the island no keeper ever touched
"""
from __future__ import annotations

import copy

import numpy as np

from .engine import config, world
from lifesim import genetics
from lifesim import households as Hh
from lifesim.luck import hash64, uniform
from lifesim.state import T
from lifesim.systems import births, education, labor, market

try:
    from analysis.names import first_name
except ImportError:                                  # a build without analysis/: a short list
    def first_name(seed, pid, sex):
        names = ("Ada", "Clara", "Elsa", "Ida", "Lena", "Mira", "Nora", "Rosa", "Tilda", "Vera", "Zoe", "Iris"), \
                ("Arlo", "Bruno", "Emil", "Felix", "Hugo", "Jonas", "Leo", "Milo", "Otto", "Remi", "Theo", "Viggo")
        return names[int(sex)][(int(seed) * 31 + int(pid) * 7) % 12]

N0, SEASONS, YEARS, HAND = 110, 8, 10, 3
ETA = 2.0                                            # a small island: bread gets dearer faster with every mouth than in the lab (eta = 1)
WARM = 72                                            # "Fill the island" asks for this happiness
PURSE, INCOME, PASS, OTHERS = 5, 2, 1, 2                        # favours: at the start, each season, for playing nothing; price of three other cards (the game's own rule)
GUESS_POINTS, MISSION_POINTS = 10, 100

# key: (words, decimals, unit, flow over the season?, luck band: what counts as "about the same"; KEEPER.md)
NUMBERS = {
    "people": ("people on the island", 0, "", False, 3),
    "births": ("babies born", 0, "", True, 2),
    "deaths": ("deaths", 0, "", True, 2),
    "starved": ("deaths from hunger", 0, "", True, 1),
    "old": ("people over 65", 0, "", False, 1),
    "bread": ("price of a day's bread", 2, "coins", False, .03),
    "wage": ("a day's pay", 2, "coins", False, .05),
    "purse": ("days of bread saved by the middle home", 1, "days", False, 1.0),
    "work": ("effort at work, out of 100", 0, "", False, 1.0),
    "happy": ("happiness, out of 100", 1, "", False, .4),
    "top": ("share of everything owned by the richest fifth", 0, "%", False, 1.5),
    "scholars": ("diplomas earned", 0, "", True, 1),
    "weds": ("weddings", 0, "", True, 1),
}


class Isle:
    """One island and the numbers of its last season. The logs are read once a year, then emptied."""

    def __init__(self, seed):
        self.w = world(config(N0, malthus={"eta": ETA}), seed)
        self.season = []                              # one dict per year of this season
        self.poor_at = {}                             # child -> was the family in the poorer half when the child was 14?
        self.poor = [0, 0]                            # children of the poorer half who left home: with a diploma, all

    def twin(self):
        return copy.deepcopy(self)

    def year(self):
        """Live one year; say who lives where, and what happened."""
        w = self.w
        p = w.st.p
        before = p.n
        for _ in range(365):
            if w.st.alive_ids().size == 0:
                break
            w.step()
        log, seed = w.log, int(w.seed)
        ev, day0 = log.events, w.day - 365
        name = lambda i: first_name(seed, int(i), int(p.sex[i]))
        news = []
        count = {k: 0 for k in ("births", "deaths", "starved", "scholars", "weds")}
        for d, kind, who, other, value, info in zip(ev["day"], ev["type"], ev["person"], ev["other"], ev["value"], ev["info"]):
            at = round((d - day0) / 365, 3)
            if kind == "birth":
                child = int(who)
                count["births"] += 1
                news.append({"t": at, "k": "born", "id": child, "n": name(child), "of": int(p.mother[child])})
            elif kind == "death":
                hungry = info == "starvation"
                count["deaths"] += 1
                count["starved"] += hungry
                news.append({"t": at, "k": "died", "id": int(who), "n": name(who), "age": int(value), "hungry": hungry})
            elif kind == "pair":
                count["weds"] += 1
                news.append({"t": at, "k": "wed", "id": int(who), "n": name(who), "to": int(other), "m": name(other)})
            elif kind == "school_done":
                count["scholars"] += 1
                news.append({"t": at, "k": "diploma", "id": int(who), "n": name(who)})
            elif kind == "leave_home":
                news.append({"t": at, "k": "leaves", "id": int(who), "n": name(who)})
                if int(who) in self.poor_at and self.poor_at.pop(int(who)):
                    self.poor[1] += 1
                    self.poor[0] += int(p.edu[who]) > 0
        out = self.look()
        y = {k: v[-1] for k, v in log.yearly.items()} if log.yearly else None
        d = log.daily
        if y is not None and y["id"].size:
            n = y["id"].size
            wealth = y["money_pc"] + y["K_pc"]
            s = np.sort(wealth)
            fifth = max(1, n // 5)
            adult = y["age"] >= w.cfg.life.adult_age
            worker = adult & (y["age"] < w.cfg.life.R) & (y["school"] == 0)
            homes = np.unique(y["hh"], return_index=True)[1]
            num = {"people": n, "old": int((y["age"] >= 65).sum()), "bread": float(np.mean(d["p_food"])),
                   "wage": float(y["wage_mean"][worker].mean()) if worker.any() else 0.0,
                   "purse": float(np.median(y["money_pc"][homes])) / max(w.p_food, 1e-9),
                   "work": 100 * float(y["effort_mean"][worker].mean()) if worker.any() else 0.0,
                   "happy": 100 * float(y["H_mean"].mean()), "top": 100 * float(s[-fifth:].sum() / max(s.sum(), 1e-9))}
            mid = np.median(wealth[homes])
            teen = (y["age"] >= 14) & (y["age"] < 15)
            for i, x in zip(y["id"][teen], wealth[teen]):
                self.poor_at[int(i)] = bool(x < mid)
        else:
            num = {k: 0.0 for k in ("people", "old", "bread", "wage", "purse", "work", "happy", "top")}
        num.update(count)
        self.season.append(num)
        log.daily, log.yearly, log.pairs = {}, {}, {}
        for v in log.events.values():
            v.clear()
        out.update(numbers=tidy(num), news=news, poor=list(self.poor), new=int(p.n - before))
        return out

    def look(self):
        """Who lives where: homes [id, condition 0..4], people [id, home, woman?, age, happiness, hungry?, at school?]."""
        w = self.w
        p, hh = w.st.p, w.st.hh
        ids = w.st.alive_ids()
        n = np.bincount(p.hh[ids], minlength=hh.n)
        hids = np.flatnonzero(n)
        each = (hh.m[hids] + hh.K[hids]) / n[hids]
        mid = np.median(each) if hids.size else 1.0
        cond = np.digitize(each / max(mid, 1e-9), (.25, .5, 2, 3))       # a ruin .. a manor: the app's own lines (home_conditions)
        age = w.age(ids)
        return {"year": w.day // 365, "homes": [[int(h), int(c)] for h, c in zip(hids, cond)],
                "people": [[int(i), int(p.hh[i]), int(p.sex[i] == 0), int(a), round(float(p.H[i]), 3), int(p.h[i] > .5), int(p.school[i])]
                           for i, a in zip(ids, age)], "bread": round(float(w.p_food), 3)}

    def sums(self):
        """The season in numbers: flows are added, the others are read in the last year."""
        if not self.season:
            return None
        last = self.season[-1]
        return {k: float(sum(y[k] for y in self.season)) if v[3] else float(last[k]) for k, v in NUMBERS.items()}


def tidy(num):
    return {k: round(float(v), 3) for k, v in num.items()}


# ---------------------------------------------------------------- the rules a card can move: ladders of settings, in order
LADDERS = {
    "land": [{"malthus.N_ref": v} for v in (85, 110, 150, 190)],
    "wages": [{"economy.Phi": v} for v in (1.7, 2.0, 2.5)],
    "pension": [{"economy.pension": v} for v in (.3, .6, 1.0)],
    "care": [{"care.c0": v} for v in (.3, .1)],
    "healer": [{"mortality.a_G": v} for v in (1e-4, 4e-5)],
    "rest": [{"life.R": v} for v in (72, 65, 58)],
    "skill": [{"economy.kappa_S": v} for v in (.2, 1.0, 2.0)],
    "joy": [{"effort.j0": v} for v in (.2, .6)],
    "tools": [{"needs.f_work": v} for v in (.1, .075)],
    "scholars": [{"education.kappa_E": v} for v in (.3, 1.0)],
    "storks": [{"family.p_max": v} for v in (.2, .5, 1.0)],
}
MORE_MOUTHS = "More mouths share the same land, so bread gets dearer."

# id: ladder, step, cost in favours (negative: you are given some), title, what it does, the setting in words,
#     asks (the numbers the bet can be about), chain = (number, which way we expect it, why)
CARDS = {
    "land": ("land", 1, 3, "Clear the wild wood", "The land can feed more people.", "Feeds {} people", ("work", "people"), (
        ("bread", -1, "The same mouths share more land, so bread gets cheaper."),
        ("work", -1, "When bread is cheap, the next coin matters less. People ease off."),
        ("births", 1, "One more plate on the table costs less, so more couples dare a child."),
        ("people", 1, "Slowly the island fills up again."))),
    "wood": ("land", -1, -3, "Let the wood grow back", "The land can feed fewer people.", "Feeds {} people", ("starved", "bread"), (
        ("starved", 1, "The same mouths share less land. Homes with no savings cannot buy bread any more."),
        ("people", -1, "Fewer people are left."),
        ("bread", 1, "That brings the price back down, but not all the way: hunger did the balancing."))),
    "wages": ("wages", 1, 3, "Boats full of orders", "The mainland pays more for a day's work.", "Base pay {} coins", ("work", "top"), (
        ("wage", 1, "Every day of work brings more coins."),
        ("work", -1, "With enough coins, rest is worth more than the next one. People ease off."),
        ("births", 1, "Homes with savings dare more children."),
        ("bread", 1, MORE_MOUTHS),
        ("top", -1, "Homes that live from their work gain the most, so the richest fifth holds a smaller part."))),
    "slump": ("wages", -1, -3, "The boats stay away", "The mainland pays less for a day's work.", "Base pay {} coins", ("work", "starved"), (
        ("wage", -1, "Every day of work brings fewer coins."),
        ("work", 1, "People work harder to make up for it."),
        ("starved", 1, "It is not enough for the poorest homes."),
        ("bread", -1, "Fewer mouths are left, so bread gets cheaper."))),
    "soup": ("pension", 1, 2, "Thick soup for the old", "Everyone who has retired gets a bigger pension.", "{} of a base wage", ("top", "work"), (
        ("purse", 1, "Homes with an old person can put coins aside."),
        ("work", 0, "Workers do not look that far ahead, so they work about as much as before."),
        ("top", -1, "The homes at the bottom hold more, so the richest fifth holds a smaller part."))),
    "thin": ("pension", -1, -4, "Thin soup for the old", "Everyone who has retired gets a smaller pension.", "{} of a base wage", ("happy", "bread"), (
        ("starved", 1, "An old person with no savings can no longer buy bread."),
        ("old", -1, "Few people grow old now."),
        ("bread", -1, "Fewer mouths share the land, so bread gets cheaper for everyone else."),
        ("happy", 1, "The people who are left feel better. An average forgets the dead."))),
    "nursery": ("care", 1, 2, "A village nursery", "Looking after a child takes a third of the effort.", "Effort per child: {}", ("work", "bread"), (
        ("births", 1, "A child takes less out of its parents, so more are born."),
        ("work", 1, "Hands freed from care go back to paid work."),
        ("bread", 1, MORE_MOUTHS),
        ("purse", -1, "More plates and dearer bread: less is saved."))),
    "healer": ("healer", 1, 1, "A healer moves in", "At every age, people die less often of old age.", "{} of the old risk", ("happy", "bread"), (
        ("old", 1, "More people grow old."),
        ("bread", 1, MORE_MOUTHS),
        ("work", 1, "Dearer bread means harder work."),
        ("happy", -1, "Living longer is not the same as living better: this happiness only counts how a day feels."))),
    "rest": ("rest", 1, 1, "Rest your bones", "People stop working seven years sooner.", "Retire at {}", ("top", "happy"), (
        ("purse", -1, "A pension is less than a wage, and it starts sooner."),
        ("top", 1, "Those who still earn pull away from those who have stopped."),
        ("happy", 0, "More rest, thinner purses: the average day hardly changes."))),
    "toil": ("rest", -1, -2, "A few more harvests", "People stop working seven years later.", "Retire at {}", ("top", "happy"), (
        ("purse", 1, "Seven more years of wages instead of a pension."),
        ("top", -1, "Older homes keep earning, so the richest fifth holds a smaller part."),
        ("happy", 0, "More coins, more tired bones: the average day hardly changes."))),
    "craft": ("skill", 1, 3, "Pay the craft", "A skilled day's work is paid much better.", "Full skill: +{} base wages", ("top", "purse"), (
        ("wage", 1, "Every bit of skill now brings more coins."),
        ("purse", 1, "Homes put more aside."),
        ("top", -1, "Nearly everyone learns by working, so nearly everyone gains. The gap does not grow."))),
    "same": ("skill", -1, -2, "Same pay for all", "Skill hardly changes what a day's work is paid.", "Full skill: +{} base wages", ("top", "starved"), (
        ("wage", -1, "The skilled lose their bonus and nobody else gains it: the average pay falls."),
        ("work", -1, "Working hard no longer builds a better wage, so people ease off."),
        ("starved", 1, "The poorest homes fall short of bread."),
        ("people", -1, "The island empties."),
        ("top", 0, "Equal pay does not make equal homes: what the richest fifth owns hardly moves."))),
    "tools": ("tools", 1, 4, "Better tools", "Work tires people a quarter less.", "Tiredness a day: {}", ("births", "bread"), (
        ("work", 1, "A day's work tires less, so people choose to do much more of it."),
        ("births", 1, "Rested parents have room for one more child."),
        ("bread", 1, MORE_MOUTHS),
        ("happy", 1, "Even so, a day feels better."))),
    "songs": ("joy", 1, 4, "Songs in the fields", "Work becomes a pleasure for those who love it.", "Joy up to {}", ("births", "work"), (
        ("work", 1, "Work is a pleasure, so people do more of it."),
        ("happy", 1, "In this model joy at work lifts the whole day."),
        ("births", 0, "A child costs what it did before, so about as many are born."))),
    "letters": ("scholars", 1, 2, "The mainland hires scholars", "Each diploma is paid three times as much.", "Diploma: +{} base wages", ("work", "top"), (
        ("scholars", 1, "A diploma pays more, so more families choose school."),
        ("work", -1, "Those who studied earn enough with less effort."),
        ("top", 1, "Homes with diplomas pull away from the others."))),
    "storks": ("storks", 1, 1, "Storks on every roof", "Couples who want a child have one twice as soon.", "Up to {} births a year", ("happy", "top"), (
        ("births", 1, "Couples who want a child wait less."),
        ("bread", 1, MORE_MOUTHS),
        ("purse", -1, "More plates on each table: less is saved."),
        ("top", 1, "Big families split what they own between more people, so the gap between persons grows."),
        ("happy", 0, "Poorer tables, but parents enjoy their children: the average day hardly changes."))),
    "wait": ("storks", -1, -1, "No hurry, storks", "Couples who want a child wait longer.", "Up to {} births a year", ("bread", "top"), (
        ("births", -1, "Couples who want a child wait longer."),
        ("bread", -1, "Fewer mouths share the land, so bread gets cheaper."),
        ("purse", 1, "Fewer plates on each table: more is saved."),
        ("top", -1, "Smaller families split what they own less, so the gap between persons shrinks."))),
}

# goal: value(game) and the three stars' lines; zero = what an island without a keeper reaches (measured, KEEPER.md)
MISSIONS = {
    "full": ("Fill the island", "Have as many people as you can at the end, and keep their happiness at 72 or more.", "people", 1, (150, 190, 230), 108),
    "fed": ("No empty bowls", "Let as few people as you can die of hunger, in all your years.", "starved", -1, (14, 9, 5), 17),
    "equal": ("A fairer island", "Make the richest fifth of the people own a smaller part of everything.", "top", -1, (37, 34, 31), 40),
    "glad": ("Glad to be here", "Make the average day on the island a happy one.", "happy", 1, (75, 79, 83), 72.7),
}


def place(rules, card):
    """Where this card would put its ladder, or None at the end of it."""
    ladder, step = CARDS[card][:2]
    i = rules[ladder] + step
    return i if 0 <= i < len(LADDERS[ladder]) else None


START = {name: next(i for i, s in enumerate(steps) if all(config(N0)[k.split(".")[0]][k.split(".")[1]] == v for k, v in s.items()))
         for name, steps in LADDERS.items()}


def apply(cfg, ladder, i):
    for key, value in LADDERS[ladder][i].items():
        section, name = key.split(".")
        cfg[section][name] = value


def say_setting(card, before, after):
    """The setting of a ladder in the words of the card: [words, before, after, words]."""
    ladder, words = CARDS[card][0], CARDS[card][5]

    def value(i):
        v = list(LADDERS[ladder][i].values())[0]
        return f"{v / 1e-4:.0%}" if ladder == "healer" else f"{v:.0%}" if ladder == "pension" else f"{v:g}"
    head, tail = words.split("{}")
    return [head, value(before), value(after), tail]


class Game:
    def __init__(self, seed, mission):
        self.seed, self.mission = int(seed), mission
        self.now = Isle(seed)
        self.rules = dict(START)
        self.season, self.purse = 0, PURSE - INCOME
        self.points, self.right, self.played, self.hist = 0, 0, [], []
        self.first = self.now.year()                   # the first year: the settlers find their feet
        self.start = self.now.sums()
        self.start_hunger = 0
        self.now.season, self.now.poor = [], [0, 0]
        self.wild = None                               # born when the first ghost has lived its ten years
        self.wild_years = []
        self.deal()

    # ---- a season
    def deal(self):
        """The messenger brings three cards of three different ladders, the same for the same seed and choices so far."""
        self.season += 1
        self.purse += INCOME
        self.card = self.guess = None
        self.ghost = self.now.twin()
        self.ghost.season, self.now.season = [], []
        self.sent_back = False
        self.draw(self.played[-1]["hand"] if self.played else [])

    def others(self):
        """Send the messenger back for three other cards, once a season."""
        if self.sent_back or self.card is not None or self.purse < OTHERS:
            raise ValueError("the messenger cannot go back now")
        self.purse -= OTHERS
        self.sent_back = True
        self.draw(self.hand)
        return self.table()

    def draw(self, last):
        can = [c for c in CARDS if place(self.rules, c) is not None]
        u = uniform(hash64(self.seed, self.season, np.arange(len(CARDS)), 77 + self.sent_back))
        can.sort(key=lambda c: u[list(CARDS).index(c)])
        can.sort(key=lambda c: c in last)              # new faces first
        hand, seen = [], set()
        for test in (lambda c: CARDS[c][2] > 0, lambda c: CARDS[c][2] > 0, lambda c: True, lambda c: True):
            for c in can:
                if len(hand) < HAND and c not in hand and CARDS[c][0] not in seen and test(c):
                    hand.append(c)
                    seen.add(CARDS[c][0])
                    break
        if not any(CARDS[c][2] <= self.purse for c in hand):       # at least one card you can afford
            cheap = [c for c in can if CARDS[c][2] <= self.purse and CARDS[c][0] not in seen]
            if cheap:
                hand[-1] = cheap[0]
        self.hand = hand

    def ask(self, card):
        """The number the bet is about: one of the card's two, picked by the seed."""
        pair = CARDS[card][6] if card else ("happy", "people")
        return pair[int(hash64(self.seed, self.season, 5) % np.uint64(len(pair)))]

    def table(self):
        cards = []
        for c in self.hand:
            ladder, step, cost, title, what = CARDS[c][:5]
            cards.append({"id": c, "title": title, "what": what, "cost": cost, "can": cost <= self.purse, "ladder": ladder,
                          "set": say_setting(c, self.rules[ladder], place(self.rules, c)), "ask": self.question(c)})
        return {"season": self.season, "of": SEASONS, "purse": self.purse, "cards": cards, "pass": PASS, "others": None if self.sent_back or self.purse < OTHERS else OTHERS, "points": self.points,
                "year": self.now.w.day // 365, "mission": self.progress(), "ask0": self.question(None)}

    def question(self, card):
        key = self.ask(card)
        words, dec, unit, flow, band = NUMBERS[key]
        before = self.hist[-1][key] if self.hist else None if flow else self.start[key]
        return {"key": key, "words": words, "dec": dec, "unit": unit, "flow": flow, "band": band, "before": before}

    def play(self, card, guess):
        if self.card is not None:
            raise ValueError("this season's card is already on the table")
        if guess not in (-1, 0, 1):
            raise ValueError("a bet is -1, 0 or 1")
        if card is None:
            self.purse += PASS
        else:
            if card not in self.hand or CARDS[card][2] > self.purse:
                raise ValueError("this card is not in your hand, or you cannot afford it")
            self.purse -= CARDS[card][2]
            ladder = CARDS[card][0]
            old = self.now.w.cfg.copy()
            self.rules[ladder] = place(self.rules, card)
            apply(self.now.w.cfg, ladder, self.rules[ladder])
            self.why = maths(self.now, old, card)
        if card is None:
            self.why = None
        self.card, self.guess = card or "", int(guess)
        return {"purse": self.purse, "why": self.why}

    def year(self, who):
        if who == "now":
            if self.card is None or len(self.now.season) >= YEARS:
                raise ValueError("choose a card first")
            isle = self.now
        elif who == "ghost":
            isle = self.ghost
            if len(isle.season) >= YEARS:
                raise ValueError("the twin has lived its ten years")
        else:
            isle = self.wild
            if isle is None or len(self.wild_years) >= SEASONS * YEARS:
                raise ValueError("no years left to live")
        out = isle.year()
        if who == "ghost" and self.season == 1 and len(isle.season) == YEARS:     # nobody has touched it yet: the wild island goes on from here
            self.wild = isle.twin()
            self.wild_years = list(isle.season)
        if who == "wild":
            self.wild_years.append(isle.season[-1])
        out["left"] = YEARS - len(isle.season)
        return out

    # ---- what came of it
    def result(self, ghost=True):
        """The season on your island against its twin: the bet, the chain, the mission; then the next hand."""
        mine = self.now.sums()
        twin = self.ghost.sums() if ghost else mine
        card, key = self.card, self.ask(self.card or None)
        band = NUMBERS[key][4]
        delta = mine[key] - twin[key]
        truth = side(delta, band)
        right = bool(card) and truth == self.guess         # letting them be is no bet: the twin is the same island
        won = GUESS_POINTS * right
        self.points, self.right = self.points + won, self.right + right
        chain = []
        for k, sign, why in (CARDS[card][7] if card else ()):
            s = side(mine[k] - twin[k], NUMBERS[k][4])
            chain.append({"key": k, "words": NUMBERS[k][0], "dec": NUMBERS[k][1], "unit": NUMBERS[k][2], "flow": NUMBERS[k][3], "why": why,
                          "mine": mine[k], "twin": twin[k], "held": "yes" if s == sign else "small" if s == 0 else "no", "sign": s})
        self.hist.append(mine)
        self.played.append({"season": self.season, "card": card, "title": CARDS[card][3] if card else "Let them be", "right": bool(right),
                            "key": key, "words": NUMBERS[key][0], "delta": delta, "hand": self.hand})
        out = {"ask": self.question_of(key), "mine": mine[key], "twin": twin[key], "delta": delta, "truth": truth, "guess": self.guess,
               "right": bool(right), "won": won, "points": self.points, "chain": chain, "tests": TESTS.get(card, {}).get(key), "why": self.why,
               "all": {k: [mine[k], twin[k], side(mine[k] - twin[k], v[4]), v[0], v[1], v[2]] for k, v in NUMBERS.items()},
               "last": self.season >= SEASONS, "mission": self.progress()}
        if not out["last"]:
            self.deal()
            out["table"] = self.table()
        return out

    def question_of(self, key):
        words, dec, unit, flow, band = NUMBERS[key]
        return {"key": key, "words": words, "dec": dec, "unit": unit, "flow": flow, "band": band}

    def value(self, hist):
        """The mission's number: hunger deaths add up over all your years, the others are read in the last year."""
        key = MISSIONS[self.mission][2]
        if key == "starved":
            return float(sum(h[key] for h in hist))
        return float((hist[-1] if hist else self.start)[key])

    def progress(self, hist=None):
        name, text, key, way, lines, zero = MISSIONS[self.mission]
        hist = self.hist if hist is None else hist
        v = self.value(hist)
        stars = sum(way * (v - line) >= 0 for line in lines)
        happy = (hist[-1] if hist else self.start)["happy"]
        kept = self.mission != "full" or happy >= WARM
        done = max(0.0, min(1.0, (v - zero) / (lines[2] - zero)))
        return {"id": self.mission, "name": name, "text": text, "words": NUMBERS[key][0], "unit": NUMBERS[key][2], "value": v, "lines": lines, "way": way,
                "stars": stars if kept else 0, "kept": kept, "points": round(MISSION_POINTS * done) if kept else 0, "zero": zero, "happy": happy, "warm": WARM}

    def end(self):
        """Your island and the one no keeper ever touched, 80 years later."""
        m = self.progress()
        wild = [{k: float(sum(y[k] for y in ys)) if v[3] else float(ys[-1][k]) for k, v in NUMBERS.items()}
                for ys in (self.wild_years[i:i + YEARS] for i in range(0, len(self.wild_years), YEARS))]
        twin = self.progress(wild) if len(self.wild_years) >= SEASONS * YEARS else None
        keys = ("people", "happy", "top", "bread", "work")
        return {"mission": m, "points": self.points, "right": self.right, "of": SEASONS, "total": m["points"] + self.points,
                "best": MISSION_POINTS + SEASONS * GUESS_POINTS, "wild": twin and {"value": twin["value"], "stars": twin["stars"]},
                "wild_left": SEASONS * YEARS - len(self.wild_years),
                "both": twin and [[NUMBERS[k][0], NUMBERS[k][1], NUMBERS[k][2], self.hist[-1][k], wild[-1][k]] for k in keys],
                "played": [{k: v for k, v in p.items() if k != "hand"} for p in self.played],
                "scene": self.wild.look() if twin else None, "poor": self.now.poor}


def side(delta, band):
    return 0 if abs(delta) < band - 1e-9 else 1 if delta > 0 else -1


# ---------------------------------------------------------------- "Why?": the equation a card moves, with someone's real numbers
def maths(isle, old, card):
    """Each line is a rule of docs/MODEL.md computed twice by the engine's own function: before the card, and after."""
    w, new = isle.w, isle.w.cfg
    p, hh = w.st.p, w.st.hh
    ids = w.st.alive_ids()
    age = w.age(ids)
    ladder = CARDS[card][0]
    f = lambda x, d=2: f"{x:.{d}f}"
    who = lambda i: first_name(int(w.seed), int(i), int(p.sex[i]))
    n = ids.size
    price = market.food_price(old, n)
    lines, person = [], ""
    workers = ids[(age >= 18) & (age < 55) & (p.school[ids] == 0)]
    mid = int(workers[np.argsort(p.wage[workers], kind="stable")[workers.size // 2]]) if workers.size else None

    def add(name, rule, a, b, d=2, unit=""):
        lines.append({"name": name, "rule": rule, "before": f(a, d) + unit, "after": f(b, d) + unit})

    def effort(cfg):
        """The effort with the best utility (A6), for the middle worker."""
        i = np.array([mid])
        grid = np.linspace(0, 1, cfg.effort.n_levels)
        om = labor.need_weights(cfg, p.traits[i], genetics.desire(p.genome[i]), np.ones(1, bool))["F"]
        U = labor.effort_utilities(cfg, hh.lam[p.hh[i]], p.S[i], p.traits[i], w.age(i), grid, care=p.care[i], omega_F=om, edu=p.edu[i])
        return float(grid[int(U[0].argmax())])

    def child():
        """A couple who could have a child today: the terms of their decision (A12)."""
        women = ids[(p.sex[ids] == 0) & (p.partner[ids] >= 0) & (age >= 20) & (age <= 40)]
        if not women.size:
            return None
        kids = Hh.living_children(w.st)
        i = women[np.argsort(np.abs(kids[women] - 1), kind="stable")[:1]]
        par = np.vstack([i, p.partner[i]])
        def terms(cfg):
            joy, food, care = births.birth_utility_terms(cfg, hh.lam[p.hh[i]], market.food_price(cfg, n), kids[par],
                                                         genetics.desire(p.genome[par.ravel()]).reshape(par.shape), p.traits[par], p.S[par],
                                                         w.age(par.ravel()).reshape(par.shape), p.care[par], p.edu[par])
            return float(joy[0]), float(food[0]), float(care[0]), 365 * float(births.birth_probability(cfg, joy - food + care)[0])
        return f"{who(i[0])} and {who(p.partner[i[0]])}, {int(kids[i[0]])} child{'' if kids[i[0]] == 1 else 'ren'}", terms(old), terms(new)

    if ladder == "land":
        lines.append({"name": "people the land feeds", "rule": "N_ref", "before": f(old.malthus.N_ref, 0), "after": f(new.malthus.N_ref, 0)})
        add("price of a day's bread", f"p = p₀ (N / N_ref)^η, with N = {n} people", price, market.food_price(new, n))
        person = "The price of bread is one rule: the more mouths per piece of land, the dearer."
    if ladder in ("wages", "skill", "scholars") and mid is not None:
        S, E, e = float(p.S[mid]), int(p.edu[mid]), float(p.e[mid])
        if ladder == "scholars":
            e = e or .5
            for lvl, label in ((0, "pay without a diploma"), (1, "pay with a diploma")):
                add(label, "w = Φ p₀ (1 + κS·S + κE·E)(0.5 + 0.5 e)", labor.wage(old, S, lvl, e), labor.wage(new, S, lvl, e))
            person = f"With the skill of {who(mid)}, the worker in the middle (S = {f(S)}, effort e = {f(e, 1)})."
        else:
            add(f"{who(mid)}'s pay today", "w = Φ p₀ (1 + κS·S + κE·E)(0.5 + 0.5 e)", labor.wage(old, S, E, e), labor.wage(new, S, E, e))
            person = f"{who(mid)} is the worker in the middle: skill S = {f(S)}, {'a diploma' if E else 'no diploma'}, effort e = {f(e, 1)}."
        add("effort that suits them best", "the e with the highest utility: pay + learning + joy − tiredness", effort(old), effort(new), 1)
    if ladder in ("tools", "joy") and mid is not None:
        k = float(old.needs.k0 * (1.5 - p.traits[mid, T["D"]]))
        person = f"{who(mid)} is the worker in the middle."
        if ladder == "tools":
            add("tiredness after full days", f"F* = (f_work / r_rest) k (e + care), with k = {f(k)}, e = 1", float(labor.fatigue_star(old, k, 1.0, 0.0)), float(labor.fatigue_star(new, k, 1.0, 0.0)))
        else:
            g = float(p.traits[mid, T["G"]])
            add("happiness times", f"1 + j₀ G e, with G = {f(g)}, e = 1", 1 + old.effort.j0 * g, 1 + new.effort.j0 * g)
        add("effort that suits them best", "the e with the highest utility: pay + learning + joy − tiredness", effort(old), effort(new), 1)
    if ladder == "pension":
        a, b = (c.economy.pension * c.economy.Phi for c in (old, new))
        add("pension, in days of bread", "pension × Φ", a, b)
        lines.append({"name": "what one person eats", "rule": "1 day of bread", "before": "1.00", "after": "1.00"})
        person = f"{int((age >= old.life.R).sum())} people live on a pension today. Below 1.00 a pension alone does not feed you."
    if ladder == "rest":
        a, b = (int(((age >= 18) & (age < c.life.R)).sum()) for c in (old, new))
        add("people of working age", "18 ≤ age < R", a, b, 0)
        add("people on a pension", "age ≥ R", (age >= old.life.R).sum(), (age >= new.life.R).sum(), 0)
        if mid is not None:
            person = f"A pension is {f(old.economy.pension * old.economy.Phi * price)} coins a day; {who(mid)}, the worker in the middle, earns {f(p.wage[mid])}."
    if ladder == "healer":
        from lifesim.systems.spending import death_within_year
        for a in (60, 75, 90):
            add(f"risk of dying this year at {a}", "1 − exp(−(a_G / b_G) e^(b_G·age) (e^b_G − 1))", 100 * death_within_year(old, a), 100 * death_within_year(new, a), 1, "%")
    if ladder in ("care", "storks", "tools"):
        c = child()
        if c:
            name, a, b = c
            if ladder == "care":
                add("joy of one more child", "present value, both parents", a[0], b[0])
                add("cost of its bread", "λ p, over 18 years", -a[1], -b[1])
            if ladder != "storks":
                add("cost of caring for it", "best day lost, 13 years", a[2], b[2])
            add("children a year they would have", "p_max / (1 + e^(−(joy + bread + care) / s_b))", a[3], b[3])
            person = (person + " " if person else "") + f"The couple: {name}."
    return {"lines": lines, "person": person}


def measure(seeds=range(1, 7), show=print):
    """python -m play.keeper: every card alone on test islands (a settled island of year 10, then ten years with the card
    and without). Prints the table of KEEPER.md, and TESTS: how often each number of a bet went down, stayed, went up."""
    diff = {}
    for seed in seeds:
        base = Isle(seed)
        for _ in range(YEARS):
            base.year()
        base.season = []
        plain = base.twin()
        for _ in range(YEARS):
            plain.year()
        zero = plain.sums()
        for card in CARDS:
            isle = base.twin()
            apply(isle.w.cfg, CARDS[card][0], place(START, card) if place(START, card) is not None else START[CARDS[card][0]])
            for _ in range(YEARS):
                isle.year()
            got = isle.sums()
            for k in NUMBERS:
                diff.setdefault((card, k), []).append(got[k] - zero[k])
    tests = {c: {k: [sum(side(d, NUMBERS[k][4]) == s for d in diff[c, k]) for s in (-1, 0, 1)] for k in CARDS[c][6]} for c in CARDS}
    show("| card | " + " | ".join(NUMBERS) + " |\n|---" * 1 + "|---" * len(NUMBERS) + "|")
    for c in CARDS:
        show(f"| {CARDS[c][3]} | " + " | ".join(f"{np.mean(diff[c, k]):+.{max(1, v[1])}f} ± {np.std(diff[c, k], ddof=1):.{max(1, v[1])}f}" for k, v in NUMBERS.items()) + " |")
    show("TESTS = " + repr(tests))
    return {f"{c}.{k}": v for (c, k), v in diff.items()}


# printed by measure(): [lower, about the same, higher] on six test islands
TESTS = {
    "land": {"work": [6, 0, 0], "people": [0, 1, 5]},
    "wood": {"starved": [0, 0, 6], "bread": [0, 0, 6]},
    "wages": {"work": [6, 0, 0], "top": [3, 3, 0]},
    "slump": {"work": [0, 3, 3], "starved": [0, 1, 5]},
    "soup": {"top": [6, 0, 0], "work": [1, 5, 0]},
    "thin": {"happy": [0, 0, 6], "bread": [6, 0, 0]},
    "nursery": {"work": [0, 0, 6], "bread": [0, 1, 5]},
    "healer": {"happy": [5, 1, 0], "bread": [0, 1, 5]},
    "rest": {"top": [1, 2, 3], "happy": [0, 5, 1]},
    "toil": {"top": [4, 2, 0], "happy": [0, 6, 0]},
    "craft": {"top": [3, 3, 0], "purse": [0, 0, 6]},
    "same": {"top": [1, 4, 1], "starved": [0, 0, 6]},
    "tools": {"births": [0, 0, 6], "bread": [0, 0, 6]},
    "songs": {"births": [1, 5, 0], "work": [0, 0, 6]},
    "letters": {"work": [6, 0, 0], "top": [0, 3, 3]},
    "storks": {"happy": [2, 4, 0], "top": [0, 3, 3]},
    "wait": {"bread": [6, 0, 0], "top": [6, 0, 0]},
}


# ---------------------------------------------------------------- the page's calls
GAMES = {}


def call(method, args):
    if method == "ping":
        return {"ok": True}
    if method == "missions":
        return {"missions": [{"id": k, "name": v[0], "text": v[1]} for k, v in MISSIONS.items()], "seasons": SEASONS, "years": YEARS}
    if method == "new":
        mission = args.get("mission") or list(MISSIONS)[int(args["seed"]) % len(MISSIONS)]
        if mission not in MISSIONS:
            raise ValueError("no such mission")
        g = Game(int(args["seed"]), mission)
        gid = str(args.get("id") or f"{g.seed}-{mission}-{len(GAMES)}")
        while len(GAMES) >= 4:                         # a browser tab keeps one; the server keeps the last few
            GAMES.pop(next(iter(GAMES)))
        GAMES[gid] = g
        return {"id": gid, "scene": g.first, "table": g.table(), "n0": N0}
    g = GAMES.get(str(args.get("id")))
    if g is None:
        raise KeyError("this island is gone: start a new one")
    if method == "mission":                            # chosen on the cover, while the island already lives
        if args["mission"] not in MISSIONS or g.played or g.card is not None:
            raise ValueError("the mission is chosen before the first card")
        g.mission = args["mission"]
        return g.table()
    if method == "others":
        return g.others()
    if method == "play":
        return g.play(args.get("card") or None, int(args["guess"]))
    if method == "year":
        return g.year(args["who"])
    if method == "result":
        return g.result()
    if method == "end":
        return g.end()
    raise ValueError(f"unknown method '{method}'")


if __name__ == "__main__":
    measure()
