"""Is the project healthy? Run: python check.py (all the tests, about 4 minutes)

The Git hooks also call it: --commit before a commit (quick checks only), --push before a push
(all the tests, unless only notes changed). The `verify-lifesim` skill stays the deeper proof.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

from project_checks import PROJECT_CHECKS

ROOT = Path(__file__).resolve().parent
MAIN = "main"
HISTORY = "Work History"
REQUIRED = ["CLAUDE.md", "docs/golden/RULES.md", "docs/CONTEXT.md", "docs/MODEL.md",
            f"{HISTORY}/README.md"]
SKIP = {".git", ".venv", "node_modules", "worktrees", "__pycache__", "runs", ".verify"}


def notes():
    for folder, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP]
        yield from (Path(folder) / f for f in files if f.endswith(".md"))


def check_files():
    return [f"missing file: {name}" for name in REQUIRED if not (ROOT / name).is_file()]


def check_links():
    problems = []
    for page in notes():
        text = re.sub(r"```.*?```|`[^`\n]*`", "", page.read_text(encoding="utf-8"), flags=re.S)  # not examples
        for target in re.findall(r"\]\(([^)\s]+)\)", text):
            path = target.split("#")[0].replace("%20", " ")
            if path and not re.match(r"[a-z]+:", path) and not (page.parent / path).exists():
                problems.append(f"broken link in {page.relative_to(ROOT)}: {target}")
    return problems


def check_tests():
    print("running all the tests, about 4 minutes...", flush=True)
    # Inside a hook, Git sets variables that would confuse tests using Git themselves.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    run = subprocess.run([sys.executable, "-m", "pytest", "-q", "-n", "auto", "tests"], cwd=ROOT,
                         env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                         encoding="utf-8", errors="replace")
    return [] if run.returncode == 0 else ["tests failed:\n" + (run.stdout + run.stderr)[-3000:]]


QUICK = [check_files, check_links, *PROJECT_CHECKS]


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def commit_problems():
    if git("rev-parse", "--verify", "HEAD").returncode != 0:
        return []  # the very first commit creates main
    problems = []
    if git("branch", "--show-current").stdout.strip() == MAIN:
        problems.append(f"no commit directly on {MAIN}: create a branch first")
    staged = git("-c", "core.quotePath=false", "diff", "--cached", "--name-only",
                 "--no-renames").stdout.splitlines()
    if staged and not any(name.startswith(f"{HISTORY}/") for name in staged):
        problems.append(f"no history entry: add what you did to {HISTORY}/logs/ and stage it")
    if (any(name.startswith("docs/golden/") for name in staged)
            and git("config", "--get", "luc.goldenok").stdout.strip() != "true"):
        problems.append("golden rules changed: only Luc can approve that")
    return problems


def only_notes(commit):
    """True if everything this push adds to main is text notes."""
    changed = git("-c", "core.quotePath=false", "diff", "--name-only", f"origin/{MAIN}...{commit}")
    return changed.returncode == 0 and all(n.endswith(".md") for n in changed.stdout.splitlines())


def push_problems():
    run_tests = False
    for line in sys.stdin.read().splitlines():
        _, local_sha, remote_ref, _ = line.rsplit(" ", 3)
        if remote_ref == f"refs/heads/{MAIN}":
            return [f"no push to {MAIN}: push your branch and open a pull request"]
        run_tests = run_tests or (set(local_sha) != {"0"} and not only_notes(local_sha))
    return check_tests() if run_tests else []


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "--push":
        problems = push_problems()
    elif mode == "--commit":
        problems = commit_problems() or [p for check in QUICK for p in check()]
    else:
        problems = [p for check in (*QUICK, check_tests) for p in check()]
    for problem in problems:
        print(f"REFUSED: {problem}" if mode else f"PROBLEM: {problem}", file=sys.stderr)
    if not problems and not mode:
        print("healthy: all checks passed")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
