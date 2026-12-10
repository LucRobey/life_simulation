# Engine run

A user runs the simulation from the command line, gets logs in a run folder, then computes the run card (`summary.json`) and the digest that the app reads.

## Sub-features

- `engine-exit` the run finishes with exit code 0 and prints `done`.
- `engine-invariants` the MODEL.md A9 invariants hold on every simulated day (`meta.json` `invariant_errors` is 0).
- `engine-summary` `analysis/summary.py` writes `summary.json`.
- `engine-digest` `analysis/digest.py` writes `digest/`.
- `engine-reference` every number in `summary.json` equals `golden/engine.json` within a relative tolerance of 1e-9.

## How to get to it (user POV)

- PowerShell: `$env:PYTHONPATH="src"; python -m lifesim run --years 30 --n0 300 --seed 42 --out <dir>`, then `python analysis/summary.py <dir>; python analysis/digest.py <dir>`.

## Driving it with verify_lifesim.py

Preconditions:

- `doctor` passes.
- For `engine-reference`: `golden/engine.json` exists and was recorded with years=30, n0=300, seed=42.

- **Run.** Run `python .claude/skills/verify-lifesim/scripts/verify_lifesim.py engine`. The rows `run verify_engine_s42 exits cleanly`, `invariants`, `summary.py` and `digest.py` are PASS.
- **Reference.** The same command compares the numbers. The row `matches reference numbers` is PASS, and `engine-matches_reference_numbers-diff.md` shows every key with its relative change.
- **Proof.** `report.md`, `engine-summary.json` and the three `.log` files in `.verify/evidence/<stamp>/`.

## Gotchas

- The reference must be recorded on the owner's machine. On another machine numbers can differ by about 1e-12 at first, and the difference can grow over 30 years.
- `tests/test_model_regression.py` uses exact equality. On a Linux machine with numpy 2.5 it failed by 1e-12 (money 2278.532693733439 vs 2278.532693731755). That is rounding noise, not a model change.
- A 1% change of one parameter (possession wear-out δ_K) moved 16 of 27 numbers, with births per year +8%. The model is sensitive, so any intended change will fail the reference: that is the point.
- pandas can't be imported on the owner's machine. Analysis scripts use NumPy and pyarrow only.
- An invariant failure stops the run with exit code 1, and the logs are still written to the scratch run, which `--keep` preserves for debugging.
