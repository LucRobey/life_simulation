"""M21, the pattern search's math (docs/ANALYSIS.md "The pattern search"): each formula by hand, luck on made-up worlds, and the
list of arrows against the registry of the rules."""
import math

import app_fixtures  # noqa: F401 (puts analysis/ and src/ on the path)
import numpy as np
import pytest

import patterns as P
from app import notions as N

VAR = {"wealth": {"money", "possessions", "lambda"}, "comfort": {"possessions", "money"}, "hunger": {"hunger"}, "effort": {"effort"}, "skill": {"skill"},
       "wage": {"wage"}, "happiness": {"happiness"}, "household": {"population", "couple"}, "coupled": {"couple"}, "children": {"population", "care"},
       "edu": {"diploma"}, "home_wealth": {"money", "possessions"}, "home_hunger": {"hunger"}, "siblings": {"population", "care"},
       "parents_edu": {"diploma"}, "desire": {"genome"}, "altruism": {"genome"}, **{t: {"traits"} for t in "IDAPGWC"}}
# the rules divide what a home owns among its members: a count of people is read wherever a home's money is
SHARED = {"household", "siblings", "children"}
# read by the rule's code but not in the registry's inputs: the desire gene in the need weights (weights.py); a rule's own result (the wage it pays, the couple that moves in)
READ_TOO = {"spending": {"desire"}, "effort": {"desire"}, "wage": {"wage"}, "love": {"coupled"}}


def test_every_rule_is_listed_and_every_arrow_is_in_it():
    assert set(P.ARROWS) == {n.id for n in N.NOTIONS}
    for n in N.NOTIONS:
        for a, b, s in P.ARROWS[n.id]:
            assert a in P.FACTS and b in P.FACTS and s in (-1, 0, 1)
            assert VAR[a] & set(n.inputs) or a in SHARED | READ_TOO.get(n.id, set()), (n.id, a)
            home = b in ("happiness", "effort") and n.id in ("fatigue", "comfort")      # through fatigue or aspiration
            assert VAR[b] & set(n.outputs) or home, (n.id, b)
    assert not any(set(P.IDLE) & {a, b} for rule in P.ARROWS.values() for a, b, _ in rule)


def person(pid, birth, end, mother=-1, father=-1, **more):
    """Yearly rows from birth to end (not included)."""
    base = dict.fromkeys(P.COLUMNS, 0.0) | {"id": pid, "mother": mother, "father": father, "partner": -1, "n_hh": 2}
    return [base | {"year": y, "age": y - birth} | {k: v(y - birth) if callable(v) else v for k, v in more.items()} for y in range(max(0, birth), end)]


def table(rows):
    return {c: np.array([r[c] for r in rows]) for c in P.COLUMNS}


