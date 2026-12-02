# F-007 — A stable founding population: no baby boom, no echo

**Date:** 2026-12-02 · **Model:** v1.7 (MODEL.md A1, D-014) · **Runs:** `runs/fstable_s{42,7}` (stable
founders) vs `runs/fyoung_s{42,7}` (v1 founders: single adults 18–40) — 1000 founders, 300 years.

## Predictions (written before the runs)
1. Births per year are flat from year 1: the coefficient of variation of the birth rate over years
   1–60 is clearly lower with stable founders, and the echo at 25–40 years (detrended
   autocorrelation) disappears.
2. Pair formation is steady: no burst of couples in the first years.
3. No founding famine (starvation in years 0–9 comparable to the background).
4. Long-run results do not change (checked later on 600-year runs).

## Result — the boom and the echo are gone (predictions 1–3 ✓; 4 not yet tested)
Reproduce: `python analysis/founders_check.py --stable runs/fstable_s42 runs/fstable_s7 --young runs/fyoung_s42 runs/fyoung_s7`

![founders](img/F-007-founders.png)

| | young s42 | young s7 | stable s42 | stable s7 |
|---|---|---|---|---|
| births per 1000, years 1–60 (mean) | 17.6 | 17.2 | 18.1 | 17.0 |
| coefficient of variation of the birth rate, years 1–60 | 1.09 | 1.14 | **0.26** | **0.29** |
| largest echo autocorrelation (lags 25–40 y) | 0.17 | 0.19 | **0.05** | **0.12** |
| couples formed per year, years 0–9 (founding couples excluded) | 50.5 | 50.7 | 26.4 | 24.1 |
| couples formed in year 0 | 370 | 379 | 115 | 95 |
| starvation deaths, years 0–9 | 101 | 91 | 34 | 19 |

1. **Flat births ✓** — the founding boom (120 births per 1000 in year 1 with young founders) is
   replaced by a small bump (≈ 30–37 per 1000 in years 0–2) and the variability of the birth rate is
   four times lower. The 32-year echo is gone (autocorrelation at the level of noise).
2. **Steady pairing ✓** — about 100 couples form in year 0 (the 25 % of founders who start single
   meet on the market), then ~25 per year, instead of 370 in the first year.
3. **No founding famine ✓** — 19–34 starvation deaths in the first decade instead of 91–101.
4. Long-run results (F-004–F-006) — not yet re-checked: it needs 600-year runs.

The small bump in the first two years comes from founding couples without children (and the
singles who pair at once) deciding to have their first child; it fades within ~3 years.

### What it took (the model was improved on the way)
Building viable founding families exposed a flaw in the model itself: the fatigue cost was capped
at 0.99, so for a household that could not carry its care load any overload cost the same, and the
"optimal" split dumped all the care on one partner, who collapsed. The cost is now continued beyond
0.99 by its tangent (MODEL.md A12). The founders also needed the skill and possessions adults
normally have (equal for everyone) — otherwise parents of large families starved in the first weeks.

