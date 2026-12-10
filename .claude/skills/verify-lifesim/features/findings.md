# Findings

The hypothesis board turns every written prediction (MODEL C5, A11 love, ANALYSIS) into a test with an effect, its standard error, z and a verdict (`analysis/hypotheses.py`, `digest/hypotheses.parquet`). The findings in `findings/` rest on these verdicts.

## Sub-features

- `findings-verdicts` every verdict on a 150-year, 1000-person run with seed 42 equals `golden/findings.json`.

## How to get to it (user POV)

- Run a long simulation, compute its digest, and open the chapter *The findings*, or `GET /api/hypotheses?run=<id>`.

## Driving it with verify_lifesim.py

Preconditions:

- `doctor` passes.
- `golden/findings.json` exists, recorded with the same parameters.

- **Run.** Run `python .claude/skills/verify-lifesim/scripts/verify_lifesim.py findings`. It is slow (several minutes). The run, its invariants, summary and digest pass.
- **Compare.** The row `verdicts match reference` is PASS. On failure, its detail names the tests whose verdicts changed (for example `C5.4 supported -> refuted`).
- **Proof.** `findings-verdicts.json` holds every verdict with its z and its text.

## Gotchas

- Short runs leave most predictions "not testable yet": a 20-year test run gave 23 of 26 not testable. Use the default 150 years.
- One seed is one sample. A verdict that flips after an intended model change may be noise near the threshold. Check z, and run more seeds before calling a finding overturned.
- When a verdict changes on purpose, the matching `findings/F-xxx` file must be updated in the same task, and the owner records a new reference.
