"""ANALYSIS 2 (MODEL.md C5.6): is half of a diploma's skill lead left five years after leaving home?"""
import json
import math

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
import yaml

from app_fixtures import DEFAULT_CFG, tiny_run  # noqa: F401,I001 (puts analysis/ and src/ on the path first)
import catchup
import hypotheses as H
from detectors import hypotheses as D
from lifesim.config import Cfg
from lifesim.systems import labor
from load import Run
from settings import app_settings
from test_catchup import planted_run


def test_what_is_left_and_its_se_by_hand():
    # starts 0, 0, 1, 1 and no other column that varies: rho = .5 - .1 = .4, residuals ±.1
    S, start = np.array([0.0, 0.2, 0.4, 0.6]), np.array([0, 0, 1, 1.0])
    r = H.skill_left(S, start, np.zeros(4), {"D": np.full(4, 0.5)}, np.arange(4))
    assert r["left"] == pytest.approx(0.4) and r["n"] == 4
    # influence of each residual on the slope: (start - 1/2) / 1 -> four terms of .05, or two families of .1 and 0
    assert r["se"] == pytest.approx(math.sqrt(4 * 0.05 ** 2))
    assert H.skill_left(S, start, np.zeros(4), {}, [0, 1, 1, 0])["se"] == pytest.approx(math.sqrt(2 * 0.1 ** 2))


def test_the_traits_and_the_time_since_leaving_are_held_fixed():
    rng = np.random.default_rng(3)
    n = 4000
    I, x = rng.uniform(size=n), rng.uniform(size=n)                                      # noqa: E741
    start = 0.1 + 0.15 * (I + rng.uniform(size=n) > 1) + 0.15 * (x > 0.5)
    r = H.skill_left(0.3 * start + 0.8 * I + 0.5 * x + rng.normal(0, 0.05, n), start, x, {"I": I}, np.arange(n))
    assert abs(r["left"] - 0.3) < 4 * r["se"] and r["se"] < 0.02


@pytest.mark.parametrize("alpha", [0.0, 1.0])
def test_lives_that_follow_the_skill_rule_give_back_its_solution(alpha):
    cfg = json.loads(json.dumps(DEFAULT_CFG))
    cfg["skill"]["alpha"] = alpha
    cfg = Cfg(cfg)
    start = np.tile([0.1, 0.25, 0.4], 40)
    S, e, I = start.copy(), 0.8, 0.5                                                     # noqa: E741
    for _ in range(5 * 365):
        S = S + labor.skill_rate(cfg, S, e, I) / 365
    up, down = cfg.skill.L0 * (0.5 + I) * e, cfg.skill.delta_S * (1 - e)
    if alpha == 0:
        expected = math.exp(-5 * (up + down))
    else:                                                    # logistic: S' = r S (1 - S / K), r = up - down, K = r / up
        r, K = up - down, (up - down) / up
        after = lambda s: K / (1 + (K / s - 1) * math.exp(-5 * r))                       # noqa: E731
        expected = (after(0.4) - after(0.1)) / 0.3
    got = H.skill_left(S, start, np.zeros(120), {}, np.arange(120))["left"]
    assert got == pytest.approx(expected, rel=0.01) and (got < 0.5) == (alpha == 0)


def test_with_exactly_half_left_z_has_a_spread_of_one():
    rng, z = np.random.default_rng(4), []
    for _ in range(300):
        fam = np.repeat(np.arange(100), 3)                   # siblings share their start and half of their luck
        start = rng.choice([0.1, 0.25, 0.4], 100)[fam]
        S = 0.5 * start + 0.05 * rng.normal(size=100)[fam] + 0.05 * rng.normal(size=300)
        tr = {t: rng.uniform(size=300) for t in "IDAWPCG"}
        z.append(H.head_start_fades(0.0, {5: H.skill_left(S, start, rng.uniform(size=300), tr, fam)}, 5, 50)["z"])
    assert np.std(z) == pytest.approx(1.0, abs=0.13) and abs(np.mean(z)) < 0.2


