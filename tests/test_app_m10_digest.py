"""M10 digest v6 (docs/ANALYSIS.md "The years and the findings, rest", APP.md 9.9): the strips of
B3, the groups of B4, the customs of P7 and "by generation", against hand computations."""
import json

import numpy as np
import pandas as pd
import pytest

from app_fixtures import tiny_run  # noqa: I001 (puts analysis/ and src/ on the path first)
import customs as C
import digest
import fake_run
from load import Run
from settings import app_settings


# ---------------------------------------------------------------- B3: edges and strips
def test_edges_one_bin_per_integer_value_and_zero_apart():
    e = digest.hist_edges([0, 0, 1, 2, 2, 5, np.nan], 24)
    assert e["values"] == [1.0, 2.0, 5.0] and e["edges"] == [0.5, 1.5, 3.5, 5.5] and not e["log"]


def test_a_skewed_positive_column_gets_log_bins_and_a_flat_one_linear():
    rng = np.random.default_rng(0)
    money = rng.lognormal(0, 2, 20000)
    e = digest.hist_edges(money, 24)
    assert e["log"] and e["lo"] == pytest.approx(np.quantile(money, 0.005))
    assert np.allclose(np.diff(np.log(e["edges"])), np.diff(np.log(e["edges"]))[0])
    age = rng.uniform(0.3, 90, 20000)                  # hi / lo > 20, but the median sits mid-range
    a = digest.hist_edges(age, 24)
    assert not a["log"] and np.allclose(np.diff(a["edges"]), np.diff(a["edges"])[0])


def test_the_strip_counts_every_finite_person_once():
    y = {"year": np.array([0, 0, 0, 0, 0, 1, 1, 1]), "sex": np.array([0, 1, 0, 1, 0, 0, 1, 1]),
         "x": np.array([0.0, 1.0, 2.0, 2.0, np.nan, 7.0, 0.0, 1.0])}
    t, edges = digest.yearly_hist(y, ["x"], 4)
    assert edges["x"]["values"] == [1.0, 2.0, 7.0]
    rows = pd.DataFrame(t)
    a0 = rows[(rows.group == "all") & (rows.year == 0)].iloc[0]
    assert (a0.zero, a0.c0, a0.c1, a0.c2, a0.c3, a0.below, a0.above) == (1, 1, 2, 0, 0, 0, 0)
    w1 = rows[(rows.group == "sex_0") & (rows.year == 1)].iloc[0]
    assert (w1.zero, w1.c2) == (0, 1)
    m1 = rows[(rows.group == "sex_1") & (rows.year == 1)].iloc[0]
    assert (m1.zero, m1.c0) == (1, 1)


def test_values_outside_the_edges_are_below_or_above():
    e = {"edges": [1.0, 2.0, 3.0], "log": False}
    assert digest.hist_slots([0.0, 0.5, 1.0, 2.5, 3.0, 9.0, np.nan], e, 2).tolist() == [2, 3, 0, 1, 1, 4, -1]


# ---------------------------------------------------------------- B4: the groups
def test_age_and_sex_groups_are_the_hand_means(tmp_path):
    run = tiny_run(tmp_path / "a_s1", years=3, events=True)
    y = Run(run).yearly
    y["sex"] = (y["id"] % 2).astype(np.int64)
    t, _, names = digest.yearly_quantiles(y, [0.1, 0.5, 0.9], 5, [18, 40, 65])
    assert names[-6:] == ["age_1", "age_2", "age_3", "age_4", "sex_0", "sex_1"]
    q = pd.DataFrame(t)
    pick = lambda g: q[(q.group == g) & (q.column == "money_pc") & (q.year == 0)]  # noqa: E731
    assert pick("age_1")["mean"].item() == 30          # person 3, age 10
    assert pick("age_2")["mean"].item() == 10          # persons 0 and 1, age 30
    assert pick("age_4")["mean"].item() == 0           # person 2, age 70
    assert pick("age_3").empty
    assert pick("sex_1")["mean"].item() == 20          # persons 1 and 3


