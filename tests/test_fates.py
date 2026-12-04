"""Two fates (Z8): the alike rule of docs/ANALYSIS.md on a small table counted by hand."""
import numpy as np

from app_fixtures import family_run  # noqa: I001 (puts analysis/ on the path first)
import fates
from load import Run


def table():
    T0 = np.full(7, 0.5)
    near = T0 + np.array([0.05, 0, 0, 0, 0, 0, 0])            # distance 0.05
    far = T0 + np.array([0.1, 0.1, 0.1, 0.05, 0, 0, 0])        # distance 0.18 from T0, 0.16 from near
    return {"id": np.array([10, 11, 12, 13, 14, 15]),
            "birth": np.array([100.0, 108, 111, 100, 104, 100]),
            "start": np.array([0.50, 0.54, 0.50, 0.50, 0.40, 0.52]),
            "end": np.array([0.9, 0.1, 0.5, 0.2, 0.3, 0.6]),
            "traits": np.array([T0, near, T0, T0, T0, far])}


def test_alike_pairs_by_hand():
    pairs = fates.alike_pairs(table(), birth=10, rank=0.05, traits=0.15)
    # 10-11 alike (Δb 8, Δp .04, d .05); 10-13 alike (Δb 0); 11-13 alike (Δb 8, Δp .04, d .05);
    # 10-12 no (Δb 11); 11-12 alike (Δb 3, Δp .04, d .05); 12-13 no (Δb 11); 14: Δp ≥ .1 from all; 15: traits far
    assert [(a, b) for a, b, _ in pairs] == [(10, 11), (10, 13), (11, 12), (11, 13)]
    assert np.allclose([d for *_, d in pairs], [0.8, 0.7, 0.4, 0.1])


def test_ties_go_to_the_smaller_ids():
    t = table()
    t["end"] = np.zeros(6)
    pairs = fates.alike_pairs(t)
    assert [(a, b) for a, b, _ in pairs] == sorted((a, b) for a, b, _ in pairs)


def test_starts_on_a_run(tmp_path):
    path, truth = family_run(tmp_path / "f_s3")
    st = fates.starts(Run(path))
    assert len(st["id"]) > 0 and st["traits"].shape == (len(st["id"]), 0)     # this run logs no traits
    for i, b in zip(st["id"].tolist(), st["birth"].tolist()):
        assert abs(b - truth["people"][i]["birth"]) < 1.01
    assert np.all((st["start"] >= 0) & (st["start"] <= 1) & (st["end"] >= 0) & (st["end"] <= 1))
