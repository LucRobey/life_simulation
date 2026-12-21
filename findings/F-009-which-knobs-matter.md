# F-009 — Which knobs matter: 13 of 27 move the population, and the screen cannot tell for λ₂

**Date:** 2026-12-21 · **Model:** v1.8 · **Runs:** `runs/screen_*`, 171 runs: 57 worlds × seeds 42, 7, 11,
1000 founders, 100 years, all from commit `d9a2c08`. Each of 27 knobs at half and double its default, the default
world, and the placebo `family.p_pair`. For the memory of origin over 300 years: `runs/spaced_s{42,7,11}`.
**Math:** `docs/ANALYSIS.md`, "Which knobs matter" and "What the screen can see".
**To reproduce every number below:** `python analysis/screen_power.py runs`.

## Prediction (written before the runs)
Two, in the spec of the screen (`docs/APP.md` §9.11, commit `6155886`):
1. the placebo gives E = B = 0 exactly;
2. Φ moves the population up, beyond luck.

Nothing was predicted for the other knobs or for λ₂.

## Result
Both hold. The placebo's six runs repeat the default world event for event. Φ has the largest effect of the screen.

E = (m⁺ − m⁻) / s is the move of a number between half and double the knob, in seed spreads s. A cell is beyond luck
when |E| > 2.45.

| Number | Default | Seed spread s | Smallest visible shift | Beyond luck | Bent | Strongest knobs (E) |
|---|---|---|---|---|---|---|
| Population | 1221 | 24.0 | 59 (5 % of the default) | 13 of 27 | 7 | Φ +57.3, `care.c0` −28.9, `mortality.b_G` −27.6, κ_S +19.0, `family.p_max` +17.5, `family.w_f0` +12.8 |
| Gini of wealth | 0.356 | 0.0051 | 0.012 (3 %) | 12 | 1 | `mortality.b_G` −17.6, `care.c0` −13.8, `family.w_f0` +13.0, `weights.w_c0` −12.6, `weights.w_F` −10.9 |
| Mean happiness | 0.7175 | 0.0019 | 0.0048 (1 %) | 11 | 5 | `weights.w_c0` −39.2, `family.k_f` −32.5, `mortality.b_G` +12.3, `family.w_f0` −12.1, Φ +12.1 |
| λ₂, memory of origin | 0.095 | 0.031 | **0.077 (81 %)** | **0** | 0 | `care.c0` +2.1, `family.p_max` −1.7, Φ −1.6 |

- **Population.** Doubling Φ from half its default adds 1,376 people. The six strongest responses but κ_S bend: the
  second doubling does not do what the first did.
- **Happiness** moves most with the weight of comfort and the children scale, about three times more than with any other knob.
- **The first screen held `family.p_b`**, which also gave exactly 0: only the old random birth rule reads it.
  `family.p_max` replaced it.

## λ₂: the screen cannot tell
No knob is beyond luck for λ₂. That is not evidence that no knob moves it. The screen flags a shift of λ₂ only above
0.077, which is 81 % of the default value. For the three other numbers it flags 1 to 5 %. Over the 27 knobs the mean
|E| of λ₂ is 0.74, and a knob that does nothing gives 0.65. The row looks like 27 knobs that do nothing, which is
also what a screen that sees nothing shows.

The rank correlation between parent and child (`rank_corr_parent_child`, the other measure in `summary.json`) says the
same: default 0.102, s = 0.045, smallest visible shift 0.110, no knob beyond luck, mean |E| 0.63.

![λ₂ against its floor](img/F-009-lambda2-floor.png)

## Why (the math)
**1. A run has too few pairs.** A 100-year run holds 288 to 1,064 parent–child pairs, 576 in the median. With n pairs
and a small true correlation, the measured rank correlation has a spread of 1/√n = 0.042 from the count alone. The seed
spread is 0.045. So 87 % of the variance between seeds is counting noise, and the worlds barely differ.

**2. λ₂ has a floor.** λ₂ is the second largest |eigenvalue| of a 5 × 5 matrix estimated from n pairs. Noise in the
matrix gives it eigenvalues of size 1/√n even when a child's fifth is independent of the parent's. Simulated with no
memory at all: mean λ₂ = 2.04/√n, which is 0.085 at n = 576, with a spread of 0.024. The 171 runs give a mean of 0.099,
0.012 above that floor (left panel).

**3. The floor moves with the population.** A knob that changes the number of pairs shifts λ₂ with no change of memory.
Φ takes the pairs from 308 to 1,054: λ₂ falls by 0.050, the floor alone predicts 0.054, and the rank correlation moves
the other way (+0.018). Over the 27 knobs the shift of λ₂ and the shift of its floor correlate at 0.71 (right panel).

## The memory of origin is small
A Gaussian link between the two ranks, simulated at n = 576, gives the runs' two means (λ₂ 0.099, rank correlation
0.073) for a correlation near 0.08. The true λ₂ is then about 0.07, and `summary.json` overstates it by about 0.03.

Over 300 years the default world (`runs/spaced_*`, about 3,400 pairs a run) gives:

| | seed 42 | seed 7 | seed 11 | mean | floor |
|---|---|---|---|---|---|
| λ₂ | 0.035 | 0.047 | 0.062 | 0.048 | 0.035 |
| rank correlation | 0.047 | 0.006 | 0.052 | 0.035 | 0 |

A child's wealth rank keeps a few percent of the parent's, at both lengths. Whether the memory really falls between
100 years (children who were 10 in years 40 to 74) and 300 years (years 100 to 274) is not established. There are
three seeds, and the two windows differ.

## How reliable
- The script's E match the app's `GET /api/screen` (Φ +57.3 on the population, 0 knobs for λ₂).
- The floor's 2.04 is simulated (3,000 draws at six values of n), not derived. Its 1/√n shape has a short argument in
  `docs/ANALYSIS.md`.
- "True λ₂ about 0.07" assumes a Gaussian link between the ranks.
- Every world uses the same three seeds, so the 171 runs are not independent. The 0.012 above the floor has no
  honest standard error here.
- Siblings share a parent, so the pairs count for a little less than n.
- With 3 seeds per world, s is rough for one world. Pooled over 57 worlds (114 degrees of freedom) it is not.

## What's next
- **Seeing a knob move the memory** takes N ≥ 2 (3 / (d √n))² seeds per world for a shift d of the rank correlation:

  | | d = 0.10 | d = 0.05 | d = 0.03 |
  |---|---|---|---|
  | 100 years, 576 pairs | 4 | 13 | 35 |
  | 300 years, 3,400 pairs | 1 | 3 | 6 |

  At 300 years the default memory is about 0.035, so 3 seeds would only show a knob that raises it well above its value.
  Running all 27 knobs again is not worth it. Choose a few by theory first.
- **The lever board** drew λ₂ like the three other numbers. Decided by the owner (2026-12-21): it draws the rank
  correlation instead, which has no floor. Its smallest visible shift (0.110) is still above its default (0.102).
- The knobs whose default is 0 (α, τ, ζ, θ₀) are not in the screen. They stay in the Atlas.
- Not looked at here: the twist between two knobs (the screen moves one at a time).
