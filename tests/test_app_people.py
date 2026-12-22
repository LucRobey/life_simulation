"""M8: The people's scene and routes (docs/APP.md 9.3) on a synthetic run (analysis/fake_run.py):
the sample stands where it stands in The years, a life matches its yearly rows, every strand of
the river agrees with its person's yearly rows, casting, two fates and search."""
import json
import threading

import numpy as np
import pytest

from app_fixtures import ROOT  # noqa: F401,I001 (puts analysis/ and src/ on the path first)
import digest
import fake_run
import names as N
from app.panels import people as PP
from app.server import ApiError, App, serve
from load import Run
from settings import app_settings


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    runs = tmp_path_factory.mktemp("runs")
    f = fake_run.Fake(200, 60, 7)
    f.run()
    fake_run.write(str(runs / "fake_s7"), f, 200, 60, 7)
    s = app_settings()
    digest.write(runs / "fake_s7", s)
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


def test_the_scene_is_the_sample_of_the_year_on_the_years_spots(app):
    d = get(app, "/api/scene/people?run=fake_s7&year=40")
    y = get(app, "/api/scene/years?run=fake_s7&year=40")
    assert d["context"]["year"] == 40
    assert d["lens"]["at"] == y["lens"]["at"] and d["homes"] == y["homes"]       # same homes, same slots
    assert all([r[k] for r in d["timeline"]] == [r[k] for r in y["timeline"]] for k in ("pop", "happiness", "gini", "food"))   # M19
    assert d["compare"] == y["compare"] and d["seeds"] == y["seeds"]
    assert d["events"] == y["events"] and any(e["born"] or e["died"] for e in d["events"])       # "Live it" plays the same life in both
    yi = [r["year"] for r in d["timeline"]].index(40)
    ids = sorted(m[0] for h in d["homes"][yi] for m in h[3])
    assert sorted(p["id"] for p in d["people"]) == ids
    assert d["status"].startswith(f"{len(ids)} people of ") and "1 in 10 households" in d["status"]
    p = d["people"][0]
    assert set(p) == {"id", "name", "sex", "age", "hh", "family", "H", "hunger", "cast"}
    assert all(i % 10 == 0 for i in {h[0] for h in d["homes"][yi]})
    s = d["sample"][str(p["id"])]
    assert s[3] == p["name"] and s[5] == p["cast"]
    assert {c["id"] for c in d["casting"]} >= {"biggest"} and all("members" not in c for c in d["casting"])


