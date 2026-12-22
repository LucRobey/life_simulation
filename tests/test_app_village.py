"""M19 step 2 (app/LAYOUT.md §3.6): the streets of the village, the events of a lived year, the happiness colours."""
import json
import re
import subprocess
from pathlib import Path

import pytest

from app_fixtures import tiny_run  # noqa: I001 (puts analysis/ and src/ on the path first)
import digest
from app import scenes
from app.panels import lenses as LN
from app.server import App, serve
from settings import app_settings
from test_app_sea import NODE

STATIC = Path(__file__).resolve().parents[1] / "app" / "static"
JS = """
import { village, route, ISLAND } from './streets.mjs';
const out = {};
for (const n of %s) { const v = village(n); out[n] = { ...v, routes: v.spots.map(p => route(v, v.pier.x, v.pier.y, p.x, p.y)), again: JSON.stringify(village(n)) === JSON.stringify(v) }; }
console.log(JSON.stringify({ out, ISLAND }));
"""
MOST = [6, 60, 90, 150, 260]


@pytest.fixture(scope="module")
def villages(tmp_path_factory):
    if NODE is None:
        pytest.skip("node is not installed")
    d = tmp_path_factory.mktemp("streets")
    (d / "streets.mjs").write_text((STATIC / "lib" / "streets.js").read_text(encoding="utf-8"), encoding="utf-8")
    (d / "t.mjs").write_text(JS % json.dumps(MOST), encoding="utf-8")
    r = subprocess.run([NODE, str(d / "t.mjs")], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.mark.parametrize("most", MOST)
def test_every_home_has_its_own_place_on_the_land(villages, most):
    v, land = villages["out"][str(most)], villages["ISLAND"]
    k, spots = v["k"], v["spots"]
    assert len(spots) >= most and v["again"]
    for i, a in enumerate(spots):
        assert ((a["x"] - land["x"]) / (land["rx"] * 0.9)) ** 2 + ((a["y"] - land["y"]) / (land["ry"] * 0.9)) ** 2 < 1
        for b in spots[i + 1:]:                                   # the foot of a home is about 11 x 6 at scale 1
            assert ((a["x"] - b["x"]) / (11 * k)) ** 2 + ((a["y"] - b["y"]) / (6 * k)) ** 2 >= 1
        for name, p in v["places"].items():
            assert abs(a["x"] - p["x"]) > 9 * k or abs(a["y"] - p["y"]) > 5 * k, name


def test_more_homes_mean_more_streets_and_smaller_ones(villages):
    vs = [villages["out"][str(n)] for n in MOST]
    assert len(vs[0]["streets"]) == 4 and vs[0]["k"] == 1        # the square's street and three rings
    assert [len(v["streets"]) for v in vs] == sorted(len(v["streets"]) for v in vs)
    assert vs[-1]["k"] < vs[0]["k"] and len(vs[-1]["streets"]) > 4


def test_a_walk_ends_at_the_door_and_never_jumps(villages):
    v = villages["out"]["60"]
    for p, path in zip(v["spots"], v["routes"]):
        assert path[-1] == [p["x"], p["y"]]
        assert all(abs(a[0] - b[0]) < 75 and abs(a[1] - b[1]) < 45 for a, b in zip(path, path[1:]))


def home(hh, cond, *ids):
    return [hh, cond, 1, [[i, 70, 0, 0, 1, 0, 0, 0] for i in ids]]


def test_the_events_of_a_year_come_from_the_year_before():
    who = {1: [0, 0, 6], 2: [1, 0, -1], 3: [0, 6, -1], 4: [0, 0, -1], 5: [1, 0, -1], 6: [1, 1, -1]}      # sex, birth, last year alive
    years = [6, 7]
    first, e = LN.events([[home(10, 2, 1, 2), home(20, 2, 4), home(40, 1, 6)], [home(10, 3, 2, 3), home(20, 1, 4), home(30, 2, 5)]], who, years)
    assert first["say"] == "3 followed homes" and not any(first[k] for k in first if k != "say")
    assert (e["born"], e["died"], e["came"], e["left"], e["moved"]) == ([3], [1], [5], [6], [])
    assert (e["built"], e["closed"], e["richer"], e["poorer"]) == ([30], [40], [10], [20])
    assert e["say"] == "3 followed homes: 1 born, 1 died, 1 joined, 1 left"
    assert LN.events([[home(10, 2, 1), home(20, 2, 4)], [home(20, 2, 1, 4)]], {1: [0, 0, -1], 4: [0, 0, -1]}, years)[1]["moved"] == [1]


def test_the_happiness_colours_have_one_range_said_in_the_legend():
    s = app_settings()
    lo, hi = s["look"]["happiness"]
    src = (STATIC / "lib" / "toy.js").read_text(encoding="utf-8")
    assert json.loads(re.search(r"let HAPPY = (\[.*?\]);", src)[1]) == [lo, hi]
    words = scenes.happy_words(s)
    assert "0.51" in words and "0.84" in words and words in LN.village_legend(s)


sync_api = pytest.importorskip("playwright.sync_api")


@pytest.fixture(scope="module")
def base(tmp_path_factory):
    import threading
    runs = tmp_path_factory.mktemp("village") / "runs"
    s = app_settings()
    s["lenses"] = dict(s["lenses"], sample_every=1)
    s["look"] = dict(s["look"], live_seconds=0.6)
    digest.write(tiny_run(runs / "a_s1", years=12, events=True), s)
    app = App(runs, version="v-test", settings=s)
    app.quiet = True
    httpd = serve(app, 0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


@pytest.mark.parametrize("motion", ["no-preference", "reduce"])
def test_live_it_plays_year_by_year_and_a_lens_can_be_changed_meanwhile(base, motion):
    with sync_api.sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception as e:  # noqa: BLE001
            pytest.skip(f"chromium is not installed for playwright: {e}")
        page = b.new_page(reduced_motion=motion)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(f"{base}/#/years?run=a_s1&year=2")
        page.wait_for_selector("#lenses .chip")
        assert page.get_attribute("#tpace [data-pace=live]", "aria-pressed") == "true"
        page.click("#tplay")
        page.wait_for_function("+document.querySelector('#trange').value >= 4")
        assert "followed home" in page.inner_text("#tsay")
        for name in ("Money", "Age", "Village"):
            page.click(f"#lenses .chip:text-is('{name}')")
            page.wait_for_timeout(300)
        page.click("#tpace [data-pace=fast]")
        page.wait_for_function("document.querySelector('#tplay').textContent.includes('Play')", timeout=20_000)      # the last year stops it
        assert page.input_value("#trange") == "11" and errors == []
        for chapter in ("people", "findings"):
            page.goto(f"{base}/#/{chapter}?run=a_s1")
            page.wait_for_function("document.querySelector('#trange').max === '11'")
        assert errors == []
        b.close()
