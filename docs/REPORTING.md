# Life Sim — how a run is represented, judged and reported

Status: **proposal** (D-008). `ANALYSIS.md` lists *what* we measure; this file says *how a run
is turned into evidence*: what goes in, what comes out, and how the report reads it like a
research paper (prediction → measurement → verdict), not like a dashboard.

Since D-015 the place where runs are listed, opened, launched and deleted is the app planned in
`APP.md`. It builds the first version of the run card (`summary.json`, L1) and of the catalog (L4,
recomputed in memory instead of `catalog.parquet`); the rest of this file is still to do.

---

## 1. What a run is, mathematically

A run is one draw of a random function:

  **Y = F(θ, ω, x₀, v)**

| symbol | what it is | where it lives |
|---|---|---|
| θ | the ~45 parameters | `config.yaml` |
| ω | the seed (all the luck) | `meta.json` |
| x₀ | the initial world (N₀ equal founders, ages U[18,40], money m₀) | `config.yaml` (`sim`, `economy.m0`) |
| v | the model version: code commit + systems turned on | `meta.json` (commit: **to add**) |
| Y | the full history (every person, every day) | never stored whole; three projections: events, yearly panel, daily aggregates |

Two consequences drive everything below.
1. **One run is a sample, not a result.** A number from one seed has an unknown error bar. The
   real object of study is the distribution P(O | θ) of an observable O, and above all its mean
   as a function of the inputs: the **response function** θ ↦ E[O | θ].
2. **There are two levels of "inputs → outputs"**, and the report must show both:

