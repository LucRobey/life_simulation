# D-012 — Love market implementation choices
**Date:** 2026-12-01 · **Status:** Accepted (MODEL.md A11; v2 step 4)

## Context
F-003 showed that random lifelong pairing wastes fertility (young men paired with women past 42).
The owner wants partner preferences to emerge, not be coded (D-009).

## Decision
- 7 new genes in the genome: β_age, β_gap, β_wealth, β_wage, β_happy, β_similar and pickiness θ;
  founders ~ N(0, 0.5²) (θ around θ₀ = 0). Shared by both sexes (no sex-specific expression).
- Perceived features are standardized among today's singles (relative perception); similarity is
  scaled on random founder pairs; "chemistry" noise N(0, 1) sets the scale of preferences.
- Singles search 1×/yr on average and meet 5 candidates; two-sided acceptance; no break-ups;
  **no upper age limit** in the market. The old random pairing stays available (`love.mode: random`).
- Every couple formed is logged in `pairs.parquet`.

## Consequences
Early generations may lose fertility (random-ish matches with older singles) until preferences
evolve. Selection on each gene is measured with the Price equation (`analysis/evolution.py`).
