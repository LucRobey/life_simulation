# D-005 — Decisions maximize the happiness we measure
**Date:** 2026-11-30 · **Status:** Accepted (resolves the open question "urgency vs. happiness")

## Context
The original spec had two separate notions: happiness H (what we measure) and hand-made
urgency curves (what drives choices). They disagreed, so agents did not maximize their own H.

## Decision
In v1, households choose food, comfort and savings to maximize the **sum of their members'
ln H** (MODEL.md A5), and workers choose effort with utilities in the same units (ln H per
day, A6). Urgencies are no longer separate formulas: they are the marginal utilities of ln H.
The common value of a coin across uses is the Lagrange multiplier λ = shadow price of money.

## Consequences
- One objective → the spending problem is concave and solved exactly (closed forms + bisection).
- The Maslow-like priority (food first when hungry) comes from the curvature of ln(s + ε).
- "People misjudge what makes them happy" is no longer automatic; it could return later as a
  deliberate bias (agents optimizing a perceived H different from the true H).
