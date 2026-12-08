"""M12, T6: the test tube's routes (docs/APP.md 9.10): the builder's defaults from the run's typical
household and one household run by the real engine, in the exact JSON the room reads."""
import json

import pytest

from app_fixtures import ROOT  # noqa: I001 (puts analysis/ and src/ on the path first)
from app import rules, tube
from app.server import ApiError, App
from app.typical import typical
from lifesim.config import load
from lifesim.sim import World


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    """A real 3-year engine run of 150 founders (logs only, no digest)."""
    runs = tmp_path_factory.mktemp("runs")
    cfg = load(ROOT / "config" / "default.yaml")
    cfg.sim["n0"] = 150
    w = World(cfg, seed=5)
    w.run(3)
    w.log.write(runs / "small_s5", cfg, w.meta(1.0))
    return runs


def test_typical_person_is_the_median_of_working_age(runs):
    import pyarrow.parquet as pq
    import numpy as np
    cfg = rules.base_config(runs / "small_s5")
    x = typical(runs / "small_s5", None, cfg)
    t = pq.read_table(runs / "small_s5" / "yearly.parquet").to_pandas()
    t = t[t.year == t.year.max()]
    t = t[(t.age >= 18) & (t.age < cfg.life.R)]
    assert x["year"] == int(t.year.max())
    assert x["S"] == pytest.approx(np.median(t.skill)) and x["lam"] == pytest.approx(np.median(t.lambda_mean))
    assert x["n"] == max(1, int(round(np.median(t.n_hh))))
    assert x["p"] == cfg.prices.p_food and x["Ne"] == 1000.0     # no digest: the base price, N_e = 1000


def test_defaults_shape(runs):
    app = App(runs)
    _, _, body = app.handle("GET", "/api/testtube?run=small_s5")
    d = json.loads(body)
    keys = {"year", "years", "years_max", "kids_max", "seed", "days_per_second", "N_market", "p_food", "p0", "eta",
            "N_ref", "h_starve", "adult_age", "R", "adults", "kids", "money", "K", "traits"}
    assert keys <= set(d)
    assert 1 <= len(d["adults"]) <= 2
    for a in d["adults"]:
        assert {"sex", "age", "traits", "S", "E"} == set(a) and set(a["traits"]) == set("IDAWPCG")
    assert all({"sex", "age"} == set(k) for k in d["kids"])
    assert [t["key"] for t in d["traits"]] == list("IDAWPCG")


def test_run_shape_and_same_seed_same_days(runs):
    app = App(runs)
    _, _, body = app.handle("GET", "/api/testtube?run=small_s5")
    d = json.loads(body)
    fam = {"adults": d["adults"], "kids": [{"sex": 0, "age": 12}], "money": 100, "K": 500, "years": 0.5, "seed": 2,
           "N_market": 1200}
    _, _, b1 = app.handle("POST", "/api/testtube?run=small_s5", json.dumps(fam).encode())
    out = json.loads(b1)
    assert {"days", "seed", "years", "price", "runtime_s", "stopped", "members", "hh", "people", "events",
            "household", "N_market"} <= set(out)
    n = out["days"]
    assert len(out["price"]) == n and all(len(v) == n for v in out["hh"].values())
    for m in out["members"]:
        assert {"id", "sex", "role", "first", "last"} == set(m)
        assert set(out["people"][str(m["id"])]) == {"age", "h", "F", "e", "t", "wage", "H", "school"}
    for e in out["events"]:
        assert {"day", "type", "person", "say"} == set(e)
    _, _, b2 = app.handle("POST", "/api/testtube?run=small_s5", json.dumps(fam).encode())
    again = json.loads(b2)
    out.pop("runtime_s"), again.pop("runtime_s")
    assert again == out


def test_bad_households_are_refused(runs):
    app = App(runs)
    for fam in ({"adults": []}, {"adults": [{"age": 30}] * 3},
                {"adults": [{"age": 30, "traits": {"I": 2}}]}, {"adults": [{"age": 10}]},
                {"adults": [{"age": 30}], "kids": [{"age": 30}]}, {"adults": [{"age": 30}], "years": 50}):
        with pytest.raises(ApiError) as e:
            app.handle("POST", "/api/testtube?run=small_s5", json.dumps(fam).encode())
        assert e.value.status == 400
    with pytest.raises(ApiError):
        app.handle("POST", "/api/testtube?run=small_s5", b"not json")


def test_the_meadow_has_the_tube(runs):
    m = rules.meadow(run_dir=runs / "small_s5")
    t = next(o for o in m["objects"] if o["id"] == "testtube")
    assert t["kind"] == "tube" and t["opens"] == {"depth": "room", "room": "testtube"}
    assert tube.household({"adults": [{"age": 30}]}, {"testtube": {"kids_max": 6}}, rules.base_config(None))["kids"] == []
