"""One life (play/LIFE.md): the twin is the untouched engine, a hand changes one person's choices, a game can be played."""
import json

import numpy as np
import pytest

from play import life                                     # first: it finds the engine (src/lifesim)
from keeper.engine import config, world
from lifesim.systems import births, education, pairing, spending, work

SEED, ME = 22, 14                                             # she leaves home at 18 and never studies


def same(a, b):
    """Every array of two worlds, bit for bit."""
    for ta, tb in ((a.st.p, b.st.p), (a.st.hh, b.st.hh)):
        assert ta.n == tb.n
        for name in ta._fields:
            assert np.array_equal(getattr(ta, name)[: ta.n], getattr(tb, name)[: tb.n]), name
    assert a.day == b.day and a.p_food == b.p_food


@pytest.fixture(scope="module")
def born():                                                # with the game's own rule: close kin never meet
    return life.to_eighteen(life.found(SEED), ME)


def start(w, hand=None):
    L = life.Life(w, ME, hand).copy()
    L.names, L.story, L.exes, L.journal, L.years, L.flags, L.track = life.Names(SEED), [], (), [], [], {}, {}
    return L


def test_twin_is_the_plain_engine_and_an_empty_hand_changes_nothing(monkeypatch):
    monkeypatch.setattr(life, "KIN_NEVER_MEET", False)
    w = life.to_eighteen(life.found(SEED), ME)
    twin, idle = start(w), start(w, life.Hand(ME))
    plain = world(config(life.N0), SEED)
    days = w.day + 900
    while plain.day < days:
        plain.step()
    while twin.w.day < days:
        twin.step()
        idle.step()
    same(plain, twin.w)
    same(plain, idle.w)


def siblings_or_parent(p, a, b):
    """The same rule, written again without the game's code."""
    pa, pb = ({int(x) for x in (p.mother[i], p.father[i]) if x >= 0} for i in (a, b))
    return bool(pa & pb) or a in pb or b in pa


def test_close_kin_never_pair_and_the_twin_is_the_engine_with_only_that_rule():
    """Island 6 over 45 years: an engine whose pairing drops kin from the people met, and nothing else, is the twin's world."""
    w, plain = life.found(6), world(config(life.N0), 6)
    meet = plain.luck.meet
    plain.luck.meet = lambda i, pool, k: meet(i, np.array([j for j in pool if not siblings_or_parent(plain.st.p, i, j)], dtype=pool.dtype), k)
    couples = 0
    for _ in range(45 * 365):
        w.step()
        plain.step()
        for e in w.log.take():
            if e["type"] == "pair":
                couples += 1
                assert not siblings_or_parent(w.st.p, e["person"], e["other"])
    same(w, plain)
    assert couples > 20


def test_no_death_by_hunger_without_a_warning(born):
    """Never working: the coins are said to run out, then hunger is said, and there are days left to act after each."""
    L = start(born, life.Hand(ME))
    L.hand.effort, L.hand.love, L.hand.child, stops = 0, False, False, []
    while L.alive and L.w.day < born.day + 5 * 365:
        L.step()
        for name in ("lean", "hungry"):
            if L.alive and getattr(life, name)(L):
                stops.append((name, L.w.day))
                if name == "hungry" and L.hand.effort == 0:
                    assert L.w.st.p.h[ME] < L.w.cfg.needs.h_starve       # not in danger yet
                    L.hand.effort = life.boards(L)["least"]              # the level marked on the slider: it must save her
    said = [s[0] for s in stops]
    assert L.alive and said[0] == "lean" and said.count("hungry") == 1
    assert stops[said.index("hungry")][1] - stops[0][1] >= 30        # a month at least between the first word and the empty table


def test_a_gift_moves_coins_and_creates_none(born):
    L = start(born, life.Hand(ME))
    L.hand.effort, L.hand.love, L.hand.child = 5, False, False
    for _ in range(300):
        L.step()
    p, hh = L.w.st.p, L.w.st.hh
    to, total = int(p.mother[ME]), hh.m.sum()
    before = float(hh.m[p.hh[ME]])
    life.give(L, to, before / 2)
    assert hh.m[p.hh[ME]] == before / 2 and hh.m.sum() == pytest.approx(total)
    for _ in range(400):                                      # the ledger every day, the home's year at new year
        L.step()


def test_choices_change_the_life_and_only_through_the_hand(born):
    real = (work.softmax_pick, births.birth_utility, births.rested, spending.household_terms, education.enrol_utility, pairing.choose_with)
    hands = []
    for effort, purse in ((0, "model"), (10, "model"), (10, "save")):
        L = start(born, life.Hand(ME))
        L.hand.effort, L.hand.purse, L.hand.love, L.hand.child = effort, purse, False, False
        for _ in range(500):
            L.step()
        p = L.w.st.p
        assert p.partner[ME] < 0                              # nobody was let in
        hands.append((float(p.S[ME]), float(L.w.st.hh.m[p.hh[ME]]), int(round(10 * p.e[ME]))))
    assert hands[0][2] == 0 and hands[1][2] >= 5
    assert hands[1][0] > hands[0][0] and hands[2][1] > hands[1][1]          # work teaches, saving saves
    assert real == (work.softmax_pick, births.birth_utility, births.rested, spending.household_terms, education.enrol_utility, pairing.choose_with)


