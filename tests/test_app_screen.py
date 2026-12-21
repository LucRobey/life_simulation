"""T9, which knobs matter (docs/ANALYSIS.md "Which knobs matter", APP.md 9.11)."""
import json

import numpy as np
import pytest

from app_fixtures import tiny_run  # noqa: F401,I001 (puts analysis/ and src/ on the path first)
import screen as S


def test_the_two_values_of_a_knob():
    assert S.values(2.0, 2) == (1.0, 4.0) and S.values(0.005, 2) == (0.0025, 0.01)
    assert S.values(5, 2) == (3, 10) and S.values(1, 2) == (1, 2) and S.values(30, 2) == (15, 60)   # halves up, never below 1
    assert all(isinstance(v, int) for v in S.values(5, 2)) and all(isinstance(v, float) for v in S.values(1.0, 2))
    assert S.folder("love.n_meet", 3, 100.0, 42) == "screen_love.n_meet_3_y100_s42"
    assert S.folder("mortality.b_G", 0.0425, 100, 7) == "screen_mortality.b_G_0.0425_y100_s7"


def test_the_plan_skips_runs_already_made(tmp_path):
    screen = {"knobs": ["a.x", "a.n"], "factor": 2, "seeds": [1, 2], "years": 10}
    todo = S.plan(tmp_path, screen, {"a.x": 1.0, "a.n": 4})
    assert [(k, v, s) for k, v, s, _ in todo] == [(None, None, 1), (None, None, 2),          # the default world first
                                                   ("a.x", 0.5, 1), ("a.x", 0.5, 2), ("a.x", 2.0, 1), ("a.x", 2.0, 2),
                                                   ("a.n", 2, 1), ("a.n", 2, 2), ("a.n", 8, 1), ("a.n", 8, 2)]
    assert todo[0][3] == "screen_default_y10_s1"
    (tmp_path / todo[2][3]).mkdir()
    (tmp_path / todo[2][3] / "meta.json").write_text("{}")
    assert len(S.plan(tmp_path, screen, {"a.x": 1.0, "a.n": 4})) == 9


def test_the_plan_prints_plain_lines(tmp_path):
    """Its lines feed xargs: a Windows line end once put a "\\r" at the end of every folder name (2026-12-11)."""
    import subprocess
    import sys
    out = subprocess.run([sys.executable, str(S.ROOT / "analysis" / "screen.py"), "plan", str(tmp_path)], capture_output=True, check=True).stdout
    assert out and b"\r" not in out and out.count(b"\n") == len(out.splitlines())
    first, second = out.splitlines()[:2]
    assert first.split() == [b"42", b"screen_default_y100_s42"] and second.split()[1:] == [b"screen_default_y100_s7"]
    assert any(b"economy.Phi=4" in line for line in out.splitlines())


def test_effect_and_bend_by_hand():
    d = S.effect([1, 2, 3], [4, 5, 6], [10, 11, 12], 2.0, 3)
    assert (d["E"], d["B"]) == pytest.approx(((11 - 2) / 2, (11 + 2 - 10) / 2))
    assert (d["luckE"], d["luckB"]) == pytest.approx((np.sqrt(2 / 3), np.sqrt(2 / 3 + 4 / 3)))
    assert d["beyond"] and not d["bent"]                                            # 4.5 > 3·0.816; 1.5 < 3·1.414
    assert type(d["beyond"]) is bool and type(d["bent"]) is bool and json.dumps(d)  # plain JSON, not numpy booleans
    d = S.effect([1, 2, 3], [2, 2, 2, 2, 2], [1, 2], 1.0, 3)
    assert d["luckE"] == pytest.approx(np.sqrt(1 / 3 + 1 / 2)) and d["luckB"] == pytest.approx(np.sqrt(1 / 3 + 1 / 2 + 4 / 5))
    assert S.effect([], [1], [1], 1.0, 3)["E"] is None and S.effect([1], [1], [1], 0.0, 3)["B"] is None


def test_luck_alone_flags_at_the_rate_it_says():
    """A knob that does nothing: E ~ N(0, 1/n⁻ + 1/n⁺) with s exact, so |E| > k sd at the rate 2(1 − Φ(k))."""
    rng = np.random.default_rng(3)
    x = rng.normal(size=(200_000, 3, 3))                                            # s = 1: worlds lo, mid, hi of 3 seeds
    lo, mid, hi = x[:, 0].mean(1), x[:, 1].mean(1), x[:, 2].mean(1)
    E, B = hi - lo, hi + lo - 2 * mid
    d = S.effect([0] * 3, [0] * 3, [0] * 3, 1.0, 2)
    assert np.mean(np.abs(E) > 2 * d["luckE"]) == pytest.approx(0.0455, abs=0.002)
    assert np.mean(np.abs(B) > 2 * d["luckB"]) == pytest.approx(0.0455, abs=0.002)
    assert np.mean(np.abs(E)) == pytest.approx(0.65, abs=0.01)                      # the 0.65 of ANALYSIS.md


# ---------------------------------------------------------------- the room (app/panels/screen.py, GET /api/screen)
import json  # noqa: E402

from app.server import ApiError, App  # noqa: E402
from settings import app_settings  # noqa: E402

V = "v-test"
BASE = {1: 0.40, 2: 0.42, 3: 0.44}                                                  # gini by seed in the default world


def put(runs, name, seed, gini, pop=100.0, **knobs):
    tiny_run(runs / f"{name}_s{seed}", version=V, seed=seed, set=knobs,
             summary={"gini_wealth": gini, "pop_mean": pop, "mean_H": 0.5, "lambda2": 0.3, "rank_corr_parent_child": 0.1, "seed": seed})