def test_one_life_one_point_by_hand():
    rows = (person(0, -20, 5, edu=2, n_children=3) + person(1, -20, 5, edu=1, n_children=1)
            + person(2, 1, 61, 0, 1, money_pc=lambda a: a, K_pc=1, partner=lambda a: 0 if a >= 42 else -1, n_children=lambda a: min(a // 20, 2),
                     hh_comfort_year=6, D=0.7, g_d_child=-1, edu=1)
            + person(3, 1, 60, 0, 1) + person(4, 1, 61))                      # one dies at 59, one has no known parents
    t = P.lives(table(rows[::-1]))                                            # the order of the rows does not matter
    assert list(t["id"]) == [2] and list(t["birth"]) == [1]
    got = {k: float(v[0]) for k, v in t.items()}
    assert got["wealth"] == 42 + 1 and got["home_wealth"] == 12.5 + 1 and got["comfort"] == 3 and got["coupled"] == pytest.approx(18 / 35)
    assert got["children"] == 2 and got["edu"] == 1 and got["siblings"] == 3 and got["parents_edu"] == 1.5 and got["D"] == 0.7 and got["desire"] == -1


def test_places_inside_a_decade():
    assert P.places([5, 7, 7, 100, 90], [0, 0, 0, 1, 1]) == pytest.approx([-1 / 3, 1 / 6, 1 / 6, 1 / 4, -1 / 4])


def test_kappa_by_hand():
    a = np.array([[0.1, 0.0], [0.3, 0.2]])                                    # each pair: mean +- 0.1, w = 10: sum 100 * 0.01 * 4 = 4
    assert P.kappa(a, [10, 10]) == pytest.approx(math.sqrt(4 / 2)) and P.kappa(a, [5, 5]) == 1.0     # 1/2 would be below 1


def test_the_false_discovery_rate_by_hand():
    assert list(P.discoveries([0.04, 0.012, 0.9, 0.03])) == [False, True, False, False]           # 0.0125, 0.025, 0.0375
    assert list(P.discoveries([0.036, 0.02, 0.9, 0.03])) == [True, True, False, True]             # the third passes and carries the others
    assert P.chance([1.959964, -1.959964]) == pytest.approx([0.05, 0.05], abs=1e-6)


def test_labels():
    assert [P.label(d, r) for d, r in ((None, 0.3), ({1, -1}, 0.3), ({1}, 0.3), ({1}, -0.3), ({-1}, 0.3), ({1, 0}, -0.3), ({0}, 0.3))] == [
        "emerged", "tug", "written", "against", "against", "written", "written"]


def test_a_merged_fact_keeps_its_arrows():
    r = np.eye(len(P.FACTS))
    e, w, d = (P.FACTS.index(f) for f in ("effort", "wage", "D"))
    r[e, w] = r[w, e] = r[e, d] = r[d, e] = 0.9
    head = P.groups(r)
    assert head["wage"] == "effort" and head["D"] == "D"                      # a gene never joins a life
    assert P.signs(head)[frozenset(("effort", "edu"))] == {1} and P.signs({f: f for f in P.FACTS}).get(frozenset(("effort", "edu"))) is None


def world(rng, n=1500, link=0.0):
    """Lives where discipline drives effort and wealth, with the link asked for between the two among people alike in D."""
    t = {f: rng.normal(size=n) for f in P.FACTS} | {"birth": rng.integers(0, 90, n)}
    t["effort"] = 1.5 * t["D"] + rng.normal(size=n)
    t["wealth"] = 1.5 * t["D"] + rng.normal(size=n) + link * (t["effort"] - 1.5 * t["D"])
    return t


def test_a_link_through_a_third_fact_is_explained_and_can_turn_around():
    rng = np.random.default_rng(1)
    o = P.search([P.measure(world(rng, link=-0.4)) for _ in range(3)])
    links = {frozenset((k["x"], k["y"])): k for k in o["links"]}
    assert set(links) == {frozenset(p) for p in (("wealth", "effort"), ("wealth", "D"), ("effort", "D"))}
    k = links[frozenset(("wealth", "effort"))]
    assert k["label"] == "tug" and k["mean"] > 0.3 and k["by"]["q"] == "D" and k["by"]["share"] > 1
    assert links[frozenset(("wealth", "D"))]["label"] == "emerged" and links[frozenset(("effort", "D"))]["label"] == "written"
    assert len(o["links"][0]["r"]) == 3 and o["kappa"] == pytest.approx(1, abs=0.15) and o["weakest"] < 0.13


def test_a_later_fact_explains_nothing_earlier():
    rng = np.random.default_rng(2)
    r = P.measure(world(rng))["r"]
    assert "effort" not in dict(P.explained([r], "home_wealth", "D", P.FACTS)) and "D" in dict(P.explained([r], "wealth", "effort", P.FACTS))


def test_luck_alone_confirms_nothing():
    """60 searches in worlds without any link: at most a stray one."""
    rng, found, beyond = np.random.default_rng(3), 0, []
    for _ in range(60):
        o = P.search([P.measure({f: rng.normal(size=300) for f in P.FACTS} | {"birth": rng.integers(0, 50, 300)}) for _ in range(3)], floor=0)
        found += len(o["links"])
        beyond.append(o["idle"]["beyond"])
    assert found <= 1 and np.mean(beyond) == pytest.approx(0.05, abs=0.012)


def test_the_lines_of_a_card_agree_with_the_partial_correlation():
    t = {f: np.zeros(10) for f in P.FACTS} | {"birth": np.zeros(10, int), "wealth": np.arange(10.0), "effort": np.arange(10.0)}
    assert P.fifths(t, "effort", "wealth") == pytest.approx([10, 30, 50, 70, 90])                    # the pairs of ten people
    t = world(np.random.default_rng(4), link=-0.4)
    r = P.measure(t)["r"]
    i, j, q = (P.FACTS.index(f) for f in ("effort", "wealth", "D"))
    left = P.partial(r[i, j], r[i, q], r[j, q])
    dec = t["birth"] // 10
    u, v, o = (P.places(t[f], dec) for f in ("effort", "wealth", "D"))
    u, v = u - o * (o @ u) / (o @ o), v - o * (o @ v) / (o @ o)
    assert (u @ v) / math.sqrt((u @ u) * (v @ v)) == pytest.approx(left)
    a, b = P.fifths(t, "effort", "wealth"), P.fifths(t, "effort", "wealth", "D")
    assert a[-1] > a[0] and b[-1] < b[0]


def test_fewer_than_three_worlds_is_refused():
    with pytest.raises(ValueError):
        P.search([P.measure(world(np.random.default_rng(5)))] * 2)