# ---------------------------------------------------------------- P7: the pure functions
def test_the_weighted_trend_by_hand():
    """Three windows m = 0.5, 1.5, 2.5, v = 1, 2, 4, se = 1, 1, 2: w = 1, 1, 1/4."""
    s, se, z = C.wls_trend([0.5, 1.5, 2.5], [1, 2, 4], [1, 1, 2])
    w = np.array([1, 1, 0.25])
    m, v = np.array([0.5, 1.5, 2.5]), np.array([1.0, 2, 4])
    mb, vb = (w * m).sum() / w.sum(), (w * v).sum() / w.sum()
    sxx = (w * (m - mb) ** 2).sum()
    assert s == pytest.approx((w * (m - mb) * (v - vb)).sum() / sxx)
    assert se == pytest.approx(1 / np.sqrt(sxx)) and z == pytest.approx(s / se)
    assert np.isnan(C.wls_trend([0.5], [1], [1])[0])


def test_spearman_and_its_fisher_se():
    a = np.arange(20.0)
    rho, se, n = C.spearman_se(a, a ** 3)                    # monotone: ρ = 1, no spread
    assert rho == pytest.approx(1.0) and se == pytest.approx(0.0) and n == 20
    # 5 pairs by hand: ranks x = 1..5, y = 2 1 4 3 5 -> d² = 1+1+1+1+0 = 4, ρ = 1 − 6·4/(5·24) = 0.8
    rho, se, n = C.spearman_se([1, 2, 3, 4, 5], [20, 10, 40, 30, 50])
    assert rho == pytest.approx(0.8) and se == pytest.approx((1 - 0.64) / np.sqrt(2)) and n == 5


def test_one_value_per_unit_and_window():
    w, v = C.unit_means([7, 7, 7, 8], [0, 0, 1, 0], [1.0, 3.0, 5.0, 4.0])
    assert sorted(zip(w.tolist(), v.tolist())) == [(0, 2.0), (0, 4.0), (1, 5.0)]
    w, v = C.unit_means([7, 7, 8], [0, 0, 0], [1.0, 3.0, 4.0], how="sum")
    assert sorted(v.tolist()) == [4.0, 4.0]


def test_generations_founders_zero_child_one_more_than_its_older_parent():
    g = C.generations([1, 2, 3, 4, 5, 6], [-1, -1, 1, -1, 3, 99], [-1, -1, 2, -1, 4, -1])
    assert g.tolist() == [0, 0, 1, 0, 2, 1]           # 6's mother was never seen: a founder parent


def test_by_generation_skips_small_generations():
    rows = C.by_generation([1, 1, 2, 3, 4], [1.0, 3.0, 4.0, 6.0, 9.0], {1: 0, 2: 0, 3: 1, 4: 1}, 2)
    # person 1 lives at 2 on average, 2 at 4: mean 3, sd √2, se √2/√2 = 1; generation 1: 6 and 9, se 1.5
    assert rows == [{"g": 0, "mean": 3.0, "se": pytest.approx(1.0), "n": 2},
                    {"g": 1, "mean": 7.5, "se": pytest.approx(1.5), "n": 2}]
    assert C.by_generation([1, 2], [1.0, 2.0], {1: 0, 2: 1}, 2) == []


# ---------------------------------------------------------------- P7 on a synthetic run, recomputed from the logs
@pytest.fixture(scope="module")
def fake(tmp_path_factory):
    path = tmp_path_factory.mktemp("runs") / "fake_s7"
    f = fake_run.Fake(250, 100, 7)
    f.run()
    fake_run.write(str(path), f, 250, 100, 7)
    s = app_settings()
    s["digest"] = {**s["digest"], "min_cohort": 20}
    digest.write(path, s)
    return path, s


def windows(t, custom):
    m = (t["custom"] == custom) & (t["k"] >= 0)
    return {int(k): (n, v, se) for k, n, v, se in zip(t["k"][m], t["n"][m], t["value"][m], t["se"][m])}


