# D-010 — Malthusian limit: food price rises with population
**Date:** 2026-12-01 · **Status:** Accepted (v2 step 2; MODEL.md A10)

## Context
With genes for reproduction coming (step 3), success must be relative and the population
bounded. In v1 the world sat at replacement by luck (one seed grew, one shrank).

## Decision
p_food(t) = p₀ (N/N_ref)^η with η = 1, N_ref = 1000 by default. Wages (w₀ = Φ p₀) and pensions
stay anchored to the base price p₀; pensions are not indexed. A new `market` system sets the
price each morning; spending, security and births use today's price.

## Consequences
Equilibrium size N* is where R₀ = 1. Predicted (before running) p*/p₀ ≈ 1.5–1.7 with births
independent of money (positive check: hunger regulates), and a much smaller, richer population
if births depend on security (ζ = 1, preventive check). Because p* > pension (1.2 days of food),
retirees without savings are predicted to starve — a known consequence of the placeholder pension.