def test_a_life_matches_its_yearly_rows(app):
    run = Run(app.runs_dir / "fake_s7")
    y = run.yearly
    pid = int(y["id"][len(y["id"]) // 2])
    d = get(app, f"/api/runs/fake_s7/person/{pid}")
    rows = run.rows_by_id[pid]
    assert d["name"] == N.for_run(run).of(pid)
    assert d["path"]["year"] == y["year"][rows].astype(int).tolist()
    assert np.allclose(d["path"]["rank"], run.wealth_rank[rows], atol=1e-3)
    assert np.allclose(d["path"]["food"], np.clip(y["hunger_mean"][rows], 0, 1), atol=1e-3)
    k, a = y["K_pc"][rows], y["aspiration"][rows]
    assert np.allclose(d["path"]["comfort"], 1 - (1 + k) / (2 + k + a), atol=1e-3)   # 1 - s_c, MODEL.md A4
    assert d["story"][0].startswith(d["name"]) and d["board"]["series"][0]["y"] == d["path"]["rank"]
    get(app, "/api/runs/fake_s7/person/999999", 404)
    get(app, "/api/runs/fake_s7/person/abc", 400)
    get(app, "/api/runs/nope/person/1", 404)


def test_every_strand_of_the_river_agrees_with_its_yearly_rows(app):
    run = Run(app.runs_dir / "fake_s7")
    pid = max(run.rows_by_id, key=lambda i: len(run.children.get(i, [])) * 1000 + len(run.rows_by_id[i]))
    d = get(app, f"/api/runs/fake_s7/family/{pid}?depth=2")
    assert 0 < d["family"]["full"] <= 60 and d["family"]["n"] >= d["family"]["drawn"]
    death = run.death_of
    y = run.yearly
    for s in d["strands"]:
        rows = run.rows_by_id[s["id"]]
        yrs = y["year"][rows].astype(int)
        assert s["years"][0] == yrs[0] and s["years"][-1] == yrs[-1]       # birth (first snapshot) and last year
        m = {int(a): r for a, r in zip(yrs, run.wealth_rank[rows])}
        assert np.allclose(s["rank"], [m[v] for v in s["years"]], atol=1e-3)
        if s["full"]:
            assert s["years"] == yrs.tolist()
        assert s["died"] == (round(death[s["id"]][0]) if s["id"] in death else None)
        assert run.birth_year[s["id"]] <= s["years"][0] + 1
    assert any(s["id"] == pid and s["full"] for s in d["strands"])


def test_casting_fates_and_search(app):
    cards = get(app, "/api/runs/fake_s7/casting")["cards"]
    assert cards and all(c["how"] and "members" not in c for c in cards)
    try:
        f = get(app, "/api/runs/fake_s7/fates")
        assert f["alike"]["yes"] and len(f["boards"]) == 2 and f["n_pairs"] >= 1
    except AssertionError:
        get(app, "/api/runs/fake_s7/fates", 409)            # a small synthetic run may have no alike pair
    run = Run(app.runs_dir / "fake_s7")
    pid = int(run.yearly["id"][-1])
    f = get(app, f"/api/runs/fake_s7/fates?a={pid}&b={pid - 1}")
    assert f["a"]["id"] == pid and len(f["boards"][0]["x"]) == len(f["boards"][0]["series"][1]["y"])
    assert get(app, f"/api/runs/fake_s7/search?q={pid}")["results"][0]["id"] == pid
    nm = N.for_run(run).of(pid)
    r = get(app, f"/api/runs/fake_s7/search?q={nm[:3].lower()}")
    assert 0 < len(r["results"]) <= 20 and all(x["name"].lower().startswith(nm[:3].lower()) or
                                                x["name"].split(" ", 1)[1].lower().startswith(nm[:3].lower()) for x in r["results"])
    assert get(app, "/api/runs/fake_s7/search?q=")["results"] == []


def test_the_bubbles_use_the_models_comfort_function(app):
    b = PP.base(app.runs_dir / "fake_s7", app.settings)
    from lifesim.systems.happiness import satisfactions
    rows = b.run.rows_by_id[int(b.run.yearly["id"][0])]
    y = b.run.yearly
    z = np.zeros(len(rows))
    want = 1 - satisfactions(b.cfg(), z, z, y["K_pc"][rows], y["aspiration"][rows], z)[2]
    assert np.allclose(PP.needs(b, rows)["comfort"], want, atol=1e-3)


def test_the_camera_goes_to_the_person_in_hand_and_comes_back(app):
    sync_api = pytest.importorskip("playwright.sync_api")
    httpd = serve(app, 0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}"
    with sync_api.sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception as e:  # noqa: BLE001
            pytest.skip(f"chromium is not installed for playwright: {e}")
        page = b.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        opened = "document.querySelector('#sheet').classList.contains('open')"
        page.goto(f"{base}/#/people?run=fake_s7&year=40")
        page.wait_for_selector("#tbar .chip")
        pid = page.evaluate("fetch('api/scene/people?run=fake_s7&year=40').then(r => r.json()).then(d => d.people[0].id)")

        def picture():
            page.wait_for_timeout(500)
            return page.evaluate("document.querySelector('#stage').toDataURL()")
        whole = picture()
        assert not page.is_visible("#whole")
        # the wheel goes closer, a drag moves and is not a click, the button brings the island back
        page.mouse.move(700, 400)
        page.mouse.wheel(0, -700)
        page.wait_for_selector("#whole")
        close = picture()
        page.mouse.down()
        page.mouse.move(560, 330, steps=6)
        page.mouse.up()
        page.mouse.move(5, 895)
        moved = picture()
        assert len({whole, close, moved}) == 3 and not page.evaluate(opened)
        assert not page.evaluate("document.querySelector('#room').classList.contains('open')")
        page.click("#whole")
        page.wait_for_selector("#whole", state="hidden")
        # someone in hand: the camera is on them, Esc puts them down
        page.goto(f"{base}/#/people?run=fake_s7&year=40&open=person:{pid}")
        page.wait_for_function(opened)
        page.wait_for_selector("#sheet .stats")
        held = picture()
        page.keyboard.press("Escape")
        page.wait_for_function("!" + opened)
        assert picture() != held and errors == []
        b.close()
    httpd.shutdown()
    httpd.server_close()
