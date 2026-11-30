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

## Result — the limit bites, but there is no stable equilibrium (prediction A failed, B held)
Reproduce: `python analysis/malthus.py runs/malA_s42 runs/malA_s7 runs/malB_s42 runs/gen_s42 runs/gen_s7`

![malthus](img/F-003-malthus.png)

| last 100 years | A seed 42 | A seed 7 | B seed 42 | control 42 | control 7 |
|---|---|---|---|---|---|
| population (mean) | 399 | 801 | 231 | 1678 | 1075 |
| food price p/p₀ | 0.40 | 0.80 | 0.23 | 1 | 1 |
| births per 1000 per year | 9.8 | 11.9 | 11.1 | 14.5 | 12.8 |
| mean happiness H | 0.82 | 0.78 | 0.84 | 0.74 | 0.74 |

### First attempt: a loophole in the hunger rule (fixed)
The first run of A looked like a success (N ≈ 1565–1700, p ≈ 1.6–1.7) but it was a coincidence:
A tracked its control almost exactly and was still growing. Starvation was rare because hunger was
capped at 1 before eating: eating 70 % of needs settled at h = 0.82 < h_starve **forever**
(retirees lived at hunger 0.78 on a pension worth 70 % of their food). Fixed: hunger above 1 is an
accumulated deficit (MODEL.md A3). The runs above use the fix.

### What happened after the fix
1. **Famine, then a long decline.** The founders' baby boom pushed the price to 1.37 by year 15:
   ~375 starvation deaths in the first 60 years (children 37–50 %, **retirees 24–44 %** — the
   pension below the food price kills them, as predicted). The population fell below 1000. But it
   **never stabilised**: for 250 years, with cheap food and almost no starvation, it kept shrinking
   (to 248 and 626 people). Predicted equilibrium p*/p₀ ≈ 1.5–1.7: wrong — the famine started at
   p ≈ 1.2–1.37 and there is no equilibrium at all.
2. **Why no equilibrium: the regulation is one-sided.** Hunger can push the population down when it
   is too big, but nothing pushes births up when food is cheap (births do not depend on means when
   ζ = 0). Below the famine level the population just drifts, with R₀ around 1 by chance.
3. **Why it drifts down: a flaw of the random-pairing placeholder.** Partners are drawn uniformly
   among singles aged 18–45 and stay together for life. A 20-year-old man can pair for life with a
   44-year-old woman. When the sex ratio tilts, many young women stay single while young men are
   "lost" to women past 42:

   | | men 20–42 in a couple whose partner is past 42 | trend |
   |---|---|---|
   | control 42 | 4 % | growing |
   | control 7, A seed 7 | 18–19 % | shrinking |
   | A seed 42 | 36 % | collapsing |

   Fertility per woman falls (TFR 1.45 vs 2.17 in the growing control). In small populations sex-
   ratio fluctuations are larger, so this works like an **Allee effect** (small populations
   reproduce worse).
4. **B (births ∝ security) stabilised** around N ≈ 190–230 at p ≈ 0.2, with no starvation and the
   highest happiness (0.84): the preventive check gives a small, rich, happy population — within
   the predicted 100–300. ✓

### What it means for the next steps
- A real Malthusian equilibrium needs **two-sided** regulation: famine when too many, more births
  when food is plentiful. That is what step 3 (births as a decision that weighs means and care
  fatigue) provides.
- Lifelong random pairing wastes fertility. With a love market where attraction to age is a gene
  (step 4), **preference for a partner of fertile age should be strongly selected**: men paired
  with women past 42 leave no descendants. This is a clean early test of emergence.
- The pension placeholder is cruel under scarcity: old people are the first to starve. Children
  supporting parents (altruism, step 3) could change that — or not; it is a prediction to test.

