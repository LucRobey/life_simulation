"""M7b: the lenses (docs/ANALYSIS.md "Lenses"): classes, moves, arrivals, departures and the two
identities, on small tables whose counts are known by hand."""
import numpy as np
import pytest

from app_fixtures import tiny_run  # noqa: I001 (puts analysis/ on the path first)
import digest
import lenses as LN
from settings import app_settings


def table(rows):
    """rows = [(year, id, k, inside)] -> count()'s arguments."""
    a = np.array(rows)
    return a[:, 0], a[:, 1], a[:, 2], a[:, 3].astype(bool)


def test_moves_arrivals_and_departures_by_hand():
    # year 0: 1 low, 2 middle, 3 high; year 1: 1 climbs, 2 dies, 4 is born low;
    # year 2: 1 climbs again, 3 falls to low, 4 stays, 5 is born middle
    c = LN.count(*table([(0, 1, 0, 1), (0, 2, 1, 1), (0, 3, 2, 1),
                         (1, 1, 1, 1), (1, 3, 2, 1), (1, 4, 0, 1),
                         (2, 1, 2, 1), (2, 3, 0, 1), (2, 4, 0, 1), (2, 5, 1, 1)]))
    assert c["n"].tolist() == [[1, 1, 1], [1, 1, 1], [2, 1, 1]]
    assert c["arrivals"].tolist() == [[1, 1, 1], [1, 0, 0], [0, 1, 0]]
    assert c["departures"].tolist() == [[0, 0, 0], [0, 1, 0], [0, 0, 0]]
    assert c["M"][1].tolist() == [[0, 1, 0], [0, 0, 0], [0, 0, 1]]
    assert c["M"][2].tolist() == [[1, 0, 0], [0, 0, 1], [1, 0, 0]]
    LN.check(c)


def test_leaving_the_band_or_the_table_is_a_departure_and_coming_back_an_arrival():
    # 7 is in the band only in year 1; 8 is missing in year 1 and back in year 2
    c = LN.count(*table([(0, 7, 0, 0), (1, 7, 0, 1), (2, 7, 0, 0),
                         (0, 8, 2, 1), (2, 8, 2, 1)]))
    assert c["arrivals"].tolist() == [[0, 0, 1], [1, 0, 0], [0, 0, 1]]
    assert c["departures"].tolist() == [[0, 0, 0], [0, 0, 1], [1, 0, 0]]
    assert c["M"].sum() == 0
    LN.check(c)


def test_a_broken_identity_is_caught():
    c = LN.count(*table([(0, 1, 0, 1), (1, 1, 1, 1)]))
    c["arrivals"][1, 1] += 1
    with pytest.raises(AssertionError, match="n_l"):
        LN.check(c)
    c = LN.count(*table([(0, 1, 0, 1), (1, 1, 1, 1)]))
    c["departures"][1, 0] += 1
    with pytest.raises(AssertionError, match="n_k"):
        LN.check(c)


def test_the_lines_cut_as_written():
    assert LN.classes([0.1, 0.5, 0.6, 0.7, 0.75, 0.9], 0.6, 0.75).tolist() == [0, 0, 1, 1, 2, 2]
    assert LN.classes([0.0, 0.01, 0.1, 0.3], 0.0, 0.1, closed=True).tolist() == [0, 1, 2, 2]   # hunger: fed = exactly 0


def small_world():
    """Two years. Year 0: six people in households 0, 10 and 7; year 1: person 5 died, 6 is born."""
    rows = [  # year, id, hh, age, money_pc, K_pc, H, hunger, edu, kids, wage, I
        (0, 1, 10, 40, 10, 0, 0.5, 0.0, 1, 2, 2.0, 0.1),
        (0, 2, 10, 38, 10, 0, 0.8, 0.2, 2, 2, 4.0, 0.2),
        (0, 3, 0, 70, 1, 1, 0.7, 0.0, 0, 4, 0.0, 0.3),
        (0, 4, 7, 20, 4, 0, 0.65, 0.05, 1, 0, 1.0, 0.4),
        (0, 5, 7, 10, 4, 0, 0.9, 0.0, 0, 0, 0.0, 0.5),
        (0, 9, 7, 30, 4, 0, 0.6, 0.0, 1, 0, 3.0, 0.6),
        (1, 1, 10, 41, 10, 0, 0.5, 0.0, 1, 3, 2.0, 0.1),
        (1, 2, 10, 39, 10, 0, 0.8, 0.0, 2, 3, 4.0, 0.2),
        (1, 3, 0, 71, 1, 1, 0.7, 0.0, 0, 4, 0.0, 0.3),
        (1, 4, 7, 21, 4, 0, 0.65, 0.0, 1, 0, 3.5, 0.4),
        (1, 6, 10, 0, 10, 0, 0.7, 0.0, 0, 0, 0.0, 0.9),
        (1, 9, 7, 31, 4, 0, 0.6, 0.0, 1, 0, 3.0, 0.6),
    ]
    a = np.array(rows, dtype=float)
    cols = ["year", "id", "hh", "age", "money_pc", "K_pc", "H_mean", "hunger_mean", "edu", "n_children", "wage_mean", "I"]
    y = {c: a[:, i] for i, c in enumerate(cols)}
    for c in ("year", "id", "hh"):
        y[c] = y[c].astype(np.int64)
    y["sex"] = np.zeros(len(a), np.int64)
    return y


