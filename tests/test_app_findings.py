"""M5: The findings: the scene (flags where each finding lives), P1 gene fate and gradients, P3
winners, Z2 breeding bench, on the small family run of app_fixtures.family_run."""
import json

import numpy as np
import pytest
import yaml

from app_fixtures import family_run, tiny_run  # noqa: I001 (puts analysis/ and src/ on the path first)
import digest
from app import scenes
from app.panels import findings as F
from app.server import ApiError, App
from detectors.cards import CARD_KEYS
from settings import app_settings


def settings():
    s = app_settings()
    s["digest"] = dict(s["digest"], min_cohort=5, z_flag=1.0)
    return s


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    root = tmp_path_factory.mktemp("f")
    path, _ = family_run(root / "runs" / "fam_s3")
    s = settings()
    digest.write(path, s)
    chapters = yaml.safe_load(scenes.CHAPTERS_FILE.read_text(encoding="utf-8"))
    for c in chapters["chapters"]:
        if c["id"] == "findings":
            c["built"] = True
    (root / "chapters.yaml").write_text(yaml.safe_dump(chapters, sort_keys=False), encoding="utf-8")
    a = App(root / "runs", settings=s)
    a.chapters_file = root / "chapters.yaml"
    a.quiet = True
    return a


def get(app, path):
    status, _, body = app.handle("GET", path)
    assert status == 200
    return json.loads(body)


def test_every_finding_has_a_flag_at_its_place_and_every_flag_opens_a_board(app):
    sc = get(app, "/api/scene/findings?year=60")
    cards = digest.read_insights(app.runs_dir / "fam_s3")
    flags = [o for o in sc["objects"] if o["kind"] == "flag"]
    assert {o["id"] for o in flags} == {c["id"] for c in cards} and len(flags) >= 2
    for c in cards:
        assert set(c) == set(CARD_KEYS)
    places = {o["id"] for o in sc["objects"] if o["kind"] in F.PLACES}
    for o in flags:
        assert o["place"] in places | {"board"} and o["verdict"] in ("supported", "refuted", "not testable yet")
        ev = o["sheet"]["evidence"]
        assert ev["effect"] and ev["why"] and ev["here"]
        b = ev["board"]
        if b["kind"] == "fate":
            d = get(app, f"/api/genes/fate/{b['gene']}")
            assert d["funnel"]["series"][0]["y"] and len(d["z"]["z"]) == d["K"]
        elif b["kind"] == "winners":
            assert get(app, "/api/winners")["testable"]
        else:
            assert b["kind"] == "drift" and set(b["Z"]) == set(b["genes"])
    gene_flags = [o for o in flags if o["sheet"]["evidence"]["board"]["kind"] == "fate"]
    for o in gene_flags:
        assert o["place"] == F.PLACE_OF_GENE[o["sheet"]["evidence"]["board"]["gene"]]
    assert [o for o in flags if o["id"] == "winners:c5_5"][0]["place"] == "graveyard"
    assert sc["context"]["year"] == 60 and sc["village"]["year"] == 60 and "timeline" not in sc
    v = scenes.village(app.runs_dir / "fam_s3", 60, app.settings)
    assert sc["village"]["houses"] == json.loads(json.dumps(scenes.marks(v, app.settings)["houses"]))


def test_the_notice_board_lists_every_finding_and_walks_into_the_three_rooms(app):
    sc = get(app, "/api/scene/findings")
    objects = {o["id"]: o for o in sc["objects"]}
    items = objects["board"]["sheet"]["list"]
    flags = [o["id"] for o in sc["objects"] if o["kind"] == "flag"]
    assert [it["open"] for it in items if not it.get("room")] == flags
    rooms = [it["open"] for it in items if it.get("room")]
    assert rooms == ["fate", "winners", "bench"]
    for r in rooms:
        assert objects[r]["opens"]["depth"] == "room"
    for p in F.PLACES:
        if p != "board":
            assert objects[p]["sheet"]["claim"]


def test_the_status_counts_verdicts_and_genes_within_drift():
    cards = [{"id": "gene_selection:D", "verdict": "supported", "data": {}},
             {"id": "winners:c5_5", "verdict": "refuted", "data": {}},
             {"id": "gene_selection:drift", "verdict": "supported", "data": {"genes": ["A", "W", "C"]}}]
    assert F.status(cards) == "1 supported · 1 refuted · 3 within drift"
    assert F.status([]) == "no finding yet"


def test_the_sign_says_the_findings_status(app):
    d = get(app, "/api/chapters")
    sign = [c for c in d["chapters"] if c["id"] == "findings"][0]
    assert sign["status"] == F.status(digest.read_insights(app.runs_dir / "fam_s3"))


