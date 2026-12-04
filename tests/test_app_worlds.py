"""M9 (A new world): the scene of the sea of worlds (docs/APP.md 9.1) from the catalog and the
queue's jobs. The queue itself (app/jobs.py) is tested with its own milestone half; here a fake
object with snapshot() stands in for it."""
import pytest

from app_fixtures import tiny_run  # noqa: I001 (puts analysis/ on the path first)
from app import catalog
from app.panels import worlds as WD
from app.server import App
from settings import app_settings

V = "v-test"
TAU = "family.tau = {} · 10 years · N0 = 4"
DEFAULT = "default · 10 years · N0 = 4"


@pytest.fixture
def runs(tmp_path):
    r = tmp_path / "runs"
    tiny_run(r / "base_s1", version=V, seed=1)
    tiny_run(r / "base_s2", version=V, seed=2)
    tiny_run(r / "tau6_s1", version=V, seed=1, set={"family.tau": 0.6})
    tiny_run(r / "tau3_s1", version=V, seed=1, set={"family.tau": 0.3})
    tiny_run(r / "_tmp", version=V, seed=5)
    tiny_run(r / "old_s1", version="v-old", seed=1)
    return r


def scene(runs, jobs=(), current=None):
    cat = catalog.build(runs, version=V)
    run = cat["runs"][current] if current else None
    world = cat["worlds"][run["world"]] if run else None
    return WD.scene(cat, list(jobs), run, world, app_settings(), runs)


def test_one_islet_per_world_in_a_row_by_knob(runs):
    sc = scene(runs, current="tau3_s1")
    ids = [w["id"] for w in sc["worlds"]]
    assert ids == [DEFAULT, TAU.format(0.3), TAU.format(0.6)]          # the reference at tau = 0 comes first
    assert len(sc["experiments"]) == 1 and sc["experiments"][0]["worlds"] == ids
    w = {w["id"]: w for w in sc["worlds"]}
    assert [r["seed"] for r in w[DEFAULT]["runs"]] == [1, 2] and w[DEFAULT]["n_seeds"] == 2
    assert all(r["state"] == "done" and r["progress"] == 1.0 for e in sc["worlds"] for r in e["runs"])
    assert w[TAU.format(0.3)]["current"] and not w[DEFAULT]["current"]
    assert w[TAU.format(0.3)]["short"] == "tau = 0.3" and w[DEFAULT]["short"] == "default"
    assert set(w[DEFAULT]["headline"]) == set(app_settings()["catalog"]["headline"])
    assert sc["context"]["run"] == "tau3_s1" and sc["context"]["world"] == TAU.format(0.3)
    assert sc["status"].startswith("3 worlds · ")
    assert sc["idle_builders"] == app_settings()["jobs"]["max_workers"]
    assert sc["trash"] == {"n": 0, "bytes": 0}


def test_scratch_and_older_worlds_are_on_the_board_only(runs):
    sc = scene(runs)
    on_sea = {w["id"] for w in sc["worlds"]}
    assert not any("scratch" in w or "v-old" in w for w in on_sea)
    board = next(o for o in sc["objects"] if o["id"] == "board")
    titles = [g["title"] for g in board["sheet"]["worlds_board"]]
    assert "Scratch runs" in titles and "Older model versions" in titles and "On the shore" in titles
    objs = {o["id"] for o in sc["objects"]}
    for g in board["sheet"]["worlds_board"]:            # every line of the board opens an object
        for it in g["items"]:
            assert it["open"] in objs, it
    assert sc["bulk"]["scratch"]["runs"] == ["_tmp"] and sc["bulk"]["older"]["runs"] == ["old_s1"]
    assert {"run:base_s1", "run:_tmp", "run:old_s1", "plot", "trash", "world:" + DEFAULT} <= objs


class FakeQueue:
    def __init__(self, jobs):
        self.jobs = jobs

    def snapshot(self):
        return [dict(j) for j in self.jobs]


JOBS = [
    {"id": "j1", "run_id": "tau3_y10_s2", "world": TAU.format(0.3), "label": "tau0.3", "seed": 2, "state": "running",
     "progress": 0.4, "years": 10, "n0": 4, "lines": [], "created": "2026-12-04T10:00:00"},
    {"id": "j2", "run_id": "tau0.9_y10_s1", "world": TAU.format(0.9), "label": "tau0.9", "seed": 1, "state": "queued",
     "progress": 0.0, "years": 10, "n0": 4, "lines": [], "created": "2026-12-04T10:00:01"},
    {"id": "j3", "run_id": "tau6_s1", "world": TAU.format(0.6), "label": "tau0.6", "seed": 1, "state": "digesting",
     "progress": 1.0, "years": 10, "n0": 4, "lines": [], "created": "2026-12-04T10:00:02"},
    {"id": "j4", "run_id": "tau0.9_y10_s2", "world": TAU.format(0.9), "label": "tau0.9", "seed": 2, "state": "failed",
     "progress": 0.5, "years": 10, "n0": 4, "lines": [f"line {i}" for i in range(60)], "created": "2026-12-04T10:00:03"},
    {"id": "j5", "run_id": "default_y10_s9", "world": DEFAULT, "label": "default", "seed": 9, "state": "interrupted",
     "progress": 0.2, "years": 10, "n0": 4, "lines": [], "created": "2026-12-04T10:00:04"},
    {"id": "j6", "run_id": "default_y10_s8", "world": DEFAULT, "label": "default", "seed": 8, "state": "cancelled",
     "progress": 0.1, "years": 10, "n0": 4, "lines": [], "created": "2026-12-04T10:00:05"},
]


