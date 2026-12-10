# Life Sim verification map

The maintained source for verifying what a user of Life Sim sees: the simulation's output and the app's chapters. Read this index, then the matching feature file.

## Baseline preconditions

- Run every command from the repository root.
- `doctor` passes. Playwright is optional, and without it the screenshot checks are skipped, not passed.
- Never drive the owner's own app (port 8766) or read and write the owner's `runs/`. The helper uses a free port and `.verify/scratch/<stamp>/runs`.

## Driving conventions

- Drive through `scripts/verify_lifesim.py` only. It calls the same commands as the README: `python -m lifesim run`, `python analysis/summary.py`, `python analysis/digest.py` and `python -m app`.
- Address chapters by URL (`#/<chapter>?run=<id>`), and wait for the caption `#captitle` to have text, never for a fixed delay.
- Seeds are fixed in the helper's defaults, so a result can be reproduced.

## Proof and skip reporting

- Each check records the result, the detail, the method and the evidence file in `report.md`.
- A skipped check (no reference, no Playwright) is reported as skipped with its reason, never as verified.
- A feature counts as proven only through the entry points listed in its file.

## Features

- [Engine run](./engine-run.md): a seeded run, invariants, analysis pipeline, comparison with reference numbers.
- [Determinism](./determinism.md): same seed, same history.
- [App chapters](./app-chapters.md): the server, its API and the eight chapters in a browser.
- [Findings](./findings.md): the hypothesis board's verdicts on a long run (slow).

Not mapped yet: launching runs from the app (*A new world*: `POST /api/jobs`), the trash, the test tube (`POST /api/testtube`) and a person's life page (`/api/runs/<id>/person/<pid>`). Add a file when one of them is changed.
