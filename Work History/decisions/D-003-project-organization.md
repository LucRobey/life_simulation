# D-003 — Project organization: `docs/` and `Work History/`
**Date:** 2026-11-30 · **Status:** Accepted

## Context
The owner wants a short, permanent trace of all work and decisions (by any agent), and one
place for everything that describes the context, the goal, the model and the code.

## Decision
- `docs/` holds the description of the project: `CONTEXT.md`, `MODEL.md`, `PARAMETERS.md`,
  `ANALYSIS.md` (later also a code architecture doc).
- `Work History/logs/` holds a brief daily log of what was done.
- `Work History/decisions/` holds one file per big decision, plus an index and open questions.
- `CLAUDE.md` stays at the root (Claude Code reads it there) and tells every agent to log its work.

## Consequences
- Every agent session ends by updating today's log, and adds a decision file when needed.
- The layout of the rest of the project (code, tests, runs, analysis) is still to be agreed.