def bot(a):
    """A simple player: works at 5, says yes to the first who agrees, one child, schools everybody."""
    if a["kind"] == "love":
        return next((c["id"] for c in a["cands"] if c["yes"]), None)
    return True


def test_a_game_from_the_cards_to_a_wedding_or_forty():
    cards = life.call("deal", {"deal": 3})["cards"]
    assert len(cards) == 3 and len({c["seed"] for c in cards}) == 3
    g = life.call("new", {"seed": SEED, "me": ME})["game"]
    while not life.call("grow", {"game": g})["ready"]:
        pass
    tick, args, kinds = 0, {}, set()
    for _ in range(25):
        out = life.call("go", {"game": g, "tick": tick, "hand": {"effort": 5, "child": True}, **args})
        json.dumps(out, allow_nan=False)
        again = life.call("go", {"game": g, "tick": tick, "hand": {"effort": 5, "child": True}, **args})
        assert out == again                                   # the same evening and the same choice: the same year
        tick, args, ask = out["tick"], {}, out["ask"]
        json.dumps(life.call("twin", {"game": g, "i": tick - 1}), allow_nan=False)
        if ask:
            kinds.add(ask["kind"])
            args = {"crossroads": True} if ask["kind"] == "path" else {} if ask["kind"] == "gift" else {"answers": {ask["key"]: bot(ask)}}
        if out["dead"] or out["me"].get("mate"):
            break
    assert "path" in kinds
    assert life.call("journal", {"game": g})["journal"]


def couple(seed=6, me=17):
    """A player who works at 5 and tries for children, lived until a home for two has a child under 13."""
    L = life.Life(life.to_eighteen(life.found(seed), me), me, life.Hand(me))
    L.names, L.story, L.exes, L.journal, L.years, L.flags, L.track = life.Names(seed), [], (), [], [], {}, {}
    L.hand.effort, L.hand.child = 5, True
    p = L.w.st.p
    for _ in range(15 * 365):
        L.step()
        if p.partner[me] >= 0 and life.Hh.living_children(L.w.st)[me] == 1:
            return L
    raise AssertionError("no child came")


def test_the_rest_said_on_the_card_is_the_rest_that_comes():
    L = couple()
    before = L.w.st.p.F.copy()
    B = life.boards(L)
    assert np.array_equal(before, L.w.st.p.F)                 # the rehearsal touches nothing of the world
    row = B["effort"][5]
    assert row["babyrest"] <= row["rest"] + 0.05 and len(B["purse"]) == 11
    L.hand.child = False
    size = life.Hh.members(L.w.st, int(L.w.st.p.hh[L.me])).size
    for _ in range(365):
        L.step()
    assert life.Hh.members(L.w.st, int(L.w.st.p.hh[L.me])).size == size
    assert row["rest"] == pytest.approx(1 - np.mean(L.recent), abs=0.08)


def test_an_orphan_is_announced_and_does_not_empty_a_full_table():
    L = couple()
    w, p, me = L.w, L.w.st.p, L.me
    life.read_news(L)
    kid = next(i for i in w.st.alive_ids() if w.age(np.array([i]))[0] < 13 and p.hh[i] != p.hh[me] and life.relation(p, me, i) is None)
    p.hh[kid], p.h[kid], w.st.hh.m[p.hh[me]] = p.hh[me], 0.6, 40.0        # as mortality.settle_household moves a child, with coins at home
    w.event("orphan_moved", kid, -1, float(p.hh[me]), "")
    news = life.read_news(L)
    assert news[0]["text"].startswith("An orphan, ") and news[0]["mine"]
    why = life.reason(L, news)
    assert why["now"] and "coins a day" in life.arrival(L, why)
    assert life.table_of(w, me)["hunger"] >= 0.5 and life.hungry(L) is None
    w.st.hh.m[p.hh[me]], p.h[kid] = 0.0, 1.0
    assert "without a meal" in life.hungry(L)["text"]


def test_a_no_stands_for_years():
    L = life.Life(life.to_eighteen(life.found(3), 1), 1, life.Hand(1))
    L.names, L.story, L.exes, L.journal, L.years, L.flags, L.track = life.Names(3), [], (), [], [], {}, {}
    L.hand.effort, L.hand.love, L.hand.child, met = 5, True, False, {}
    for _ in range(6 * 365):
        q = L.foresee()
        if q:
            life.open_question(L, q)
            for c in q["cands"]:
                assert L.w.day >= met.get(c["id"], 0), "back too soon"
                met[c["id"]] = L.w.day + life.NO_HOLDS[q["kind"]] * 365
            no = None if q["kind"] == "love" else False
            L.hand.answers[q["key"]] = no
            life.note_answer(L, q["key"], no)
        L.step()
    assert met and L.w.st.p.partner[1] < 0


def test_nobody_is_named_after_a_close_elder():
    w = life.found(5)
    for _ in range(40 * 365):
        w.step()
    p, N = w.st.p, life.Names(5)
    born = [i for i in range(p.n) if p.mother[i] >= 0]
    assert born and all(N.first(p, i) not in {N.first(p, j) for j in life.elders(p, i)} for i in born)
