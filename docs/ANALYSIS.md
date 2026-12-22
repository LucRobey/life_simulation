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
slope of the child's rank on the parents' rank (0 = no memory, 1 = rank fully inherited), with its
OLS standard error se² = s² / Σ(x − x̄)², s² = RSS / (n − 2) (used by the test of MODEL.md C5.6, C5.4 b).
An era with fewer than `min_pairs` = 200 pairs is reported as "too few families" without
numbers (25 random pairs per row are not enough to tell λ₂ = 0.3 from 0.5). The whole run is
also given as one era.

**Lenses: three islands per measure** (`analysis/lenses.py`, written to `digest/lenses.parquet`;
The years, app panel B10; owner's idea, 2026-12-03). A lens ℓ cuts the people alive in year t
into three classes by one value v_ℓ(i, t), with two lines c₁ < c₂ that are fixed for the whole
run (so a class growing means the value moved, not the ruler):
  κ_ℓ(i, t) = 0 if v < c₁,   2 if v ≥ c₂,   1 otherwise
(the hunger lens closes its first class, 0 if v ≤ c₁ = 0: "no hunger at all").
A lens may count only an age band B_ℓ (adults, working age); a person outside it is not in the lens.

| Lens | v (person i, year t) | Lines c₁, c₂ | Who |
|---|---|---|---|
| money | (money_pc + K_pc) / that year's median: wealth per member against the median | ½, 2 (`lenses.money`) | everyone |
| happiness | H of the year | 0.6, 0.75 (`lenses.happiness`) | everyone |
| hunger | mean hunger of the year | "> 0", 0.1 (`lenses.hunger`: class 0 = no hunger at all) | everyone |
| genes (7) | the trait T = σ(g) | the founders' thirds: q⅓ and q⅔ of T among the people alive in the first year | everyone |
| education | edu (0 none, 1 basic, 2 advanced) | 1, 2 | adults (`summary.adult_age`) |
| age | age | `summary.adult_age`, `summary.retire_age` | everyone |
| family | living children | 1, 3 (`lenses.family`) | adults |
| wage | wage of the year | the founders' thirds among the working-age people of the first year | working age |

Why fixed lines: half the median is the usual line of relative poverty (OECD), twice the median
its mirror; the founders' thirds start every gene and wage lens at one third each, so any drift
away from thirds is the run's doing.

**What is counted, year by year.** n_k(t) = people in class k. For the people in the lens in both
t − 1 and t, the moves M_kl(t) = #{i : κ(i, t−1) = k, κ(i, t) = l} (k ≠ l crossed a bridge);
arrivals a_k(t) (born, or entered the age band, in class k) and departures d_k(t) (died, or left
the band, from class k). Two identities hold every year and are checked:
  n_l(t) = Σ_k M_kl(t) + a_l(t),   n_k(t − 1) = Σ_l M_kl(t) + d_k(t).
Dividing a row by its sum gives the one-year transition matrix P_kl(t) = M_kl / Σ_l M_kl, a Markov
chain on the three classes: the expected stay in class k is 1 / (1 − P_kk) years (shown in the
islet's sheet, averaged over a window of years).

**Homes in a lens.** The island shows real households: those whose id is a multiple of
`lenses.sample_every` (10), followed for their whole life (D-018: a sample written in the caption).
A household lens places a home by its household's value: money by its wealth per member;
happiness by its members' mean H; hunger by its hungriest member. The counts n, M, a, d are
always over people (each person by their own value), so an islet's size is the share of the
whole population, not of the sample. Gene, education, age, family and wage lenses place people,
not homes (they are facts about one person). The sample is written beside the counts
(`digest/lenses_members.parquet`, `lenses_homes.parquet`, `lenses_people.parquet`; columns in
`analysis/lenses.py`).

**The people: ancestry, roots and gene threads** (`analysis/ancestry.py`; The people, app
panels Z1, Z6, Z8; M8). Parents are known for everyone born in the run; the founders are the
ids below `n0`. In the stable start (D-014) about a quarter of the founders are children of other
founders, born before year 0: their parents are recorded, but every rule below stops at a founder
(a founder has no parents in the story). Measured in fstable_s42 on the 1,538 people alive in
year 299 (median, and 5 % to 95 %): a person has about 1,000 distinct ancestors (480 to 1,610) and
descends from about 360 of the 1,000 founders (210 to 430), the largest founder carrying only
about 1.3 % of their genes (0.9 % to 3.1 %). A family is not a small tree: the
ancestry is too wide to draw person by person, and too evenly spread for founders to explain it.

- **Pedigree slots.** The ancestors of person i are placed in slots: slot (g, s) is the
  ancestor reached by the path s ∈ {mother, father}^g, g generations up (g = 1 parents, 2
  grandparents, 3 great-grandparents: 2 + 4 + 8 = 14 slots for `people.roots_thick` = 3). The
  same person can fill several slots when the line folds back on itself (two grandparents who
  were cousins): they are drawn once, with one root to each slot (shared ancestors merge).
- **Bundles.** Each slot of generation `roots_thick` + 1 (≤ 16 great-great-grandparents b)
  starts a bundle: B_b = {b} ∪ every ancestor of b. Its size is n_b = |B_b| and its thickness
  is ∝ √n_b, like the islets (area ∝ head count). Bundles of a folded line overlap, so the n_b
  can add up to more than the person's ancestors; the sheet says both numbers. Clicking a
  bundle makes b the person in focus: the roots regrow around b, so any branch can be walked
  down to the founders.
- **Founder shares** (said in the sheet, not drawn). The expected share of i's genes copied
  from founder f, a_f(i), obeys the rule of inheritance (MODEL.md A2: each gene comes from
  the mother or the father with probability ½):
    a_f(f′) = 1 if f′ = f, 0 otherwise, for a founder f′;   a_f(i) = ½ a_f(mother) + ½ a_f(father).
  By induction Σ_f a_f(i) = 1 for everyone. The sheet says "descends from n of 1,000
  founders" (n = #{f : a_f(i) > 0}) and lists the five largest a_f with the founder's name.
- **Depth is birth year.** A face or a bundle hangs at the birth year of its person (a bundle
  at its b), with a line in the soil every `people.soil_years` = 50 years; the vertical axis
  is data, not generations.
- **A gene's thread (Z6).** For gene k the engine copies one parent's value exactly, then
  mutates it with probability μ. So the source of i's copy is read from the values:
    src_k(i) = mother if g_k(i) = g_k(mother); father if g_k(i) = g_k(father);
    otherwise a mutation (a knot), and the source is the parent with the nearer value.
  If both parents carry the same value (0.8 % of genes in fstable_s42), it is the same copy
  and the mother is taken. Following src_k from i gives one path that ends at a founder (or at
  an ancestor never observed in a yearly snapshot, said as such). Measured: 48 % of copies
  match the mother exactly, 51 % the father, 2 % neither (μ = 0.02). Equality is exact
  because `genetics.inherit` copies the float. A test checks it on a run.
- **Two fates (Z8,** `analysis/fates.py`**).** Two people with the same start and different ends. Start = birth year,
  the parents' wealth rank at age `mobility.child_age` (10), and the seven traits T = σ(g).
  Two people are alike when |Δ birth| ≤ 10 years, |Δ rank| ≤ `people.fates.rank`
  (0.05) and the Euclidean distance between their traits is ≤ `people.fates.traits` (0.15).
  End = mean wealth rank over `mobility.adult_ages` (35–45). The pair shown first is the
  alike pair with the largest |Δ end| (ties by id); fstable_s42 has 49 alike pairs, the widest
  0.6 of rank apart. The owner can also pick any two people.
  Both lives are aligned by age.
  Siblings count as alike (owner, 2026-12-04): most alike pairs are siblings born close
  together (the widest, Dean and Vera Becker, have the same parents), and that is the point:
  the same start, and luck alone splits them.

**The years and the findings, rest (M10)** (app panels B3, B4, B5, B8, P2, P4, P7, P8; digest
v6). Measured on the four 300-year reference runs. Each block says what it computes, what each
term means and why that shape.

**B3: distributions moving (`digest/yearly_hist.parquet`).**
For each logged column c of `yearly.parquet` and each group G (everyone, women, men):
- **Edges, one set per column for the whole run**, so that strips of different years can be
  compared: lo = the run's q(0.005) of c, hi = q(0.995) (`digest.hist_range`), both taken
  over the values that are not exactly 0 (zero has its own cell, below). If c is positive,
  hi / lo > `digest.hist_log_ratio` (20) **and its median would fall in the first of B equal
  bins** (q50 < lo + (hi − lo)/B), the B = `digest.hist_bins` (24) bins are equal in ln c
  (money, λ, hunger: money_pc runs from 0 to 36 at its 99th percentile around a median of 0.8);
  otherwise equal in c. Why the median test (m10-data, 2026-12-04): hi / lo alone also sent age
  (lo 0.3, hi 88), effort, care and ambition to a log axis, where the pyramid and the shares
  would be bent; the reason for a log axis is that equal bins would crush half the people into
  the first bin, and that is what the test says. On fstable_s42 it picks money_pc, money_hh,
  λ and hunger; possessions (median at 23 % of the range) stay linear. A column with at most
  B distinct integer values (sex, edu, school, n_children, n_hh) gets one bin per value.
- **Counts:** n_{t,b} = number of people of G alive in year t with c in bin b; plus
  `zero` (c exactly 0), `below` (< lo, not zero) and `above` (> hi). Zero is kept apart because
  it is a different state, not a small value: 41 % of person-years have wage 0 and effort 0
  (children, retired), 98 % have hunger 0, 41 % have no child.
- **What the strip shows:** row t is the share n_{t,b} / N_t (N_t = people of G with c finite),
  so a strip does not grow with the population; the shape moving is the point.
- Why fixed edges and not each year's own quantiles: with yearly quantiles every strip would
  look flat (each bin holds 1/24 by construction) and nothing would move.

Measured: 43 columns × 3 groups × 300 years; computing all counts takes about 1.8 s per group
on fstable_s42 (393,671 person-years); the file is about 0.4 MB per group (≈ 1.1 MB).

**B4: splits by class, age and sex (`yearly_quantiles.parquet` gains groups).**
The digest already writes, for each year and column, n, mean, q10, q50, q90 for `all` and
`wealth_1…wealth_5`. New groups:
- `age_1…age_4`: age in [0, 18), [18, 40), [40, 65), [65, ∞) (`digest.age_groups` = [18, 40, 65];
  18 and 65 are `summary.adult_age` and `retire_age`);
- `sex_0` (women), `sex_1` (men).
Cost measured: +2.3 s for the age groups; rows grow from 77,400 to about 155,000 and the file
from 1.9 MB to about 3.7 MB per run. Generation is not a per-year group: in a given year it is almost age (correlation −0.90 in year
250 of fstable_s42), so it is its own board (owner, 2026-12-04), see "By generation" below.

**B5: two additions to the mobility per era (`mobility.json`).**
The matrix, λ₂, −1/ln λ₂ and the rank slope stay as in ANALYSIS.md. Added per era (and for the
whole run), because the report shows them and the app does not:
- **Intergenerational elasticity (IGE):** the OLS slope β of ln m_child on ln m_parent over
  the pairs with both > 0 (m_parent = money per member of the parents' household when the
  child is `child_age`; m_child = the child's mean money per member over `adult_ages`), with
  its OLS se. β = 0: the child's money forgets the parents'; β = 1: it copies it in
  proportion. It is the classic measure (ANALYSIS.md core metrics), kept beside the rank slope
  because it weighs the tails, which ranks do not.
- **The rank–rank curve:** the pairs cut into `mobility.rank_bins` (10) equal-count bins of the
  parents' rank; per bin the mean child rank and its se. The rank slope is the straight line
  through this curve; the curve shows whether the memory sits at the top or the bottom.
- The full list of eigenvalues of P (the report prints them; one line in the board's note).

**B8: seeds of one world, and two worlds compared.**
A world W has seeds s = 1…n_W. For a board (a series of one value per year y_s(t)):
- the world's line is m_W(t) = (1/n_W) Σ_s y_s(t) (for a median series, the mean of the
  seeds' medians);
- each seed is drawn as a faint line;
- the **seed band** m_W(t) ± sd_W(t) is drawn only when n_W ≥ `compare.min_seeds` (3).
**One number for "do these two worlds differ?"** Per seed, its mean over the years after the
burn-in, ȳ_s (one value per seed, so seeds are independent). Then
  d = (ȳ_A − ȳ_B) / √(s_A²/n_A + s_B²/n_B)   (Welch's statistic),
with s² the variance of the ȳ_s over a world's seeds. d is in "seed spreads": |d| ≥ `digest.z_flag`
(3) is read as a real difference. Shown only when both worlds have n ≥ `compare.min_seeds`.
Why the threshold: with 2 seeds the variance has one degree of freedom and |d| ≥ 3 happens by
chance about one time in ten (Student t with ≈ 2 degrees of freedom). Measured: after year 100
the stable and young worlds differ no more than two seeds of one world (Gini: 0.0084 between
worlds, 0.0093–0.0117 between seeds). Owner, 2026-12-04: the band and d only from 3 seeds, and
seed 11 is run for both reference worlds.
The **seeds table** applies the same to every numeric key of `summary.json` (about 20).

**P4: one column against another (the relation explorer).**
**Observations.** O = the person-years (i, t) with t in the chosen years, i in the chosen
group, x and y finite (x > 0 when the x axis is logarithmic). If x and y are both household
columns (hh_*, food share, income per member), one observation per household-year (its
first member), so a household of five does not count five times.
**Bins.** B = `relation.bins` (15) equal-count bins of x (edges = quantiles of x over O).
**Each bin's mean and its error.** In bin b: n_b observations from G_b people (or households);
  ȳ_b = (1/n_b) Σ y_it,
  se_b² = G_b/(G_b − 1) · Σ_g ( Σ_{(i,t) ∈ b, i ∈ g} (y_it − ȳ_b) )² / n_b²
(cluster-robust: the observations of one person are summed before squaring). Why: one adult
is seen about 46 years; treating person-years as independent shrinks se by √(years) at worst.
Measured on money → happiness (adults 18–64, years 100–300): the clustered se is 1.6 to 2.3
times the naive one in every bin. The board draws ȳ_b with the band ȳ_b ± 1.96 se_b.
**One slope.** OLS y = a + β u + e with u = x, or u = ln x on a log axis, with the same
clustered variance Var β̂ = G/(G−1) · Σ_g (Σ_{obs ∈ g} ũ ê)² / (Σ ũ²)², ũ = u − ū; z = β̂ / se.
On a log axis the sentence is "each doubling of x adds β ln 2 to y".
**Log axis** when no x is below 0 and, over the x > 0, q99/q1 > `relation.log_ratio` (20) **and
the median would fall in the first of B equal bins between q1 and q99** (the rule of B3; the
zeros are then left out). Why (m10-data, 2026-12-04): q99/q1 alone sent the wealth rank (0.01
to 0.99) to a log axis. On fstable_s42 λ gets a log axis; the adults' money per member does not
(median 6.2 against q1 0.0007 and q99 40: half the adults are spread over the first bins already).
**Derived columns** (registered in `app/notions.py` with the yearly columns, formula here):
food share of spending = hh_food_year / (hh_food_year + hh_comfort_year); income per member =
hh_income_year / n_hh; wealth per member = money_pc + K_pc; wealth rank = within-year rank of
wealth per member (as the lenses and the digest).
Measured: reading 13 columns of fstable_s42's yearly.parquet and binning: 0.51 s.

**P2: the fitness landscape.**
Same people and generations as MODEL.md C1.1 (cohorts of `gen_years` = 30 years who reached 18;
only complete cohorts: t_k + L ≤ end − `digest.complete_years` (60: the children had time to reach 18), n ≥ `min_cohort`), from `digest/people.parquet`.
- Fitness w_i = children who reached 18; **relative fitness** ω_i = w_i / w̄_k(i), the mean of
  its own cohort, so cohorts with more or fewer children can be pooled (w̄ is 2.0 to 2.2 in the
  complete cohorts of fstable_s42, 0.98 in the first censored one).
- Trait T = σ(g) for the character genes, δ and α; the raw gene for the love genes.
- **Curve:** the pooled people cut into `landscape.bins` (8) equal-count bins of T; per bin
  ω̄_b ± 1.96 sd_b/√n_b. A flat line at 1 = no selection on this trait.
- **Its shape in two numbers:** with x = (T − T̄_k)/sd_k standardised inside each cohort,
  ω = a + βx + (γ/2)x² (Lande–Arnold, as C5.2), β̂ and γ̂ pooled over cohorts by inverse
  variance. β: does more of the trait give more children; γ < 0: is there a best inside value.
- **Map (two traits):** `landscape.map_bins` (6) equal-count bins on each axis, ω̄ per cell;
  cells with fewer than `landscape.min_cell` (30) people are left blank; colour strength =
  (ω̄_cell − 1) / se_cell.
- Switch: all complete cohorts | the earlier half | the later half (per cohort is too noisy:
  ≈ 550 people a cohort, 8 bins → ±5.5 % of w̄ per bin; pooled ≈ 5,400 → ±1.7 %).

**P7: customs that change over generations (`digest/customs.parquet`).**
Windows W_k of `digest.gen_years` (30) years of the event's year. **One observation per unit
and window** (couple, mother, household), as MODEL C5.6 "Independence". The customs, one pure
function each in `analysis/customs.py`:
| id | Value in window k | Unit | se |
|---|---|---|---|
| `assortative_wealth` | Spearman ρ of the partners' wealth at pairing (`pairs.parquet`) | couple | Fisher: z(ρ) ± 1/√(n−3) |
| `age_gap` | mean \|age_a − age_b\| of couples formed | couple | sd/√n |
| `birth_spacing` | mean interval between a mother's consecutive births (second birth in W_k) | mother | sd/√n |
| `first_birth_age` | mother's age at her first birth | mother | sd/√n |
| `care_lower_wage` | share of a couple's care carried by the lower-wage partner (yearly care_mean) | couple | sd/√n |
| `care_women` | share carried by the woman | couple | sd/√n |
| `leaving_gift` | gift at leaving home (money + goods) / the year's median wealth per member | child | sd/√n |
| `bequest` | estate received per heir / the year's median wealth per member | heir | sd/√n |
**Trend:** weighted least squares of v_k on the window's middle (in generations), weights
1/se_k²: slope s per generation, se_s = 1/√Σ w_k (m_k − m̄_w)², z = s/se_s. A custom whose
|z| ≥ `z_flag` "changed over generations" and gets a card in the findings list.
Windows with fewer than `min_cohort` units are skipped. Birth spacing and first-birth age are
censored near the end (a mother still fertile has not had her next child): windows ending
after end − `customs.fertile_years` (22 = 42 − 20) are dropped for these two.
Measured (eras of 100 years, fstable_s42 → the four runs agree in direction):
care by the lower-wage partner 0.73 → 0.70 → 0.63 (all four runs fall); the man's share of care
0.55–0.59; age gap of new couples 19.0 → 17.2 → 15.8 years in the stable world, 14.4 → 19.4 →
20.2 in the young world; wealth ρ at pairing 0.01–0.04 after the first era (0.33–0.36 in the
young world's first era); birth spacing median 3.8–5.2 years, flat. So P7 has real material.

**By generation.**
**By generation (owner, 2026-12-04).** Generation g(i) = 0 for a founder, else 1 + the larger
of the parents' generations. For a column c, the board shows per generation the mean over its
people of their lifetime mean of c (adult years), with sd/√n; generations with fewer than
`min_cohort` people are skipped. It answers "did generation 10 live better than generation 6?",
which the age split cannot. It lives in the customs room (P7).

**P8: the personality map.**
People with adult years in `digest/people.parquet` (6,379 in fstable_s42), outcome one of:
wealth rank (mean within-year rank over adult years), happiness (mean H over adult years),
relative fitness ω (complete cohorts only, as P2).
- **Map:** two traits as axes, `personality.bins` (6) equal-count bins each (traits sit between
  about 0.15 and 0.85: equal-width bins would leave the corners empty); per cell the mean
  outcome minus the overall mean, strength = that difference / (sd_cell/√n_cell); cells under
  `personality.min_cell` (30) blank. Default axes: the two traits with the largest gap below.
- **The seven traits list (the report's panel, in numbers):** for each trait, the outcome's
  mean in its low (< 1/3), middle and high (≥ 2/3) third (`personality.thirds`), the gap
  high − low, its se and z.
- Why not a 2D projection (PCA): the seven traits are independent (eigenvalues of their
  correlation matrix 0.91–1.11 in all four runs), so PCA axes would come from noise (owner,
  2026-12-04: two chosen traits).

## Adopt a newborn (G2, M13)
A game on a finished run: eight babies of one birth year, one is adopted, then the eight lives are
shown. `analysis/newborns.py`.

**The cohort of year t:** everyone whose first yearly row is in year t at age 0 (a baby who died
before that snapshot is not offered). t runs from the end of the burn-in to T − `newborn.age` − 1
(T = the run's last year), so everyone offered is dead or has turned 50 by T, whatever the question:
the list of babies says nothing about what happens to them.

**The deal.** The n babies are sorted by quarter of their household's wealth, then by
intelligence. Deal j (0 ≤ j < n) holds the babies of sorted places ⌊(j + kn)/m⌋, k = 0 … m − 1, with
m = `newborn.babies` = 8. As (j + kn) takes each value 0 … mn − 1 exactly once, **each baby is in
exactly m of the n deals**: the deals cover the range of wealth and nobody is favoured, so every
score below is an exact average over the n deals, with no random sampling.

**Three questions.** For baby i, with w = `money_pc` + `K_pc`:
- *Rich:* in their first snapshot at age 50 or more, the rank of w_i among the people whose age is
  within `newborn.peers` = 5 years is above `newborn.top` = 0.8. Rank = (people poorer + half of those
  equal, self included)/n. Never reaching that snapshot loses. Age-peers, because 50-year-olds are
  richer than the rest: against everyone, 38 % of babies would win.
- *Happy:* H̄_i, the mean of their yearly H over the life (so far, if alive at T), is above the median
  H̄ of their whole cohort.
- *Lineage:* D_i = descendants alive at T, with D_i = max over the deal and D_i > 0. Ties win.

**Strategies.** "Pick the highest (or lowest) x" wins a deal with the share of winners among the
babies tied at the best x; luck wins it with the share of winners among the m. A strategy's score is
the mean over every deal of every eligible year of the run. These are descriptions of one run, not
tests: babies of neighbouring years share parents and world.

## The Betting Book (G1, M13)
A guess drawn before the result, then its score. `analysis/bets.py`.

A bet is about one knob at values x₀ … x_K (x₀ = the default, its world already known) and one
number of `summary.json`. m_k = the mean of that number over the n_k seeds of world k, g_k = the
guess. The curve starts at the known point (x₀, m₀), so the guess is g₁ … g_K.

- **The seed spread** s = the pooled standard deviation over all the worlds,
  s² = Σ_k (n_k − 1) s_k² / Σ_k (n_k − 1), k = 0 … K. Pooled, because three seeds alone give a poor
  s_k; it assumes that luck is about as strong in every world.
- **The score** = (1/K) Σ_{k≥1} |g_k − m_k| / s: the mean miss, in seed spreads. Lower is better.
- **The opponent, "nothing changes"**: the flat guess g_k = m₀, scored the same way. You win when
  your score is the lower one. Its score also says how much the knob mattered.
- **What a perfect guess scores:** m_k is itself noisy (sd s/√n_k), so knowing the true means would
  still miss by E|m_k − μ_k| = s √(2 / (π n_k)): floor = (1/K) Σ √(2 / (π n_k)) ≈ 0.46 with 3 seeds.

A score close to the floor, or two scores closer than it, says nothing more than luck. The score is
undefined (null) when the seeds do not vary at all.

**The first question: compounding α.** dS/dt = L e S^α (1 − S) − δ_S (1 − e) S (MODEL A6), α = 0, ¼, ½,
¾, 1. The inheritance tax τ was the first idea, and was dropped before any run: it only taxes the money of a
household whose last adult dies, 4 to 5 coins a year against 1.1 million of income (the three
`fstable` runs, years 100–300): every curve would be noise.

## Twin worlds (G3, M14)
Two worlds with personal luck (MODEL A15), the same seed and one rule changed. Three kinds of world
per seed: the **base**, its **twin** (one knob changed, same dice) and its **stranger** (no knob
changed, other dice: `sim.dice`). Strangers say what luck alone does.

**Who is who.** Founders have the same number in all three. A baby is known by its line: its
mother's line, then its rank among her children. Same line = the same dice; the father may differ.

**When two lives part.** A life is the list of its marriages (with whose line), births (which line)
and its death (which day). The lives of founder i part on T_i, the day of the first event that one
life has and the other has not; a marriage or a birth that happens in both, on other days, does not
part them. T_i = ∞ if every event is shared. The curve

  S(t) = share of founders with T_i > t

falls from 1. Twins' S against strangers' S, mean ± sd over the seeds, is the panel's conclusion. Events only:
money and happiness already differ a little from the first day.

**What the rule did.** For an outcome X averaged over the whole run, the differences d_s = X_twin − X_base
(one per seed) have mean d̄ and spread sd(d). The same against the strangers gives what the spread
would be without twins; (sd strangers / sd twins)² is how many times fewer seeds twins need
(Var d = 2σ²(1 − ρ)). With 5 seeds these spreads are themselves rough (± 35 %).

## The experiment room (M20)
One question, one number X chosen before any run, S pairs of twin worlds (MODEL A15): pair s = seed s, a **base** and a
**twin** with one knob changed. X is a number of `summary.json`, so it is already averaged after the burn-in. Pure functions:
`analysis/experiment.py`.

  d_s = X_twin − X_base,  d̄ = mean of d_s,  e = sd(d) / √S (n − 1),  I = [d̄ − 3e, d̄ + 3e]

- **e**, the error: how far luck usually moves the mean of S differences.
- **I**: every change the runs still allow. For normal differences it holds the true change with probability
  1 − F(S), where F(S) = P(|T_{S−1}| > 3), T Student's t: F = 9.5 % for 3 pairs, 4.0 % for 5, 1.5 % for 10, 0.7 % for 20.
  F is also how often a rule that does nothing passes the first test below.
- **m**, the smallest change worth noticing: one per number, fixed in the settings before any run. For a count it is a
  share of the base world's mean, for a number between 0 and 1 a plain difference.

**Two tests, four answers.** Real and large are different questions: with twins a tiny effect can be sure.

| 0 outside I (the same as \|t\| > 3) | size | answer |
|---|---|---|
| yes | \|d̄\| ≥ m | **moved**: the rule moved X by d̄, more than luck does |
| yes | \|d̄\| < m | **little**: it moves X, but by very little |
| no | \|d̄\| + 3e < m (I inside ±m) | **nothing**: if it does anything, it is less than \|d̄\| + 3e |
| no | I reaches beyond ±m | **unclear**: these runs cannot tell |

**How many pairs would tell.** S* = ⌈(4 sd(d) / m)²⌉: then m = 4e. With m = 4e and 5 to 20 pairs, a true change of size m
passes the first test 8 times in 10, and a rule that does nothing gets "nothing" 6 times in 10 (400,000 simulated
experiments). S* is rough: 5 differences know their own spread to ± 35 %. When S* ≤ S the answer sits near m and only says "a few more pairs".

**Adding pairs.** All pairs are judged together, never the new ones alone. Judging at 5 and again at 10 calls a rule that
does nothing real 5.0 % of the time instead of 4.0 %; judging the new pairs alone would make it 7.8 %. No result is shown
while pairs are missing: each look is one more chance for luck.

**The guess** g is a change. It is in I (the runs allow it), or too big, too small, or in the wrong direction. It never changes the answer.

**The other numbers** that pass both tests are listed as worth testing next, without an answer: many numbers find false effects.

**Trial (2026-12-22, 60 worlds: 100 years, N0 = 600, 5 pairs, one question per subject).** The land feeding twice as many: people
+453 ± 32 (moved). Half the care of a child: births a year +7.7 ± 1.0 (moved). Skill lost half as fast: effort −0.033 ± 0.013
(moved). Free secondary school: diplomas +0.029 ± 0.026 (moved). More generous founders: diplomas +0.035 ± 0.016 (moved). Looking for love
half as often: births −0.88 ± 0.78 (little). An inheritance tax of 70 %: Gini of wealth +0.003 ± 0.005 (nothing). Getting used to
things twice as fast: happiness 0.000 ± 0.002 (nothing). A slower rise of the risk of death: people +10 ± 47 (unclear, S* = 8). ± is 3e.
Twins against strangers (same founders, other dice): (sd strangers / sd twins)² is about 9 for people alive, 2 for the Gini of
wealth, 1 for mean happiness. The parent–child rank correlation is too noisy for 5 pairs: 3e was 0.8 to 2 times its own value.

## The pattern search (M21)
Compare every pair of facts about people's lives, keep the links that show in every world, and set aside those a rule already
contains. Pure functions: `analysis/patterns.py`.

**One life, one point.** A person counts if born in the run to known parents and alive in every yearly row from 8 to 59. A fact is
one number per person: adult facts are means over ages 25 to 59 (wealth and comfort per member, hunger, effort, skill, wage, happiness,
household size, share of years in a couple), childhood facts means over ages 8 to 17 (wealth and hunger of the home); then children
born, diploma, siblings, parents' diplomas (mean of the two), the traits, and the genes of desire and altruism.
35 years of one person are one point, not 35.

**Rank inside a decade of birth.** u = the person's rank of x among those born in the same decade, minus the decade's mean, divided by its size.
r(x, y) = Σ u v / √(Σ u² Σ v²), over everyone. Drifts of the whole society play no part.
Two life facts of the same age with a mean |r| above `same` = 0.8 rank people the same way: the later one in the list joins the first.

**How far luck moves r.** For n independent people in D decades, artanh(r) has standard deviation 1/√(n − D − 3). Relatives share genes
and homes, so it is κ times that. Worlds with different seeds are independent, so their spread measures κ, pooled over all Q pairs:

  κ² = Σ_pairs Σ_s w_s² (artanh r_s − ā)² / (Q (S − 1)),  w_s = √(n_s − D_s − 3),  ā = Σ_s w_s² artanh r_s / Σ_s w_s²,  κ ≥ 1

  z_s = w_s artanh(r_s) / κ

- **ā** is the pair's mean over the S worlds; a pair whose true link differs between worlds makes κ larger, which is cautious.
- One κ for all pairs: a pair of facts that run strongly in families has more luck than this, one that does not has less.
- **The check:** warmth W and contentment C enter no rule but likeness in love. Their links should pass a 5 % test about 5 % of the
  time and never be confirmed. They take no part in κ or in the search.

**Search, then confirm.** World A = the lowest seed; it keeps the pairs passing a 5 % false-discovery rate (Benjamini–Hochberg:
the largest k with p_(k) ≤ 0.05 k / Q), M of them. A pair is **confirmed** if the next two seeds both have its sign and
p < 0.05 / M. A confirmed pair with a mean |r| below `floor` = 0.1 is real but too weak to show. Every pair is searched once: a subject only
filters the list, so looking at nine subjects gives luck no extra chance. More seeds sharpen κ and are shown as an extra check.
The weakest link these worlds could confirm is about r = tanh(z* κ / w), z* the normal quantile of 0.05 / M (two-sided).

**What we wrote ourselves.** An arrow = one rule reads a fact and changes another, + or − when the rule has one direction. What is not a
fact here (fatigue, care, the value of money) is passed through: discipline lowers fatigue, fatigue lowers happiness, so discipline → happiness is one arrow.
A merged fact keeps all its arrows.

| arrows between x and y | label |
|---|---|
| none | **emerged** |
| both + and − | **tug of war**: rules pull apart, and which one wins is written nowhere |
| all of one known sign, the link has the other | **against** the rule |
| anything else | written in the rules, set aside |

**What explains it.** Among people alike in a third fact q, the link left is the partial correlation, and q's share is E:

  r_xy·q = (r_xy − r_xq r_yq) / √((1 − r_xq²)(1 − r_yq²)),  E = 1 − r_xy·q / r_xy  (mean over the three worlds)

The largest E is named if it reaches `explains` = 0.5; above 1 the link turns around. A fact of a later age than both x and y
(genes, then childhood, then adult life) cannot explain them and is not tried. E says where a link passes, not what causes it.
It is the same as removing from u and v the part that follows q's ranks, then correlating what is left; the room's switch draws exactly that.

**Trial (2026-12-22, 8 worlds: 150 years, N0 = 600, about 1,150 lives each).** 150 pairs, M = 53, 31 confirmed: 16 written, 12 emerged,
3 tugs of war. All 31 kept their sign in the five worlds not used. κ = 1.38 with three worlds, 1.32 with eight. Over the 168 ways to choose the three
worlds, idle links passed 5 % 17 % of the time without κ and 6.5 % with it, and none was ever confirmed. Harder workers
end up richer (r = +0.29), but among equally disciplined people they are poorer in all eight worlds (−0.14 to −0.23), as the effort rule says.
**Not seen:** links weaker than about 0.13 in worlds of this size, U shapes, waves over time. People who die before 60 are left out.

## The Atlas (B9, M15)
One knob at values x₀ < … < x_K, one world each, and one number of `summary.json`. World k has n_k
finished seeds, whose values have mean m_k and standard deviation s_k (n_k − 1). The board draws m_k ± s_k.

- **One seed spread** s: the pooled s of "The Betting Book" above, over the worlds with at least 3 seeds.
- **How much the knob moved the world:** the span, (max m_k − min m_k) / s, over the same worlds.
- **What luck alone would give:** if the knob did nothing, the M means would still differ, since each
  is noisy (sd s/√n_k). The range of M independent normal numbers of sd 1 has mean
  R(M) = ∫ [1 − Φ(z)^M − (1 − Φ(z))^M] dz (R(2) = 1.13, R(5) = 2.33), so luck ≈ R(M) · mean(1/√n_k): 1.3 spreads for 5 worlds of
  3 seeds. A span near it says nothing. It assumes normal seeds and equal luck in every world; s itself is rough with few seeds.
- **A tipping point** = a step with |m_{k+1} − m_k| > 3 s, looked for only with at least 6 values. It
  depends on how far apart the values are.

### Two knobs (M16)
One knob at I values, another at J values, one world per pair (i, j), with n_ij seeds and mean m_ij. Split the means as

**m_ij = μ + a_i + b_j + c_ij**

μ is the grand mean, a_i what the first knob does on average, b_j what the second does, and c_ij = m_ij − m_i· − m_·j + μ
what is left: how much the effect of one knob depends on the other. If the two effects simply add up, every c_ij is 0.

- **What each knob does alone:** the span of its averages, (max a − min a) / s and (max b − min b) / s.
- **The twist:** rms(c_ij) / s = √(Σ c_ij² / (I·J)) / s, how much the two knobs act together.
- **What luck alone would give:** the means are noisy (sd s/√n_ij), so with no interaction the twist is about
  √((1 − 1/I)(1 − 1/J) · mean(1/n_ij)): 0.38 for 3 × 3 worlds of 3 seeds. This follows from E[Σ c²], for independent
  seeds. Worlds that share seeds and have nearly the same history make the same errors, which mostly cancel in c_ij; luck then
  gives less, so the comparison is cautious.
- **All worlds needed:** a, b and c compare averages over a full row or column. With a world missing or short of seeds, they are not computed.

## Which knobs matter (T9, M17)
A screen around the default world. For each knob j of `screen.knobs`, with default x⁰ ≠ 0, two worlds:
**x⁻ = x⁰ / f and x⁺ = f · x⁰** (f = `screen.factor` = 2, the sliders' range in The rules; a whole-number knob is
rounded to the nearest whole number, halves up, and never below 1), each run on the seeds `screen.seeds`, for `screen.years` years at
N0 = `screen.n0`. With the default world, run on the same seeds and length, they make a one-knob experiment of three worlds,
so the Atlas can show each one.
The numbers screened are those of `screen.outcomes`: the population, the Gini of wealth, mean happiness and the
parent–child rank correlation. The memory of origin is read on the rank correlation, not on λ₂ (owner, 2026-12-21): λ₂
has a floor that moves with the population (below, F-009), so a knob that changes the population would seem to move it.
For one number O of them: world means m⁻, m⁰, m⁺ over n⁻, n⁰, n⁺ seeds, and s the pooled seed spread of O over
every world of the screen with at least `compare.min_seeds` seeds (one s per number, so every knob is in the same unit).

- **Effect:** E = (m⁺ − m⁻) / s. Signed: E > 0 means raising the knob raises the number. It is the move over a × f² range.
- **Bend:** B = (m⁺ + m⁻ − 2m⁰) / s. About 0 when the number moves in a straight line with log x; large when the response
  bends or tips inside the range.
- **What luck alone would give:** if the knob did nothing, E ~ N(0, 1/n⁻ + 1/n⁺) and B ~ N(0, 1/n⁻ + 1/n⁺ + 4/n⁰)
  (taking s as exact). A cell is **beyond luck** when |E| > k · √(1/n⁻ + 1/n⁺), k = `screen.beyond` = 3: 2.45 for 3 seeds;
  the mean |E| of a knob that does nothing is 0.65. With about 100 cells, k = 3 gives about 0.3 false flags in all
  (k = 2: about 5). Same for B: bent when |B| > k · √(1/n⁻ + 1/n⁺ + 4/n⁰).
  The three worlds share their seeds, so part of their luck cancels: luck gives less than this, and the test is cautious.
- **The ranking:** knobs by their largest |E| over the numbers screened.
- **The placebo** `screen.placebo` = `family.p_pair`: read only by the old random pairing (A8), never by the love market.
  Its worlds must have the default world's histories exactly: E = B = 0. A check of the whole chain.
  (The first screen also held `family.p_b`: read only by the old random birth rule, it gave E = B = 0 exactly too; it was
  replaced by `family.p_max`, the ceiling of the birth decision, A12.)
- **Limits:** the memory of origin is barely seen at 100 years with 3 seeds (below, and F-009); local (around the default only), one knob at a time (the twist of the two-knob Atlas is not seen), and
  `screen.years` = 100 can hide long effects: over 100 years κ_S raised happiness, over 300 it lowered it. Knobs whose
  default is 0 (α, τ, ζ, θ₀) have no × f step and stay in the Atlas.

### What the screen can see
"Within luck" means two different things: the knob does nothing, or the screen is too coarse for that number. These
formulas say which. `python analysis/screen_power.py` prints them on the real runs (F-009).

- **Smallest visible shift** of a number: Δ_min = k · s · √(1/n⁻ + 1/n⁺), 2.45 s for 3 seeds. A knob whose true shift
  m⁺ − m⁻ is smaller is not flagged. Read Δ_min as a share of the default mean m⁰ before reading a row of zeros.
- **Counting noise of the memory of origin.** A run has n parent–child pairs. When the true rank correlation is small, the
  measured one has a spread of 1/√n from the count of pairs alone. If s is close to 1/√n, the seeds differ by their
  pairs, not by their worlds, and only more pairs help: more seeds, more years or more founders.
- **The floor of λ₂.** λ₂ is the second largest |eigenvalue| of a 5 × 5 matrix estimated from n pairs. Each entry is a
  share over about n/5 pairs, with a spread of √(0.2 · 0.8 · 5/n) = 0.89/√n. Even when a child's fifth is independent of
  the parent's, that noise has eigenvalues of the order of 2 × 0.89/√n, and |·| keeps them positive. Simulated
  (`screen_power.linked`, ρ = 0): **mean λ₂ = c/√n with c = 2.04**. Two consequences:
  - λ₂ of a run says something only above c/√n: 0.085 at n = 576, 0.035 at n = 3,400.
  - a knob that changes the number of pairs shifts λ₂ by c (1/√n⁺ − 1/√n⁻) with no change of memory. The rank
    correlation has no floor: its mean is 0 with no memory.
- **Seeds it takes.** For a shift d of the rank correlation to be beyond luck when a run's spread is 1/√n:
  k √(2/N) / √n ≤ d, so **N ≥ 2 (k / (d √n))² seeds per world**.

## Character and work (research questions 3 and 5, F-010)
Two questions of `CONTEXT.md` read on the default world's runs (`character.runs`). `python analysis/character.py`
prints every number. It reads logs and digests and runs no world.

### Which characters end happy, rich, with descendants
The people are those of MODEL C5.5 (`eligible` in `digest/people.parquet`). Three outcomes Y per person: lifetime
happiness H̄ (mean H over the adult years), wealth rank R, descendants w. Each outcome and each of the seven traits
T = σ(g) is standardised within the run (mean 0, sd 1, written Ỹ and T̃), then one regression per outcome holds the
seven traits together:

  Ỹ_i = Σ_T b_T · T̃_i + noise.

- **The coefficient** b_T is the sd of the outcome that one sd of trait T is worth, the six other traits held fixed.
  Its se is the OLS one, which takes the people as independent.
- **The direction** of an outcome is the vector b^Y of its seven coefficients. Two outcomes reward the same character
  when their directions align: cos(b^H, b^R) = b^H · b^R / (|b^H| |b^R|). It is 1 for the same character, 0 for
  unrelated ones, −1 for opposite ones. Two directions drawn at random in 7 dimensions have a cosine of mean 0 and sd
  1/√7 = 0.38, so a cosine is read against that spread.
- **The split** of happiness along wealth: b^H = c · b^R + r, with c = b^H · b^R / |b^R|² and r ⊥ b^R. The vector r is
  the character that makes one happier with no change of wealth rank.
- **The placebos.** Warmth W and contentment C enter no rule (MODEL A2). Their t = b / se must look like draws of
  N(0, 1). Relatives share genes and homes, so the people are not independent: if the placebos' t spread well beyond 1,
  every se of the table is too small by that factor.
- **Birth decade** (robustness). Traits evolve and the food price moves over 300 years. Each outcome and trait loses
  its mean over the people born in the same `character.cohort_years` = 10 years, then the same regression is run.
- **Seeds.** Every number is given per seed, with the mean and the sd over the seeds.

### Work: for pleasure or for money
The effort rule (MODEL A6) adds four terms. Two hold money (today's wage, and future wages through skill) and two do
not. The two without money are the **direct payoff of work**, for a person carrying a care load t (A12):

  g(e; t) = ln(1 + j e) + ω_F · [ φ(F*(e + t)) − φ(F*(t)) ],

with j = j₀ G the joy of work, F*(x) = c k x the fatigue a load x leads to, c = f_work / r_rest, k = k₀ (1.5 − D), and
φ(F) = ln(1 − F + ε) (`labor.fatigue_cost`). g is U(e) − U(0) of the effort rule at λ = 0. It is also the change of
ln H between working at e and not working, at the same food, comfort, savings and family. The script builds it from
the model's own `labor.fatigue_star` and `labor.fatigue_cost`; two tests hold it equal to `labor.effort_utilities` at
λ = 0 and to the ratio of two `happiness.happiness`.

- **Free effort** e° is the effort that maximises g: what one would give if money were worth nothing. g is concave,
  and g′(e) = j / (1 + j e) − ω_F c k / (1 + ε − c k (e + t)) = 0 gives

    e° = [ j (1 + ε − c k t) − ω_F c k ] / [ j c k (1 + ω_F) ],

  clipped to [0, min(1, 0.99 / (c k) − t)] (the rule excludes an effort whose fatigue reaches 1; 0.99 is where φ
  leaves the logarithm).
- **For whom the first unit of work is pleasant**: e° > 0, that is j (1 + ε − c k t) > ω_F c k. With no care load it is
  G > ω_F c k₀ (1.5 − D) / (j₀ (1 + ε)), a line in the (discipline, engagement) plane. ω_F depends on ambition and on
  the desire for children, so the line moves a little from one person to the next.
- **Work for money**: m = max(e − e°, 0), the effort given beyond the free effort. Its share of all the work done is
  M = Σ m / Σ e over the worker-years.
- **The direct payoff of the work done**: g(e; t) at the effort and care logged. Negative: that year's work lowered
  happiness directly, and was done for the money.
- **Worker-years**: a yearly row with `character.work_ages[0]` ≤ age < `character.work_ages[1]` (19 and 64, so no year
  holds a first or a last day of work), not at school, a wage above 0, in the years after the burn-in. e is
  `effort_mean`, t is `care_mean`, ω_F comes from `weights.need_weights` with the desire δ = σ(g_d_child).
- **Yearly means.** The log holds the year's mean effort, and g is concave in e. So g at the mean effort is above the
  year's mean of g: the payoffs given are upper bounds, and the share of negative payoffs is a lower bound.

**Between people and within one life.** Does more work go with more happiness? Two answers that can differ in sign.
With e_it and H_it the worker-years of person i, and ē_i, H̄_i their means over i's worker-years (people with at
least `character.min_years` = 5 of them):
- **between people**: the OLS slope b_B of H̄_i on ē_i over the people, with its OLS se;
- **within one life**: the slope of H_it − H̄_i on e_it − ē_i over the worker-years,

    b_W = Σ x̃ ỹ / Σ x̃²,   se² = Σ_i ( Σ_t x̃_it û_it )² / ( Σ x̃² )²,   û = ỹ − b_W x̃,

  where the se adds the residuals of one person before squaring (a person's years are not independent);
- **within one life, age removed**: effort and happiness first lose their mean over the worker-years of the same whole
  age, then the same b_W. It removes what every life shares (children around 30, fewer working years left at 60).

**The need for money.** The effort rule weighs the wage by the household's shadow price λ. Worker-years are cut into
`character.need_groups` = 5 groups by the within-year rank of `lambda_mean`. Per group: mean e − e°, mean g, mean H.

**Predictions (written 2026-12-21, before the script existed).** A prototype had already shown, on the three runs: the
seven coefficients of each outcome without the birth-decade step (discipline first for all three, ambition +0.12 on
wealth and −0.12 on happiness, engagement +0.25 on happiness), cos(b^H, b^R) of 0.70 to 0.75, the placebos' t (sd
0.95), a rank correlation of −0.13 between effort and happiness over the worker-years, and a first unit of work
pleasant in 31 to 38 % of them (with no care load). These are not predictions. The predictions are:
1. Within one life the slope is negative, b_W < 0, with or without age: a person works more in the years the
   household needs money, and those are the less happy years.
2. Between people the slope is positive, b_B > 0: discipline and engagement raise both effort and happiness. With 1,
   the −0.13 comes from the years, not from the people.
3. Most work is done for money: M > 0.8.
4. The direct payoff of the work done is negative in more than 60 % of the worker-years.
5. e − e° rises from the group with the lowest λ to the group with the highest.
6. With the birth decade removed, discipline keeps the largest coefficient of the three outcomes and ambition keeps
   opposite signs for wealth and happiness.

**Added after the results (2026-12-22, not predicted).** Prediction 2 failed as written: b_B = 0.000. The checks below
were added to find out why, and F-010 reports them as such.
- **Between people, age removed**: effort and happiness lose their mean over the worker-years of the same whole age
  before the person means are taken. A run holds people seen only young (born late) and people seen only old (born
  before the burn-in ended), and the young years have more effort and less happiness for everyone.
- **Between people with a whole working life**: the raw b_B over the people with at least
  `character.full_life_years` = 40 worker-years, who are all seen at the same ages.
- **Within one life, care held fixed**: effort and happiness (age removed, person means removed) each lose what the
  care load, treated the same way, explains (their OLS projection on it), then the same b_W and se. The slope of care
  on effort within one life is given beside it.
- **By age**: mean effort, care, happiness, λ and g in the bands of `character.age_bands` (19–29, 30–44, 45–63).
- **Traits over the worker-years**: the regression of "Which characters" with D, A and G only (the traits the
  worker-years carry), for a person's mean happiness and mean care load over their worker-years.

## Catching up (research question 4, F-011)
Can a poor, intelligent, hard-working child catch up with a rich, coasting one? How often, and how fast?
`python analysis/catchup.py` prints every number. It reads the logs of runs on disk and runs no world. The runs are the
default world's (`catchup.runs`, α = 0) and the same world with skill compounding (`catchup.runs_compounding`, α = 1).

**Who.** Every child whose yearly row at age `catchup.origin_age` = 12 falls after the burn-in. Wealth is money plus
possessions per member of the household, and R is its percentile rank among the living in the same year. The origin
o ∈ (0, 1) is the percentile rank of R(12) among the children of the run. Two groups:
- **poor and able**: o below `catchup.tail` = 0.2, intelligence I and discipline D above the children's medians;
- **rich and coasting**: o above 1 − 0.2, discipline below the median. Discipline is fixed at birth. The effort itself
  answers the need for money, so it would mix the cause and the result.

**How often.** For all n_x · n_y pairs of a poor able person x and a rich coasting one y alive at whole age a,

  C(a) = P(R_x > R_y) + ½ P(R_x = R_y).

- **Its se.** Let u_x be the share of the rich coasting that x beats (ties count ½), and v_y the share of the poor able
  that beat y. Both have mean C. Then se² = Σ_f ( Σ_{x ∈ f} (u_x − C) / n_x + Σ_{y ∈ f} (v_y − C) / n_y )², where f is
  a family, the children of one mother. Siblings share a home, so their errors are added before squaring.
- **How fast.** The first whole age with C(a) ≥ ½.

**What a rich home is worth at equal character.** At each whole age a, over all the children:

  R_i(a) = c + h(a) · o_i + Σ_T b_T · T̃_i + noise,

with the seven standardised traits. h(a) is the head start: the rank a child of the richest home has above one of the
poorest home, at the same character. Its se adds the residuals of one family before squaring. The placebos are warmth
and contentment, read by no rule: their b / se must look like draws of N(0, 1).

**Why it fades: leaving home.** A leaver receives ᾱ · (M + K) / n, the parents' mean altruism times one member's share
(A13). Goods wear out at δ_K = 0.002 a day, so exp(−365 δ_K) = 48 % of a gift of goods is left after one year. Three
readings:
- h among the children aged 19 to 21 who have left home, and among those of the same ages who have not. A student
  stays home until the studies end (A14), so age and leaving come apart;
- h by whole years τ since the person's own `leave_home` event. τ = −1 is the last yearly row before leaving and τ = 0
  the first one after it. The same people are followed over all the τ;
- the gift g_i = money + goods of the `gift` event, with its OLS slope on origin.

**Where the wage lead comes from.** A6 gives w = w₀ · B · X with B = 1 + κ_S S + κ_E E and X = ½ + ½ e. Between the two
groups at age `catchup.wage_age` = 30, the gap of mean ln w is the gap of ln X (effort) plus the gap of ln B. ln B
is shared between skill and diploma by the mean of the two orders in which they can be changed (Shapley), with each
group's mean S and mean E. S and e are yearly values, so a remainder is left. The script prints it.

**Already seen (prototype of 2026-12-22, burn-in of 50 years; these are not predictions).** C is 0.05 at 16, 0.34 at 18,
0.52 at 19, 0.59 at 22, 0.55 at 30, 0.52 at 40 and 0.60 at 50. h is +0.56 at 16, +0.20 at 18, +0.06 at 19 and +0.03 at
30. The poor able earn more in 77 % of the pairs at 30. With α = 1, h is +0.056 at 25 against +0.030 with α = 0. The
children of the poorest fifth out-earn those of the richest fifth in 35 % of the pairs.

**Predictions (written 2026-12-22, before the script existed).**
1. Leaving home is the cause, not the age: at 19 to 21, h > 0.4 among those still at home and h < 0.2 among those who
   have left.
2. Followed on each person's own date, h loses more than half of its value between τ = −1 and τ = 0.
3. The gift grows with origin (slope above 0, z > 3). What it brings is gone fast: h(τ = 3) is less than half of
   h(τ = 0).
4. In the wage lead of the poor able at 30, skill and effort count for them and the diploma counts against them.
5. Skill counts for more than effort in that lead.

**Added after the results (2026-12-22, not predicted).** Prediction 1 failed on one threshold: h among those still at
home at 19 to 21 is 0.32, not above 0.4. Two checks were added, and F-011 reports them as such.
- **Early and late leavers**: h by whole age, once among the children who left before 19 and once among those who left
  at `catchup.late_from` = 20 or later. If leaving is the cause, each group loses its head start at its own age.
- **Household size**: the mean number of members at 20, 30, 40, 50 and 60 in the two groups. Wealth is counted per
  member, so more children at home lower a person's rank.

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
   (Tested on every run for the skill lead of a diploma: MODEL C5.6, "ANALYSIS 2". For the wealth of the home: F-011.)
3. **Scarcity trap:** hungry teenagers choose work over school even when school pays more.
4. **Poverty trap:** with expensive school and no loans, wealth splits into two stable groups
   (two fixed points of dynasty wealth, cf. Galor–Zeira).
5. **Engel's law** and a **concave (≈ log) money–happiness curve** emerge without being coded.
6. **Rich but unhappy:** high ambition (fast aspiration) + high comparison + burnout → rich
   people with low H̃; "simple, warm" people with modest means among the happiest.
   (The ambition half is tested on every run: MODEL C5.6, "ANALYSIS 6". Comparison and warmth are not in the model.)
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
