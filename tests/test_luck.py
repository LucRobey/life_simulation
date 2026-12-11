"""Personal luck (MODEL.md A15, D-020): the four checks of the spec, and the dice themselves."""
import numpy as np
import pytest
from conftest import DEFAULT, make_world

from lifesim import config as config_mod, luck


def world(seed=42, n0=120, only=None, **sim):
    cfg = config_mod.load(DEFAULT)
    cfg["sim"].update(n0=n0, **sim)
    return make_world(cfg, seed=seed, only=only) if only else make_world(cfg, seed=seed)


def fingerprint(w):
    p, hh, e = w.st.p, w.st.hh, w.log.events
    return (p.n, p.alive[:p.n].tolist(), p.partner[:p.n].tolist(), p.genome[:p.n].tolist(), p.S[:p.n].tolist(),
            hh.m[:hh.n].tolist(), hh.K[:hh.n].tolist(), list(map(tuple, zip(*e.values()))))


# ---- (1) stream = the past: test_model_regression keeps the exact numbers; here, a config without the key
def test_a_config_from_before_personal_luck_means_the_one_sequence():
    a = world()
    cfg = config_mod.load(DEFAULT)
    cfg["sim"]["n0"] = 120
    del cfg["sim"]["luck"], cfg["sim"]["dice"]
    b = make_world(cfg, seed=42)
    a.run(1), b.run(1)
    assert fingerprint(a) == fingerprint(b)


# ---- (2) identical twins
def test_identical_twins_stay_identical():
    a, b = world(luck="personal"), world(luck="personal")
    a.run(4), b.run(4)
    assert any(t == "birth" for t in a.log.events["type"])
    assert fingerprint(a) == fingerprint(b)


@pytest.mark.parametrize("other", [{"luck": "stream"}, {"luck": "personal", "dice": 1}])
def test_same_seed_same_founders_whatever_the_dice(other):
    a, b = world(luck="personal"), world(**other)
    fa, fb = fingerprint(a), fingerprint(b)
    assert fa == fb
    a.run(2), b.run(2)
    assert fingerprint(a) != fingerprint(b)


# ---- (3) one fate changed moves nobody else's dice
def deaths_without(removed, **sim):
    """The day each founder dies when only mortality runs; one person may be gone from day 0."""
    w = world(only=["mortality"], n0=150, invariants_every=0, **sim)
    if removed is not None:
        w.st.p.alive[removed] = False
    for _ in range(365 * 25):
        w.alive = w.st.alive_ids()
        w.today = {"deaths": 0, "deaths_starvation": 0}
        from lifesim.systems import mortality
        mortality.run(w)
        w.day += 1
    return w.st.p.death_day[:150].copy()


def _loner(w):
    return int(np.flatnonzero(w.st.p.partner[:150] < 0)[0])


def test_one_person_less_changes_no_other_death():
    gone = _loner(world(n0=150))
    a, b = deaths_without(None, luck="personal"), deaths_without(gone, luck="personal")
    others = np.arange(150) != gone
    assert (a[others] >= 0).sum() > 20                       # enough people died for this to mean something
    assert np.array_equal(a[others], b[others])


def test_the_one_sequence_does_shift_everybody():
    """Why personal luck exists: the same removal changes most other deaths with one sequence."""
    gone = _loner(world(n0=150))
    a, b = deaths_without(None), deaths_without(gone)
    others = np.arange(150) != gone
    assert (a[others] != b[others]).sum() > 20


def test_draws_do_not_depend_on_who_else_is_drawn():
    w = world(luck="personal")
    ids = w.st.alive_ids()
    some = ids[::3]
    for what in luck.DRAWS:
        assert np.array_equal(w.luck.chance(what, ids)[::3], w.luck.chance(what, some))
    both = [x for x in w.luck.order(ids) if x in set(some)]
    assert both == list(w.luck.order(some))
    out, back = w.luck.tastes(0, ids[1:])
    out2, back2 = w.luck.tastes(0, ids[1:][::2])
    assert np.array_equal(out[::2], out2) and np.array_equal(back[::2], back2)


def test_a_baby_s_dice_come_from_its_mother_not_from_the_count_of_people():
    a, b = world(luck="personal"), world(luck="personal")

    def baby(w, mother):
        k = w.st.p.add(1)
        w.st.p.mother[k] = mother
        w.luck.born(k, np.array([mother]))
        return w.luck.key[k[0]]
    baby(b, 5)                                               # another baby first, in world b only
    ka, kb = baby(a, 7), baby(b, 7)
    assert ka == kb and baby(a, 7) != ka                     # same baby; her next one is another


# ---- the dice are fair
def test_the_uniforms_are_uniform_and_unrelated():
    w = world(luck="personal", n0=1000)
    ids = np.arange(1000)
    U = []
    for w.day in range(200):
        U.append(w.luck.chance("death", ids))
    U = np.array(U)
    n = U.size
    ks = np.abs(np.sort(U.ravel()) - (np.arange(n) + 0.5) / n).max()
    assert ks < 1.95 / np.sqrt(n)                            # Kolmogorov-Smirnov, p = 0.001
    for other in (U[1:, :], ):
        assert abs(np.corrcoef(U[:-1].ravel(), other.ravel())[0, 1]) < 4 / np.sqrt(n)     # day to day
    assert abs(np.corrcoef(U[:, :-1].ravel(), U[:, 1:].ravel())[0, 1]) < 4 / np.sqrt(n)   # person to person
    w.day = 0
    x = np.concatenate([w.luck.tastes(i, ids)[0] for i in range(100)])
    assert abs(x.mean()) < 4 / np.sqrt(x.size) and abs(x.var() - 1) < 4 * np.sqrt(2 / x.size)


def test_meetings_are_a_fair_draw_without_replacement():
    w = world(luck="personal", n0=300)
    pool, met = np.arange(100, 120), []
    for w.day in range(3000):
        got = w.luck.meet(3, pool, 5)
        assert np.unique(got).size == 5
        met.extend(got.tolist())
    count = np.bincount(met, minlength=120)[100:]
    z = (count - 750) / np.sqrt(3000 * 0.25 * 0.75)
    assert np.abs(z).max() < 4


# ---- the switch
def test_a_wrong_switch_is_refused():
    with pytest.raises(ValueError):
        world(luck="lucky")
    with pytest.raises(ValueError):
        world(luck="stream", dice=2)


def test_old_and_new_default_runs_are_one_world(tmp_path):
    """The app groups runs by config: a run made before sim.luck existed is still the default world."""
    import json
    import yaml
    from app import catalog
    cfg = yaml.safe_load(DEFAULT.read_text(encoding="utf-8"))
    old = {**cfg, "sim": {k: v for k, v in cfg["sim"].items() if k not in ("luck", "dice")}}
    own = {**cfg, "sim": {**cfg["sim"], "luck": "personal"}}
    for name, c in (("old", old), ("new", cfg), ("own", own)):
        (tmp_path / name).mkdir()
        (tmp_path / name / "config.yaml").write_text(yaml.safe_dump(c), encoding="utf-8")
        (tmp_path / name / "meta.json").write_text(json.dumps({"seed": 1, "version": "v"}), encoding="utf-8")
    cat = catalog.build(tmp_path, DEFAULT, "v")
    runs = cat["runs"] if isinstance(cat["runs"], dict) else {r["id"]: r for r in cat["runs"]}
    assert runs["old"]["world"] == runs["new"]["world"] != runs["own"]["world"]
