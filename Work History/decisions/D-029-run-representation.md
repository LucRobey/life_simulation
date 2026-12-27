# D-029 — How a run is represented, judged and reported
**Date:** 2026-11-30 · **Status:** Proposed · Numbered D-008 until 2026-12-27, a number it shared with the genome

## Context
The owner wants to read runs like research on human behavior: outputs as a function of
inputs, judged against predictions from the model, not a dashboard of charts.

## Decision (proposed)
- A run = one draw of Y = F(θ, seed, x₀, version); the object of study is the response θ ↦ E[O | θ].
- Two levels of inputs → outputs: world (parameters → society observables) and life
  (traits, origin, cohort, luck → life outcomes; choices are mediators).
- New layers: run card `summary.json`, life table `lives.parquet`, verdicts `tests.json`,
  catalog `runs/catalog.parquet` (one row per run: inputs + observables).
- Hypothesis registry `findings/hypotheses.yaml`, written before the test, never edited after.
- Every comparison stated in seed units z = (O − μ₀)/σ₀ against a 20-seed baseline.
- Full design and build order: `docs/REPORTING.md`.

## Consequences
- Needs: commit hash in `meta.json` (nothing is committed yet), a baseline of ~20 runs,
  a sweep runner. Later: one RNG stream per system and state restart (twin worlds).
