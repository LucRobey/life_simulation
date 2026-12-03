# D-017 — The app's sections, views and generic data contract
**Date:** 2026-12-03 · **Status:** Accepted

## Context
The first plan (D-015) listed eight separate rooms. The owner wanted the app organised by lens
instead — the rules and their math, the big picture over time, zooming on families and genes,
patterns that emerged — with each notion of the model seen through each lens, and did not
want to change the app each time runs change. The owner chose from a menu of 42 panels
(`docs/design/app-menu.html`) and accepted almost all of them.

## Decision
- Six sections: **Theory, Big picture, Zoom, Patterns, Runs, Play**. Home page = the grid of
  17 notions × 4 lenses; each cell opens the matching view.
- Every panel of the menu is kept except T4, T8, T9 (later). All notions get all four lenses.
- Because so many panels were kept, each section shows **preset views** (named groups of
  panels, defined in `config/views.yaml`) and **topic buttons** (Money, Body, Mind, Family,
  Learning, Genes) instead of all panels at once (owner's idea).
- **The app knows nothing specific to a run.** It reads a notion registry, the standard run
  files, and `insights.json` written after each run by detectors; it draws only a fixed set of
  shapes. The old rooms become panels.

## Consequences
- `docs/APP.md` §8 (sections, views, panels), §9 (old room specs, now panel specs), §10 (new
  build order: Theory comes right after the shell).
- New pieces to build: `app/notions.py` for all 17 notions, `app/panels/`, `config/views.yaml`,
  `analysis/digest.py` and `analysis/detectors/`, `app/static/lib/shapes.js`.
- Panels T5 (ripple) and T6 (one household in a test tube) need a MODEL.md spec before code.

## Amended after an independent review (same day)
A reviewer agent found the plan too big and its order wrong for the owner's priorities. Kept:
- **Version 0 = Theory + Genes + over time** (M0–M3 in `docs/APP.md` §10); launch, delete,
  Gazette, Atlas and games come later.
- **Precompute at run end** (`analysis/digest.py`): a long run takes ~36 s to read cold.
- **Hypothesis tests are the main detectors** (verdict, effect size, against drift and seeds).
- **No copied prose in the registry:** the notion sheet reads its text from MODEL.md.
- Owner: the app replaces every old page; old runs deleted (only v1.7 kept); English; baseline later.
- Still open: KaTeX, household logging for Z5, the four headline numbers (APP.md §12).
