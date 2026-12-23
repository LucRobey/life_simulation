"""One life (play/LIFE.md): the twin is the untouched engine, a hand changes one person's choices, a game can be played."""
import json

import numpy as np
import pytest

from play import life                                     # first: it finds the engine (src/lifesim)
from play.engine import config, world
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
