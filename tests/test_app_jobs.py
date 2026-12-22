"""M9 (A new world): the launch form, the queue, deleting runs and the trash (docs/APP.md 6, 7).

Never touches the real runs/: every queue and server works in a temporary folder. The real engine
runs once for 2 years with N0 = 100 to the end (summary + digest); the other engine processes are
cancelled, killed or fail within a second or two.
"""
import copy
import hashlib
import json
import threading
import time
import urllib.error
import urllib.request

import pytest

from app import catalog, launch, trash
from app.jobs import Queue
from app.server import App, serve
from app_fixtures import tiny_run
from settings import app_settings


def settings(workers=2):
    s = copy.deepcopy(app_settings())
    s["jobs"]["max_workers"] = workers
    return s


# ---------------------------------------------------------------- pure rules
def test_form_reads_default_yaml():
    sections = launch.form()
    by_key = {f["key"]: f for s in sections for f in s["fields"]}
    assert by_key["founders.mode"]["type"] == "select" and by_key["founders.mode"]["choices"] == ["stable", "young"]
    assert by_key["family.birth_mode"]["choices"] == ["decision", "random"]
    assert by_key["love.mode"]["choices"] == ["market", "random"]
    assert by_key["education.enabled"]["type"] == "bool"
    assert by_key["effort.n_levels"]["type"] == "int" and by_key["family.tau"]["type"] == "float"
    assert by_key["family.tau"]["help"].startswith("inheritance tax")
    assert by_key["sim.seed"].get("own_field") is True
    flat = launch.default_flat()
    assert set(by_key) == set(flat)                     # every key of the config, none invented


def test_params_defaults():
    p = launch.params(settings(), {}, dirty=True)
    assert p["defaults"] == {"label": "", "years": 300, "seeds": [42, 7, 11], "n0": 1000}
    assert p["max_knobs"] == 2 and p["dirty"] is True and "uncommitted" in p["dirty_note"]
    assert p["estimate"]["sec_per_year_k"] == 3.8 and p["estimate"]["sec_per_year_n0"] is None


def test_run_id_rule():
    assert launch.run_id("default", 300, 42, set()) == "default_y300_s42"
    taken = {"default_y300_s42", "default_y300_s42_b"}
    assert launch.run_id("default", 300, 42, taken) == "default_y300_s42_c"
    assert launch.run_id("a b/../c", 2.0, 7, set()) == "a-b-..-c_y2_s7"
    s = settings()
    runs = launch.plan({"set": {"family.tau": 0.7}, "seeds": [42]}, s)
    assert runs[0]["run_id"] == "tau0.7_y300_s42" and runs[0]["world"] == "family.tau = 0.7 · 300 years"
    runs = launch.plan({"seeds": [42]}, s, taken={"default_y300_s42"})
    assert runs[0]["run_id"] == "default_y300_s42_b" and runs[0]["world"] == "default · 300 years"
    runs = launch.plan({"label": "my test", "seeds": "1, 2"}, s)
    assert [r["run_id"] for r in runs] == ["my-test_y300_s1", "my-test_y300_s2"]


def test_world_label_matches_catalog(tmp_path):
    """The label the form shows is the one the catalog gives the finished run."""
    diff = launch.world_diff({"family.tau": 0.3, "love.mode": "market"}, 2, 100, launch.default_flat())
    assert diff == {"family.tau": 0.3, "sim.years": 2, "sim.n0": 100}
    assert catalog.world_label(diff) == "family.tau = 0.3 · 2 years · N0 = 100"


def test_estimate():
    s = settings(workers=8)
    e = launch.estimate(3, 300, 1000, s)              # no reference run: 3.8 s and 180 kB per year x 1000
    assert e["seconds"] == pytest.approx(3.8 * 300) and e["bytes"] == pytest.approx(3 * 180e3 * 300)
    e = launch.estimate(16, 100, 500, s, {"sec_per_year_n0": 0.002, "bytes_per_year_n0": 100.0, "n_reference": 4})
    assert e["parallel"] == 8 and e["seconds"] == pytest.approx(0.002 * 100 * 500 * 16 / 8)
    assert e["bytes"] == pytest.approx(100 * 100 * 500 * 16) and e["basis"] == "reference runs"
    cat = {"runs": {
        "a": {"comparable": True, "scratch": False, "failed": False, "summary_missing": False, "years": 10, "n0": 100,
              "runtime_s": 10.0, "bytes": 1000},
        "b": {"comparable": True, "scratch": False, "failed": False, "summary_missing": False, "years": 10, "n0": 100,
              "runtime_s": 30.0, "bytes": 3000},
        "c": {"comparable": True, "scratch": False, "failed": False, "summary_missing": False, "years": 10, "n0": 100,
              "runtime_s": 20.0, "bytes": 2000},
        "old": {"comparable": False, "scratch": False, "failed": False, "summary_missing": False, "years": 10,
                "n0": 100, "runtime_s": 999.0, "bytes": 9},
        "_t": {"comparable": True, "scratch": True, "failed": False, "summary_missing": False, "years": 1,
               "n0": 1, "runtime_s": 999.0, "bytes": 9}}}
    r = launch.rates(cat)
    assert r == {"sec_per_year_n0": 0.02, "bytes_per_year_n0": 2.0, "n_reference": 3}


