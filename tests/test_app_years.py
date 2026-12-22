"""M4: The years: the series panels (B1, B2), the scene with its timeline, the notice board."""
import json

import numpy as np
import pytest

from app_fixtures import ROOT, tiny_run  # noqa: I001 (puts analysis/ and src/ on the path first)
import digest
from app import notions as N
from app import scenes
from app.panels import years as P
from app.server import ApiError, App
from settings import app_settings

REAL = ROOT / "runs" / "fstable_s7"


@pytest.fixture
def app(tmp_path):
    run = tiny_run(tmp_path / "runs" / "a_s1", years=12, events=True)
    digest.write(run)
    a = App(tmp_path / "runs")
    a.quiet = True
    return a


def get(app, path):
    status, _, body = app.handle("GET", path)
    assert status == 200
    return json.loads(body)


def test_every_series_is_reachable_and_every_place_shows_real_series(app):
    sc = get(app, "/api/scene/years")
    listed = {it["series"] for g in sc["lists"] for it in g["items"] if "series" in it}
    assert listed == set(P.series_ids(P.meta_columns(app.runs_dir / "a_s1")))
    for o in sc["objects"]:
        for sid in o["sheet"].get("series", []):
            assert sid in P.HEADLINES or sid.removeprefix("col:") in N.COLUMNS, sid
    assert {o["id"] for o in sc["objects"]} == {p[0] for p in P.PLACES} | {"board", "stand"}
    for o in sc["objects"]:              # a sheet's rows are (label, value) pairs: the page draws them as stats
        assert all(isinstance(r, list) and len(r) == 2 for r in o["sheet"].get("rows", [])), o["id"]
    manor = next(o for o in sc["objects"] if o["id"] == "manor")
    assert manor["sheet"].get("also") == ["B5"]   # the richest house's second board (years.js sheetEnd)


def test_a_logged_column_is_its_digest_quantiles(app):
    d = get(app, "/api/series/col:money_pc?split=1")
    q = digest.read_quantiles(app.runs_dir / "a_s1", column="money_pc", group="all")
    assert d["x"] == list(range(12))
    assert d["series"][0]["y"] == pytest.approx(list(q["q50"]))
    assert d["band"]["lo"] == pytest.approx(list(q["q10"])) and d["band"]["hi"] == pytest.approx(list(q["q90"]))
    poor = digest.read_quantiles(app.runs_dir / "a_s1", column="money_pc", group="wealth_1")
    assert [s["role"] for s in d["series"]] == ["main", "group", "group"]   # M10: the groups of a split
    assert d["series"][1]["y"] == pytest.approx(list(poor["q50"]))
    assert get(app, "/api/series/col:edu")["band"] is None          # shown by its mean


def test_a_headline_is_its_digest_total(app):
    d = get(app, "/api/series/gini_wealth")
    t = digest.read_totals(app.runs_dir / "a_s1")
    assert d["series"][0]["y"] == pytest.approx(list(t["gini_wealth"]))
    assert [s["role"] for s in d["series"]] == ["main", "also"] and not d["split"]
    assert get(app, "/api/series/age_death")["series"][0]["y"] == pytest.approx(list(60 + np.arange(12)))


def test_the_timeline_is_the_cover_of_each_year(app):
    sc = get(app, "/api/scene/years?year=5")
    assert [r["year"] for r in sc["timeline"]] == list(range(12)) and sc["context"]["year"] == 5
    s = app_settings()
    v = scenes.village(app.runs_dir / "a_s1", 7, s)
    row = sc["timeline"][7]
    assert row["pop"] == v["pop"] == 4
    assert row["houses"] == json.loads(json.dumps(scenes.marks(v, s)["houses"]))
    assert row["say"].startswith("4 alive")


def test_an_older_digest_or_an_unknown_series_says_so(app):
    meta = app.runs_dir / "a_s1" / "digest" / "meta.json"
    m = json.loads(meta.read_text())
    m["digest_version"] = 2
    meta.write_text(json.dumps(m))
    for path, status in (("/api/scene/years", 409), ("/api/series/nope", 404), ("/api/series/col:nope", 404)):
        with pytest.raises(ApiError) as e:
            app.handle("GET", path)
        assert e.value.status == status


def test_every_logged_column_has_a_title():
    cols = P.meta_columns(REAL) if (REAL / "digest" / "meta.json").exists() else []
    tiny = ["money_pc", "K_pc", "H_mean", "hunger_mean", "effort_mean", "lambda_mean", "hh_food_year",
            "hh_comfort_year", "edu", "skill", "age"]
    assert not [c for c in set(cols) | set(tiny) if c not in N.COLUMNS]
    for col in N.COLUMNS:
        assert N.column_topic(col) in N.TOPICS


def test_the_report_no_longer_draws_what_the_years_show():
    """M4 moved the report's time series to The years; M10 retired the report and the sea (APP.md 9.9)."""
    for gone in ("report.py", "sea.py", "family_tree.py", "pages", "sea"):
        assert not (ROOT / "analysis" / gone).exists(), gone


def test_the_year_bar_draws_the_same_number_as_its_hill(app):
    """M19: the four numbers of the year bar are the main lines of the series its hill asks for
    (people alive too on a real run; the tiny run's daily count is a constant)."""
    of = {"happiness": "mean:H_mean", "gini": "gini_wealth", "food": "p_food"}
    rows = get(app, "/api/scene/years")["timeline"]
    for key, sid in of.items():
        d = get(app, f"/api/series/{sid}?seeds=1")
        main = dict(zip(d["x"], next(s for s in d["series"] if s["role"] == "main")["y"]))
        for r in rows:
            assert r[key] == (None if main[r["year"]] is None else pytest.approx(main[r["year"]], rel=1e-6)), (key, r["year"])
