# D-015 — One local app to see the rules, the results and the families
**Date:** 2026-12-03 · **Status:** Accepted (plan only; nothing built yet)

## Context
Results live in separate static pages (three-tab report, village replay, La Mer des λ, PNG family
trees). Nothing links them, no parameter can be moved, families are hard to follow, and `runs/`
already holds about 80 folders (2.1 GB) with names nobody can read. The owner asked for a step
back: original, fun ways to see the rules, the results and the families.

## Decision
Build **one local web app**, specified in [`docs/APP.md`](../../docs/APP.md), mockups in
`docs/mockups/idea-gallery.html`.
- **Rooms:** Library (runs), The Machine (notions, equations, sliders), The Saga (a family as a
  river, named people, casting), The Gazette (a front page per decade), The Atlas (map of worlds),
  The Betting Book (draw your prediction first), Adopt a Newborn, Twin Worlds.
- **Runs** are grouped automatically into worlds (same config, different seeds) and experiments
  (worlds differing by one or two parameters). The app reads only small `summary.json` files at
  start and **loads a run's logs when it is opened**.
- Runs can be **launched** (queue of subprocesses, sweeps) and **deleted** from the app.
- The owner asked for the plan first; a cheaper agent builds it, milestone by milestone.

Chosen by the assistant as defaults, to be confirmed by the owner (APP.md §11): standard-library
server (no web framework is installed and pandas is blocked); deletion through a trash, runs cited
in findings protected, "delete logs, keep summary" preselected; surnames through the father's line;
English interface; bets stored in `findings/bets.yaml`.

## Consequences
- The app never feeds back into the model, and never re-implements an equation: curves are computed
  by the functions in `src/lifesim/systems/`.
- `meta.json` gains `commit`, `dirty`, `created`; each run gains `summary.json` (the L1 run card of
  `REPORTING.md`, first version). `REPORTING.md` stays the reference for confidence intervals, the
  life table, the hypothesis registry and the baseline, which come later.
- Twin Worlds needs one RNG stream per system (changes every history): a separate decision, last.
- The existing report, replay and sea scripts keep working and are linked from the app.
