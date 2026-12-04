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
