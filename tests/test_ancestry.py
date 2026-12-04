"""M8: pedigree slots, bundles, founder shares and gene threads (analysis/ancestry.py,
docs/ANALYSIS.md "The people: ancestry, roots and gene threads").

The hand-drawn family (n0 = 6 founders, 0..5); 10 and 11 are cousins (both grandchildren of 0 and 1):

    0 ♀ x 1 ♂ -> 6 ♀, 7 ♂        2 ♀ x 3 ♂ -> 8 ♂        4 ♀ x 5 ♂ -> 9 ♀
    6 x 8 -> 10 ♂                9 x 7 -> 11 ♀
    11 x 10 -> 12                (12's line folds: 0 and 1 each fill two slots)
Founder 5 has recorded parents (2, 3), as in the stable start: they must be ignored.
"""
import math

import numpy as np
import pytest

import app_fixtures  # noqa: F401  (puts analysis/ on the path)
import ancestry as A

MOTHER = [-1, -1, -1, -1, -1, 2, 0, 0, 2, 4, 6, 9, 11]
FATHER = [-1, -1, -1, -1, -1, 3, 1, 1, 3, 5, 8, 7, 10]
BIRTH = [-60, -58, -55, -57, -50, -52, -30, -28, -25, -26, 0, 2, 30]
# gene 0: distinct founder values; 11 is 7's value mutated (+0.01) -> a knot on the father's side
# gene 1: founders 0 and 1 carry the same value (7.0): 6's copy is said to come from the mother
G0 = [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 0.0, 1.0, 3.0, 4.0, 0.0, 1.01, 1.01]
G1 = [7.0, 7.0, 2.0, 3.0, 4.0, 5.0, 7.0, 7.0, 2.0, 4.0, 7.0, 4.0, 7.0]


@pytest.fixture
def fam():
    return A.Ancestry(MOTHER, FATHER, 6, birth=BIRTH, genes=np.c_[G0, G1], gene_names=["I", "D"])


def test_founders_have_no_parents(fam):
    assert fam.parents(5) == (-1, -1)
    assert fam.ancestors(5) == frozenset()
    assert fam.ancestors(12) == frozenset(range(12))


def test_slots_mother_left_and_folded_line(fam):
    assert fam.slot_people(12, 1) == [11, 10]
    assert fam.slot_people(12, 2) == [9, 7, 6, 8]
    assert fam.slot_people(12, 3) == [4, 5, 0, 1, 0, 1, 2, 3]
    s = {d["id"]: d["slots"] for d in fam.slots(12, 3)}
    assert len(s) == 12                               # 14 slots, 12 people: 0 and 1 drawn once each
    assert s[0] == [(3, 2), (3, 4)] and s[1] == [(3, 3), (3, 5)]
    assert s[11] == [(1, 0)] and s[8] == [(2, 3)]
    assert [d["id"] for d in fam.slots(12, 3)][:2] == [11, 10]


def test_slot_x():
    assert A.slot_x(0, 0) == 0
    assert A.slot_x(1, 0) == -0.5 and A.slot_x(1, 1) == 0.5
    assert A.slot_x(2, 3) == 0.75
    # a slot's parents split its interval: their mean is the child's x
    for g in range(1, 6):
        for s in range(2 ** g):
            assert (A.slot_x(g + 1, 2 * s) + A.slot_x(g + 1, 2 * s + 1)) / 2 == pytest.approx(A.slot_x(g, s))


