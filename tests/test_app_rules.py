"""M3: the rules chapter's routes (docs/APP.md 8.5): the meadow, a rule's room, its live curve
and a real person put on the board."""
import json

import numpy as np
import pytest

from app_fixtures import ROOT, tiny_run  # noqa: I001 (puts analysis/ and src/ on the path first)
from app import notions as N
from app import rules
from app.server import ApiError, App

REAL = ROOT / "runs" / "fstable_s7"


@pytest.fixture
def app(tmp_path):
    tiny_run(tmp_path / "runs" / "a_s1", years=3, set={"mortality.b_G": 0.1})
    a = App(tmp_path / "runs")
    a.quiet = True
    return a


def get(app, path):
    status, ctype, body = app.handle("GET", path)
    assert status == 200 and ctype == "application/json"
    return json.loads(body)


def test_the_meadow_has_a_hut_per_rule_and_the_registry_paths(app):
    sc = get(app, "/api/scene/rules")
    huts = [o for o in sc["objects"] if o["kind"] == "hut"]
    assert [h["id"] for h in huts] == [n.id for n in N.NOTIONS]
    assert sum(h["built"] for h in huts) == 17                    # every hut built (M6)
    assert all(len(h["short"]) <= 13 for h in huts) and len({h["short"] for h in huts}) == 17       # the name on its tag (M19)
    assert {o["id"] for o in sc["objects"] if o["kind"] == "sign"} == {f"sign-{t}" for t in N.TOPICS}
    assert {(e["from"], e["to"]) for e in sc["edges"]} == {(e["from"], e["to"]) for e in N.edges()}
    for o in sc["objects"]:
        assert o["tip"] and o["sheet"]["title"] and o["sheet"]["claim"]
    board = next(o for o in sc["objects"] if o["id"] == "board")
    assert len(board["sheet"]["list"]) == 17 + 1 and sc["lists"][0]["items"]   # the rules + the test tube (M12)
    assert sc["context"]["run"] == "a_s1"


def test_a_room_has_terms_sliders_doors_and_the_section(app):
    r = get(app, "/api/rules/mortality")
    assert r["tex"] == N.BY_ID["mortality"].equation
    assert all(t["say"] for t in r["terms"].values())
    b_G = next(p for p in r["params"] if p["key"] == "mortality.b_G")
    assert b_G["value"] == 0.1                                       # the run's own config
    assert {d["id"] for d in r["fed_by"]} == {e["from"] for e in N.edges() if e["to"] == "mortality"}
    assert {d["id"] for d in r["feeds"]} == {e["to"] for e in N.edges() if e["from"] == "mortality"}
    assert r["section"].startswith("<h4>A7.") and "**" not in r["section"]
    assert r["views"] == [{"id": "main", "title": ""}] and r["person"]
    assert get(app, "/api/rules/wage")["views"] == [{"id": "wage", "title": "Wage and skill"}]


def test_the_curve_follows_the_sliders_and_ignores_other_keys(app):
    base = get(app, "/api/rules/mortality/curve")
    steep = get(app, "/api/rules/mortality/curve?mortality.b_G=0.12")
    odd = get(app, "/api/rules/mortality/curve?economy.Phi=9&sim.seed=3")
    ours = N.curve(N.BY_ID["mortality"], None, {"mortality.b_G": 0.1}, rules.base_config(app.runs_dir / "a_s1"))
    assert np.allclose(np.array(base["series"][0]["y"], float), np.array(ours["series"][0]["y"], float))
    assert not np.allclose(base["series"][0]["y"], steep["series"][0]["y"])
    assert odd["series"] == base["series"]
    assert get(app, "/api/rules/school/curve?view=enrol")["view"] == "enrol"


def test_errors_are_plain_sentences(app):
    for path, status in (("/api/rules/nope", 404), ("/api/rules/mobility/curve", 409),
                         ("/api/rules/fatigue/curve?D=abc", 400), ("/api/rules/fatigue/x", 404)):
        with pytest.raises(ApiError) as e:
            app.handle("GET", path)
        assert e.value.status == status and str(e.value)


def test_slider_values_never_change_the_config(app):
    before = (app.runs_dir / "a_s1" / "config.yaml").read_text(encoding="utf-8")
    default = (ROOT / "config" / "default.yaml").read_text(encoding="utf-8")
    get(app, "/api/rules/fatigue/curve?needs.f_work=0.3")
    assert (app.runs_dir / "a_s1" / "config.yaml").read_text(encoding="utf-8") == before
    assert (ROOT / "config" / "default.yaml").read_text(encoding="utf-8") == default


def test_markdown_subset():
    h = rules.markdown_html("## A1. T\nSome **bold\nacross** lines.\n\n- one `x`\n  - two\n- three\n\n| a | b |\n|---|---|\n| 1 | 2 |")
    assert h == ("<h4>A1. T</h4><p>Some <strong>bold across</strong> lines.</p>"
                 "<ul><li>one <code>x</code><ul><li>two</li></ul></li><li>three</li></ul>"
                 '<table class="plain"><thead><tr><th>a</th><th>b</th></tr></thead>'
                 "<tbody><tr><td>1</td><td>2</td></tr></tbody></table>")


@pytest.mark.skipif(not (REAL / "yearly.parquet").exists(), reason="the real run fstable_s7 is not here")
@pytest.mark.parametrize("nid", [n.id for n in N.NOTIONS if n.person], ids=str)
def test_a_real_person_on_the_board(nid):
    p = rules.rule_person(nid, REAL, 150, 0)
    assert p["year"] == 150 and p["say"].startswith(f"Person {p['id']}")
    assert p == rules.rule_person(nid, REAL, 150, 0)                  # the same person each time
    assert rules.rule_person(nid, REAL, 150, 1)["id"] != p["id"] or p["eligible"] == 1
    assert set(p["states"]) <= {s.key for s in N.BY_ID[nid].states}
    assert p["curve"]["series"][0]["y"]
