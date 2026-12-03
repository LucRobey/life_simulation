"""M0: the digest's per-year quantiles, overall and by wealth fifth (docs/APP.md 1)."""
import json

import numpy as np
import pytest

from app_fixtures import tiny_run
import digest


def test_quantiles_by_hand(tmp_path):
    run = tiny_run(tmp_path / "t_s1")
    digest.write(run)
    meta = json.loads((run / "digest" / "meta.json").read_text())
    assert meta["groups"][0] == "all" and "money_pc" in meta["columns"] and "id" not in meta["columns"]
    q = digest.read_quantiles(run, column="money_pc", group="all")
    assert list(q["year"]) == list(range(10))
    # money 0, 10, 10, 30 every year
    assert q["q50"] == pytest.approx(10) and q["mean"] == pytest.approx(12.5) and set(q["n"]) == {4}
    # ranks of 10, 10, 0, 30 -> (0.5, 0.5, 0.125, 0.875) -> fifths 3, 3, 1, 5; fifths 2 and 4 empty
    groups = set(digest.read_quantiles(run, column="money_pc")["group"])
    assert groups == {"all", "wealth_1", "wealth_3", "wealth_5"}
    w3 = digest.read_quantiles(run, column="money_pc", group="wealth_3")
    assert w3["mean"] == pytest.approx(10) and set(w3["n"]) == {2}
    sk = digest.read_quantiles(run, column="skill", group="all")
    assert sk["q90"] == pytest.approx(0.1 * np.arange(10))     # everyone's skill is 0.1 * year