def lens_rows(c, name, year):
    t = c["counts"]
    m = (t["lens"] == name) & (t["year"] == year)
    o = np.argsort(t["k"][m])
    return {k: t[k][m][o].tolist() for k in ("n", "arrivals", "departures", "to_0", "to_1", "to_2")}


def test_every_lens_on_a_small_world():
    s = app_settings()
    c = LN.compute(small_world(), s)
    # money: year 0 wealths 10 10 2 4 4 4, median 4: ratios 2.5 2.5 0.5 1 1 1 (0.5 is not below the line);
    # year 1 wealths 10 10 2 4 10 4, median 7: ratios 1.43 1.43 0.29 0.57 1.43 0.57
    assert lens_rows(c, "money", 0)["n"] == [0, 4, 2]
    m1 = lens_rows(c, "money", 1)
    assert m1["n"] == [1, 5, 0] and m1["arrivals"] == [0, 1, 0] and m1["departures"] == [0, 1, 0]
    assert m1["to_0"] == [0, 1, 0] and m1["to_1"] == [0, 2, 2] and m1["to_2"] == [0, 0, 0]
    # hunger: 2 (0.2) hungry, 4 (0.05) short; in year 1 both are fed: two moves to class 0
    h0, h1 = lens_rows(c, "hunger", 0), lens_rows(c, "hunger", 1)
    assert h0["n"] == [4, 1, 1] and h1["n"] == [6, 0, 0] and h1["to_0"] == [3, 1, 1]
    # education counts adults only (18+): 5 (10 years old) is outside; 6 is a baby
    assert sum(lens_rows(c, "education", 0)["n"]) == 5 and sum(lens_rows(c, "education", 1)["n"]) == 5
    assert lens_rows(c, "education", 1)["departures"] == [0, 0, 0]          # 5 left the world, but was never inside
    # wage: working age (18 to 64) of the first year cut at the founders' thirds of their wages 2, 4, 1, 3
    c1, c2, lo, hi = c["lines"]["wage"]
    assert (c1, c2) == pytest.approx(tuple(np.quantile([2, 4, 1, 3], [1 / 3, 2 / 3]))) and (lo, hi) == (18, 65)
    assert lens_rows(c, "wage", 1)["to_2"] == [1, 0, 2]       # 4 climbs from 1.0 to 3.5; 2 and 9 stay high
    # genes: the founders' thirds of everyone in year 0
    assert c["lines"]["gene_I"][:2] == pytest.approx(tuple(np.quantile([0.1, 0.2, 0.3, 0.4, 0.5, 0.6], [1 / 3, 2 / 3])))
    assert lens_rows(c, "gene_I", 1)["arrivals"] == [0, 0, 1]                 # the baby has a high trait
    # age: children, working age, retired; family: adults' living children 0 / 1-2 / 3+
    assert lens_rows(c, "age", 0)["n"] == [1, 4, 1]
    assert lens_rows(c, "family", 1)["n"] == [2, 0, 3] and lens_rows(c, "family", 1)["to_2"] == [0, 2, 1]
    assert set(c["counts"]["lens"]) == set(LN.LENSES) - {f"gene_{g}" for g in "DAWPCG"}


def test_the_sample_follows_whole_households():
    s = app_settings()
    s["lenses"] = dict(s["lenses"], sample_every=10)
    y = small_world()
    c = LN.compute(y, s)
    out = LN.sample(y, s, c["classes"])
    m, h, p = out["members"], out["homes"], out["people"]
    assert sorted(set(m["hh"].tolist())) == [0, 10]                           # 7 is not a multiple of 10
    assert sorted(p["id"].tolist()) == [1, 2, 3, 6]
    assert dict(zip(p["id"].tolist(), p["last"].tolist())) == {1: -1, 2: -1, 3: -1, 6: -1}
    rows = {(int(a), int(b)): (bool(sm), int(km), int(kh), int(ku)) for a, b, sm, km, kh, ku in
            zip(h["year"], h["hh"], h["smoke"], h["k_money"], h["k_happiness"], h["k_hunger"])}
    assert rows[(0, 10)] == (False, 2, 1, 2)       # rich; mean H 0.65; its hungriest member 0.2
    assert rows[(1, 10)] == (True, 1, 1, 0)        # everyone ate: smoke
    assert rows[(0, 0)] == (True, 1, 1, 0)
    k = dict(zip(zip(m["year"].tolist(), m["id"].tolist()), m["k_education"].tolist()))
    assert k[(1, 6)] == -1 and k[(0, 2)] == 2       # a baby is outside the education lens


def test_the_digest_writes_the_lenses(tmp_path):
    run = tiny_run(tmp_path / "a_s1", years=6, events=True)
    out = digest.write(run)
    assert digest.version(run) >= 5
    for part in LN.PARTS:
        assert (out / f"{part}.parquet").exists()
    t = digest.read_part(run, "lenses", [("lens", "=", "money")])
    assert sorted(set(t["year"].tolist())) == list(range(6)) and (t["n"].reshape(6, 3).sum(axis=1) == 4).all()
