# Work History

A short trace of everything done on this project: what changed, and why.
Keep entries **brief**. Details belong in the docs, the code and git, not here.

## logs/ — what we did
- One file per day: `logs/YYYY-MM-DD.md`. Append to today's file; create it if missing.
- One entry per piece of work (a session, a task, an agent run): a title and 2–6 bullets.
- Say **what** changed and **where** (files, folders). Link a decision when one was taken.
- **An entry ≈ a commit.** Write the entry when a logical step is done and commit it *with*
  that work; the entry title is the commit summary. Git keeps the details (diff, hash), the
  log keeps the story. See [D-011](decisions/D-011-git-workflow.md).

```markdown
## Short title of the work
- What was done, in one line.
- Files touched: `docs/MODEL.md` §7, `src/...`
- Result / status: done, partly done, blocked on X.
- Decisions: [D-002](../decisions/D-002-no-food-production.md)
```

## decisions/ — what we decided
- One file per **big** decision: `decisions/D-NNN-short-name.md`, numbered in order.
- A big decision is one that changes the model, the scope, the architecture, or how we work.
  A typo fix or a parameter tweak is not; it goes in the log only.
- Never rewrite an old decision. If it is reversed, write a new one and mark the old one
  `Superseded by D-NNN`.
- List every decision, and every still-open question, in [decisions/README.md](decisions/README.md).

```markdown
# D-NNN — Title
**Date:** YYYY-MM-DD · **Status:** Proposed | Accepted | Superseded by D-NNN

## Context
Why the question came up (2–4 lines).

## Decision
What we chose.

## Consequences
What it changes, what we lose, what to revisit later.
```