| level | inputs | outputs | like… |
|---|---|---|---|
| **World** (between runs) | θ: scarcity Φ, inheritance tax τ, heritability ρ_T… | society observables: Gini, mobility, mean H… | comparing countries / policies |
| **Life** (inside a run) | what a person did not choose: traits T (7), origin (parents' wealth rank, siblings), birth cohort, luck | life outcomes: lifetime H, lifetime income, wealth rank at 40, age at death, children | a cohort survey (panel data) |

Choices (effort, spending) are neither inputs nor outputs: they are **mediators**, the
channel through which inputs become outcomes. The report should say how much of an effect
passes through them.

---

## 2. Representation layers

```
L0  raw logs            events / daily / yearly .parquet          (exists)
L1  run card            summary.json : the observables + CIs     (new)
L2  life table          lives.parquet : one row per finished life (new)
L3  verdicts            tests.json : one row per hypothesis test  (new)
L4  run catalog         runs/catalog.parquet : one row per run = θ, ω, v + observables  (new)
L5  experiments         a filter on the catalog (one knob × many seeds)
```

The **catalog is the master dataset of the project**: every run ever made, inputs and outputs
side by side. "How do outputs depend on inputs" becomes a query on one table. An experiment
is just a slice of it.

### L1 — the run card (the fixed list of observables)
Computed on the **stationary window** (after burn-in), each with a 95% interval from a
**block bootstrap over years** (blocks of ~30 years, because births come in echo waves of
~32 years — F-001; plain bootstrap would make the intervals too narrow).

| group | observable | definition |
|---|---|---|
| Demography | growth r | slope of ln(pop) per year |
| | e₀ | life expectancy at birth (from the deaths) |
| | TFR | births per woman over 20–42 |
| | echo period, damping | from the births autocorrelation |
| Economy | hunger share | share of person-days with h > 0.5 |
| | median λ | median shadow price of money (not the mean: F-001) |
| | food share | food / (food + comfort) spending |
| | mean effort (18–64) | |
| Inequality | Gini (money/person), Gini (money + K) | |
| | top-10% share | |
| | Pareto tail α | Hill estimator on the top 10% |
| Mobility | rank correlation parent–child | ranks at 35–45 |
| | \|λ₂\| of the 5×5 matrix, half-life −ln2/ln\|λ₂\| | in generations |
| Wellbeing | mean H, sd H, share H < 0.5 | |
| | slope of H on ln(wealth) | money→happiness |
| Health of the run | stationary? | slope of each observable over the window ≈ 0 |
| | invariant errors | must be 0 |

### L2 — the life table
One row per person who died (or reached 65) after the burn-in:
- **inputs:** 7 traits, founder flag, birth year, parents' wealth rank when the person was 10,
  number of siblings, parents' traits, age at parents' death;
- **mediators:** lifetime mean effort, skill at 40, age at pairing (or never), partner's traits;
- **outcomes:** lifetime mean H, lifetime income, wealth rank at 40, age at death, cause, number of
  children, inheritance received (amount, age).

This is the table a sociologist dreams of: complete, exact, with no missing data.

---

## 3. Hypotheses first: the registry

File: `findings/hypotheses.yaml` (machine-readable). Each entry is written **before** looking at
the run that tests it, and its prediction is never edited afterwards (a new version gets a new
id suffix, like decisions).

```yaml
- id: H-001
  claim: The poor work harder.
  mechanism: "MODEL A6: effort's money term is λ·∂w/∂e; poorer ⇒ higher λ ⇒ more effort"
  kind: sign            # verification | sign | shape | value | open
  test: effort_vs_lambda   # function in analysis/tests.py
  predicts: "slope of e on ln λ > 0 (workers 18–64, within run)"
  pass_if: "95% CI of slope entirely > 0"
  written: 2026-11-30
```

Four kinds, judged differently:

| kind | example | prediction | failure means |
|---|---|---|---|
| **verification** | survival follows Gompertz; skill → S\*; ledger; Leslie period | exact curve from the equations | a **bug** |
| **sign / shape** | poor work harder; Engel; concave money→H | sign of a slope, sign of a curvature | the intuition was wrong → interesting |
| **value** | echo period = 32.4 y (Leslie) | a number with a tolerance | the approximation is wrong → why? |
| **open** | how mobile is v1? | none; measure only | — |

**Verdicts:** ✓ confirmed · ✗ rejected · ? inconclusive (the interval contains the threshold) ·
— not testable (needed module not built). Every verdict comes with the measured value and its
interval, so "?" tells us how many more seeds are needed.

**Prediction drawn on the data.** Whenever the math gives a curve, the panel overlays it on the
observation, and the gap is the finding:
- survival: Gompertz S(x) vs Kaplan–Meier from the deaths;
- skill: S\*(e, I) = L e / (L e + δ_S(1−e)) vs observed skill at 40, by effort;
- effort: the model's own decision rule E[e | λ, S, age, D, G] evaluated on the population vs
  observed effort by λ — a gap means composition (who is poor) matters, not the rule;
- births: the Leslie autocorrelation vs the observed one.

The gap between a **mean-field prediction** and the agent result is our working definition of
**emergence** (CONTEXT: "where it doesn't follow, that is worth studying").

---

## 4. Judging a run: the reference distribution

"Surprising" needs a reference. We keep a **baseline**: the default config run with ~20 seeds
(`runs/_baseline/seed-*`). For any observable, the baseline gives a mean μ₀ and a seed
spread σ₀. A new run is then read in **seed units**:

  **z = (O − μ₀) / σ₀**

|z| < 2 is noise, |z| > 3 is a real change. Every comparison in the report (run vs baseline,
knob value vs knob value) is stated this way, so we never mistake luck for an effect.

Two engine changes make this sharper (proposed, not built):
- **Common random numbers:** give each system its own RNG stream
  (`np.random.SeedSequence(seed).spawn(k)`). Today one stream feeds everything, so changing Φ
  also changes who meets whom. With separate streams, two runs with the same seed and a
  different knob differ *only* through the knob: comparisons need far fewer seeds.
- **Twin worlds:** save the full state at year t and restart it with a different seed for the
  future. The spread between twins is **pure luck**; what they share is **structure**. Real
  social science can never do this.

---

## 5. Inside a run: what shapes a life

From the life table (L2):
1. **Nature / origin / luck decomposition.** For each life outcome, regress it on groups of
   inputs — nature (traits), origin (parents' rank, siblings), cohort — and split the R² among
   the groups with the **Shapley value** (average gain in R² when the group is added, over all
   orders; order-independent). The rest, 1 − R², is luck + noise. One stacked bar per
   outcome answers "what decides a life in this world?". Compare across worlds: does τ shift
   the bar from origin to nature?
2. **Mediation (path analysis).** On the influence graph of `CONTEXT.md`, put the measured
   standardized coefficient on each edge (e.g. D → effort → skill → wage → H). The direct and
   indirect effects of a trait then read off the graph. This is the drawn version of
   "everything affects everything".
3. **Trait maps.** Outcome as a heat map on a plane of two traits (e.g. ambition × engagement
   for H; intelligence × discipline for income). Research question 5 ("happiest = richest?")
   is two maps side by side.
4. **Catch-up curves** (research question 4): wealth rank by age for children born in the
   bottom quintile with high I and D, against those born in the top quintile with low D.

---

## 6. Between runs: outputs according to inputs

1. **One-knob sweep** (the experiments of `ANALYSIS.md`): k values × s seeds. For each
   observable, the response curve E[O | θ] with the seed band, the elasticity
   ∂ln O / ∂ln θ at the default, and the model's prediction overlaid when one exists.
   Verdict matrix: hypotheses (rows) × knob values (columns) → ✓ ✗ ? — does "the poor work
   harder" hold at every Φ?
2. **Sensitivity screen (Morris method).** Move one parameter at a time along r random paths
   through parameter space: (k+1)·r runs (k ≈ 30 parameters, r = 10 → ~310 short runs). For
   each (parameter, observable) pair: mean |effect| μ\* (does it matter?) and spread σ (does it
   interact or act non-linearly?). Shown as a **heat map parameters × observables**: the map of
   which inputs drive which outputs. Later, Sobol indices for the few that matter.
3. **Bifurcation scans:** a fine sweep of one knob to find tipping points (e.g. the Φ where
   hunger appears; the τ where mobility jumps).

Cost: one 150-year run at N₀ = 1000 takes ~6 min. Screens use short, smaller runs (N₀ = 300,
80 years) after checking which observables survive the downscaling (fluctuations ~ 1/√N).

---

## 7. The report

### One run
0. **Identity card:** model version and commit, seed, N₀, years, runtime, invariants, and
   **only the parameters that differ from the default** (the inputs that matter for reading
   this run), plus "stationary after year X".
1. **Abstract** (generated, ~5 lines): hypotheses ✓/✗/?, the three observables furthest from
   the baseline in seed units, and the flagged surprises.
2. **Verification:** pass/fail table, one small plot each (prediction vs observed).
3. **Hypothesis scorecard:** id, claim, prediction, measured value [CI], verdict, change since
   the last run; then one panel per hypothesis with the prediction drawn on the data.
4. **Portrait of the society:** the run card as a dumbbell chart against the baseline
   (in z units), and the time series with their steady-state band.
5. **What shapes a life:** the Shapley bars, the annotated influence graph, trait maps,
   catch-up curves.
6. **Surprises:** generated flags: |z| > 3, rejected hypotheses, non-stationary observables,
   extreme lives (richest dynasty, the happiest poor, the unhappiest rich).
7. **Lives:** the stories and family trees (exists).
Appendix: full config, data dictionary.

### One experiment
Identity card of the knob and seeds; response curves; verdict matrix; Shapley bars per knob
value; a written conclusion that feeds a `findings/F-NNN` file (prediction → result → why → next).

---

## 8. Build order (each step useful on its own)

1. `meta.json` gets the commit hash; `analysis/summary.py` writes `summary.json`;
   `runs/catalog.parquet` is rebuilt from all `summary.json`; the report shows the config diff.
2. `findings/hypotheses.yaml` with the tests F-001 already did (H-001 poor work harder,
   H-005 Engel, money→H, Gompertz, S\*, Leslie period) + `analysis/tests.py` + the scorecard.
3. Baseline: default × 20 seeds (≈ 2 h sequential, less in parallel) → z-scores, surprises.
4. `lives.parquet` + Shapley decomposition + trait maps.
5. Sweep runner (`python -m lifesim sweep --set economy.Phi=1.6,2.0,2.5 --seeds 20`) +
   experiment report.
6. Morris screen.
7. Engine: one RNG stream per system; state save/restart → twin worlds.
