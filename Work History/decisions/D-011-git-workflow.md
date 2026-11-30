# D-011 — Work through Git: small logical commits, one log entry ≈ one commit
**Date:** 2026-12-01 · **Status:** Accepted

## Context
The project is now on GitHub (`LucRobey/life_simulation`, branch `main`). The owner wants
every agent to code with Git: regular, logical commits, and the Work History tied to them.

## Decision
- Agents commit as they go: one commit per logical step that leaves the project working
  (spec, then code + tests, then analysis/findings…), message `<area>: <summary>`.
- A Work History log entry is written when a step is done and goes in the same commit;
  its title is the commit summary.
- Tests pass before any code commit; push to `origin` at the end of each task; never
  force-push or rewrite pushed history. Branches/worktrees are merged by the owner.
- Full rules live in `CLAUDE.md` § Git.

## Consequences
- Git history becomes the detailed record; the log stays a short readable story on top of it.
- More, smaller commits; an agent that forgets to commit leaves the work unfinished.
