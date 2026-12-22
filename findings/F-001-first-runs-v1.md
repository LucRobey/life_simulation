# F-001 — First runs of v1: scarcity, effort, Engel, mobility

**Date:** 2026-11-30 · **Model:** v1 (MODEL.md Part A) · **Runs:** `runs/phi1.6`, `runs/phi2.0`,
`runs/phi2.5` — 1000 equal founders, 150 years, seed 42, burn-in 30 years. One seed only:
**these are first impressions, not results.** Repeat with 30+ seeds before believing any number.

Reproduce:
```powershell
$env:PYTHONPATH="src"; python -m lifesim run --years 150 --n0 1000 --seed 42 --set economy.Phi=2.0 --out runs/phi2.0
```
```powershell
python analysis/compare.py runs/phi1.6 runs/phi2.0 runs/phi2.5 --burn 30
```

## The experiment: Φ (how many days of food a day of work buys)

| outcome (years 30–150) | Φ = 1.6 (scarce) | Φ = 2.0 | Φ = 2.5 (plenty) |
|---|---|---|---|
| final population | 1628 | 1730 | 1831 |
| mean happiness H | 0.655 | 0.738 | 0.762 |
| mean hunger | 0.140 | 0.011 | 0.003 |
| mean effort (18–64) | 0.709 | 0.671 | 0.643 |
| median shadow price of money λ | 0.114 | 0.079 | 0.057 |
| Gini of money per person | 0.66 | 0.51 | 0.37 |
| Gini of money + possessions | 0.43 | 0.34 | 0.28 |
| food share of spending | 0.61 | 0.51 | 0.43 |
| parent–child wealth rank correlation | 0.03 | 0.02 | 0.05 |
| \|λ₂\| of the 5×5 mobility matrix | 0.06 | 0.05 | 0.04 |

![compare](img/F-001-compare-phi.png)

## 1. The poor work harder — confirmed (predicted from the math)
*Note of 2026-12-22: this holds for the v1 model. In v1.8 the richer work more between people, while need still
makes each person work more: see the AN.1 card of the hypothesis board and F-010.*

**Prediction (MODEL.md A6, written before running):** effort's money term is λ · ∂w/∂e, so a
higher shadow price λ (poorer household) should mean more effort.
**Observed:** within a run, effort rises from ≈ 0.58 to ≈ 0.84 as λ rises; the poorest wealth
quintile works hardest. Across runs, the scarcer society works harder (0.71 vs 0.64).
Not monotone at the very top: the richest households (λ < 0.05) work a bit more than the
middle — probably young, high-skill workers for whom the skill-investment term dominates
(to check: effort by age × λ).

![effort](img/F-001-effort-lambda.png)

## 2. Engel's law — emerges (predicted)
Food share of spending falls with income within a run and across Φ (0.61 → 0.43), without any
rule saying so: it comes from food saturating (hunger can't go below 0) while comfort doesn't.

![engel](img/F-001-engel.png)

## 3. Money and happiness — rising, no plateau yet
H rises steadily with log money per person over the whole range observed. Because savings are
small in v1 (a 30-day security horizon, D-006), nobody is rich enough in *money* to reach a
plateau. Possessions K are where the surplus goes; the next check is H vs money + K.

![money-happiness](img/F-001-money-happiness.png)

## 4. Surprise: almost perfect mobility — no dynasties
Parent–child rank correlation ≈ 0.03 and |λ₂| ≈ 0.05: knowing your parents' wealth quintile
tells you almost nothing about yours ("origin stops mattering" in < 1 generation; real
societies are around 0.3–0.5 correlation).
**Why (the math):** in v1 nothing carries advantage across generations except
(a) traits, only half inherited (ρ_T = 0.5) and only affecting wages through skill, which
converges to S* whatever the start; (b) inheritance, which arrives when children are ~45–55
and is small because people save only ~30 days of security. Children leave home with zero
money. So wealth here is mostly "current wage × family size", reset every generation.
**What it suggests:** persistence needs a channel from parents to children *early in life* —
education paid by parents (the next module), gifts when leaving home, or planned saving with
a bequest motive (Bellman). This is a clean baseline to measure each channel against.

![mobility](img/F-001-mobility.png)

## 5. Demographic echo waves drive effort and happiness (not a balancing bug)
The founders are all 18–40, so births come in a boom that echoes once per generation.
**Prediction (Leslie matrix, `analysis/leslie.py`):** from the run's own age-specific fertility
and the Gompertz survival, the second eigenvalue λ₂ = |λ₂|e^{iθ} gives waves of period
2π/θ = **32.4 years** that halve every **25 years** (|λ₂|/λ₁ = 0.973 per year); growth
λ₁ = 1.0022 (+0.22 %/yr, TFR 2.17, mean age at birth 30.0). **Observed:** the detrended births
series has its autocorrelation peak at **33 years**. (An earlier version of this note said
"~45 years" by eye — wrong.)
Effort and happiness follow the waves: when many households have young children, λ rises (more
mouths, same wages), people work harder and are less happy. Scarce societies feel them more.
Starting from the stable age distribution (Leslie eigenvector) would remove the waves.

## Caveats
- One seed. Population still grows slowly (≈ 0.35 %/yr); p_b = 0.10 is close to but above
  replacement.
- Mean λ in the daily log is dominated by a few broke households (λ in the thousands); use the
  median.
- v1 placeholders (random pairing, outside pension) shape these results (D-007).
