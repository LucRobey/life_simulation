# Determinism

All randomness goes through one seeded generator (CLAUDE.md "Reproducible"), so the same seed must give the same history, cell for cell.

## Sub-features

- `det-tables` `daily`, `yearly`, `events` and `pairs` parquet tables are identical for two runs with the same seed.
- `det-summary` every model number in `summary.json` is identical.

## How to get to it (user POV)

- Run the same command twice with the same `--seed` and compare the run folders.

## Driving it with verify_lifesim.py

Preconditions:

- `doctor` passes.

- **Two runs.** Run `python .claude/skills/verify-lifesim/scripts/verify_lifesim.py determinism`, which uses years=10, n0=200, seed=7. Both runs pass `exits cleanly` and `invariants`.
- **Compare.** The rows `daily.parquet identical` up to `summary.json identical` are PASS, compared with exact equality (pyarrow `Table.equals`).
- **Proof.** `report.md` and the run logs.

## Gotchas

- This compares two runs on the same machine. It does not prove that two machines agree (see engine-run Gotchas).
- `meta.json` holds the run time and creation date, which always differ. It is not compared.
- A failure here usually means randomness that bypasses the seeded generator (`np.random` used directly, a `set` iterated in hash order, or a clock read).
