"""M12, T5: the ripple (docs/MODEL.md C7, docs/APP.md 9.10): one pass along the arrows for the run's
typical person, breadth-first from the moved rule; rules upstream never change; the exact JSON."""
import json

import pytest

from app_fixtures import ROOT  # noqa: I001 (puts analysis/ and src/ on the path first)
from app import notions as N
from app import ripple as R
from app import rules
from app.server import ApiError, App
from lifesim.config import load
from lifesim.sim import World

OPTS = {"threshold": 0.01, "hunger_days": 30}
X = {"year": 10, "age": 40.0, "h": 0.1, "S": 0.6, "e": 0.8, "t": 0.1, "w_med": 3.0, "lam": 0.08, "E": 0, "n": 3,
     "m": 12.0, "kappa": 400.0, "K": 1200.0, "a": 380.0, "y": 7.0, "n_c": 2.0,
     "traits": {k: 0.5 for k in "IDAWPCG"}, "g": {"d_child": 0.0, "altruism": 0.0, "b_wealth": 1.0, "theta": 0.0},
     "p": 1.5, "N": 1500.0, "Ne": 900.0, "phi": 1.0}


def test_every_rule_but_mobility_has_a_measure():
    assert {n.id for n in N.NOTIONS if n.ripple is None} == {"mobility"}
    assert all(n.ripple_measure for n in N.NOTIONS if n.ripple is not None)


def test_order_is_breadth_first():
    seq, followed = R.order("food_price")
    dist = dict(seq)
    assert seq[0] == ("food_price", 0) and [d for _, d in seq] == sorted(d for _, d in seq)
    ids = [n.id for n in N.NOTIONS if n.ripple is not None]
    arrows = [(e["from"], e["to"]) for e in N.edges() if e["from"] in ids and e["to"] in ids]
    for rid, d in seq[1:]:                         # each rule is one step further than its nearest feeder
        assert d == 1 + min(dist[a] for a, b in arrows if b == rid and a in dist)
    for e in followed:
        assert (e["from"], e["to"]) in arrows and dist[e["to"]] == dist[e["from"]] + 1
    assert len({r for r, _ in seq}) == len(seq)    # each rule once


def test_upstream_rules_never_change():
    cfg = load(ROOT / "config" / "default.yaml")
    x0 = R.start_values(X, cfg)
    # mu is read by the genes rule only: in a pass from hunger, every rule but genes keeps its value
    moved = N.cfg_with({"genetics.mu": 0.3}, cfg)
    seq, _ = R.order("hunger")
    b, a = R.one_pass(seq, cfg, x0, OPTS), R.one_pass(seq, moved, x0, OPTS)
    assert {r for r in b if a[r] != b[r]} == {"genes"}
    # a rule computed before the moved one reads only x0 and its own parameters: Phi moves the wage, and
    # in a pass from food_price the rules before the wage that do not read Phi themselves stay put
    moved = N.cfg_with({"economy.Phi": 4.0}, cfg)
    seq, _ = R.order("food_price")
    b, a = R.one_pass(seq, cfg, x0, OPTS), R.one_pass(seq, moved, x0, OPTS)
    before_wage = [r for r, _ in seq][:[r for r, _ in seq].index("wage")]
    reads_phi = {"effort", "children", "school"}           # their own functions use w0 = Phi p0 (A6, A12, A14)
    assert all(a[r] == b[r] for r in before_wage if r not in reads_phi)
    out = R.ripple("wage", cfg, moved, X, OPTS)
    assert out["order"][0]["id"] == "wage" and out["order"][0]["sign"] == "up"
    # the same config twice: nothing moves anywhere
    same = R.ripple("fatigue", cfg, cfg, X, OPTS)
    assert all(r["r"] == 0 and r["sign"] == "" for r in same["order"])


def test_sign_and_threshold():
    assert R.shift(1.0, 1.0) == 0 and R.shift(0.0, 0.0) == 0
    assert R.shift(1.0, 2.0) == pytest.approx(0.5) and R.shift(2.0, 1.0) == pytest.approx(-0.5)
    assert R.shift(float("nan"), 1.0) == 0


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    runs = tmp_path_factory.mktemp("runs")
    cfg = load(ROOT / "config" / "default.yaml")
    cfg.sim["n0"] = 150
    w = World(cfg, seed=5)
    w.run(2)
    w.log.write(runs / "small_s5", cfg, w.meta(1.0))
    return runs


def test_route_shape(runs):
    app = App(runs)
    status, _, body = app.handle("GET", "/api/rules/food_price/ripple?run=small_s5&prices.p_food=2&needs.r_h=9")
    assert status == 200
    out = json.loads(body)
    assert set(out) == {"from", "year", "typical", "order", "edges", "threshold", "moved"}
    assert out["from"] == "food_price" and out["threshold"] == 0.01 and out["moved"] == {"prices.p_food": 2.0}
    assert set(out["order"][0]) == {"id", "title", "dist", "before", "after", "r", "sign", "measure"}
    assert out["order"][0]["id"] == "food_price" and out["order"][0]["sign"] == "up"
    assert all(r["sign"] in ("up", "down", "") for r in out["order"])
    assert all(set(e) == {"from", "to"} for e in out["edges"])
    assert {"age", "S", "lam", "p", "N", "Ne"} <= set(out["typical"])
    assert rules.rule("food_price", runs / "small_s5")["ripple"] is True
    assert rules.rule("love", runs / "small_s5")["ripple"] is False        # no parameter slider: nothing to move
    with pytest.raises(ApiError) as e:
        app.handle("GET", "/api/rules/mobility/ripple?run=small_s5")
    assert e.value.status == 409