def test_birth_spacing_and_bequest_are_recomputed_from_the_logs(fake):
    path, s = fake
    t = digest.read_part(path, "customs")
    L = s["digest"]["gen_years"]
    ev = pd.read_parquet(path / "events.parquet")
    y = pd.read_parquet(path / "yearly.parquet")
    # children of each mother: birth events, plus children seen at the start (born before year 0)
    first = y.sort_values("year").groupby("id").first()
    born = (first.year + 1 - first.age).to_dict()
    b = ev[ev.type == "birth"]
    born.update(dict(zip(b.person, b.year)))
    mothers = dict(zip(first.index, first.mother))
    mothers.update(dict(zip(b.person, b.other)))
    kids = pd.DataFrame({"c": list(mothers), "m": list(mothers.values())})
    kids = kids[kids.m >= 0].assign(t=lambda d: d.c.map(born)).sort_values(["m", "t"])
    kids["gap"] = kids.groupby("m").t.diff()
    gaps = kids.dropna(subset=["gap"])
    gaps = gaps[gaps.t >= 0].assign(k=lambda d: np.floor(d.t / L).astype(int))
    per = gaps.groupby(["m", "k"]).gap.mean().reset_index()
    end = 100 - 1 / 365
    got = windows(t, "birth_spacing")
    assert got, "no window of birth spacing"
    for k, (n, v, se) in got.items():
        x = per[per.k == k].gap
        assert (k + 1) * L <= end - s["customs"]["fertile_years"]
        assert n == len(x) and v == pytest.approx(x.mean()) and se == pytest.approx(x.std() / np.sqrt(len(x)))
    # bequest: the sum each heir received in the window, against the year's median wealth per member
    med = (y.money_pc + y.K_pc).groupby(y.year).median()
    inh = ev[ev.type == "inherit"].assign(k=lambda d: np.floor(d.year / L).astype(int))
    inh = inh.assign(r=inh.value / np.floor(inh.year).astype(int).map(med))
    per = inh.groupby(["person", "k"]).r.sum().reset_index()
    for k, (n, v, se) in windows(t, "bequest").items():
        x = per[per.k == k].r
        assert n == len(x) and v == pytest.approx(x.mean())
    tr = (t["custom"] == "bequest") & (t["k"] == -1)
    rows = windows(t, "bequest")
    ks = sorted(rows)
    sl, sse, z = C.wls_trend([k + 0.5 for k in ks], [rows[k][1] for k in ks], [rows[k][2] for k in ks])
    assert t["slope"][tr][0] == pytest.approx(sl) and t["z"][tr][0] == pytest.approx(z)


def test_a_custom_card_is_verdict_free_and_its_numbers_are_the_table(fake):
    path, s = fake
    t = digest.read_part(path, "customs")
    from detectors import customs as D
    s2 = {**s, "digest": {**s["digest"], "z_flag": 0.5}}     # a low bar, so the synthetic run has cards
    cards = D.detect({"customs": t}, s2)
    assert cards
    for c in cards:
        cid = c["data"]["custom"]
        tr = (t["custom"] == cid) & (t["k"] == -1)
        assert c["verdict"] == "custom" and c["data"]["word"] == "a change over generations"
        assert c["data"]["z"] == pytest.approx(t["z"][tr][0]) and abs(c["data"]["z"]) >= 0.5
        assert [w["value"] for w in c["data"]["windows"]] == pytest.approx([v for _, v, _ in windows(t, cid).values()])


def test_digest_v6_meta_and_files(fake):
    path, _ = fake
    meta = json.loads((path / "digest" / "meta.json").read_text(encoding="utf-8"))
    assert meta["digest_version"] == digest.DIGEST_VERSION == 6
    assert {"age_1", "sex_0", "sex_1"} <= set(meta["groups"]) and set(meta["hist"]) == set(meta["columns"])
    h = digest.read_hist(path, "age", "all")
    q = digest.read_quantiles(path, "age", "all")
    total = h["zero"] + h["below"] + h["above"] + sum(h[f"c{b}"] for b in range(meta["hist_bins"]))
    assert total.tolist() == q["n"].astype(int).tolist()
    mob = json.loads((path / "digest" / "mobility.json").read_text(encoding="utf-8"))
    blocks = [mob["all"]] + mob["eras"]
    assert any("ige" in b for b in blocks if not b.get("too_few"))
