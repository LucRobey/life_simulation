# D-028 — Branches, pull requests and locks
**Date:** 2026-12-27 · **Status:** Accepted

## Context
The rules of [D-011](D-011-git-workflow.md) were only written: nothing failed when an agent skipped one.

## Decision
- Every change goes through a branch and a pull request. Only the owner merges.
- What a script can judge becomes a lock: `check.py`, `.githooks/`, `.claude/hooks/guard.py`.
- `docs/golden/` is locked for the owner's golden rules. Its content is a separate change.

## Consequences
- The full tests take about 4 minutes, so they run before a push, not before each commit.
- The locks stop mistakes, not a determined agent. Each new copy of the project must turn them on once.
- D-011 still holds for small commits, messages and log entries.
