# D-023 — The living island: full-window layout and motion
**Date:** 2026-12-22 · **Status:** Accepted (owner, 2026-12-22)

## Context
The owner asked for better layout and animations. In the app, cards covered the island, paragraphs stood under
it, homes overlapped and years jumped. A playable mockup (`app/static/design/liveworld/`) showed another way;
the owner chose "Build all of it".

## Decision
- The island fills the window; text moves to cards at its edges and to "How to read".
- The village has streets, and a year can be lived: births, deaths and moves of the run are shown.
- Chapters change on the same island. D-018 (story, six chapters, rooms) stays.
- Rules and order of work: `app/LIVING_ISLAND.md` (M19).

## Consequences
- `LAYOUT.md` §3 and `DESIGN.md` §5, §6, §8 are updated step by step as each part is built.
