"""M2: the chapters file and the scenes the server sends to the island (docs/APP.md 8.2, 8.6)."""
import json
import threading
import urllib.error
import urllib.request

import pytest

from app_fixtures import tiny_run  # noqa: I001 (puts analysis/ on the path first)
import digest
from app import scenes
from app.server import App, serve
from settings import app_settings

IDS = ["cover", "rules", "worlds", "years", "people", "findings", "bets", "workbench"]
KINDS = {"houses", "people", "graveyard", "trees", "board", "site", "flag", "easel", "mirror"}   # what static/chapters/ can draw


def test_chapters_file_is_complete():
    chapters = scenes.load_chapters()
    assert [c["id"] for c in chapters] == IDS            # LAYOUT.md 1: never rename or reorder
    for c in chapters:
        for key in ("sign", "title", "question", "todo", "bridge", "milestone"):
            assert isinstance(c.get(key), str) and c[key].strip(), (c["id"], key)
        if not c.get("built"):
            assert c.get("soon"), c["id"]
        for o in c.get("objects", []):
            assert o["kind"] in KINDS
            assert o["opens"]["depth"] in ("sheet", "room")
            assert o["opens"].get("go", "cover") in IDS
    assert [c["id"] for c in chapters if c.get("bench")] == ["workbench"]


@pytest.fixture
def run(tmp_path):
    path = tiny_run(tmp_path / "runs" / "a_s1", years=12)
    digest.write(path)
    return path


def test_cover_matches_the_run(run):
    """The tiny run: 4 people every year, 1 death and 2 births a year, 1 death of hunger in year 7."""
    s = app_settings()
    sc = scenes.cover(run, {"id": "a_s1", "seed": 1, "years": 12.0}, {"label": "w"}, s)
    assert sc["context"] == {"world": "w", "run": "a_s1", "seed": 1, "year": 11, "years": 12.0}
    assert sc["status"] == "year 11 · 4 alive"
    obj = {o["id"]: o for o in sc["objects"]}
    span = s["scene"]["grave_years"]
    assert obj["graveyard"]["value"] == span                         # years 2..11, one death each
    assert "1 of them from hunger" in obj["graveyard"]["sheet"]["claim"]
    houses = [obj[f"houses-{g}"] for g in range(1, 6)]
    people = sum(int(h["sheet"]["rows"][0][1]) for h in houses)
    assert people == 4                                               # every person is in one fifth
    shares = [float(h["sheet"]["rows"][3][1].rstrip(" %")) for h in houses if int(h["sheet"]["rows"][0][1])]
    assert sum(shares) == pytest.approx(100, abs=0.5)
    # wealth = money_pc (K_pc = 0): 0, 10, 10, 30 -> mean 12.5; the richest (30) is 2.4 x the mean: a manor
    assert houses[-1]["value"] == 2 and houses[-1]["count"] == 1
    assert obj["trees"]["count"] == round(s["scene"]["trees_max"] * (0.4 + 0.8 + 0.6 + 0.9) / 4)
    assert {o["kind"] for o in sc["objects"]} <= KINDS
    fifths = obj["board"]["sheet"]["tables"][0]["rows"]
    assert [r[1] for r in fifths] == [h["sheet"]["rows"][0][1] for h in houses]
    assert [i["open"] for i in sc["lists"][0]["items"]] == [o["id"] for o in sc["objects"] if o["id"] != "board"]


def test_cover_year_is_the_nearest_in_the_digest(run):
    sc = scenes.cover(run, {"id": "a_s1"}, None, app_settings(), year="5")
    assert sc["context"]["year"] == 5
    assert scenes.cover(run, {"id": "a_s1"}, None, app_settings(), year=999)["context"]["year"] == 11


