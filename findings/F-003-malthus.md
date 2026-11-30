# F-003 — The Malthusian limit: positive vs preventive check

**Date:** 2026-12-01 · **Model:** v1.2 (MODEL.md A10) · **Runs:** `runs/malA_s42`, `runs/malA_s7`
(η = 1, births independent of money), `runs/malB_s42` (η = 1, births ∝ security, ζ = 1);
controls without the limit: `runs/gen_s42`, `runs/gen_s7`. 1000 founders, 300 years.

## Predictions (written before the runs)
Without the limit R₀ ≈ 1.062, so ≈ 5.8 % more people must die before reproducing (A) or be
born less (B) for the population to stop growing.
- **A (positive check, hunger regulates):** from the v1 income distribution, solving
  E_young[max(0, 1 − x/p*)] = 5.8 % gives **p*/p₀ ≈ 1.5–1.7 → N* ≈ 1500–1650**. Starvation becomes
  a steady cause of death, hitting large poor families and — because p* > pension = 1.2 days of
  food — **retirees without savings**. Life expectancy at 65 should collapse.
  Effort should rise (higher λ). Both seeds should converge to the same N* (it is an attractor).
- **B (preventive check, fewer births):** R₀ = 1 needs mean security s_s ≈ 0.94, i.e. ~60 days
  of food saved per member, far above v1 habits → the population should **shrink a lot**
  (rough guess N* ~ 100–300) to become rich in food. Almost no starvation; happier people.

## Result
(filled after the runs)
