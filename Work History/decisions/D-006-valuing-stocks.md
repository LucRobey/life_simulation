# D-006 — How a daily decision values things that last (durables, savings)
**Date:** 2026-11-30 · **Status:** Accepted (v1 approximation until Bellman planning)

## Context
First test run: a purely myopic household valued comfort goods (which last ~500 days) for one
day only → λ ≈ 0.0003, money stopped mattering. Fixing it with a full Euler equation for
savings made the poor starve to save (a kept coin was valued for ~6800 days of security, and
zero savings was as painful as starvation).

## Decision
- Comfort goods: **user cost of durables**, value = daily service × D, D = 1/(1 − γ_d(1 − δ_K)).
- Savings: security valued over a **horizon T_sec = 30 days** (not forever), and security
  satisfaction has a **floor s_floor = 0.5** (no savings = unhappy, not as bad as starving).
- Food stays myopic (it is consumed today).

## Consequences
λ is back on the food scale (~0.1). Savings stay small (≈ 5–15 days of food per person), so
wealth differences come mostly from wages, family size and inheritance. Real planning
(retirement, consumption smoothing) needs the Bellman module (MODEL.md Part B §6.4).
