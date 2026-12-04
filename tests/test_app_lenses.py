"""M7b: The years through a lens (B10): the server places homes and people on stable slots,
sends the islets' counts and crossings, and writes a followed person's story."""
import json

import numpy as np
import pytest

from app_fixtures import tiny_run, write_table  # noqa: I001 (puts analysis/ and src/ on the path first)
import digest
from app.panels import lenses as LN
from app.server import ApiError, App
from settings import app_settings


def settings(every=1):
    s = app_settings()
    s["lenses"] = dict(s["lenses"], sample_every=every)
    return s


def moving_run(path, years=6):
    """tiny_run, then a yearly table where person 1 gets richer each year and person 3 dies in year 3."""
    run = tiny_run(path, years=years, events=True)
    rows = {k: [] for k in ("year", "id", "sex", "age", "hh", "money_pc", "K_pc", "H_mean", "hunger_mean",
                            "edu", "n_children", "wage_mean", "I", "mother", "father")}
    for y in range(years):
        for pid, hh, age, money, hunger, kids in ((0, 0, 30, 10, 0.0, 1), (1, 1, 30, 4 * 3 ** y, 0.2 if y == 1 else 0.0, 0 if y < 2 else 1),
                                                  (2, 2, 70, 10, 0.0, 3), (3, 3, 10, 10, 0.0, 0)):
            if pid == 3 and y >= 3:
                continue
            for k, v in zip(rows, (y, pid, pid % 2, age + y, hh, money, 0.0, 0.7, hunger, 1, kids, 2.0, 0.1 * pid, -1, -1)):
                rows[k].append(v)
    write_table(run / "yearly.parquet", rows)
    digest.write(run, settings())
    return run


@pytest.fixture
def app(tmp_path):
    moving_run(tmp_path / "runs" / "a_s1")
    a = App(tmp_path / "runs", settings=settings())
    a.quiet = True
    return a


def get(app, path):
    status, _, body = app.handle("GET", path)
    assert status == 200
    return json.loads(body)


def test_slots_are_stable_and_freed_slots_are_reused_smallest_first():
    at, used = LN.assign([[(1, 0), (2, 0), (3, 0)], [(1, 0), (3, 0)], [(1, 0), (3, 1), (4, 0), (5, 0)]])
    assert at[0] == [[1, 0, 0], [2, 0, 1], [3, 0, 2]]
    assert at[1] == [[1, 0, 0], [3, 0, 2]]                        # 3 keeps its slot when 2 leaves
    assert at[2] == [[1, 0, 0], [3, 1, 0], [4, 0, 1], [5, 0, 2]]  # 3 crossed: its slot and 2's go to 4 and 5
    assert used[2] == [6, 6, 6]


def test_the_scene_sends_the_homes_and_the_asked_lens(app):
    sc = get(app, "/api/scene/years?lens=money&year=2")
    years = [r["year"] for r in sc["timeline"]]
    assert len(sc["homes"]) == len(years) and sc["lens"]["id"] == "money" and sc["sample_every"] == 1
    assert [c["id"] for c in sc["lenses"]] == [k for k, _ in LN.CHIPS]
    hh0 = {h[0]: h for h in sc["homes"][1]}
    assert sorted(hh0) == [0, 1, 2, 3] and hh0[1][2] == 0 and hh0[0][2] == 1     # household 1 went hungry in year 1: no smoke
    assert hh0[1][3][0][3] == 2                                                     # its member is hungry (0.2 >= 0.1)
    assert set(sc["people"]) == {"0", "1", "2", "3"} and sc["people"]["3"][2] == 2   # 3's last year alive
    t = digest.read_part(app.runs_dir / "a_s1", "lenses", [("lens", "=", "money")])
    for row in sc["lens"]["years"]:
        m = t["year"] == row["year"]
        assert row["n"] == t["n"][m][np.argsort(t["k"][m])].tolist()
        M = np.stack([t[f"to_{l}"][m][np.argsort(t["k"][m])] for l in range(3)], axis=1)
        assert row["bridges"] == [[M[0, 1] + M[0, 2], M[1, 0] + M[2, 0]], [M[0, 2] + M[1, 2], M[2, 1] + M[2, 0]]]
        assert np.array_equal(row["n"], M.sum(axis=0) + row["in"])                 # the first identity, as sent


def test_a_home_walks_to_the_islet_of_its_class(app):
    b = get(app, "/api/lens/money")
    where = [{k: (c, s) for k, c, s in at} for at in b["at"]]
    assert [w[1][0] for w in where] == [0, 1, 2, 2, 2, 2]       # household 1 gets richer: poorest, middle, richest
    assert where[2][1][1] == where[5][1][1]                     # and keeps its slot there
    assert 3 not in where[4]                                     # household 3 is gone with its only member
    v = get(app, "/api/lens/village")
    assert {c for at in v["at"] for _, c, _ in at} == {0} and "years" not in v
    p = get(app, "/api/lens/genes?gene=I")
    assert p["person"] and p["still"] and "intelligence" in p["legend"]


def test_a_followed_persons_story(app):
    s = get(app, "/api/lens/money/story/1")
    texts = [t for _, t in s["events"]]
    assert s["events"][0] == [0, "a founder, 30 years old, in household 1"]
    assert "crosses from Middle to Richest" in texts and "goes short of food for the first time" in texts
    assert "living children 0 → 1" in texts and s["last"] == -1
    d = get(app, "/api/lens/age/story/3")
    assert d["events"][-1] == [2, "last year alive, at 12"] and d["title"].startswith("A man")      # sex 1 = man (src/lifesim/state.py)


def test_the_lens_routes_say_what_is_wrong(app):
    for path, status in (("/api/lens/nope", 404), ("/api/lens/genes?gene=Z", 404), ("/api/lens/money/story/99", 404),
                         ("/api/lens/money/story/x", 400)):
        with pytest.raises(ApiError) as e:
            app.handle("GET", path)
        assert e.value.status == status, path
    for f in LN.tables(app.runs_dir / "a_s1"):
        (app.runs_dir / "a_s1" / "digest" / f"{f}.parquet").unlink()
    with pytest.raises(ApiError) as e:
        app.handle("GET", "/api/scene/years")
    assert e.value.status == 409
