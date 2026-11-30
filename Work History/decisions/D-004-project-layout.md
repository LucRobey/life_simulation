# D-004 — Project layout and tooling
**Date:** 2026-11-30 · **Status:** Accepted

## Context
The owner approved the proposed layout ("Ok") and asked for a first version to be built.
pandas cannot be imported on this machine (Windows application control blocks one of its DLLs).

## Decision
`config/` (YAML parameters), `src/lifesim/` (engine, one file per system in `systems/`),
`tests/`, `analysis/` (report, biographies, family trees), `findings/` (research results),
`runs/` (outputs, not in git). Tooling: NumPy + pyarrow (parquet logs) + matplotlib + pytest;
**no pandas**. Git repository initialized (no commits made without the owner's OK).

## Consequences
Analysis code works on dicts of NumPy arrays. If pandas becomes available later it can be
added for notebooks without changing the log format.
