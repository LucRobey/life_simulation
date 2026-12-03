# D-019 — Two app milestones may be built at once, by sub-agents on their own branches
**Date:** 2026-12-03 · **Status:** Accepted

## Context
The owner wants the app built faster. `app/CLAUDE.md` said a milestone starts only when the
previous one is done, so one agent built every milestone in turn, and the full test run took
about seven minutes before each code commit.

## Decision
- Two milestones whose subjects do not overlap (first pair: M5 genes findings and M6 the rest of
  The rules) get their specs written together; the owner approves both at once.
- Each is then built by a sub-agent in its own worktree and branch (`m5-…`, `m6-…`), following
  the same rules (math first, kit before page, small commits, Work History).
- The lead agent merges both branches into `main` (the owner allows it for these branches,
  an exception to D-011), resolves the shared files by hand (`app.js`, `base.css`, the style guide,
  `chapters.yaml`, the day's log), then checks the result itself: full tests, the browser, the
  mockup at 1000 and 1400 px.
- Tests run in parallel: `python -m pytest -q -n auto` (pytest-xdist).

## Consequences
- Specs, the merge and the browser check stay one at a time; the building runs side by side.
- Sub-agents start without this conversation: each brief names the spec, the files and the rules.
- More tokens are spent, and style may drift between branches: the lead agent compares each with
  the mockup before merging.