def test_the_fate_board_is_the_digest(app):
    d = get(app, "/api/genes/fate/d_child?year=40")
    g = digest.read_part(app.runs_dir / "fam_s3", "genes", [("gene", "=", "d_child")])
    assert d["funnel"]["series"][0]["y"] == pytest.approx(list(g["mean"]))
    z0 = g["mean"][0]
    assert d["funnel"]["band"]["hi"] == pytest.approx(list(z0 + 2 * g["sigma"]))
    assert d["price"]["S"] == pytest.approx(list(g["S"])) and d["price"]["T"] == pytest.approx(list(g["T"]))
    assert d["z"]["z"] == pytest.approx(list(g["z"])) and d["Z"] == pytest.approx(g["Z"][0])
    assert d["gens"][d["peg"]]["from"] <= 40 < d["gens"][d["peg"]]["to"]
    assert {x["id"] for x in d["genes"]} == {"I", "D", "d_child", "altruism"}
    gr = get(app, "/api/genes/gradients")
    assert len(gr["beta"]) == 3 and len(gr["beta"][0]) == 4 and len(gr["r2"]) == 3


def test_winners_board(app):
    d = get(app, "/api/winners")
    assert [c["id"] for c in d["columns"]] == ["descendants", "wealth", "happiness"]
    assert all(len(c["rows"]) == 2 for c in d["columns"])        # the family logs the genes of I and D
    assert {p["kind"] for p in d["pairs"]} == {"overlap", "spearman"} and d["words"]


def test_the_breeding_bench_is_stable_and_unbiased(app):
    q = "/api/genes/breed?mother=20&father=21&n=4000"
    a, b = get(app, q), get(app, q)
    assert [s["counts"] for s in a["strips"]] == [s["counts"] for s in b["strips"]]
    for s in a["strips"]:
        assert sum(s["counts"]) == 4000 and s["q10"] <= s["q50"] <= s["q90"]
        parents = (s["gene_mother"] + s["gene_father"]) / 2
        assert abs(s["gene_mean"] - parents) < 3 * s["gene_se"] + 1e-12, s["gene"]
    assert len(a["lookalikes"]) == 5 and a["mother"]["id"] == 20 and a["father"]["id"] == 21
    d = [x["distance"] for x in a["lookalikes"]]
    assert d == sorted(d)
    r1, r2 = get(app, "/api/genes/breed?mother=random&father=random&year=40"), get(app, "/api/genes/breed?year=40")
    assert r1["random"] and r1["mother"]["id"] == r2["mother"]["id"]
    assert get(app, "/api/genes/breed?year=40&draw=1")["draw"] == 1


def test_the_breeding_bench_uses_the_models_inherit(app):
    from lifesim import genetics
    from app.rules import base_config
    s = app.settings["digest"]
    people = digest.read_part(app.runs_dir / "fam_s3", "people")
    genes = [c[2:] for c in people if c.startswith("g_")]
    i, j = (int(np.flatnonzero(people["id"] == k)[0]) for k in (20, 21))
    G = np.column_stack([people["g_" + g] for g in genes])
    kids = genetics.inherit(np.random.default_rng(int(s["breed_seed"])), base_config(app.runs_dir / "fam_s3"),
                            np.tile(G[i], (50, 1)), np.tile(G[j], (50, 1)))
    d = get(app, "/api/genes/breed?mother=20&father=21&n=50")
    for k, st in enumerate(d["strips"]):
        assert st["gene_mean"] == pytest.approx(kids[:, k].mean())


def test_errors_say_so(app, tmp_path):
    for path, status in (("/api/genes/fate/nope", 404), ("/api/genes/breed?mother=99999&father=1", 409),
                         ("/api/genes/breed?mother=x&father=1", 400), ("/api/genes/breed?mother=20&father=21&n=0", 400)):
        with pytest.raises(ApiError) as e:
            app.handle("GET", path)
        assert e.value.status == status, path
    old = tiny_run(tmp_path / "runs" / "o_s1", years=12, events=True)
    digest.write(old)
    meta = old / "digest" / "meta.json"
    m = json.loads(meta.read_text())
    m["digest_version"] = 3
    meta.write_text(json.dumps(m))
    a = App(tmp_path / "runs", settings=app.settings)
    a.chapters_file = app.chapters_file
    for path in ("/api/scene/findings?run=o_s1", "/api/winners?run=o_s1", "/api/genes/gradients?run=o_s1"):
        with pytest.raises(ApiError) as e:
            a.handle("GET", path)
        assert e.value.status == 409, path
