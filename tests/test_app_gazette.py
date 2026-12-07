"""M11 The Gazette (APP.md 9.4) through the server: the issue list, one issue, the stand in the scene,
and the exact JSON shapes the page (app/static/chapters/years.js) reads."""
import json

import pytest

from app_fixtures import ROOT  # noqa: F401,I001 (puts analysis/ and src/ on the path first)
import digest
import fake_run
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


STORY = {"rule", "why", "title", "text", "people", "years", "value", "score"}


def test_the_issue_list(app):
    d = get(app, "/api/gazette?run=fake_s7")
    assert d["run"] == "fake_s7" and d["name"] == "The Island Gazette" and d["years_per_issue"] == 10
    assert d["boy_seconds"] == 3 and d["flip_seconds"] == 4
    assert [i["issue"] for i in d["issues"]] == list(range(6))
    for i in d["issues"]:
        assert set(i) == {"issue", "number", "years", "quiet", "lead"}
        assert isinstance(i["lead"], str) and len(i["years"]) == 2 and i["number"] == i["issue"] + 1
        if i["quiet"]:
            assert i["lead"] == "A quiet decade"
    assert (app.runs_dir / "fake_s7" / "digest" / "gazette.json").exists()


def test_one_issue_has_the_shape_the_page_reads(app):
    lst = get(app, "/api/gazette?run=fake_s7")["issues"]
    for k, head in enumerate(lst):
        d = get(app, f"/api/gazette?run=fake_s7&issue={k}")
        assert d["issue"] == k and d["count"] == 6 and d["years"] == head["years"]
        assert all(isinstance(r, list) and len(r) == 2 and all(isinstance(x, str) for x in r) for r in d["numbers"])
        if d["quiet"]:
            assert d["lead"] is None and d["shorts"] == []
            continue
        assert d["lead"]["title"] == head["lead"]
        for s in [d["lead"]] + d["shorts"]:
            assert STORY <= set(s)
            assert all(isinstance(x, str) for x in (s["title"], s["text"], s["why"]))
            for p in s["people"]:                       # a name the page turns into a link to The people
                assert set(p) == {"id", "name"} and isinstance(p["id"], int) and p["name"] in s["title"] + s["text"]


def test_bad_issues_say_so(app):
    get(app, "/api/gazette?run=fake_s7&issue=6", 404)
    get(app, "/api/gazette?run=fake_s7&issue=x", 400)
    get(app, "/api/gazette?run=nobody", 404)


def test_the_stand_stands_in_the_years(app):
    sc = get(app, "/api/scene/years?run=fake_s7")
    stand = next(o for o in sc["objects"] if o["id"] == "stand")
    assert stand["kind"] == "stand" and stand["sheet"]["gazette"] is True and stand["sheet"]["wide"] is True
    assert "rows" not in stand["sheet"]                  # the page draws the front page itself
    assert sc["gazette"] == {"years_per_issue": 10, "boy_seconds": 3.0, "flip_seconds": 4.0}
    assert "newspaper stand" in sc["legend"]