@pytest.mark.parametrize("body, words", [
    ({"set": {"family.nope": 1}}, "no parameter"),
    ({"set": {"nope": 1}}, "no parameter"),
    ({"set": {"family.tau": "high"}}, "is a number"),
    ({"set": {"effort.n_levels": 2.5}}, "whole number"),
    ({"set": {"education.enabled": 1}}, "true or false"),
    ({"set": {"love.mode": "arranged"}}, "must be one of"),
    ({"set": {"sim.seed": 3}}, "own field"),
    ({"seeds": []}, "at least one seed"),
    ({"seeds": [1, 1]}, "twice"),
    ({"years": 0}, "Years"),
    ({"sweep": {"family.tau": [0.1], "economy.Phi": [2], "skill.alpha": [0]}}, "at most 2"),
    ({"set": {"family.tau": 0.1}, "sweep": {"family.tau": [0.2]}}, "both set and swept"),
])
def test_validation(body, words):
    with pytest.raises(launch.InvalidLaunch, match=words):
        launch.plan(body, settings())


def test_values_are_coerced():
    runs = launch.plan({"set": {"family.tau": "0.3", "education.enabled": "false", "effort.n_levels": 6.0},
                        "seeds": [1]}, settings())
    assert runs[0]["set"] == {"family.tau": 0.3, "education.enabled": False, "effort.n_levels": 6}
    cmd = launch.command(runs[0], "out", "py")
    assert cmd[:3] == ["py", "-m", "lifesim"] and "family.tau=0.3" in cmd and "education.enabled=false" in cmd


def test_sweep_is_a_cartesian_product():
    runs = launch.plan({"sweep": {"family.tau": [0.3, 0.7], "education.enabled": [True, False]},
                        "seeds": [42, 7], "years": 2, "n0": 100}, settings())
    assert len(runs) == 8 and len({r["run_id"] for r in runs}) == 8
    assert len({r["world"] for r in runs}) == 4
    runs = launch.plan({"sweep": {"family.tau": "0.3, 0.7"}, "n_seeds": 2, "years": 2, "n0": 100}, settings())
    assert [(r["set"]["family.tau"], r["seed"]) for r in runs] == [(0.3, 1), (0.3, 2), (0.7, 1), (0.7, 2)]


# ---------------------------------------------------------------- the queue, with the real engine
def test_real_job_ends_done_with_summary_and_digest(tmp_path):
    runs = tmp_path / "runs"
    changed = []
    q = Queue(runs, settings(), on_change=lambda: changed.append(1))
    q.start()
    t0 = time.time()
    [job] = q.submit({"seeds": [3], "years": 2, "n0": 100})
    assert job["run_id"] == "default_n0100_y2_s3" and job["state"] in ("queued", "running")
    assert q.wait(timeout=120)
    took = time.time() - t0
    [snap] = q.snapshot()
    assert snap["state"] == "done", snap["lines"]
    assert set(snap) == {"id", "run_id", "world", "label", "seed", "state", "progress", "years", "n0", "set", "lines", "created"}
    assert snap["progress"] == 1.0 and any("done in" in line for line in snap["lines"])
    run = runs / "default_n0100_y2_s3"
    assert (run / "summary.json").exists() and (run / "digest" / "meta.json").exists()
    assert (run / "digest" / "insights.json").exists()
    assert not any((runs / "_running").iterdir()) and changed
    saved = json.loads((runs / "_jobs.json").read_text(encoding="utf-8"))
    assert saved["jobs"][0]["state"] == "done"
    cat = catalog.build(runs)
    assert list(cat["runs"]) == ["default_n0100_y2_s3"]        # _running, _trash, _jobs.json are not runs
    r = cat["runs"]["default_n0100_y2_s3"]
    assert not r["failed"] and not r["summary_missing"] and r["world"] == snap["world"]
    print(f"2-year job with summary and digest: {took:.1f}s")