def test_houses_follow_the_jobs(runs):
    sc = scene(runs, JOBS)
    w = {w["id"]: w for w in sc["worlds"]}
    new = "new: " + TAU.format(0.9)
    assert [x["id"] for x in sc["worlds"]] == [DEFAULT, TAU.format(0.3), TAU.format(0.6), new]   # a row by tau
    assert w[new]["pending"] and w[new]["values"] == {"family.tau": 0.9} and w[new]["experiment"] == sc["experiments"][0]["id"]
    st = {r["seed"]: (r["state"], r["progress"]) for r in w[TAU.format(0.3)]["runs"]}
    assert st == {1: ("done", 1.0), 2: ("running", 0.4)}                 # a new seed of an existing world
    assert w[TAU.format(0.6)]["runs"][0]["state"] == "digesting"        # in the catalog, its roof going on
    assert {r["seed"]: r["state"] for r in w[new]["runs"]} == {1: "queued", 2: "failed"}
    assert [r["seed"] for r in w[DEFAULT]["runs"]] == [1, 2]            # interrupted and cancelled: no house
    objs = {o["id"]: o for o in sc["objects"]}
    assert objs["job:j4"]["lines"] == [f"line {i}" for i in range(10, 60)]      # the last 50 lines
    assert objs["job:j1"]["cancellable"] and objs["job:j2"]["cancellable"] and not objs["job:j4"]["cancellable"]
    assert "job:j5" in objs and "job:j6" not in objs                    # interrupted: on the board, to resume
    assert "year 4 of 10" in objs["job:j1"]["sheet"]["claim"]
    assert sc["idle_builders"] == app_settings()["jobs"]["max_workers"] - 2    # running + digesting
    assert sc["waiting"] == 1 and sc["interrupted"] == 1
    assert "3 being built" in sc["status"]                              # queued, running, digesting


def test_app_scene_reads_the_queue_and_needs_no_run(tmp_path, runs):
    app = App(tmp_path / "empty", version=V)
    sc = app.worlds_scene()
    assert sc["worlds"] == [] and sc["status"].startswith("0 worlds")
    app = App(runs, version=V)
    app._jobs = FakeQueue(JOBS)                                        # the queue is built on first use; a fake takes its place
    sc = app.worlds_scene("no-such-run")                               # a stale run in the browser: the default
    assert any(w["pending"] for w in sc["worlds"])
    assert sc["context"]["run"] == app.default_run(app.catalog())
    assert app.chapters()["chapters"][2]["status"].startswith("4 worlds · 3 being built · ")   # the sign of A new world


def test_trash_is_counted(runs):
    t = runs / "_trash" / "base_s3__20261204-1000"
    t.mkdir(parents=True)
    (t / "meta.json").write_text("{}" * 100, encoding="utf-8")
    sc = scene(runs)
    assert sc["trash"] == {"n": 1, "bytes": 200}
    assert "1 run" in next(o for o in sc["objects"] if o["id"] == "trash")["tip"]


def test_estimate_rates(tmp_path, runs):
    s = app_settings()
    sc = scene(runs)
    assert sc["plot"]["rates"]["sec_per_year_k"] == s["jobs"]["sec_per_year_k"]        # no summary yet: the config
    tiny_run(tmp_path / "r2" / "a_s1", version=V, summary={"pop_mean": 4}, events=True)
    cat = catalog.build(tmp_path / "r2", version=V)
    r = WD.rates(cat, s)
    run = cat["runs"]["a_s1"]
    assert r["sec_per_year_k"] == pytest.approx(1.0 / (10 * 4 / 1000))               # runtime 1 s, 10 years x 4 founders
    assert r["kb_per_year_k"] == pytest.approx(run["bytes"] / 1000 / (10 * 4 / 1000))
    assert r["from"] == "1 finished run"


def test_words():
    assert WD.parse_label("family.tau = 0.3 · economy.Phi = 2 · 300 years · N0 = 1000") == {"family.tau": 0.3, "economy.Phi": 2}
    assert WD.pm({"mean": 1412.3, "sd": 35.2, "n": 3}) == "1 412 ± 35"
    assert WD.pm({"mean": 0.4812, "sd": None, "n": 1}) == "0.48"
    assert WD.pm(None) == "not known yet"
    assert WD.mb(165e6) == "165 MB" and WD.mb(1.4e9) == "1.4 GB" and WD.mb(32e3) == "32 kB"
    assert WD.knob_words({"founders.mode": "young"}) == "mode = young"


def test_a_short_test_world_never_replaces_the_reference(tmp_path):
    """The default run is the typical seed of the largest default world (years × N0)."""
    app = App(tmp_path, version=V)
    cat = {"baselines": ["default · 2 years · N0 = 100", "default · 300 years"],
           "experiments": [], "other_worlds": [], "scratch": [], "runs": {"tiny_s42": {}, "big_s42": {}},
           "worlds": {"default · 2 years · N0 = 100": {"years": 2, "n0": 100, "typical": "tiny_s42"},
                      "default · 300 years": {"years": 300, "n0": 1000, "typical": "big_s42"}}}
    assert app.default_run(cat) == "big_s42"
