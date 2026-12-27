"""Rules of this project that a script can judge. check.py runs them before each commit.

Each check returns a list of problems, empty when all is well, and says what to do instead.
tests/test_project_checks.py plants each mistake to prove that the check sees it.
"""
import ast
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SYSTEMS = "src/lifesim/systems"
DECISIONS = "Work History/decisions"

FREE = {0, 1, 2, 0.5, 365}         # plain arithmetic and the days of a year
TINY = 1e-5                        # smaller than this = a guard against a division by zero
# Numbers already in the code on 2026-12-27, and how often. Remove from this list, never add.
KNOWN = {
    "births": {50: 2},
    "care": {11: 1},
    "education": {50: 2, 0.95: 1, 0.1: 1},
    "labor": {0.99: 1, 1.5: 2},
    "pairing": {4: 2, 3: 1, 10: 1},
    "spending": {3: 2, 4: 1},
    "work": {1.5: 1},
}


def _systems(root):
    return {p.stem: ast.parse(p.read_text(encoding="utf-8")) for p in sorted((root / SYSTEMS).glob("*.py"))}


def _functions(tree):
    return [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]


def _imports(tree):
    """(line, full name) of everything a system imports, relative imports resolved."""
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            yield from ((n.lineno, a.name) for a in n.names)
        elif isinstance(n, ast.ImportFrom):
            base = {0: "", 1: "lifesim.systems", 2: "lifesim"}[n.level]
            yield from ((n.lineno, ".".join(filter(None, (base, n.module, a.name)))) for a in n.names)


def check_systems_stay_apart(root=ROOT):
    """A system may use another file's formulas, never a function that works on the world `w`."""
    trees = _systems(root)
    acting = {name: {f.name for f in _functions(tree) if "w" in [a.arg for a in f.args.args]}
              for name, tree in trees.items()}
    problems = []
    for name, tree in trees.items():
        for line, target in _imports(tree):
            if target != "lifesim.systems" and not target.startswith("lifesim.systems."):
                continue
            system, _, function = target.removeprefix("lifesim.systems").removeprefix(".").partition(".")
            acts = acting.get(system, set())
            if not system or (acts and function in {"", "*", *acts}):
                problems.append(f"{SYSTEMS}/{name}.py line {line} imports {target}: systems never call each other. "
                                "Let sim.py run it, or import only a formula that does not take w")
    return problems


def check_no_new_numbers(root=ROOT):
    """Every number is a parameter: a system may not gain a number written in its code."""
    problems = []
    for name, tree in _systems(root).items():
        found = {}
        for f in _functions(tree):
            for n in ast.walk(f):
                if (isinstance(n, ast.Constant) and type(n.value) in (int, float)
                        and n.value not in FREE and n.value >= TINY):
                    found.setdefault(n.value, set()).add((n.lineno, n.col_offset))
        for value, places in found.items():
            if len(places) > KNOWN.get(name, {}).get(value, 0):
                lines = ", ".join(str(line) for line, _ in sorted(places))
                problems.append(f"{SYSTEMS}/{name}.py has the number {value} in its code (line {lines}): "
                                "name it in config/default.yaml and explain it in docs/PARAMETERS.md")
    return problems


def check_decision_numbers(root=ROOT):
    """One number, one decision."""
    numbers = Counter(re.match(r"D-\d+", p.name).group() for p in (root / DECISIONS).glob("D-[0-9]*.md"))
    return [f"{number} names {n} decisions in {DECISIONS}/: give the newer one the next free number"
            for number, n in numbers.items() if n > 1]


PROJECT_CHECKS = [check_systems_stay_apart, check_no_new_numbers, check_decision_numbers]