def test_failed_job_keeps_folder_and_lines(tmp_path):
    runs = tmp_path / "runs"
    q = Queue(runs, settings())
    [job] = q.submit({"seeds": [1], "years": 2, "n0": 100, "set": {"effort.n_levels": 0}})
    assert q.wait(timeout=60)
    [snap] = q.snapshot()
    assert snap["state"] == "failed" and any("Error" in line for line in snap["lines"])
    run = runs / job["run_id"]
    failed = json.loads((run / "failed.json").read_text(encoding="utf-8"))
    assert failed["returncode"] != 0 and failed["lines"] == snap["lines"]
    r = catalog.build(runs)["runs"][job["run_id"]]
    assert r["failed"] is True and r["diff"]["effort.n_levels"] == 0


def test_cancel_removes_the_folder_and_queue_limits_workers(tmp_path):
    runs = tmp_path / "runs"
    q = Queue(runs, settings(workers=1))
    try:
        a, b = q.submit({"seeds": [1, 2], "years": 300, "n0": 100})
        assert [j["state"] for j in q.snapshot()] == ["running", "queued"]   # one worker: the second waits
        (runs / "_running" / a["id"]).mkdir(parents=True, exist_ok=True)   # the CLI writes its logs at the end
        q.cancel(b["id"])
        q.cancel(a["id"])
        assert [j["state"] for j in q.snapshot()] == ["cancelled", "cancelled"]
        assert not (runs / "_running" / a["id"]).exists() and not (runs / a["run_id"]).exists()
        assert q.wait(timeout=5) and not q.procs
        with pytest.raises(ValueError):
            q.cancel(a["id"])
    finally:
        q.shutdown()


def test_restart_marks_running_jobs_interrupted(tmp_path):
    runs = tmp_path / "runs"
    q = Queue(runs, settings(workers=1))
    try:
        a, b = q.submit({"seeds": [1, 2], "years": 300, "n0": 100})
        assert q.snapshot()[0]["state"] == "running"
        (runs / "_running" / a["id"]).mkdir(parents=True, exist_ok=True)
    finally:
        q.shutdown()                                                # the server dies: states stay as they were
    assert [j["state"] for j in json.loads((runs / "_jobs.json").read_text(encoding="utf-8"))["jobs"]] == \
        ["running", "queued"]
    q2 = Queue(runs, settings(workers=1))
    try:
        q2.start()
        assert [j["state"] for j in q2.snapshot()] == ["interrupted", "queued"]
        assert q2.paused and not (runs / "_running" / a["id"]).exists() and not q2.procs   # waits for "resume"
        q2.resume()
        assert [j["state"] for j in q2.snapshot()] == ["running", "queued"]   # the interrupted job is rebuilt first
    finally:
        q2.shutdown()


# ---------------------------------------------------------------- deleting and the trash
def hashes(folder):
    return {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob("*")) if p.is_file()}


def make_runs(runs):
    tiny_run(runs / "a_s1", seed=1, events=True)
    import summary
    summary.write(runs / "a_s1")
    (runs / "a_s1" / "digest").mkdir()
    (runs / "a_s1" / "digest" / "meta.json").write_text("{}", encoding="utf-8")
    (runs / "a_s1" / "app_cache").mkdir()
    (runs / "a_s1" / "app_cache" / "x.json").write_text("[1]", encoding="utf-8")
    tiny_run(runs / "_scratch", seed=2)


def test_delete_logs_then_restore_is_identical(tmp_path):
    runs = tmp_path / "runs"
    make_runs(runs)
    before = hashes(runs / "a_s1")
    t = trash.delete(runs, "a_s1", "logs")
    left = sorted(p.name for p in (runs / "a_s1").iterdir())
    assert left == ["config.yaml", "meta.json", "summary.json"]
    assert json.loads((runs / "a_s1" / "summary.json").read_text(encoding="utf-8"))["logs_deleted"] is True
    assert catalog.build(runs, version="v-test")["runs"]["a_s1"]["logs_deleted"] is True
    assert t["name"].startswith("a_s1__") and (runs / "_trash" / t["name"] / "yearly.parquet").exists()
    trash.restore(runs, t["name"])
    assert hashes(runs / "a_s1") == before
    assert trash.listing(runs)["n"] == 0


