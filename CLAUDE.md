# Life Sim — instructions for Claude Code

This folder contains an agent-based simulation of human lives: people are born into families,
eat, love, study, work, earn and spend money, age, die and pass on wealth. The goal is to
**watch social patterns emerge from simple mathematical rules, then analyze them**.

## Read first
- `docs/CONTEXT.md` — vision, scope, research questions, design principles
- `docs/MODEL.md` — the full mathematical specification (source of truth for every rule)
- `docs/PARAMETERS.md` — every parameter with a starting value
- `docs/ANALYSIS.md` — what we measure, the experiments, and the hypotheses to test
- `docs/APP.md` — build plan of the local app (chapters, panels, data contract, milestones);
  read it before any work on `app/`, together with `app/CLAUDE.md` and the files it lists:
  `app/VISION.md`, `app/LAYOUT.md` (the decided story and layout: six chapters on one island,
  the world is the page), `app/DESIGN.md` (Wooden World), `app/IDEAS.md` (the owner's taste),
  and the approved mockup `app/static/design/reference/mockup.html`
- `Work History/decisions/README.md` — decisions taken so far (they override older text in
  the docs until the docs are updated) and open questions

## Git (mandatory for every agent)
The project lives in Git, remote `origin` = https://github.com/LucRobey/life_simulation
(branch `main`). Every piece of work ends up in **small, logical commits**. Rules:
[D-011](Work%20History/decisions/D-011-git-workflow.md).
- **Commit as you go, not once at the end.** One commit = one logical step that leaves the
  project working: e.g. "spec: add care fatigue to MODEL.md" then "code: care fatigue in
  births system + tests". Do not mix unrelated changes in one commit.
- **A Work History log entry ≈ a commit.** When you write an entry in today's log, you have
  probably just finished a logical step: put the log entry *in the same commit* as the work
  it describes, with the same title. A long task may have several commits but each log entry
  must match at least one commit.
- **Every change goes through a branch and a pull request**, even a small one
  ([D-028](Work%20History/decisions/D-028-locks.md)). Start from an up-to-date `main`. The pull request
  says in simple words what changed, why, how it was checked, what could go wrong, and whether you
  advise merging. The owner is learning Git: explain.
- **Tests:** `python check.py` runs the quick checks and all the tests. The push lock runs the tests
  again when more than notes changed: allow 10 minutes for `git push`.
- **Before reporting a task as done:** prove it with the `verify-lifesim` skill
  (`python .claude/skills/verify-lifesim/scripts/verify_lifesim.py all`, plus `findings` after a change
  to the model's rules) and give the owner its verdict line and evidence folder. Never record a new
  reference (`golden-record`) without the owner's approval.
- **Message format:** `<area>: <imperative summary>` (≤ 72 chars), blank line, then 1–5 lines
  of *why* if useful. Areas: `spec` (docs/MODEL, PARAMETERS), `code` (src/, config/),
  `test`, `analysis`, `findings`, `docs`, `history` (Work History only), `chore` (tooling).
  End with the `Co-Authored-By` line the harness gives you.
- **Stage files explicitly** (`git add <paths>`), check `git status` / `git diff --staged`
  first. Never commit `runs/`, caches, secrets or `.claude/settings.local.json`.
- **Push** your branch to `origin` at the end of each task. Never force-push, rewrite or amend
  already-pushed commits, or skip hooks.
- **Stop at the pull request: only the owner merges**, with the "Create a merge commit" button.
  After that: `git switch main`, `git pull --ff-only`, `git branch -d <branch>`.

| Rule | What holds it |
|---|---|
| No commit or push on `main`; a Work History entry in each commit; no broken links | lock: `.githooks/` and `check.py` |
| Systems never call each other; a system's functions gain no new number; one decision per D-number | lock: `project_checks.py`, called by `check.py` |
| Tests pass before a push | lock: `.githooks/pre-push` |
| Golden rules (`docs/golden/`, not written yet) change only with the owner's yes | lock: `.githooks/pre-commit` and `guard.py` |
| Only the owner merges, no destructive Git, no skipping hooks | lock: `.claude/hooks/guard.py` (Claude Code only) |
| Plan first, clear messages, accurate docs, `verify-lifesim` before "done" | written only: nothing fails if you skip them, so don't |

If a lock refuses something, do not look for a way around it: tell the owner. In a fresh copy, turn
the locks on first: `git config core.hooksPath .githooks`. After the owner says yes to a golden rule
change, commit it with `git -c luc.goldenok=true commit …`; the owner is asked to confirm.

## Work History (mandatory for every agent)
- Each time you finish a logical step that adds or changes something, append a **short**
  entry to today's log `Work History/logs/YYYY-MM-DD.md` (create it if missing): title +
  2–6 bullets — and commit it together with that step (see Git above).
- When a big decision is taken (model, scope, architecture, way of working), add
  `Work History/decisions/D-NNN-name.md` and list it in `Work History/decisions/README.md`.
- Format and rules: `Work History/README.md`. Keep it brief: no details that live in
  the docs, the code or git.

## How to work on this project
- **The math comes first.** The owner is interested in the mathematics above all. Before
  writing or changing code for a rule, write or update the equation in `docs/MODEL.md`, and
  explain it (what each term means, why that shape). Code follows the spec, not the reverse.
- **Nothing is hardcoded as an outcome.** Never write rules like "20% of people are farmers"
  or "rich people are unhappy". Outcomes must emerge from needs, prices, choices and luck.
- **One rule, one place.** Each mechanism lives in its own module (system) that declares
  which state it reads and writes. Modules never call each other directly.
- **Every number is a parameter** in a config file, mirrored in `docs/PARAMETERS.md`.
- **Reproducible:** all randomness goes through one seeded RNG. Same seed = same history.
- **Invariants are checked every run** (see `docs/MODEL.md` §13). A broken invariant is a bug.
- **Log everything** needed for later analysis (events + periodic snapshots). Analysis runs on
  logs, not inside the simulation.
- Keep it simple. Add complexity only when asked, one mechanism at a time, and keep the
  previous behavior working.
- Suggested stack: Python 3 + NumPy (vectorized over agents), pandas / matplotlib / Jupyter
  for analysis.
