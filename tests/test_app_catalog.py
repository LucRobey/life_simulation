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