def test_delete_all_then_empty_frees_the_size(tmp_path):
    runs = tmp_path / "runs"
    make_runs(runs)
    size = catalog.folder_bytes(runs / "a_s1")
    t = trash.delete(runs, "a_s1", "all")
    assert not (runs / "a_s1").exists() and (runs / "_trash" / t["name"] / "daily.parquet").exists()
    assert "a_s1" not in catalog.build(runs, version="v-test")["runs"]
    listed = trash.listing(runs)
    assert listed["n"] == 1 and listed["bytes"] >= size
    freed = trash.empty(runs)
    assert freed == {"n": 1, "bytes": listed["bytes"]} and catalog.folder_bytes(runs / "_trash") == 0


# ---------------------------------------------------------------- the routes
@pytest.fixture
def server(tmp_path):
    runs = tmp_path / "runs"
    make_runs(runs)
    app = App(runs, static_dir=tmp_path, settings=settings(), version="v-test")
    app.quiet = True
    httpd = serve(app, 0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}", runs, app
    app.jobs.shutdown()
    httpd.shutdown()
    httpd.server_close()


def call(url, method="GET", body=None):
    data = json.dumps(body).encode("utf-8") if body is not None else (b"" if method == "POST" else None)
    req = urllib.request.Request(url, method=method, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def test_routes_params_preview_and_jobs(server):
    base, runs, app = server
    status, p = call(base + "/api/params")
    assert status == 200 and p["defaults"]["years"] == 300 and p["sections"][0]["name"] == "founders"
    status, out = call(base + "/api/jobs/preview", "POST", {"sweep": {"family.tau": [0.3, 0.7]}, "seeds": [1, 2],
                                                            "years": 2, "n0": 100})
    assert status == 200 and len(out["runs"]) == 4 and len(out["worlds"]) == 2 and out["estimate"]["runs"] == 4
    status, out = call(base + "/api/jobs", "POST", {"set": {"family.nope": 1}})
    assert status == 400 and "no parameter" in out["error"]
    status, out = call(base + "/api/jobs")
    assert status == 200 and out["jobs"] == [] and out["paused"] is False
    status, out = call(base + "/api/jobs/nope/cancel", "POST")
    assert status == 404


def test_routes_delete_restore_and_bulk(server):
    base, runs, _ = server
    status, out = call(base + "/api/runs/a_s1/delete", "POST", {"mode": "logs"})
    assert status == 200 and out["trashed"][0]["mode"] == "logs"
    status, out = call(base + "/api/trash")
    assert status == 200 and out["n"] == 1
    name = out["items"][0]["name"]
    status, out = call(f"{base}/api/trash/{name}/restore", "POST")
    assert status == 200 and out == {"run_id": "a_s1", "mode": "logs"}
    status, out = call(base + "/api/runs/delete", "POST", {"mode": "all", "group": "scratch"})
    assert status == 200 and [t["run_id"] for t in out["trashed"]] == ["_scratch"]
    status, out = call(base + "/api/runs/delete", "POST", {"mode": "all", "runs": ["a_s1"]})
    assert status == 200 and not (runs / "a_s1").exists()
    status, out = call(base + "/api/trash/empty", "POST")
    assert status == 200 and out["n"] == 2 and out["bytes"] > 0


@pytest.mark.parametrize("path", ["/api/runs/../delete", "/api/runs/..%2Fa_s1/delete", "/api/runs/a_s1%2F..%2F..%2Fx/delete",
                                  "/api/runs/%2E%2E/delete", "/api/trash/..%2F..%2Fruns/restore",
                                  "/api/trash/%2E%2E/restore", "/api/jobs/..%2F_jobs/cancel"])
def test_bad_ids_are_refused(server, path):
    base, runs, _ = server
    status, out = call(base + path, "POST", {"mode": "all"})
    assert status in (400, 404) and "error" in out
    assert (runs / "a_s1" / "config.yaml").exists()


def test_bad_mode_and_body(server):
    base, _, _ = server
    assert call(base + "/api/runs/a_s1/delete", "POST", {"mode": "everything"})[0] == 400
    req = urllib.request.Request(base + "/api/jobs", method="POST", data=b"{not json")
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(req)
    assert e.value.code == 400
