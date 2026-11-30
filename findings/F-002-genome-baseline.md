# F-002 — Genome baseline: is anything selected in the v1 world?

**Date:** 2026-11-30 · **Model:** v1.1 (Mendelian genome, MODEL.md A2) · **Runs:** `runs/gen_s42`,
`runs/gen_s7` — 1000 founders, 300 years (~10 generations), Φ = 2.0.

## Prediction (written before the runs)
In v1, almost nothing a gene does changes the number of children who reach 18:
births are random (10 %/yr for a fertile couple, whatever the means), pairing is random, death
is Gompertz for everyone. The only channel is starvation of very large poor families, which is
rare. So:
1. **No gene should be under detectable selection**: Price selection terms within ±3 drift s.d.
   (|z| < 3) in almost every generation.
2. **Gene means drift** like a random walk: per generation, s.d. ≈ sqrt(V / N_e) ≈ 0.04
   (V ≈ 1, N_e ≈ several hundred).
3. **Gene variances stay ≈ 1** (Mendelian copying keeps them; the old averaging rule would have
   shrunk them).
4. W and C (dormant genes) are strictly neutral: same behaviour as the others.

This is the control experiment: later steps (children as a decision, love market) must produce
|z| far above 3 to claim that a behaviour was selected.

## Result — all four predictions hold
Reproduce: `python analysis/evolution.py runs/gen_s42` (and `runs/gen_s7`).

| | seed 42 | seed 7 | expected if neutral |
|---|---|---|---|
| generations analysed | 9 | 9 | |
| s.d. of the 63 selection z-scores | 1.02 | 1.03 | 1 |
| share of \|z\| > 2 | 5 % | 6 % | 5 % |
| largest \|z\| | 2.89 | 2.93 | ~3 for 63 tests |
| N_e per generation (from Var of offspring) | 450–760 | 320–530 | |

1. **No selection** — the z-scores are distributed exactly like N(0, 1). ✓
2. **Means drift at random**: over ~8 generations the 14 gene means moved by 0.13 on average
   (r.m.s.), vs sqrt(8 · V / N_e) ≈ 0.12 predicted. Directions differ between seeds (ambition
   +0.19 in seed 42, −0.27 in seed 7): drift, not selection. ✓
3. **Variances stay near 1** (0.7–1.3 after 300 years; they drift too). ✓ A first-generation dip
   seen in the decade plot was checked: 98.2 % of children's genes are exact copies of a parent
   (= 1 − μ), mates are uncorrelated (|r| < 0.06), and children's variance equals that of the
   parents who reproduced — it is sampling noise in small decade bins, not a bug.
4. W and C behave like the others. ✓

Side observation: seed 7's population shrank (1000 → 984 over 300 years, w̄ ≈ 1.85 in late
generations) while seed 42 grew (→ 1757). At p_b = 0.10 the world sits right at replacement,
so size wanders. Step 2 (Malthusian limit) will make size self-regulating.

**Conclusion:** the genetic machinery is clean and the measuring tool works. This is the
baseline: any future claim that "a behaviour was selected" must show |z| well above 3,
repeatedly, across seeds.

