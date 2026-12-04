"""M10 rooms of The findings (APP.md 9.9): P2 fitness landscape, P7 customs and by generation,
P8 personality, on the family run of M5 (known genomes) and by hand."""
import json

import numpy as np
import pandas as pd
import pytest

from app_fixtures import family_run  # noqa: I001 (puts analysis/ and src/ on the path first)
import digest
import evolution as E
import hypotheses as H
import landscape as LS
from app.panels import findings as F
from app.server import ApiError, App
from load import Run
from settings import app_settings


def settings():
    s = app_settings()
    s["digest"] = dict(s["digest"], min_cohort=5, z_flag=1.0)
    s["landscape"] = dict(s["landscape"], bins=4, map_bins=2, min_cell=3)
    s["personality"] = dict(s["personality"], bins=2, min_cell=3)
    return s


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    root = tmp_path_factory.mktemp("f")
    path, _ = family_run(root / "runs" / "fam_s3")
    s = settings()
    digest.write(path, s)
    a = App(root / "runs", settings=s)
    a.quiet = True
    return a


def get(app, path, status=200):
    try:
        st, _, body = app.handle("GET", path)
    except ApiError as e:
        st, body = e.status, json.dumps({"error": str(e)})
    assert st == status, body
    return json.loads(body)


# ---------------------------------------------------------------- P2
def test_the_cohorts_are_those_of_evolution_generations(app):
    run_dir = app.runs_dir / "fam_s3"
    s = app.settings["digest"]
    people, groups, om, idx = F.complete_cohorts(run_dir, app.settings)
    rows, _, _ = E.generations(Run(run_dir), float(s["gen_years"]), 0, min_cohort=int(s["min_cohort"]),
                               complete_years=float(s["complete_years"]))
    assert len(groups) == len(rows) >= 2
    for g, r in zip(groups, rows):
        assert sorted(people["id"][g["idx"]].tolist()) == sorted(r["cohort"]["ids"])
    # relative fitness pooled over everyone is 1 by construction, and 1 in each cohort
    assert om.mean() == pytest.approx(1.0)
    k = 0
    for g in groups:
        assert om[k:k + g["idx"].size].mean() == pytest.approx(1.0)
        k += g["idx"].size


def test_the_quadratic_is_c5_2s_fit():
    rng = np.random.default_rng(3)
    groups = []
    for _ in range(3):
        T = rng.normal(0, 1, 300)
        w = rng.poisson(np.exp(0.6 - 0.3 * T ** 2)).astype(float)
        groups.append((w, T))
    q = LS.quadratic(groups)
    st = H.stabilizing(groups)
    assert q["gamma"] == pytest.approx(st["gamma"]) and q["se_gamma"] == pytest.approx(st["se"])
    assert q["beta"] == pytest.approx(st["beta"]) and q["gamma"] < -3 * q["se_gamma"]


def test_the_landscape_route(app):
    d = get(app, "/api/landscape?trait=D&trait2=I")
    assert {"trait", "bins", "beta", "gamma", "se_beta", "se_gamma", "map", "cohorts", "note"} <= set(d)
    n = sum(b["n"] for b in d["bins"])
    assert sum(b["n"] * b["w"] for b in d["bins"]) / n == pytest.approx(1.0)        # pooled ω̄ = 1
    assert len(d["map"]["value"]) == 2 and d["map"]["x"] == "D"
    for row_n, row_v in zip(d["map"]["n"], d["map"]["value"]):
        for k, v in zip(row_n, row_v):
            assert (v is None) == (k < 3)                                           # blank under min_cell
    early, late = get(app, "/api/landscape?trait=D&half=early"), get(app, "/api/landscape?trait=D&half=late")
    assert len(early["cohorts"]) + len(late["cohorts"]) == len(d["cohorts"])
    get(app, "/api/landscape?trait=Z", 404)
    get(app, "/api/landscape?trait=D&half=middle", 400)


# ---------------------------------------------------------------- P8
def test_the_thirds_are_the_hand_computation(app):
    d = get(app, "/api/personality?outcome=happiness")
    p = pd.read_parquet(app.runs_dir / "fam_s3" / "digest" / "people.parquet")
    p = p[p.adult & np.isfinite(p.H)]
    for r in d["thirds"]:
        T = 1 / (1 + np.exp(-p["g_" + r["id"]]))
        lo, hi = p.H[T < 0.333], p.H[T >= 0.667]
        assert r["low"] == pytest.approx(lo.mean()) and r["high"] == pytest.approx(hi.mean())
        assert r["gap"] == pytest.approx(hi.mean() - lo.mean())
        assert r["se"] == pytest.approx(np.sqrt(hi.var() / len(hi) + lo.var() / len(lo)))
    gaps = [abs(r["gap"]) for r in d["thirds"]]
    assert gaps == sorted(gaps, reverse=True)
    assert {d["map"]["x"], d["map"]["y"]} == {d["thirds"][0]["id"], d["thirds"][1]["id"]}  # default: the two largest
    assert "coral above the mean" in d["note"]
    f = get(app, "/api/personality?outcome=fitness&x=I&y=D")
    assert f["map"]["x"] == "I" and f["n"] > 0
    get(app, "/api/personality?outcome=luck", 400)


def test_thirds_by_hand():
    r = LS.thirds([0.1, 0.2, 0.5, 0.8, 0.9], [1.0, 3.0, 5.0, 6.0, 10.0])
    assert (r["low"], r["mid"], r["high"], r["gap"]) == (2.0, 5.0, 8.0, 6.0)
    assert r["se"] == pytest.approx(np.sqrt(8 / 2 + 2 / 2)) and r["n"] == [2, 1, 2]


# ---------------------------------------------------------------- P7
def test_the_customs_room_and_by_generation(app):
    c = get(app, "/api/customs")
    assert isinstance(c["customs"], list) and c["note"]
    zs = [abs(x["z"] or 0) for x in c["customs"]]
    assert zs == sorted(zs, reverse=True)
    t = digest.read_part(app.runs_dir / "fam_s3", "customs")
    for x in c["customs"]:
        m = (t["custom"] == x["id"]) & (t["k"] >= 0)
        assert [w["value"] for w in x["windows"]] == pytest.approx(t["value"][m].tolist())
    g = get(app, "/api/generations?column=money_pc")
    assert g["column"] == "money_pc" and g["rows"] and [r["g"] for r in g["rows"]] == sorted(r["g"] for r in g["rows"])
    assert all(r["n"] >= 5 for r in g["rows"])
    get(app, "/api/generations?column=nothing", 404)


def test_the_rooms_are_reachable_from_the_scene(app):
    import yaml
    from app import scenes
    chapters = yaml.safe_load(scenes.CHAPTERS_FILE.read_text(encoding="utf-8"))
    for c in chapters["chapters"]:
        if c["id"] == "findings":
            c["built"] = True
    f = app.runs_dir.parent / "chapters.yaml"
    f.write_text(yaml.safe_dump(chapters, sort_keys=False), encoding="utf-8")
    app.chapters_file = f
    sc = get(app, "/api/scene/findings")
    rooms = {o["id"]: o for o in sc["objects"] if o["kind"] == "room"}
    assert {rooms[r]["panel"] for r in ("landscape", "customs", "personality")} == {"P2", "P7", "P8"}
    board = next(o for o in sc["objects"] if o["id"] == "board")
    assert {"landscape", "customs", "personality"} <= {r["open"] for r in board["sheet"]["rooms"]}
    assert get(app, "/api/chapters")["chapters"]          # the signs' status lines count customs apart, no crash