def scr_settings(**screen):
    s = json.loads(json.dumps(app_settings()))
    s["bets"]["questions"] = []
    s["screen"] |= {"years": 10, "n0": 4, "seeds": [1, 2, 3],
                    "knobs": ["economy.Phi", "skill.L0", "family.p_pair", "needs.r_h"]} | screen
    return s


@pytest.fixture
def scr(tmp_path):
    for s, g in BASE.items():
        put(tmp_path, "base", s, g)
        put(tmp_path, "phi1", s, g - 0.10, **{"economy.Phi": 1.0})                # Phi: down 0.1 at half, up 0.2 at double
        put(tmp_path, "phi4", s, g + 0.20, **{"economy.Phi": 4.0})
        put(tmp_path, "pp_lo", s, g, **{"family.p_pair": 0.15})                     # the placebo: exactly the default world
        put(tmp_path, "pp_hi", s, g, **{"family.p_pair": 0.6})
        put(tmp_path, "l0_lo", s, g + 0.01, **{"skill.L0": 0.15})                  # L0: a little, within luck
    return tmp_path


def get(app, status=200):
    try:
        out = app.handle("GET", "/api/screen", None)
    except ApiError as e:
        assert e.status == status, e
        return {"error": str(e)}
    assert status == out[0] == 200
    return json.loads(out[2])


def test_the_screen_by_hand(scr):
    d = get(App(scr, settings=scr_settings(), version=V))
    assert [k["key"] for k in d["knobs"]] == ["economy.Phi", "needs.r_h", "skill.L0", "family.p_pair"]   # ranked (no number: by name), placebo last
    assert d["spread"]["gini_wealth"] == pytest.approx(0.02)                        # every world: sd 0.02 over its 3 seeds
    phi = d["knobs"][0]
    assert (phi["lo"], phi["hi"], phi["missing"], phi["few"]) == (1.0, 4.0, False, False)
    c = phi["cells"]["gini_wealth"]
    assert (c["E"], c["B"]) == pytest.approx((0.30 / 0.02, (0.20 - 0.10) / 0.02))
    assert c["beyond"] and c["bent"]                                                # 15 > 3·0.816 and 5 > 3·1.414
    pp = d["knobs"][-1]
    assert pp["placebo"] and all(v["E"] == 0 and v["B"] == 0 for v in pp["cells"].values() if v["E"] is not None)
    l0 = d["knobs"][2]
    assert l0["missing"] and l0["cells"]["gini_wealth"]["E"] is None                # its double was never run
    assert d["knobs"][1]["missing"] and d["knobs"][1]["experiment"] is None
    assert [o["key"] for o in d["outcomes"]] == app_settings()["screen"]["outcomes"]


def test_the_screen_has_its_own_numbers(scr):
    """screen.outcomes, not catalog.headline: the memory of origin is screened on the rank correlation, which has no floor
    (λ₂'s floor moves with the population: findings/F-009). The other rooms keep λ₂."""
    from app.panels.atlas import TOPIC_OF
    from app.panels.seeds import SUMMARY_LABELS
    real = app_settings()
    assert "rank_corr_parent_child" in real["screen"]["outcomes"] and "lambda2" not in real["screen"]["outcomes"]
    assert "lambda2" in real["catalog"]["headline"]
    assert all(k in SUMMARY_LABELS and k in TOPIC_OF for k in real["screen"]["outcomes"])
    d = get(App(scr, settings=scr_settings(outcomes=["rank_corr_parent_child", "pop_mean"]), version=V))
    assert [o["key"] for o in d["outcomes"]] == ["rank_corr_parent_child", "pop_mean"]
    assert d["outcomes"][0]["label"] == "Parent-child rank correlation"
    assert all(set(k["cells"]) == {"rank_corr_parent_child", "pop_mean"} for k in d["knobs"])
    assert set(d["spread"]) == {"rank_corr_parent_child", "pop_mean"}


def test_few_seeds_and_older_worlds(scr):
    put(scr, "rh_lo", 1, 0.9, **{"needs.r_h": 0.125})
    put(scr, "rh_hi", 1, 0.1, **{"needs.r_h": 0.5})
    tiny_run(scr / "old_s4", version="v-old", seed=4, set={"needs.r_h": 0.5}, summary={"gini_wealth": 9.0, "seed": 4})
    d = get(App(scr, settings=scr_settings(), version=V))
    rh = next(k for k in d["knobs"] if k["key"] == "needs.r_h")
    assert rh["few"] and not rh["missing"]
    assert rh["cells"]["gini_wealth"]["E"] == pytest.approx(-0.8 / 0.02)             # the older run is not a seed of it
    assert d["spread"]["gini_wealth"] == pytest.approx(0.02)                        # one-seed worlds give no spread


def test_no_screen_yet(tmp_path):
    for s, g in BASE.items():
        put(tmp_path, "base", s, g)
    app = App(tmp_path, settings=scr_settings(), version=V)
    assert "screen" in get(app, 409)["error"]
    assert all(o["id"] != "levers" for o in app.scene("rules")["objects"])


def test_the_rack_stands_on_the_meadow(scr):
    sc = App(scr, settings=scr_settings(), version=V).scene("rules")
    o = next(o for o in sc["objects"] if o["id"] == "levers")
    assert o["opens"] == {"depth": "room", "room": "levers"}
    assert any(it["open"] == "levers" for g in sc["lists"] for it in g["items"])
