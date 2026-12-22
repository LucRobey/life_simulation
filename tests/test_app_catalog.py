"""M0: the catalog groups runs into worlds and experiments (docs/APP.md 4.3)."""
from app_fixtures import tiny_run

from app import catalog

V = "v-test"


def build(tmp_path, **kw):
    return catalog.build(tmp_path, version=V, **kw)


def test_two_seeds_one_world(tmp_path):
    tiny_run(tmp_path / "a_s1", seed=1)
    tiny_run(tmp_path / "a_s2", seed=2)
    cat = build(tmp_path)
    assert len(cat["worlds"]) == 1
    w = next(iter(cat["worlds"].values()))
    assert w["runs"] == ["a_s1", "a_s2"] and w["n_seeds"] == 2
    assert w["label"] == "default · 10 years · N0 = 4"         # years come from meta.json, not config.yaml
    assert w["typical"] == "a_s1"                     # fewer than 3 summaries: lowest seed
    assert cat["runs"]["a_s1"]["world"] == w["id"] and cat["baselines"] == [w["id"]]


def test_one_knob_is_an_experiment_with_the_default_as_reference(tmp_path):
    tiny_run(tmp_path / "base_s1")
    tiny_run(tmp_path / "tau3_s1", set={"family.tau": 0.3})
    tiny_run(tmp_path / "tau6_s1", set={"family.tau": 0.6})
    cat = build(tmp_path)
    assert len(cat["experiments"]) == 1
    e = cat["experiments"][0]
    assert e["knobs"] == ["family.tau"] and e["reference"] == "default · 10 years · N0 = 4"
    assert e["worlds"] == ["default · 10 years · N0 = 4", "family.tau = 0.3 · 10 years · N0 = 4",
                           "family.tau = 0.6 · 10 years · N0 = 4"]


def test_too_many_knobs_and_scratch_and_hidden(tmp_path):
    tiny_run(tmp_path / "x_s1", set={"family.tau": 0.3, "economy.Phi": 2.5, "needs.r_h": 0.3})
    tiny_run(tmp_path / "_tmp", seed=5)
    tiny_run(tmp_path / "_running" / "job1")
    tiny_run(tmp_path / "_trash")
    cat = build(tmp_path)
    assert set(cat["runs"]) == {"x_s1", "_tmp"}
    assert len(cat["other_worlds"]) == 1 and cat["experiments"] == []
    assert cat["runs"]["_tmp"]["scratch"] and cat["scratch"] == [cat["runs"]["_tmp"]["world"]]


def test_older_version_not_comparable(tmp_path):
    tiny_run(tmp_path / "old_s1", version="v-old")
    tiny_run(tmp_path / "new_s1")
    cat = build(tmp_path)
    assert cat["runs"]["old_s1"]["comparable"] is False and cat["runs"]["new_s1"]["comparable"]
    assert cat["older"]["runs"] == ["old_s1"] and cat["older"]["bytes"] > 0
    assert cat["baselines"] == [cat["runs"]["new_s1"]["world"]]


def test_typical_seed_by_z_scores(tmp_path):
    for seed, g, h in [(1, 0.2, 0.5), (2, 0.4, 0.6), (3, 0.9, 0.9)]:
        tiny_run(tmp_path / f"w_s{seed}", seed=seed,
                 summary={"gini_wealth": g, "mean_H": h, "pop_mean": 100, "lambda2": None, "seed": seed})
    cat = build(tmp_path)
    w = next(iter(cat["worlds"].values()))
    assert w["typical"] == "w_s2"
    assert cat["runs"]["w_s2"]["typical"] and not cat["runs"]["w_s1"]["typical"]
    assert w["headline"]["gini_wealth"]["mean"] == 0.5 and w["headline"]["lambda2"] is None


def test_flags(tmp_path):
    r = tiny_run(tmp_path / "f_s1")
    (r / "events.parquet").unlink(missing_ok=True)
    cat = build(tmp_path)
    run = cat["runs"]["f_s1"]
    assert run["summary_missing"] and run["logs_deleted"] and not run["failed"]


