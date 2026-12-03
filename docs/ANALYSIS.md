# Life Sim — analysis plan

Running the world is half the fun; the other half is studying what happened.
The simulation logs events and snapshots; all analysis runs afterwards (notebooks).
How a run is turned into evidence (run card, life table, hypothesis registry, baseline,
report layout): see `REPORTING.md`.

## What to log
- **Events:** birth, death, pairing, break-up, school start/finish/fail, job start/loss,
  promotion, sector switch, inheritance (amount, heirs), illness, windfall, burnout.
- **Yearly snapshots per person:** age, money, K, E, q, S, job, ℓ, H̃, traits, partner, parents.
- **Daily aggregates:** prices, sector shares, mean/median money, Gini, mean H, population.

## Core metrics
| Metric | Math | Question |
|---|---|---|
| Gini coefficient | standard | How unequal is wealth / income? |
| Wealth distribution tail | fit Pareto exponent | Does a Pareto law emerge? |
| **Mobility matrix** | P[i][j] = P(child in wealth quintile j \| parents in i) — a Markov chain | Do rich families stay rich? |
| Stationary distribution | left eigenvector of P for eigenvalue 1 | Long-run class structure |
| **λ₂ of P** | second-largest eigenvalue modulus | Generations until origin stops mattering ≈ −1 / ln λ₂ |
| Intergenerational elasticity | slope of log(child income) on log(parent income) | Classic mobility measure |
| Engel curve | food share of spending vs. income | Does Engel's law emerge? |
| Money–happiness curve | H̃ vs. wealth (and log wealth) | Does it flatten? |
| Returns to education | regress log wage on years of school (Mincer) | ~8–10% per year like real data? |
| Wasted talent | share of high-I children from poor families who never studied | Cost of credit constraints |
| Assortative mating | correlation of partners' wealth / education | Do rich marry rich? |
| Happiness by trait | H̃ by region of trait space | Which personalities are happiest? Richest? |
| Effort vs. happiness | H̃ vs. mean effort, by G and D | Does work make people happy? |
| **Selection on genes** | Price equation Δz̄ = Cov(w,z)/w̄ + E(wΔz)/w̄, w = children reaching 18; z-score vs drift s.d. sqrt(V/N_e) (`analysis/evolution.py`) | Which characters spread? |

**Terms (mobility):** the symbols of the rule, one sentence each (the app's teacher says these).
- `P_qr` — the probability that a child ends in wealth fifth r when the parents were in fifth q.
- `λ₂` — the second-largest eigenvalue modulus of P: how much of the origin survives one generation.
- `−1 / ln λ₂` — the number of generations until origin stops mattering.

**Mobility per era** (`analysis/mobility.py`, written to `digest/mobility.json`). A pair is a child
and the parents' household: the parents' wealth rank is the within-year percentile rank of
money per member in the year the child is `child_age` = 10; the child's rank is the mean of its
within-year ranks over ages 35–45 (`load.mobility_pairs`). Pairs are grouped into **eras of
`era_years` = 100 years of the children's birth year**. In each era, ranks are cut into fifths
within the era's pairs, and
  P_qr = n_qr / Σ_r n_qr   (a row with no pair is spread evenly, 0.2),
so every row sums to 1. λ₂ = the second-largest eigenvalue modulus of P; the memory is
−1 / ln λ₂ generations (infinite when λ₂ ≥ 1, zero when λ₂ = 0); the **rank slope** is the OLS
slope of the child's rank on the parents' rank (0 = no memory, 1 = rank fully inherited).
An era with fewer than `min_pairs` = 200 pairs is reported as "too few families" without
numbers (25 random pairs per row are not enough to tell λ₂ = 0.3 from 0.5). The whole run is
also given as one era.

## Experiments (one knob at a time)
| Knob | Values to compare | Watch |
|---|---|---|
| Meritocracy κ_S/κ_E and μ | diploma-driven ↔ skill-driven | λ₂, catch-up rate of poor talented kids |
| Skill compounding α | 0, 0.5, 1 | Matthew effect, λ₂ |
| Tuition / public school free | costly ↔ free | wasted talent, λ₂, Gini |
| Inheritance tax τ | 0, 0.3, 0.7 | Gini, λ₂, happiness |
| Luck strength (σ_A, p_wind, p_ill) | low ↔ high | Gini with identical agents |
| Information radius R_info | small ↔ large | education mistakes, cobweb cycles |
| Comparison θ₀ | 0 ↔ 1 | money–happiness curve, rich unhappiness |
| Trait heritability ρ_T | 0 ↔ 0.9 | dynasties: genes vs. money |
| Food abundance A_food | scarce ↔ plenty | scarcity trap, love rates, birth rates |

Run each setting with **many seeds** (e.g., 30–100) and report distributions, not single runs.

## Hypotheses to test (predict first, then check)
1. **The poor work harder** because v_m is higher for them (§7.2).
2. **Head starts fade:** a coasting rich child is overtaken by a hard-working poor one within a
   few years when α = 0; with α > 0 the head start persists.
3. **Scarcity trap:** hungry teenagers choose work over school even when school pays more.
4. **Poverty trap:** with expensive school and no loans, wealth splits into two stable groups
   (two fixed points of dynasty wealth, cf. Galor–Zeira).
5. **Engel's law** and a **concave (≈ log) money–happiness curve** emerge without being coded.
6. **Rich but unhappy:** high ambition (fast aspiration) + high comparison + burnout → rich
   people with low H̃; "simple, warm" people with modest means among the happiest.
7. **Loneliness trap:** unhappy people pair less, which keeps them unhappy (bimodal H̃ for singles).
8. **Cobweb cycles** in sector choice when people react to current wages with a lag.
9. **Couples survive shocks better** thanks to food/money pooling.

## Deeper math tools (later)
- Mean-field ODEs vs. simulation as N grows (fluctuations ~ 1/√N).
- Estimated Jacobian of macro variables: influence graph, eigenvalues (stability, cycles),
  eigenvectors (collapse modes).
- Sensitivity analysis (Sobol indices): which of the ~60 parameters actually matter?
- Bifurcation scans: vary one knob continuously and find tipping points.
- Inverse problems: find parameters that reproduce a target history.
- Evolution of preferences: inherited need weights under selection.
