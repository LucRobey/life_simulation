"""M8: names are labels, deterministic for a seed and an id; a child takes its founder line's
surname (the father's line, else the mother's) (docs/APP.md 9.3)."""
import subprocess
import sys

import numpy as np

from app_fixtures import ROOT, family_run  # noqa: I001 (puts analysis/ on the path first)
import biography
import names as N
from load import Run


def test_the_lists_are_long_enough_and_have_no_twins():
    assert len(N.WOMEN) >= 200 and len(N.MEN) >= 200 and len(N.SURNAMES) >= 400
    for lst in (N.WOMEN, N.MEN, N.SURNAMES):
        assert len(set(lst)) == len(lst)


def test_a_name_is_stable_for_a_seed_and_an_id_even_in_another_process():
    here = [N.first_name(42, i, i % 2) for i in range(50)]
    assert here == [N.first_name(42, i, i % 2) for i in range(50)]
    code = "import sys; sys.path.insert(0, 'analysis'); import names; print(','.join(names.first_name(42, i, i % 2) for i in range(50)))"
    other = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    assert other.split(",") == here                       # not Python's salted hash()
    assert [N.first_name(7, i, i % 2) for i in range(50)] != here
    assert all(N.first_name(1, i, 0) in N.WOMEN and N.first_name(1, i, 1) in N.MEN for i in range(30))


def test_a_child_takes_the_fathers_line_else_the_mothers():
    #        0  1  2  3 | 4: 0 x 1   5: 2 x 3   6: 4 x 5   7: mother 5, no father   8: no parent
    mother = np.array([-1, -1, -1, -1, 0, 2, 5, 5, -1])
    father = np.array([-1, -1, -1, -1, 1, 3, 4, -1, -1])
    line = N.lines(mother, father, 4)
    assert line.tolist() == [0, 1, 2, 3, 1, 3, 1, 3, 8]
    sex = np.array([0, 1, 0, 1, 1, 0, 0, 1, 0])
    nm = N.Names(42, sex, mother, father, 4)
    assert nm.surname(6) == nm.surname(1) == nm.surname(4)
    assert nm.surname(7) == nm.surname(3) != nm.surname(1)
    assert nm.of(6).startswith(N.first_name(42, 6, 0) + " ")
    assert len(set(N.surnames(42, 1000).values())) == 1000     # two founders never share a surname


def test_biography_puts_the_name_before_the_id(tmp_path):
    path, _ = family_run(tmp_path / "f_s3")
    run = Run(path)
    nm = N.for_run(run)
    assert biography.name(run, 25).startswith(nm.of(25) + " #25")
    assert nm.surname(25) == nm.surname(int(N.lines(*_parents(run), 20)[25]))


def _parents(run):
    n = 1 + max(run.parents)
    m, f = np.full(n, -1), np.full(n, -1)
    for i, (a, b) in run.parents.items():
        m[i], f[i] = a, b
    return m, f
