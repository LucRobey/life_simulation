"""The checks of project_checks.py accept the project as it is and refuse each planted mistake."""
import shutil
import sys

import pytest
from conftest import ROOT

sys.path.insert(0, str(ROOT))
import project_checks as PC  # noqa: E402


@pytest.fixture
def copy(tmp_path):
    """A copy of the real systems and decisions, free to break."""
    for folder in (PC.SYSTEMS, PC.DECISIONS):
        shutil.copytree(ROOT / folder, tmp_path / folder, ignore=shutil.ignore_patterns("__pycache__"))
    return tmp_path


def plant(copy, system, text):
    with open(copy / PC.SYSTEMS / f"{system}.py", "a", encoding="utf-8") as f:
        f.write(f"\n\n{text}\n")


@pytest.mark.parametrize("check", PC.PROJECT_CHECKS)
def test_the_project_passes(check):
    assert check() == []


@pytest.mark.parametrize("line", [
    "from .needs import run as feed",
    "from .needs import *",
    "from . import needs",
    "from .. import systems",
    "from ..systems.needs import run",
    "from lifesim.systems.needs import run",
    "import lifesim.systems.needs",
    "from .spending import altruism_terms",        # not named run, but it works on the world
    "def later(w):\n    from .needs import run\n    run(w)",
])
def test_a_system_calling_another_is_refused(copy, line):
    plant(copy, "pension", line)
    problems = PC.check_systems_stay_apart(copy)
    assert len(problems) == 1 and "pension.py" in problems[0]


@pytest.mark.parametrize("line", ["from .needs import hunger_fed", "from . import weights", "from .. import genetics"])
def test_formulas_and_other_modules_stay_allowed(copy, line):
    plant(copy, "pension", line)
    assert PC.check_systems_stay_apart(copy) == []


@pytest.mark.parametrize("system, code", [
    ("mortality", "def f(x):\n    return 1.07 * x"),
    ("mortality", "def f(x, k=0.3):\n    return k * x"),
    ("mortality", "def f(x):\n    return x - 40"),
    ("work", "def f(x):\n    return 1.5 * x"),       # known in this file, but once more than today
    ("care", "def f(x):\n    return 1.5 * x"),       # known in another file only
])
def test_a_new_number_is_refused(copy, system, code):
    plant(copy, system, code)
    problems = PC.check_no_new_numbers(copy)
    assert len(problems) == 1 and f"{system}.py" in problems[0]


def test_plain_arithmetic_stays_allowed(copy):
    plant(copy, "mortality", "def f(x):\n    return 0.5 * x ** 2 / max(365.0, 1e-9) - 1")
    assert PC.check_no_new_numbers(copy) == []


def test_the_list_of_known_numbers_is_not_too_long(copy):
    """A number that left the code leaves the list too, so it cannot come back unseen."""
    for system, numbers in PC.KNOWN.items():
        for value in numbers:
            shorter = {**PC.KNOWN, system: {**numbers, value: numbers[value] - 1}}
            with pytest.MonkeyPatch.context() as m:
                m.setattr(PC, "KNOWN", shorter)
                assert PC.check_no_new_numbers(copy), f"{value} in {system}.py: lower its count in KNOWN"


def test_two_decisions_with_one_number_are_refused(copy):
    (copy / PC.DECISIONS / "D-008-again.md").write_text("# D-008", encoding="utf-8")
    problems = PC.check_decision_numbers(copy)
    assert len(problems) == 1 and "D-008 names 2 decisions" in problems[0]