def test_the_night_of_the_cover_is_the_village_of_the_years(run):
    """M19: the same homes on the same slots as The years; a lit window = everyone in the home ate enough that year."""
    s = app_settings()
    s["lenses"] = dict(s["lenses"], sample_every=1)
    y = scenes.years_scene(run, {"id": "a_s1"}, None, s)
    for year in (5, 7):
        n = scenes.cover(run, {"id": "a_s1"}, None, s, year=year)["night"]
        i = [r["year"] for r in y["timeline"]].index(year)
        assert n["homes"] == y["homes"][i] and n["at"] == y["lens"]["at"][i] and n["slots"] == y["slots"]
        assert n["homes"] and n["lit"] == sum(h[2] for h in n["homes"])


def test_totals_without_the_digest_file(run):
    a = digest.read_totals(run)
    (run / "digest" / "yearly_totals.parquet").unlink()
    b = digest.read_totals(run)
    assert set(b) <= set(a) and all((a[k] == b[k]).all() for k in b)   # the daily numbers


@pytest.fixture
def server(tmp_path):
    runs = tmp_path / "runs"
    digest.write(tiny_run(runs / "a_s1"))
    tiny_run(runs / "b_s2", seed=2, set={"sim.years": 7})          # no digest
    app = App(runs, static_dir=tmp_path, version="v-test")
    app.quiet = True
    httpd = serve(app, 0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


def get(url):
    try:
        with urllib.request.urlopen(url) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def test_chapters_route(server):
    status, d = get(server + "/api/chapters?run=a_s1")
    assert status == 200 and d["run"] == "a_s1"
    assert [c["id"] for c in d["chapters"]] == IDS
    assert d["chapters"][0]["status"] == "year 9 · 4 alive"
    assert d["chapters"][1]["status"] == "ready"
    assert d["chapters"][2]["status"].startswith("1 world · ")         # A new world (M9): its worlds and disk
    assert d["chapters"][6]["status"] == "place your bet"           # The next bet (M13)
    assert get(server + "/api/chapters?run=b_s2")[1]["chapters"][0]["status"] == "no digest yet"


def test_scene_route(server):
    status, d = get(server + "/api/scene/cover?run=a_s1&year=3")
    assert status == 200 and d["context"]["year"] == 3 and d["context"]["run"] == "a_s1"
    status, d = get(server + "/api/scene/bets?run=a_s1")
    assert status == 200 and [o["id"] for o in d["objects"]] == ["book"]      # no default world of 1000 people: no question
    status, d = get(server + "/api/scene/worlds?run=a_s1")
    assert status == 200 and d["objects"][0]["kind"] == "islet" and d["worlds"][0]["current"]
    status, d = get(server + "/api/scene/rules?run=a_s1")
    assert status == 200 and d["objects"][0]["kind"] == "hut"
    assert get(server + "/api/scene/cover?run=b_s2")[0] == 409        # no digest: say so
    assert get(server + "/api/scene/nope")[0] == 404
    assert get(server + "/api/scene/cover?run=..")[0] == 404


def test_a_scene_is_kept_until_a_run_changes(tmp_path, monkeypatch):
    """Going back to a chapter answers from memory; a changed run, another year or another run does not."""
    import json
    import digest
    from app.server import App
    run = tiny_run(tmp_path / "a_s1")
    digest.write(run)
    app, made = App(tmp_path, version="v-test"), []
    real = app.scene
    monkeypatch.setattr(app, "scene", lambda *a: made.append(a[:3]) or real(*a))
    ask = lambda y: app.handle("GET", f"/api/scene/cover?run=a_s1&year={y}")   # noqa: E731
    first = ask(5)
    assert ask(5) == first and made == [("cover", "a_s1", "5")]
    assert json.loads(ask(8)[2])["context"]["year"] == 8 and len(made) == 2
    (run / "summary.json").write_text('{"gini_wealth": 0.5}', encoding="utf-8")
    ask(5)
    assert len(made) == 3
    app.handle("GET", "/api/scene/worlds?run=a_s1"), app.handle("GET", "/api/scene/worlds?run=a_s1")
    assert len(made) == 5                                                      # the queue lives there: never kept
