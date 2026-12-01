# D-013 — Index the pension on the food price
**Date:** 2026-12-01 · **Status:** Accepted (reversible: `economy.pension_indexed: false`)

## Context
With the Malthusian price (D-010), an unindexed pension (1.2 coins/day) stopped buying enough food
as soon as the price passed 1.2. In F-003 and in the first step-3a runs, 85 % of starvation deaths
were retirees and old-age starvation — not births — fixed the population size (N ≈ 1200 at p = 1.2).
The pension is a placeholder; it should not decide the demography we are trying to study.

## Decision
Pension = 0.6 × Φ × today's food price: always worth 1.2 days of food. Wages stay anchored to p₀.

## Consequences
Population size must now be regulated by births (A12: money cost of a child rises with the price)
and by hunger among the working poor. Elderly support by children (altruism, step 3b) is no
longer needed to keep retirees alive, but can still be studied.
