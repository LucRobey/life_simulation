"""Z5: a household's year (docs/APP.md 9.3, MODEL.md A9.1) through the server and in the browser: a run of
the real engine that logged every flow, and an older kind of run that did not."""
import json
import threading

import numpy as np
import pytest

from app_fixtures import ROOT  # noqa: F401,I001 (puts analysis/ and src/ on the path first)
import digest
import fake_run
from app.server import ApiError, App, serve
from conftest import make_cfg, make_world
from load import Run
from settings import app_settings


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    runs = tmp_path_factory.mktemp("runs")
    s = app_settings()
    f = fake_run.Fake(120, 40, 7)                                    # logs income, food and comfort only
    f.run()
    fake_run.write(str(runs / "before_s7"), f, 120, 40, 7)
    w = make_world(make_cfg(sim__n0=120, founders__mode="stable"), seed=3)
    w.run(6)
    w.log.write(runs / "whole_s3", w.cfg, w.meta(1.0))
    for r in ("before_s7", "whole_s3"):
        digest.write(runs / r, s)
    a = App(runs, settings=s)
    a.quiet = True
    return a


def get(app, path, status=200):
    try:
        st, _, body = app.handle("GET", path)
    except ApiError as e:
        st, body = e.status, json.dumps({"error": str(e)})
    assert st == status, body
    return json.loads(body)


def test_every_year_of_every_house_has_two_equal_bars(app):
    y = Run(str(app.runs_dir / "whole_s3")).yearly
    for hid in np.unique(y["hh"])[:40].tolist():
        d = get(app, f"/api/runs/whole_s3/household/{hid}")
        assert d["closed"] and [r["year"] for r in d["years"]] == np.unique(y["year"][y["hh"] == hid]).tolist()
        for k, r in enumerate(d["years"]):
            came, went = (sum(p["value"] for p in r[s]) for s in ("came", "went"))
            assert came == pytest.approx(went, abs=0.06)              # ten numbers rounded to a cent
            assert sum(p["share"][k] for p in d["strip"]["parts"]) == pytest.approx(1, abs=1e-3)
            rows = (y["hh"] == hid) & (y["year"] == r["year"])
            assert sorted(m["id"] for m in r["members"]) == sorted(y["id"][rows].tolist())
            v = {p["id"]: p["value"] for p in r["came"] + r["went"]}
            assert v["earned"] == pytest.approx(y["hh_income_year"][rows][0], abs=0.01)
            assert v["food_minors"] + v["food_adults"] == pytest.approx(y["hh_food_year"][rows][0], abs=0.02)
            assert r["children_cost"] == pytest.approx(v["food_minors"] + v["tuition"], abs=0.02)


def test_a_run_made_before_says_what_it_does_not_know(app):
    y = Run(str(app.runs_dir / "before_s7")).yearly
    d = get(app, f"/api/runs/before_s7/household/{int(y['hh'][-1])}")
    r = d["years"][-1]
    assert not d["closed"] and [p["id"] for p in r["came"] + r["went"]] == ["earned", "food", "comfort"]
    assert r["children_cost"] is None and "made before" in d["note"] and "ended with" not in r["say"]
    assert get(app, "/api/scene/people?run=before_s7")["saved"] is None


def test_the_tooltips_savings_are_the_houses_of_the_island(app):
    d = get(app, "/api/scene/people?run=whole_s3")
    y = Run(str(app.runs_dir / "whole_s3")).yearly
    for row, homes, saved in zip(d["timeline"], d["homes"], d["saved"]):
        assert len(homes) == len(saved)
        for h, s in zip(homes, saved):
            i = np.flatnonzero((y["hh"] == h[0]) & (y["year"] == row["year"]))[0]
            assert s == pytest.approx(y["money_hh"][i] - y["hh_start_year"][i], abs=0.06)


def test_the_sentence():
    from app.panels.household import sentence
    v = {"start": 17.0, "earned": 1760.0, "inherited": 0.0, "brought": 0.0, "food": 897.0, "comfort": 794.0, "tuition": 57.6,
         "given": 1.6, "left": 26.8}
    assert sentence(10, 4, "Ana", v, True) == ("In year 10 the four of them earned 1 760 coins, spent 1 749, gave 2 to a child who "
                                               "left and ended with 10 more than they started with.")
    assert sentence(3, 1, "Ana", v | {"given": 0.0, "left": 17.1}, True).startswith("In year 3 Ana, alone, earned 1 760 coins, spent")
    assert sentence(3, 2, "Ana", v, False) == "In year 3 the two of them earned 1 760 coins and spent 897 on food and 794 on comfort."


def test_wrong_addresses(app):
    get(app, "/api/runs/whole_s3/household/999999", 404)
    get(app, "/api/runs/whole_s3/household/abc", 400)
    get(app, "/api/runs/whole_s3/household", 404)
    get(app, "/api/runs/nope/household/1", 404)


@pytest.mark.parametrize("run", ["whole_s3", "before_s7"])
def test_the_houses_open_in_the_browser(app, run):
    sync_api = pytest.importorskip("playwright.sync_api")
    scene = get(app, f"/api/scene/people?run={run}")
    houses = [h[0] for h in scene["homes"][-1]][:4]
    assert houses
    httpd = serve(app, 0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        with sync_api.sync_playwright() as p:
            try:
                browser = p.chromium.launch()
            except Exception as e:  # noqa: BLE001
                pytest.skip(f"chromium is not installed for playwright: {e}")
            errors = []
            for h in houses:
                page = browser.new_page(viewport={"width": 1000, "height": 700})
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.goto(f"http://127.0.0.1:{httpd.server_address[1]}/#/people?run={run}&open=house:{h}")
                page.wait_for_selector("#room.open canvas.board.money", timeout=60_000)
                assert "earned" in page.inner_text("#room p.claim")
                rng = page.locator("#room input[type=range]")
                first = rng.get_attribute("min")
                rng.fill(first)                                       # move to its first year: the room follows
                page.wait_for_function(f"document.querySelector('#room p.claim').textContent.startsWith('In year {first} ')")
                assert page.locator("#room table.plain tr").count() > 1
                page.close()
            browser.close()
            assert errors == []
    finally:
        httpd.shutdown()
        httpd.server_close()