def test_the_sign_follows_the_world():
    left = {5: {"left": 0.2, "se": 0.05, "n": 400}, 20: {"left": 0.0, "se": 0.05, "n": 300}}
    a, b = H.head_start_fades(0.0, left, 5, 50), H.head_start_fades(0.5, left, 5, 50)
    assert a["e"] == pytest.approx(0.3) and a["z"] == pytest.approx(6) and a["n"] == 400
    assert b["e"] == pytest.approx(-0.3) and b["z"] == pytest.approx(-6)
    assert a["curve"] == [[5, 0.2, 0.05, 400], [20, 0.0, 0.05, 300]] and a["alpha"] == 0
    few = H.head_start_fades(0.0, {5: {"left": 0.2, "se": 0.05, "n": 49}}, 5, 50)
    assert "too few" in few["why"] and not np.isfinite(few["z"])
    assert "too few" in H.head_start_fades(0.0, {}, 5, 50)["why"]


def skilled_run(path, left, alpha, diplomas=True, noise=0.01):
    """test_catchup's planted run, with a diploma level per person and `left` (a function of the years since leaving)
    of its skill lead in every row; intelligence adds to skill and to nothing else."""
    planted_run(path)
    y = {k: v.to_numpy() for k, v in zip(pq.read_schema(path / "yearly.parquet").names, pq.read_table(path / "yearly.parquet").columns)}
    ev = pq.read_table(path / "events.parquet").to_pydict()
    gone = {p: d for p, d, t in zip(ev["person"], ev["day"], ev["type"]) if t == "leave_home"}
    rng = np.random.default_rng(6)
    level = {p: int(rng.integers(0, 3)) if diplomas else 0 for p in gone}
    y["edu"] = np.array([level[i] for i in y["id"].tolist()])
    tau = catchup.years_since(y["year"], np.array([gone[i] for i in y["id"].tolist()]))
    y["skill"] = 0.1 + 0.15 * y["edu"] * np.array([left(t) for t in tau]) + 0.1 * y["I"] + rng.normal(0, 1, len(tau)) * noise
    pq.write_table(pa.table(y), path / "yearly.parquet")
    cfg = json.loads(json.dumps(DEFAULT_CFG))
    cfg["skill"]["alpha"] = alpha
    (path / "config.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
    return Run(str(path))


def test_a_run_is_read_at_five_years_after_leaving(tmp_path):
    s = app_settings()
    falls = lambda t: max(0.0, 1 - 0.15 * t)                                             # noqa: E731  (.25 at 5, 0 at 10)
    r = H.read_head_starts(skilled_run(tmp_path / "a", falls, 0.0), s)
    assert r["left5"] == pytest.approx(0.25, abs=0.02) and r["z"] > 3 and r["n"] == 600
    assert [c[0] for c in r["curve"]] == s["hypotheses"]["head_start_shown"]
    assert dict((c[0], c[1]) for c in r["curve"])[1] == pytest.approx(0.85, abs=0.02)
    r = H.read_head_starts(skilled_run(tmp_path / "b", falls, 1.0), s)
    assert r["left5"] == pytest.approx(0.25, abs=0.02) and r["z"] < -3                   # the same lives, refuted where α > 0
    assert "diploma" in H.read_head_starts(skilled_run(tmp_path / "c", falls, 0.0, diplomas=False), s)["why"]
    assert "leaving home" in H.read_head_starts(Run(str(tiny_run(tmp_path / "t"))), s)["why"]


def test_the_board_and_the_card_say_what_is_left(tmp_path):
    s = app_settings()
    run = skilled_run(tmp_path / "a", lambda t: 1 / (1 + 0.1 * max(t, 0)), 1.0, noise=0.0)   # 2/3 at 5 years, 1/3 at 20
    res = {rid: H.untestable(0, "x") for tid, *_ in H.PREDICTIONS for rid in H.PARTS.get(tid, (tid,))}
    res["AN.2"] = H.tests(run, s, [], {}, None)["AN.2"]
    t = H.table(res, s)
    k = t["id"].tolist().index("AN.2")
    assert len(t["id"]) == 28 and t["verdict"][k] == "supported" and t["waits"][k] == "" and t["part"][k] == ""
    assert "67 %" in t["text"][k] and "α = 1" in t["text"][k] and "33 % after 20" in t["text"][k]
    card = next(c for c in D.detect({"hypotheses": t}, s) if c["data"]["test"] == "AN.2")
    assert card["verdict"] == "supported" and card["shape"] == "zBars" and "skill" in card["text"]
