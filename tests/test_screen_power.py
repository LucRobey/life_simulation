"""What the screen can see (docs/ANALYSIS.md "What the screen can see", findings/F-009)."""
import json
import math

import numpy as np
import pytest

from app_fixtures import tiny_run  # noqa: F401,I001 (puts analysis/ and src/ on the path first)
import screen as S
import screen_power as SP
from summary import lambda2_of


def test_lambda2_by_hand():
    q = np.repeat(np.arange(5), 10)
    assert lambda2_of(q, q) == pytest.approx(1.0)                       # every child in its parent's fifth: nothing forgotten
    pq, cq = np.repeat(np.arange(5), 5), np.tile(np.arange(5), 5)       # every fifth sends one child to every fifth
    assert lambda2_of(pq, cq) == pytest.approx(0.0, abs=1e-9)
    stay = np.r_[np.repeat(np.arange(5), 5), np.repeat(np.arange(5), 5)], np.r_[np.repeat(np.arange(5), 5), np.tile(np.arange(5), 5)]
    assert lambda2_of(*stay) == pytest.approx(0.5)                      # P = I/2 + J/10: eigenvalues 1, then 1/2 four times


def test_the_smallest_visible_shift_and_the_seeds_it_takes():
    assert SP.visible(0.03137, 3, 3, 3) == pytest.approx(3 * 0.03137 * math.sqrt(2 / 3))
    assert SP.visible(1.0, 3, 3, 3) == pytest.approx(2.449, abs=1e-3)
    # k √(2/n) / √pairs ≤ d: by hand, 576 pairs and d = 0.05 give n ≥ 2 (3 / (0.05 · 24))² = 12.5
    assert SP.seeds_needed(0.05, 576, 3) == 13 and SP.seeds_needed(0.10, 576, 3) == 4
    assert SP.seeds_needed(0.05, 3600, 3) == 2                          # 2 (3 / (0.05 · 60))² = 2 exactly
    n = SP.seeds_needed(0.03, 3400, 3)
    assert 3 * math.sqrt(2 / n) / math.sqrt(3400) <= 0.03 < 3 * math.sqrt(2 / (n - 1)) / math.sqrt(3400)


def test_no_memory_still_gives_a_lambda2():
    rng = np.random.default_rng(3)
    lam, rc = SP.linked(600, 0.0, 400, rng)
    assert abs(rc.mean()) < 0.01 and rc.std() == pytest.approx(1 / math.sqrt(600), rel=0.15)   # the rank correlation has no floor
    assert 0.07 < lam.mean() < 0.10                                     # λ₂ has one: about 2.04 / √600 = 0.083
    c = SP.floor_constant([300, 1200], 400, rng)
    assert 1.9 < c < 2.2                                                # the floor falls as 1/√n


def test_a_real_memory_is_found_again():
    rng = np.random.default_rng(4)
    lam, rc = SP.linked(4000, 0.3, 60, rng)
    assert rc.mean() == pytest.approx(0.287, abs=0.02)                  # Spearman of a Gaussian link: (6/π) asin(ρ/2)
    assert lam.mean() == pytest.approx(0.27, abs=0.03)


def test_the_table_on_made_up_runs(tmp_path):
    screen = {"knobs": ["a.x", "a.p"], "placebo": "a.p", "factor": 2, "seeds": [1, 2, 3], "years": 10}
    default = {"a.x": 1.0, "a.p": 4.0}
    world = {(None, None): [10, 12, 14], ("a.x", 0.5): [4, 6, 8], ("a.x", 2.0): [20, 22, 24],
             ("a.p", 2.0): [10, 12, 14], ("a.p", 8.0): [10, 12, 14]}
    for (knob, v), ys in world.items():
        for seed, y in zip(screen["seeds"], ys):
            d = tmp_path / S.folder(knob, v, screen["years"], seed)
            d.mkdir()
            (d / "summary.json").write_text(json.dumps({"y": y, "n_pairs": 100}))
    (tmp_path / S.folder("a.x", 2.0, 10, 3) / "summary.json").unlink()   # one run without its summary: left out
    data = SP.read(tmp_path, screen, default)
    assert [len(w) for w in data["knobs"]["a.x"]] == [3, 2] and len(data["default"]) == 3
    t = SP.table(data, "y", 3, 3, placebo="a.p")
    assert t["s"] == pytest.approx(2.0) and t["df"] == 8                # four worlds of 3 seeds, each of sd 2; the fifth has 2 seeds
    assert t["mean"] == 12 and t["visible"] == pytest.approx(3 * 2 * math.sqrt(2 / 3))
    assert [r["knob"] for r in t["rows"]] == ["a.x"]                    # the placebo is pooled, not ranked
    r = t["rows"][0]
    assert r["shift"] == pytest.approx(15) and r["E"] == pytest.approx(7.5) and r["beyond"]   # (21 − 6) / 2
