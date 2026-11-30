# D-002 — No food production: an open economy
**Date:** 2026-11-30 · **Status:** Accepted (written into `docs/MODEL.md` Part A)

## Context
The original spec had two producing sectors (food, comfort), market prices and sector choice.
With the starting parameters the society could not feed itself (one food worker produces
~0.85 food units/day while everyone eats 1), and markets add many hard-to-specify rules
(rationing, unsold goods, who gets food in a shortage).

## Decision
There are no farmers. Every job pays a wage in money, whatever the job, and people buy food
(and comfort goods) from an outside store at a fixed price with unlimited supply.
- Wage: w = w₀ · (1 + κ_E·cred + κ_S·S) · m_ℓ · (0.5 + 0.5e)
- Money: m ← m + wage − p_food·food − p_comfort·comfort − tuition − …
- Main knob: subsistence ratio Φ = base daily wage / cost of one day of food (first guess ≈ 2.5).

## Consequences
- Total money is no longer conserved. The invariant becomes an exact **ledger**: the change
  in total money = wages + windfalls − purchases − tuition − illness costs.
- Lost for now: emergent prices, occupations/sector choice, cobweb cycles, food shortages
  (hypothesis 8 in `docs/ANALYSIS.md`).
- Prices stay variables in the code, so a future "market" module can make them move again.
- Fortunes can grow without bound; inequality is measured in relative terms.
