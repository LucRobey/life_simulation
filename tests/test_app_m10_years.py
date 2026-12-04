"""M10 The years (APP.md 9.9): B3 a column's distribution and B4 the splits, through the server."""
import json

import numpy as np
import pytest

from app_fixtures import tiny_run  # noqa: I001 (puts analysis/ and src/ on the path first)
import digest
import fake_run
from app.panels import years as P
from app.server import ApiError, App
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


def test_a_distribution_holds_every_person_of_every_year(app):
    d = get(app, "/api/dist/money_pc")
    keys = {"id", "title", "topic", "unit", "log", "edges", "values", "years", "shares", "zero", "outside", "q50", "note"}
    assert keys <= set(d)
    B = len(d["edges"]) - 1
    q = digest.read_quantiles(app.runs_dir / "fake_s7", "money_pc", "all")
    assert d["years"] == q["year"].astype(int).tolist() and d["n"] == q["n"].astype(int).tolist()
    for row, z, out in zip(d["shares"], d["zero"], d["outside"]):
        assert len(row) == B and sum(row) + z + sum(out) == pytest.approx(1, abs=1e-4)
    assert d["q50"] == pytest.approx(q["q50"].tolist())                 # the peg is B2's median


def test_women_and_men_sum_to_everyone_and_age_is_not_bent(app):
    a = get(app, "/api/dist/age")
    w, m = get(app, "/api/dist/age?group=sex_0"), get(app, "/api/dist/age?group=sex_1")
    assert not a["log"] and w["edges"] == a["edges"]
    last = -1
    assert w["n"][last] + m["n"][last] == a["n"][last]
    both = np.array(w["shares"][last]) * w["n"][last] + np.array(m["shares"][last]) * m["n"][last]
    assert both == pytest.approx(np.array(a["shares"][last]) * a["n"][last], abs=0.05)   # shares are rounded to 5 decimals
    get(app, "/api/dist/age?group=elves", 400)
    get(app, "/api/dist/nothing", 404)


def test_the_splits_are_the_digest_groups(app):
    run = app.runs_dir / "fake_s7"
    d = get(app, "/api/series/col:H_mean?split=fifths")
    groups = [s for s in d["series"] if s["role"] == "group"]
    assert [(s["k"], s["of"]) for s in groups] == [(k, 5) for k in range(1, 6)] and d["group_split"] == "fifths"
    for k, s in enumerate(groups, 1):
        q = digest.read_quantiles(run, "H_mean", f"wealth_{k}")
        assert s["y"] == pytest.approx(q["q50"].tolist())
    rp = get(app, "/api/series/col:H_mean?split=1")                    # the old switch is rich_poor
    assert [s["role"] for s in rp["series"]] == ["main", "group", "group"] and rp["series"][2]["k"] == 2
    assert rp["series"][1]["y"] == groups[0]["y"] and rp["series"][2]["y"] == groups[-1]["y"]
    age = get(app, "/api/series/col:H_mean?split=age")
    labels = [s["label"] for s in age["series"] if s["role"] == "group"]
    assert labels == ["aged 0 to 17", "aged 18 to 39", "aged 40 to 64", "aged 65 and over"]
    assert all(s["y"][0] is not None for s in age["series"])           # the age lines exist from year 0
    assert "age groups" in age["note"]
    sex = get(app, "/api/series/col:H_mean?split=sex")
    assert [s["label"] for s in sex["series"]][1:] == ["women", "men"]
    head = get(app, "/api/series/gini_wealth?split=fifths")            # a headline number has no split
    assert not head["split"] and len(head["series"]) == 2


def test_an_older_digest_says_so(tmp_path):
    run = tiny_run(tmp_path / "runs" / "old_s1", years=5, events=True)
    digest.write(run)
    (run / "digest" / "yearly_hist.parquet").unlink()
    meta = json.loads((run / "digest" / "meta.json").read_text(encoding="utf-8"))
    (run / "digest" / "meta.json").write_text(json.dumps(meta | {"digest_version": 5}), encoding="utf-8")
    a = App(tmp_path / "runs")
    a.quiet = True
    assert "older than the app" in get(a, "/api/dist/money_pc", 409)["error"]
    assert P.split_name("1") == "rich_poor" and P.split_name("x") == "none"
