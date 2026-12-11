"""M14, twin worlds (G3, docs/ANALYSIS.md): a hand-made pair parts on the expected day, a world against itself
never parts, the pairs are the right worlds, and a sealed world is in none."""
import json

import pytest
from conftest import DEFAULT

from app_fixtures import ROOT  # noqa: F401,I001 (puts analysis/ and src/ on the path first)
import twins as TW
from app.panels import twins as TP
from app.server import ApiError, App
from lifesim import config as config_mod
from lifesim.sim import VERSION, World


# ---------------------------------------------------------------- by hand
def test_lines_count_the_children_of_each_mother():
    got = TW.lines([(3, 0), (4, 1), (5, 0), (6, 3)], {2: 0}, 3)      # founder 2 is already a child of founder 0
    assert got == {0: (0,), 1: (1,), 2: (2,), 3: (0, 1), 4: (1, 0), 5: (0, 2), 6: (0, 1, 0)}


def events(*extra):
    return [(0, "pair", 0, 2, 0.0, "founder"), (10, "pair", 0, 1, 0.0, ""), (400, "birth", 3, 0, 1.0, "")] + list(extra)


LINE = {0: (0,), 1: (1,), 2: (2,), 3: (0, 0), 4: (2, 0)}


def test_a_pair_parts_on_the_expected_day():
    a = TW.lives(events((900, "death", 1, -1, 50.0, "old_age")), LINE, 3)
    b = TW.lives([(0, "pair", 0, 2, 0.0, "founder"), (12, "pair", 0, 1, 0.0, ""), (420, "birth", 3, 0, 1.0, ""),
                  (700, "birth", 4, 2, 1.0, ""), (900, "death", 1, -1, 50.0, "old_age")], LINE, 3)
    assert TW.parting(a[0], b[0]) == float("inf")        # same marriage and birth, on other days
    assert TW.parting(a[1], b[1]) == 700                 # a child with another woman, in b only
    assert TW.parting(a[2], b[2]) == 700                 # the founding marriage does not count; her child does
    assert TW.own(a[1], b[1]) == ([False, False, False], [False, False, True, False])
    c = TW.lives(events((950, "death", 1, -1, 50.0, "old_age")), LINE, 3)
    assert TW.parting(a[1], c[1]) == 900                 # dead on another day: they part on the first death


def test_the_share_of_lives_still_together():
    assert TW.together([100, 365, 800, float("inf")], 3) == [1.0, 0.75, 0.5, 0.25]


# ---------------------------------------------------------------- real small worlds
N0, YEARS = 80, 12


def make(runs, name, seed, **knobs):
    cfg = config_mod.load(DEFAULT, [f"{k.replace('__', '.')}={v}" for k, v in knobs.items()])
    cfg["sim"].update(n0=N0, seed=seed)
    w = World(cfg)
    w.log.write(runs / name, cfg, {**w.meta(w.run(YEARS)), "commit": None, "dirty": False})


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    d = tmp_path_factory.mktemp("twins")
    for seed in (1, 2):
        make(d, f"base{seed}", seed, sim__luck="personal")
        make(d, f"twin{seed}", seed, sim__luck="personal", skill__alpha=0.5)
    make(d, "stranger1", 1, sim__luck="personal", sim__dice=1)
    make(d, "stream1", 1, skill__alpha=0.5)
    return d


def call(app, path, status=200):
    try:
        out = app.handle("GET", path, None)
    except ApiError as e:
        assert e.status == status, e
        return {"error": str(e)}
    assert status == out[0] == 200
    return json.loads(out[2])


@pytest.fixture
def app(runs):
    return App(runs, version=VERSION)


def test_the_pairs_are_the_right_worlds(app):
    [s] = TP.sets(app.catalog())
    assert s["knob"] == "skill.alpha" and s["seeds"] == [1, 2]
    assert s["base"] == {1: "base1", 2: "base2"} and s["twin"] == {1: "twin1", 2: "twin2"} and s["stranger"] == {1: "stranger1"}


def test_a_world_against_itself_never_parts(runs):
    a = TP.World(str(runs / "base1"))
    assert any(a.lives[i] for i in range(N0))
    assert all(TW.parting(a.lives[i], a.lives[i]) == float("inf") for i in range(N0))


def test_our_lines_are_the_engine_s_dice():
    """Two people of two worlds with the same line have the same dice (the promise the page makes)."""
    def world(alpha):
        cfg = config_mod.load(DEFAULT, ["sim.luck=personal", f"skill.alpha={alpha}", f"sim.n0={N0}"])
        cfg["sim"]["invariants_every"] = 0
        w = World(cfg, 1)
        w.run(YEARS)
        e = w.log.events
        births = [(p, m) for t, p, m in zip(e["type"], e["person"], e["other"]) if t == "birth"]
        line = TW.lines(births, {i: int(w.st.p.mother[i]) for i in range(N0)}, N0)
        return {line[i]: int(w.luck.key[i]) for i in range(w.st.p.n)}
    a, b = world(0.0), world(0.9)
    common = set(a) & set(b)
    assert any(len(x) > 1 for x in common) and all(a[x] == b[x] for x in common)


def test_the_room(app):
    d = call(app, "/api/twins")
    assert d["set"] == "skill.alpha = 0.5" and d["seed"] == 1 and d["labels"] == {"base": "skill.alpha = 0", "twin": "skill.alpha = 0.5"}
    assert len(d["founders"]) == N0 and len(d["life"]["lives"]) == 2
    for kind, n in (("twin", 2), ("stranger", 1)):
        c = d["part"][kind]
        assert c["n"] == n and c["mean"][0] == 1.0 and all(x >= y for x, y in zip(c["mean"], c["mean"][1:]))
    assert all(e["fewer"] is None for e in d["effects"])              # two seeds say nothing about a spread
    f = next(f for f in d["founders"] if f["parts"] is not None)
    life = call(app, f"/api/twins?seed=1&founder={f['id']}")["life"]
    alone = [e["t"] for x in life["lives"] for e in x["events"] if e["alone"]]
    assert life["parts"] == pytest.approx(min(alone)) == pytest.approx(f["parts"])


def test_bad_questions(app, tmp_path):
    call(app, "/api/twins?seed=9", 404)
    call(app, "/api/twins?founder=5000", 404)
    call(app, "/api/twins?founder=x", 400)
    call(app, "/api/twins?set=nope", 404)
    call(App(tmp_path, version=VERSION), "/api/twins", 409)


def test_a_sealed_world_is_in_no_pair(app):
    cat = app.catalog()
    wid = next(k for k, w in cat["worlds"].items() if "twin1" in w["runs"])
    hidden = {**cat, "worlds": {**cat["worlds"], wid: {**cat["worlds"][wid], "sealed": True}}}
    assert TP.sets(hidden) == [] and TP.mirror(hidden) is None


def test_the_mirror_stands_on_the_island_only_with_twins(app, tmp_path):
    assert TP.mirror(app.catalog())["id"] == "mirror"
    assert TP.mirror(App(tmp_path, version=VERSION).catalog()) is None
