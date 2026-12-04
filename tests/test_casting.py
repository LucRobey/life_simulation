"""The casting of The people (Z7, docs/APP.md 9.3): each finder on a small table counted by hand."""
from types import SimpleNamespace

import numpy as np

from app_fixtures import family_run  # noqa: I001 (puts analysis/ on the path first)
import stories as S
from load import Run


def kin(line, gen, rank, alive=None, birth=None, anc=None, end=99):
    n = len(line)
    return SimpleNamespace(n=n, n0=anc.shape[1] if anc is not None else 0, line=np.array(line), gen=np.array(gen),
                           rank=np.array(rank, float), alive=np.array(alive if alive is not None else [False] * n, bool),
                           birth=np.array(birth if birth is not None else np.arange(n), float), anc=anc, end=end)


# two lines: line 0 falls (0.9, 0.9, 0.9 | 0.5 x3 | 0.1 x3), line 1 climbs (0.1 x3 | 0.3 x3 | 0.7 x3), one top-fifth gen
LINE = [0] * 9 + [1] * 9 + [2] * 6
GEN = [0, 0, 0, 1, 1, 1, 2, 2, 2] * 2 + [0, 0, 0, 1, 1, 1]
RANK = [0.9] * 3 + [0.5] * 3 + [0.1] * 3 + [0.1] * 3 + [0.3] * 3 + [0.7] * 3 + [0.85] * 3 + [0.82, 0.9, np.nan]


def test_line_ranks_need_enough_members():
    k = kin(LINE, GEN, RANK)
    R = S.line_ranks(k, 3)
    assert {g: (round(r, 9), c) for g, (r, c) in R[0].items()} == {0: (0.9, 3), 1: (0.5, 3), 2: (0.1, 3)}
    assert set(R[2]) == {0}                                    # generation 1 of line 2 has only 2 ranks
    assert np.isclose(S.line_ranks(k, 2)[2][1][0], 0.86)


def test_fall_climb_floor_ceiling_by_hand():
    k = kin(LINE, GEN, RANK)
    R = S.line_ranks(k, 3)
    fall, climb = S.the_fall(k, R), S.the_climb(k, R)
    assert fall["top"] == 0 and fall["numbers"][-1] == ["Drop", "80 points"] and fall["n"] == 9
    assert climb["top"] == 1 and climb["numbers"][-1] == ["Rise", "60 points"]
    floor, ceil = S.the_floor(k, R), S.the_ceiling(k, R)
    assert floor["top"] == 0 and "1 generation in a row" in floor["caption"]   # line 0 g2 and line 1 g0: tie on size, smaller id
    assert ceil["top"] == 0                                                     # line 0 g0 (9 members) beats line 2 g0 (6)
    k2 = kin(LINE, GEN, [0.1] * 9 + RANK[9:])
    assert "3 generations" in S.the_floor(k2, S.line_ranks(k2, 3))["caption"]


def test_biggest_and_extinct_families():
    #            founders 0 1 2;  3 = 0 x 1, 4 = 3 x 2, 5 = 1 x 2 (dies), 6 = 4 alone
    anc = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [1, 1, 0], [1, 1, 1], [0, 1, 1], [1, 1, 1]], bool)
    k = kin([0, 1, 2, 1, 1, 1, 1], [0] * 7, [np.nan] * 7, alive=[0, 0, 0, 1, 0, 0, 1], anc=anc)
    big = S.biggest_family(k)
    assert big["top"] == 1 and big["numbers"][0] == ["Living descendants", "2"] and big["pid"] == 6   # 0 and 1 tie on 2 living: 1 has more ever (4)
    anc2 = anc.copy()
    anc2[:, 2] = [0, 0, 1, 0, 0, 1, 0]                         # founder 2's line: only 5, dead
    k2 = kin([0, 1, 2, 1, 1, 1, 1], [0] * 7, [np.nan] * 7, alive=[0, 0, 0, 1, 0, 0, 1], anc=anc2)
    ext = S.extinct_line(k2)
    assert ext["top"] == 2 and ext["numbers"][0] == ["Descendants ever", "1"] and ext["pid"] == 2


def test_the_spread_gene_and_the_longest_couple():
    # founders 0, 1 (gene A values 0.3, 0.7); end year 1: three carry 0.7, one 0.3, one a mutant
    y = {"year": np.array([0, 0, 1, 1, 1, 1, 1]), "id": np.array([0, 1, 2, 3, 4, 5, 6]),
         "g_A": np.array([0.3, 0.7, 0.7, 0.7, 0.7, 0.3, 0.71]),
         "sex": np.array([0, 1, 0, 1, 0, 1, 0]), "partner": np.array([1, 0, 3, 2, -1, -1, -1])}
    run = SimpleNamespace(yearly=y, rows_by_id={i: np.array([i]) for i in range(7)})
    k = kin([0, 1, 1, 1, 1, 0, 1], [0, 0, 1, 1, 1, 1, 1], [np.nan] * 7, alive=[0, 0, 1, 1, 1, 1, 1],
            anc=np.ones((7, 2), bool), end=1)
    g = S.spread_gene(run, k, gen_years=1)
    assert g["top"] == 1 and g["gene"] == "A" and g["n"] == 4 and "3 of 5" in g["caption"]
    p0, V = 0.5, 0.25 * (1 - (1 - 1 / 2))                     # one generation start (year 0) of 2 people
    assert g["numbers"][3] == ["z against drift", f"{(3 / 5 - p0) / np.sqrt(V):.1f}"]
    y2 = {"year": np.array([0, 0, 1, 1, 2, 2, 2, 2]), "id": np.array([0, 1, 0, 1, 0, 1, 2, 3]),
          "sex": np.array([0, 1, 0, 1, 0, 1, 0, 1]), "partner": np.array([1, 0, 1, 0, 1, 0, 3, 2])}
    c = S.longest_couple(SimpleNamespace(yearly=y2), k)
    assert c["members"] == [0, 1] and c["numbers"][0] == ["Years together", "3"]


def test_casting_on_a_run_returns_cards_with_their_people(tmp_path):
    path, truth = family_run(tmp_path / "f_s3")
    cards = S.casting(Run(path))
    ids = [c["id"] for c in cards]
    assert "biggest" in ids and "couple" in ids
    for c in cards:
        assert c["how"] and c["caption"] and c["n"] == len(c["members"]) and c["pid"] in truth["people"]
    big = next(c for c in cards if c["id"] == "biggest")
    f = big["top"]
    desc = {f}
    for p in sorted(truth["people"].values(), key=lambda p: p["birth"]):
        if p["mother"] in desc or p["father"] in desc:
            desc.add(p["id"])
    assert set(big["members"]) == desc