def test_bundles_counted_by_hand(fam):
    # depth 1: a bundle per grandparent slot: B_9 = {9, 4, 5}, B_7 = {7, 0, 1}, B_6 = {6, 0, 1}, B_8 = {8, 2, 3}
    b = fam.bundles(12, 1)
    assert [(d["b"], d["slot"], d["n"]) for d in b] == [(9, (2, 0), 3), (7, (2, 1), 3), (6, (2, 2), 3), (8, (2, 3), 3)]
    assert fam.union_size(12, 1) == 10                # the bundles overlap on 0 and 1: 12 > 10
    # depth 3: the slots of generation 4 are empty (everyone of generation 3 is a founder)
    assert fam.bundles(12, 3) == []
    assert [(d["b"], d["n"]) for d in fam.bundles(10, 1)] == [(0, 1), (1, 1), (2, 1), (3, 1)]   # founders
    assert [(d["b"], d["n"]) for d in fam.bundles(12, 0)] == [(11, 7), (10, 7)]   # {11, 9, 7, 4, 5, 0, 1}, {10, 6, 8, 0, 1, 2, 3}
    assert fam.union_size(12, 0) == 12


def test_founder_shares_by_hand(fam):
    sh = fam.founder_shares(12)
    want = {0: 0.25, 1: 0.25, 2: 0.125, 3: 0.125, 4: 0.125, 5: 0.125}
    assert sh["shares"] == pytest.approx(want) and sh["n"] == 6 and sh["lost"] == 0
    assert sh["top"] == [(0, 0.25), (1, 0.25), (2, 0.125), (3, 0.125), (4, 0.125)]
    assert fam.founder_shares(3)["shares"] == {3: 1.0}
    for i in range(13):
        assert math.fsum(fam.founder_shares(i)["shares"].values()) == pytest.approx(1.0)


def test_gene_thread_with_a_knot(fam):
    t = fam.gene_thread(12, "I")
    assert [(s["id"], s["g"], s["s"], s["from"], s["knot"]) for s in t["steps"]] == [
        (11, 1, 0, "mother", False), (7, 2, 1, "father", True), (1, 3, 3, "father", False)]
    assert t["end"] == "founder" and t["value"] == 1.01
    assert fam.slot_people(12, 3)[3] == 1             # the thread's last slot holds the founder it names


def test_gene_thread_both_parents_equal_takes_the_mother(fam):
    t = fam.gene_thread(12, "g_D")
    assert [(s["id"], s["from"], s["knot"]) for s in t["steps"]] == [(10, "father", False), (6, "mother", False),
                                                                    (0, "mother", False)]
    with pytest.raises(KeyError):
        fam.gene_thread(12, "nope")


def test_gene_thread_ends_at_an_unobserved_ancestor():
    obs = np.ones(13, bool)
    obs[9] = False
    a = A.Ancestry(MOTHER, FATHER, 6, genes=np.c_[G0, G1], gene_names=["I", "D"], observed=obs)
    t = a.gene_thread(11, "D")                        # 11 = 4.0: not 7's value, the mother never seen
    assert [s["id"] for s in t["steps"]] == [9] and t["end"] == "unobserved"


def test_exact_share(fam):
    e = fam.exact_share()
    # 7 children x 2 genes = 14 copies; one mutation (11, gene I)
    assert e["copies"] == 14 and e["neither"] == pytest.approx(1 / 14)


def test_lineage_follows_the_father(fam):
    lin = A.lineage(fam)
    assert lin[12] == 3 and lin[11] == 1 and lin[8] == 3 and lin[9] == 5 and lin[5] == 5


@pytest.fixture(scope="module")
def engine_run(tmp_path_factory):
    from lifesim import __main__ as cli
    out = tmp_path_factory.mktemp("runs") / "eng_s5"
    cli.main(["run", "--years", "5", "--n0", "100", "--seed", "5", "--out", str(out)])
    return out


def test_engine_copies_genes_exactly(engine_run):
    """genetics.inherit copies the float: most copies equal one parent exactly (ANALYSIS.md: 98 %)."""
    from load import Run
    a = A.from_run(Run(str(engine_run)))
    e = a.exact_share()
    assert e["copies"] >= 100
    assert e["mother"] + e["father"] >= 0.9
    born = [i for i in range(a.n0, a.N) if a.mother[i] >= 0]
    assert born
    for i in born:
        assert math.fsum(a.founder_shares(i)["shares"].values()) == pytest.approx(1.0)
        assert a.gene_thread(i, "I")["end"] in ("founder", "unobserved")