# ---------------------------------------------------------------- reading only what changed
def counting(monkeypatch):
    from app import catalog
    read, real = [], catalog.scan_run
    monkeypatch.setattr(catalog, "scan_run", lambda path, default: read.append(path.name) or real(path, default))
    return read


def test_a_run_is_read_again_only_when_a_file_in_it_changed(tmp_path, monkeypatch):
    from app.server import App
    for k in (1, 2, 3):
        tiny_run(tmp_path / f"a_s{k}", seed=k, summary={"gini_wealth": 0.1 * k})
    read = counting(monkeypatch)
    app = App(tmp_path, version="v-test")
    first = app.catalog(fresh=True)
    assert sorted(read) == ["a_s1", "a_s2", "a_s3"]
    read.clear()
    assert app.catalog(fresh=True) is first and read == []                     # nothing changed: nothing read
    (tmp_path / "a_s2" / "summary.json").write_text('{"gini_wealth": 0.75}', encoding="utf-8")
    second = app.catalog(fresh=True)
    assert read == ["a_s2"] and second["runs"]["a_s2"]["summary"] == {"gini_wealth": 0.75}
    assert second["runs"]["a_s1"]["summary"] == {"gini_wealth": 0.1}
    read.clear()
    (tmp_path / "a_s3" / "digest").mkdir()                                     # a file deeper in the folder counts too
    (tmp_path / "a_s3" / "digest" / "x.json").write_text("1234", encoding="utf-8")
    third = app.catalog(fresh=True)
    assert read == ["a_s3"] and third["runs"]["a_s3"]["bytes"] == second["runs"]["a_s3"]["bytes"] + 4
    assert third == build(tmp_path)                                            # the same catalog as reading everything


def test_runs_that_come_and_go_are_seen_at_once(tmp_path):
    import shutil
    from app.server import App
    tiny_run(tmp_path / "a_s1")
    app = App(tmp_path, version="v-test")
    assert set(app.catalog(fresh=True)["runs"]) == {"a_s1"}
    tiny_run(tmp_path / "a_s2", seed=2)
    cat = app.catalog(fresh=True)
    assert set(cat["runs"]) == {"a_s1", "a_s2"} and cat["worlds"][cat["baselines"][0]]["n_seeds"] == 2
    shutil.rmtree(tmp_path / "a_s1")
    cat = app.catalog(fresh=True)
    assert set(cat["runs"]) == {"a_s2"} and cat["worlds"][cat["baselines"][0]]["n_seeds"] == 1


def test_a_summary_that_could_not_be_read_is_asked_again(tmp_path, monkeypatch):
    from app import catalog
    tiny_run(tmp_path / "a_s1", summary={"gini_wealth": 0.5})
    scanner, real = catalog.Scanner(), catalog._read_json
    monkeypatch.setattr(catalog, "_read_json", lambda p: None if p.name == "summary.json" else real(p))
    scanner.look(tmp_path)
    assert catalog.build(tmp_path, scanner=scanner)["runs"]["a_s1"]["summary"] is None
    monkeypatch.setattr(catalog, "_read_json", real)
    assert scanner.look(tmp_path)
    assert catalog.build(tmp_path, scanner=scanner)["runs"]["a_s1"]["summary"] == {"gini_wealth": 0.5}


def test_a_request_looks_at_the_runs_once(tmp_path, monkeypatch):
    from app import catalog
    from app.server import App
    tiny_run(tmp_path / "a_s1", summary={"gini_wealth": 0.5})
    app, looks, real = App(tmp_path, version="v-test"), [], catalog.Scanner.look
    monkeypatch.setattr(catalog.Scanner, "look", lambda self, *a: looks.append(1) or real(self, *a))
    app.handle("GET", "/api/chapters?run=a_s1")
    assert len(looks) == 1
    app.handle("GET", "/api/chapters?run=a_s1")
    assert len(looks) == 2                                                     # and the next request looks again
