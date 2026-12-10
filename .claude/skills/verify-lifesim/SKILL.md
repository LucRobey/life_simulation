---
name: verify-lifesim
description: "Prove that Life Sim still works after a change, by driving the real thing: a seeded CLI run with its invariants, summary and digest, a bit-exact determinism check, the app server with every chapter rendered in a browser, and (slow) the hypothesis board's verdicts. Use after any change to src/, config/, analysis/ or app/, before reporting a task as done, or when asked to 'verify', 'check it still works' or 'prove it'."
---
<!-- why: Poteto-style verification: the agent proves its own work on the real simulation and app. | source: generated with create-verification-skill | added: 2026-12-09 | last-reviewed: 2026-12-09 -->

# Verify Life Sim

Life Sim has two surfaces. The **engine** is the CLI `python -m lifesim run`, followed by `analysis/summary.py` and `analysis/digest.py` (README "Run it"). The **app** is `python -m app`, a local server whose chapters are addressed as `#/<chapter>?run=<id>`. This skill drives both and writes evidence. Unit tests (`python -m pytest -q -n auto`) stay mandatory before committing. They test pieces; this skill tests the whole path a user takes.

Everything goes through one helper, run from the repository root (PowerShell or bash):

```
python .claude/skills/verify-lifesim/scripts/verify_lifesim.py <command>
```

## Launch

- Engine: `engine` runs `python -m lifesim run --years 30 --n0 300 --seed 42 --out .verify/scratch/<stamp>/runs/verify_engine_s42` (about 20 s), then summary.py and digest.py on it. Ready = exit code 0 and `invariant_errors == 0` in `meta.json`.
- App: `app` starts `python -m app --port <free port> --runs .verify/scratch/<stamp>/runs` and polls `GET /api/catalog` until it answers (under 1 s usually, 60 s limit). It opens a fresh 10-year run unless you pass `--run <run folder>`, which is copied into scratch first.
- Isolation: every instance uses its own free port and its own runs folder under `.verify/scratch/`. The owner's app on port 8766 and the owner's `runs/` folder are never read, written or stopped.

## Doctor

`doctor` is read-only. It checks Python ≥ 3.10, the imports numpy, pyarrow, matplotlib and yaml, whether Playwright is available, the entry files, that `.verify/` is git-ignored, the git commit and dirty state, and whether reference files exist. Run it first, and again whenever anything looks off.

## Drive

| Command | What it proves | Time |
|---|---|---|
| `doctor` | The machine can run the checks | 2 s |
| `engine` | A seeded run finishes, invariants hold, analysis runs, and the numbers equal the reference | ~25 s |
| `determinism` | Two runs with the same seed give identical tables, cell for cell | ~20 s |
| `app` | Server starts; catalog, chapters, hypotheses and the 8 scenes answer; each chapter renders in Chromium without errors | ~15 s |
| `findings` | The hypothesis-board verdicts of a 150-year, 1000-person run equal the reference | slow (minutes) |
| `all` | doctor, engine, determinism, app, then cleanup | ~1 min |

Use `all` after any change. Add `findings` after a change to the model's rules (`src/lifesim/systems/`, `config/default.yaml`) or when a finding is involved. `--years`, `--n0` and `--seed` override the defaults, but a reference only applies to the parameters it was recorded with.

The feature map in [features/README.md](features/README.md) lists each feature, its user paths and its traps. Read the matching file before driving a feature.

## Evidence

Each command writes `.verify/evidence/<stamp>/`:

- `report.md` and `report.json`: one row per check with the result, the detail, **how it was checked**, and the evidence file. Paste the verdict line and the failing rows into your answer to the owner.
- One `.log` per command run (the command line, stdout and exit code), `engine-summary.json`, a `*-diff.md` table for each comparison with the reference, `app-api.json` with every API answer, and `app-chapter-<id>.png` for every chapter.

Exit code 0 = all passed, 1 = a check failed, 2 = incomplete (skipped checks or no reference yet). Never report "verified" on exit code 2: say what was skipped.

Proof standards: drive the real CLI and the real server, never internal functions. A failed check is reported, not worked around: never loosen a tolerance, shorten a run or edit a reference to make a check pass.

## References (golden files)

`golden/engine.json` and `golden/findings.json` hold the outputs the owner accepted. Compare rules: every number in `summary.json` within a relative tolerance of 1e-9, and every hypothesis verdict exactly.

- A difference means the model's output changed. If the task was not meant to change the model (a refactor, the app, docs), that is a bug: find it.
- If the task was meant to change the model, show the owner the diff table and explain the change in terms of the equations. Record a new reference with `golden-record engine` (or `findings`) **only after the owner says yes**, and commit the golden file with a message saying why it changed.
- Record references on the owner's machine. Floating-point rounding differs between machines by about 1e-12, and a long run can magnify that through random draws.

## Cleanup

Each command deletes its own scratch folder at the end, unless `--keep` was given. `cleanup` removes any leftover scratch folder and stops a server this skill started and left running (by its saved PID, never by process name). Evidence is never deleted. `.verify/` is git-ignored and is never committed.

## Helpers

- `scripts/verify_lifesim.py`: the only helper. `python .claude/skills/verify-lifesim/scripts/verify_lifesim.py --help` lists the commands.
- Screenshots need Playwright: `pip install playwright` then `python -m playwright install chromium`. Without it, the chapter checks are reported as skipped. The API checks still run.

## Keeping this skill honest

When a chapter, route or command changes, update the feature map in the same commit. Run `/maintain-verification-skill` from time to time to check that the map still matches the app.
