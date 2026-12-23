# Life Sim — mathematical model

Source of truth for every rule. Parameter values are in `PARAMETERS.md` and `config/default.yaml`.
Notation: σ(x) = 1/(1+e^(−x)) is the logistic function; clip(x,a,b) clamps; ε is a small constant.
Time step: **1 tick = 1 day**, 365 days per year. Yearly rates are divided by 365.

This file has three parts:
- **Part A — the implemented model.** What the code does today. Exact.
- **Part C — the v2 design in progress** (evolution of character, love and children).
- **Part B — the original full design.** Mechanisms move from B/C to A one at a time. Where
  they disagree, A describes the code and the decisions in `Work History/`.

---

# Part A — implemented model (v1)

v1 contains: demography (aging, Gompertz death, births), households (couples, children,
leaving home, inheritance), hunger, fatigue, comfort, security, an **open economy**
(decision D-002: wages come from outside, food and comfort goods are bought at fixed prices),
effort and skill, and happiness. Not yet: education, careers, love choices (pairing is a
random placeholder), loneliness, personality-driven envy, luck shocks, markets.

## A1. People and households
- A person has: sex, birth day, household, partner, mother, father, traits, hunger h,
  fatigue F, skill S. **Adult** = age ≥ 18. **Worker** = 18 ≤ age < R. **Retired** = age ≥ R.
- A **household** holds money m ≥ 0, a comfort stock K ≥ 0 and a comfort aspiration a ≥ 0,
  shared by its n members. Every living person is in exactly one household.
- Household decisions maximize the **sum of its members' log-happiness** (an altruistic
  household: a parent values food for a child like food for themself).
- **Founders** (day 0), `founders.mode: stable` (default since D-014). Everyone starts **equal in
  money, possessions, skill and education**; all inequality must emerge. But the founders already
  form a population with a realistic **age structure and families**, so that there is no founding
  baby boom and no echo waves (F-001: waves of period ≈ 32 years from founders all aged 18–40).
  1. **Ages from the stationary population** (Lotka): the density of age a is
       c(a) ∝ S(a) = exp(−(a_G/b_G)(e^{b_G a} − 1)),   0 ≤ a < a_max,
     the Gompertz survival curve (A7). This is the dominant eigenvector of the Leslie matrix of a
     population that neither grows nor shrinks: starting on it, the oscillating modes (the complex
     eigenvalues that make echoes) start at zero. With the default mortality: 0–14 y 20 %, 15–17 y 4 %,
     18–29 y 16 %, 30–44 y 20 %, 45–64 y 24 %, 65+ 15 %; mean age 38.
  2. **Couples.** Each woman aged couple_age_min–couple_age_max is in a couple with probability
     couple_share; her partner is the single man of that age range whose age is closest to hers plus
     a gap drawn from N(gap_mean, gap_sd²). A couple shares one household.
  3. **Children** (under 18) are attached to a couple whose woman was 20–42 when the child was born
     (at most max_kids children per couple, chosen at random among eligible couples, and only if the
     couple can still feed everyone: with the care of its children under 13 split equally, the two
     wages at the highest sustainable effort must cover one day of food per member at p₀); failing that,
     to a single adult 20–50 years older; failing that, to any household with an adult 18+ years older.
     Their mother/father links point to these founders and **their genes are inherited from them**
     (A2), so founding families resemble each other like real ones.
  4. **The same endowment for every person, children included**: m₀ coins and K_f units of
     possessions per member (a household holds n·m₀ and n·K_f), with its comfort aspiration equal to
     K_f; the **same skill S_f for every adult** (S_f = 0.6, about the long-run mean skill of workers); nobody educated or in
     school; all adults' genes ~ founders' distribution (A2, A11–A13). (A first version gave every
     adult the beginner's skill S₀ = 0.1: parents of large families earned too little and ~145
     people, mostly children, starved in the first weeks. In the young start couples had years to
     build skill before having children; a stable population needs the skill adults normally have.
     With no possessions at all, families then spent their savings on a first stock of furniture
     — worth a lot as a durable — and a few dozen children still starved before effort adapted:
     hence the equal endowment of possessions per person, K_f = 200, about the long-run level.)
  These are **initial conditions only**: from day 1 every behaviour follows the rules. The old start
  (`founders.mode: young`: N₀ single adults aged 18–40, each alone with m₀) stays available.
  **Predictions:** births per year flat from the start (no boom, no 32-year echo beyond chance); pair
  formation steady; a much shorter burn-in; long-run results (F-004–F-006) unchanged.

## A2. Genome and traits (DNA — decision D-008)
Each person carries a **genome** g = (g_1 … g_K) of real numbers (one gene per trait for now).
The observable **trait** is the logistic of its gene: T_k = σ(g_k) ∈ (0, 1).
Seven traits: I intelligence, D discipline, A ambition, W warmth, P patience, C contentment,
G engagement.
- **Founders:** g_k ~ N(0, σ_g0²) independently (σ_g0 = 1 gives traits spread over (0,1) with
  s.d. ≈ 0.21, close to the former Beta(2,2)).
- **Mendelian inheritance (haploid, free recombination):** for each gene the child copies the
  mother's or the father's value with probability ½ each — no averaging — then, with
  probability μ, a mutation adds N(0, σ_m²):
    g_child,k = (g_mother,k  or  g_father,k)  +  [mutation] N(0, σ_m²).
- **Why not the average of the parents (the old rule):** averaging halves the genetic variance
  every generation (Fisher's argument against blending inheritance), and the old term
  (1 − ρ_T)·0.5 pulled every trait back to 0.5 whatever selection did, so evolution was
  impossible. With copying, the variance of a gene is kept from one generation to the next
  (up to drift and mutation), so selection has something to act on.
- **Neutral predictions** (a gene that does not change the number of children), with N_e the
  effective population size and G the number of generations:
  - the mean drifts like a random walk: Var(ḡ after G generations) ≈ G · V / N_e;
  - the variance V loses V/N_e per generation by drift and gains μσ_m² by mutation, so it
    tends to V* = N_e · μ · σ_m² (with μ = 0.02, σ_m = 0.2, N_e ≈ 1000: V* ≈ 0.8, close to the
    starting 1 — neutral genes keep their diversity over the runs we can afford).
Used in v1: I (learning speed), D (effort cost), A (comfort weight, aspiration speed),
P (patience), G (enjoyment of work). W and C are inherited but dormant (neutral test genes).

Per-person need weights (before normalization): w_h (food), w_F (rest), w_c = w_c0 (0.5 + A)
(comfort), w_s (security). Normalized: ω_k = w_k / Σ w. A household uses the mean of its
members' normalized weights.

**Terms (genes):** the symbols of the rule, one sentence each (the app's teacher says these).
- `g` — a gene: a real number carried by every person, one per trait.
- `T` — the trait the gene shows: T = σ(g), between 0 and 1.
- `σ` — the logistic curve σ(g) = 1 / (1 + e^(−g)); a gene of 0 gives a trait of one half.
- `g_mother or g_father` — the child copies one parent's value, each with probability one half; nothing is averaged.
- `μ` — the probability that a copied gene mutates at a birth.
- `σ_m` — the size of a mutation: it adds a normal draw with this standard deviation.

## A3. Needs (each day)
- **Hunger** rises first: h ← min(h_max, h + r_h). **Hunger above 1 is an accumulated food
  deficit** (each missing day of food adds r_h); h_max only prevents absurd values. Why
  (found in F-003): with the old cap h ← min(1, h + r_h), a person eating 70 % of their needs
  climbed back to exactly 1 every morning and settled at 0.82 after eating — below the
  starvation threshold — so chronic undernourishment could last forever and hunger never
  regulated the population. Now a persistent deficit accumulates until h ≥ h_starve after
  eating, and the starvation hazard applies. Then the household buys food; one **food unit**
  (= one day of food) lowers hunger by u = r_h, and hunger cannot go below 0 (food saturates).
- **Fatigue** (after work): F ← clip(F + f_work · k · e − r_rest · F, 0, 1), with effort e ∈ [0,1]
  and effort cost k = k₀ (1.5 − D). Non-workers have e = 0. Steady state under constant effort:
  **F*(e) = (f_work / r_rest) · k · e** — the fatigue level a given effort leads to.
- **Comfort stock** wears out: K ← K (1 − δ_K) + purchases.
- **Aspiration** (hedonic treadmill): a ← a + λ_a (K/n − a), λ_a = λ₀ (0.5 + Ā).

**Terms (hunger):** the symbols of the rule, one sentence each (the app's teacher says these).
- `h` — hunger: 0 when fed; above 1 it counts days of food missed.
- `r_h` — how much hunger rises each day.
- `h_max` — a ceiling that only prevents absurd values.
- `u` — how much one unit of food lowers hunger (one day of food: u = r_h).
- `f` — the units of food the household gives this person today.
- `h_starve` — the hunger after eating from which a person is starving (mortality, A7).

In code, the two steps are the pure functions `needs.hunger_rise(cfg, h)` = min(h_max, h + r_h)
and `needs.hunger_fed(cfg, h, f)` = clip(h − u f, 0, h_max); the needs and spending systems call them.

**Terms (fatigue):** the symbols of the rule, one sentence each (the app's teacher says these).
- `F*` — the fatigue a constant effort leads to in the long run.
- `f_work` — the fatigue added per unit of effort, per day.
- `r_rest` — the share of fatigue that rest removes each day.
- `k` — the cost of effort for this person: k = k₀ (1.5 − D).
- `k₀` — the base cost of effort, the same for everyone.
- `D` — discipline, a trait: the more disciplined, the less effort tires.
- `e` — paid effort, from 0 to 1.
- `t` — the care load carried for young children, in units of effort.

## A4. Satisfactions and happiness
With per-member comfort κ = K/n:

| need | satisfaction s ∈ [0,1] |
|---|---|
| food | s_h = max(0, 1 − h) (after eating) |
| rest | s_F = 1 − F |
| comfort | s_c = (1 + κ) / (2 + κ + a) = σ( ln((1+κ)/(1+a)) ) |
| security | s_s = 1 − (1 − s_floor) · exp(−m / (n · m_ref)),  m_ref = N_sec · p_food(t) |

- Comfort: s_c = ½ when possessions equal aspiration; more than you're used to feels good,
  less feels bad. This is the spec's §4 formula with envy θ = 0 and c₀ = 0 (envy needs a
  neighbor network, not built yet).
- Security: money measured in "days of food per member". With no savings s_s = s_floor
  (unhappy, but not as bad as starving — D-006).

**Happiness** (weighted geometric mean, times the joy of work):
  H = exp( Σ_k ω_k ln(s_k + ε) ) · (1 + j · e),  j = j₀ · G.

**Terms (comfort):** the symbols of the rule, one sentence each (the app's teacher says these).
- `s_c` — comfort satisfaction: one half when possessions equal what one is used to.
- `κ` — possessions per member of the household, K / n.
- `a` — aspiration: the level of possessions one is used to.
- `λ_a` — how fast aspiration catches up with possessions: λ₀ (0.5 + A), faster for the ambitious.

**Terms (security):** the symbols of the rule, one sentence each (the app's teacher says these).
- `s_s` — security satisfaction, from s_floor with no savings to 1 with a lot.
- `s_floor` — how secure one feels with no savings at all.
- `m` — the money the household keeps.
- `n` — the number of members of the household.
- `m_ref` — the scale of savings: N_sec days of food at today's price.
- `N_sec` — the number of days of food that makes one feel fairly secure.
- `p_food` — today's price of one day of food.

**Terms (happiness):** the symbols of the rule, one sentence each (the app's teacher says these).
- `H` — happiness: between 0 and 1 for someone who does not work, a little more with the joy of work.
- `ω_k` — the weight of need k (food, rest, comfort, security, family); the weights add up to 1.
- `s_k` — how well need k is satisfied, from 0 to 1.
- `ε` — a small floor inside the logarithm, so one empty need is very bad but not minus infinity.
- `j` — the joy of work: j = j₀ G.
- `j₀` — the largest joy of work, for the most engaged.
- `G` — engagement, a trait: how much one enjoys working.
- `e` — paid effort, from 0 to 1.

## A5. Spending: one optimization, solved exactly (the shadow price of money)
Each day, after income arrives, a household with money M chooses food, comfort and the money
it keeps, m', to maximize the sum over members of ln H, subject to the budget
  p_food · Σ_i f_i + p_comfort · c + m' = M.

Every term is concave, so the optimum is where **one coin brings the same utility in every
use**. That common value is the Lagrange multiplier λ: **the shadow price of money** (v_m in
Part B §6.3). Given λ, each use has a closed form (from setting marginal utility = λ · price):

- **Food (hunger is a stock too).** Member i's marginal utility of a food unit today is
  ω_h · u / (1 − h_i + ε). But hunger carries over: a unit eaten today is a unit that does not
  need to be bought tomorrow (food is only wasted below h = 0). So in a steady state the Euler
  equation gives today's marginal utility = (1 − γ_d) · λ · p_food, and everybody in the
  household is fed down to the same hunger level
    h†(λ) = clip( 1 + ε − ω_h · u / ((1 − γ_d) · λ · p_food), 0, 1 ),   f_i = max(0, h_i − h†) / u.
  Because 1 − γ_d is tiny (~10⁻⁴), h† = 0 (everyone fully fed) unless money is so short that
  λ is enormous: **a household rations food only when it cannot afford to feed everyone**, and
  then it spends everything on food. (Found by the tests, 2026-11-30: with food valued for one
  day only and comfort for ~465 days, a starving person bought furniture instead of bread.)
- **Comfort (a durable good).** With κ' = 1 + K/n and a' = 1 + a, the household objective is
  n·ω_c·[ln κ' − ln(κ' + a')], whose derivative in K is ω_c a' / (κ'(κ' + a')) *per day*. But a unit
  of K bought today is still there tomorrow (minus wear δ_K), so its value is the discounted
  stream of those daily services — the economists' **user cost of durables**:
    value of one unit = MU_c · D,   D = Σ_t (γ_d (1 − δ_K))^t = 1 / (1 − γ_d (1 − δ_K)),
  with γ_d = γ^{1/365} the household's daily discount factor (mean over members, from trait P).
  Setting MU_c · D = λ·p_comfort gives a quadratic:
    κ'*(λ) = ( −a' + √(a'² + 4 D ω_c a' / (λ p_comfort)) ) / 2,   c = n · max(0, κ'* − κ').
- **Money kept (security).** A coin kept today gives a feeling of security for a while. It is
  valued over a horizon of T_sec days: F_s = Σ_{t<T_sec} γ_d^t = (1 − γ_d^{T_sec})/(1 − γ_d)
  (not forever: a full Euler equation here made poor people hoard and starve — D-006).
  The objective n·ω_s·ln(1 − (1 − s_floor) e^{−m'/(n m_ref)}) has derivative
  ω_s / (m_ref (e^{m'/(n m_ref)} / (1 − s_floor) − 1)); setting F_s times it equal to λ:
    m'(λ) = n · m_ref · max(0, ln( (1 − s_floor) (1 + F_s ω_s / (m_ref λ)) )).
  Patient households (high P) keep a little more money.

Why this matters (found in the first test run, 2026-11-30): with the purely myopic version
(D = 1 and no Euler term), households valued a durable unit only for one day. They kept buying
comfort until its *one-day* value was tiny, so λ fell to ≈ 0.0003 and money stopped mattering
for effort. The intertemporal values put λ back on the same scale as food (≈ 0.1).

Total spending + kept money is decreasing in λ, so the λ that exactly exhausts M is unique;
it is found by bisection on ln λ (warm-started at yesterday's λ). If even λ_max cannot make
the demands fit the budget, purchases are scaled down to M (this is when a household is broke).

What should emerge: poor households have a high λ, ration food and buy no comfort; rich ones
have a low λ, eat fully and spend a small share on food (**Engel's law**).

In code: `spending.household_terms(cfg, traits, genome, adult, hix, n)` gives each household's
ω_h, ω_c, ω_s (mean need weights of its members) and γ_d (mean of γ^{1/365}); `spending.solve`
finds λ; `spending.one_household(cfg, M, members, K, a, p_food)` runs both for a single
household (the app's schoolroom uses it).

v1 is **myopic except for stocks**: it values durables and money by their steady-state
intertemporal value (above), but it does not plan for retirement or future hunger. Full
planning = Bellman, later.

**Terms (spending):** the symbols of the rule, one sentence each (the app's teacher says these).
- `H_i` — the happiness of member i; the household maximizes the sum of their logarithms.
- `f_i` — units of food bought for member i.
- `p_food` — the price of one day of food.
- `c` — comfort bought (possessions).
- `p_c` — the price of one unit of comfort.
- `m'` — the money kept for tomorrow.
- `M` — the money the household has today.
- `λ` — the shadow price of money: what one more coin adds to the household's happiness.

## A6. Work: wage, effort and skill
- **Wage** (paid by the outside economy, decision D-002), workers only:
    w = w₀ · (1 + κ_S · S + κ_E · E) · (0.5 + 0.5 e),   w₀ = Φ · p₀   (p₀ = base food price; wages do
  NOT follow the current food price p_food(t), see A10; E ∈ {0, 1, 2} is the diploma level, A14).
  **Φ = subsistence ratio**: a worker with S = 0, no diploma and full effort earns Φ days of food
  per day (half of that at zero effort).
  In code: `labor.wage(cfg, S, E, e)`, called by the work system, the effort utility, the school
  decision (a child's expected wage: `wage(S₀ + s_E, 1, e = 1) · ē`) and the founders' check.
- **Pension** (placeholder for family support and planned saving): retired people receive
  π_pen · Φ · p_food(t) per day from outside — **indexed on the food price** (D-013), so it is
  always worth π_pen·Φ = 1.2 days of food. (Unindexed — `economy.pension_indexed: false`, the
  rule until D-013 — retirees starved as soon as the price passed 1.2, and old-age starvation,
  not births, set the population size: F-003 and the first step-3a runs.)
- **Skill** (per year; per day divide by 365), use it or lose it:
    dS/dt = L · S^α · e · (1 − S) − δ_S · (1 − e) · S,   L = L₀ (0.5 + I).
  With α = 0 and constant e, S converges to **S* = L e / (L e + δ_S (1 − e))**, whatever the start.
  Workers start at S = S₀ at 18. Skill is frozen after retirement.
  In code: `labor.skill_rate(cfg, S, e, I)` (per year; the work system adds it ÷ 365 each day and
  keeps S in [0, 1]; the effort utility uses it as ΔS(e)) and `labor.skill_star(cfg, e, I)` (only
  meaningful when α = 0).
- **Effort.** Each worker picks e from the grid {0, 0.1, …, 1} by softmax (β_e) over
    U(e) = λ · w(e)                                  money, valued at the household's shadow price
         + λ · ∂w/∂S · Γ · ΔS(e)                     future wages from skill gained today
         + ln(1 + j e)                               joy of work (engaged people)
         + ω_F · ln(1 − F*(e) + ε)                   the fatigue this effort leads to
  where λ is the household's shadow price from yesterday, ∂w/∂S = w₀ κ_S (0.5 + 0.5e),
  ΔS(e) = L S^α e (1 − S) − δ_S (1 − e) S (per year), and Γ = Σ_{t<T} γ^t = (1 − γ^T)/(1 − γ)
  is the discounted number of working years left (T = R − age, γ = γ_min + (γ_max − γ_min) P).
  The first line is why **the poor should work harder**: same wage, higher λ.
  Effort levels with F*(e) ≥ 1 are **not sustainable** and are excluded (the fatigue process is
  capped at 1, so without this rule extra effort beyond exhaustion would look free — a bug the
  tests found: undisciplined workers jumped to e = 1).

**Terms (wage):** the symbols of the rule, one sentence each (the app's teacher says these).
- `w` — the wage of one day of work, paid by the outside economy.
- `w₀` — the base wage: Φ days of food at the base price.
- `Φ` — the subsistence ratio: days of food a full day's work buys with no skill.
- `p₀` — the base food price; wages do not follow today's price.
- `κ_S` — the skill premium.
- `S` — skill, from 0 to 1.
- `κ_E` — the premium of one diploma level.
- `E` — the diploma level: 0, 1 or 2.
- `e` — effort: zero effort still earns half the wage.

**Terms (skill):** the symbols of the rule, one sentence each (the app's teacher says these).
- `S` — skill, from 0 to 1.
- `dS/dt` — the change of skill per year.
- `L` — learning speed: L = L₀ (0.5 + I).
- `L₀` — the base learning speed.
- `I` — intelligence, a trait.
- `α` — compounding: above 0, skill helps learn more skill.
- `e` — effort: working hard builds skill, coasting loses it.
- `δ_S` — how fast unused skill is lost.

**Terms (effort):** the symbols of the rule, one sentence each (the app's teacher says these).
- `U(e)` — the utility of working at effort e, in happiness per day.
- `λ` — the household's shadow price of money: the poorer, the more a coin is worth.
- `w(e)` — the wage earned at effort e.
- `∂w/∂S` — how much a little more skill raises the wage.
- `Γ` — the discounted number of working years left.
- `ΔS(e)` — the skill gained (or lost) this year at effort e.
- `j` — the joy of work.
- `ω_F` — the weight of rest among the needs.
- `F*(e)` — the fatigue this effort leads to.
- `β_e` — how sharply people pick the best effort: very large means almost always the best.

## A7. Mortality
Daily death probability 1 − exp(−μ), with
  μ = a_G · e^{b_G · age} / 365 + μ_starve · [h ≥ h_starve].
The first term is Gompertz aging. Its survival curve S(x) = exp(−(a_G/b_G)(e^{b_G x} − 1)) is
the analytic prediction to compare with (median ≈ 75 years for the default values).

**Terms (mortality):** the symbols of the rule, one sentence each (the app's teacher says these).
- `μ` — the daily hazard: the probability of dying today is 1 − e^(−μ).
- `a_G` — the hazard per year at birth (Gompertz).
- `b_G` — how fast the hazard grows with age: it doubles every ln 2 / b_G years.
- `a` — the age in years.
- `μ_starve` — the extra daily hazard of a starving person.
- `h` — hunger after eating.
- `h_starve` — the hunger above which a person is starving.

## A8. Families
- **Pairing** follows the love market of A11 (`love.mode: market`). The old placeholder
  (`love.mode: random`): each single adult aged 18–45 looks for a partner with daily
  probability p_pair/365 and pairs with a uniformly random single adult (18–45) of the other sex.
  Either way the two households merge: money and comfort add up, aspiration is averaged,
  children come along. No break-ups yet.
- **Births.** A couple whose woman is aged 20–42 has a child with daily probability
  (p_b/365) · s_s^ζ, where s_s is the household's security satisfaction (never less than G days after her last birth: A12). ζ = 0 by default
  (births independent of money; the sign of the money effect is an experiment).
  The child has h = 0, F = 0, inherits traits (A2) and joins the household.
- **Leaving home.** On their 18th birthday a person leaves with no money and starts their own
  household (K = 0, a = 0) and starts working with skill S₀.
  Two later rules change this: a student leaves when the studies end (A14), and the parents give money and
  goods in proportion to their altruism (A13, on by default).
- **Death and inheritance.** If the household still has another adult, everything stays with
  it (the partner inherits). If the dead person was the last adult, the estate (the
  household's money) goes to an inheritance tax τ redistributed equally to all households, and
  the rest is split equally among the deceased's living children. A minor child's share
  goes with them: minors are moved to the household of their oldest living adult sibling, or
  else to a random household with an adult (foster family). With no living child, the estate
  leaves the world (`estate_lost`). Possessions K are split the same way (heirs' households
  receive their share of K; with no heir they are lost). Possessions are not money, so they
  are outside the ledger, and the inheritance tax τ applies to money only.

## A10. Food price: the Malthusian limit (v2 step 2)
The food price depends on the number of living people N (land is limited):
  p_food(t) = p₀ · (N(t) / N_ref)^η
η = 0 gives the old fixed price. Wages and pensions are anchored to p₀, so a bigger population
makes everybody poorer in food. Food spending, the security scale m_ref and λ all use p_food(t).
**Equilibrium.** Population stops growing when the net reproduction rate R₀ = 1. Without the
limit R₀ ≈ 1.062 (Leslie, F-001/F-002), so about 1 − 1/R₀ ≈ 5.8 % more people must die before
reproducing. Two ways this can happen (Malthus):
- **positive check** (births independent of money, ζ = 0): hunger kills. A household with income
  per member x (in days of food at p₀) facing price p loses about max(0, 1 − x/p) of its members
  to starvation, until the survivors can be fed. Solving E_young[max(0, 1 − x/p*)] = 5.8 % with
  the income distribution of the v1 world gives **p*/p₀ ≈ 1.5–1.7, N* ≈ N_ref · (p*/p₀)^{1/η}**.
  Because p* exceeds the pension (1.2 days of food), retirees without savings should starve.
- **preventive check** (ζ = 1: births ∝ security satisfaction): fewer births instead of more
  deaths. R₀ = 1 needs mean s_s ≈ 0.94, i.e. savings of ~60 days of food per member, far above
  v1 habits (~10–15 days) → the population should shrink a lot (rough guess N* ~ 100–300) to
  become rich enough in food; no starvation.

**Terms (food_price):** the symbols of the rule, one sentence each (the app's teacher says these).
- `p_food` — today's price of one day of food.
- `p₀` — the base price, when the population equals N_ref.
- `N` — the number of people alive.
- `N_ref` — the population the land feeds at the base price.
- `η` — how strongly crowding raises the price; 0 means a fixed price.

## A11. The love market (v2 step 4) — "perception, not opinion"
**Why it replaces random pairing (F-003):** random lifelong pairing let a 20-year-old man pair
for life with a woman past 42 and wasted fertility. We do *not* add an age rule: we give people
the ability to perceive candidates and let the weights they put on each feature be genes.

**Preference genes** (added to the genome, inherited like the others, used raw — no sigmoid):
β_age, β_gap, β_wealth, β_wage, β_happy, β_similar and the pickiness θ. Founders:
β ~ N(0, σ_pref²), θ ~ N(θ₀, σ_pref²): **at the start nobody cares about anything on average.**

**Meeting.** Every single adult (18 or older, no upper age limit) searches with daily probability
p_search/365. A searcher meets n_meet random single adults of the other sex.

**Attraction** of i for candidate j:
  A_ij = β_i,age · z(age_j) + β_i,gap · |age_i − age_j|/10 + β_i,wealth · z(ln(1 + m_j))
       + β_i,wage · z(w_j) + β_i,happy · z(H_j) + β_i,similar · z(c_ij) + ε_ij,   ε_ij ~ N(0, 1)
- z(·) = standardized among today's single adults (perception is relative: "richer than the
  other singles"); m_j = **wealth** per member of j's household = (money + p_comfort · K) / n —
  money plus possessions (changed in step 3b: possessions are where most wealth lives; the first
  F-004 runs perceived money only); w_j = today's wage (0 if not working).
- c_ij = 1 − mean_k |T_i,k − T_j,k| (character similarity), standardized with the mean and s.d.
  of c among random pairs of founders.
- ε_ij = "chemistry": the part of attraction no gene controls. It sets the scale: a β of 1 means
  one standard deviation of that feature matters as much as one s.d. of chemistry.

**Mutual acceptance.** i accepts j if A_ij > θ_i; a couple forms only if A_ij > θ_i **and**
A_ji > θ_j. Among the candidates who accept and are accepted, the searcher takes the one with
the highest A_ij. Pickiness trades off: high θ = better partners but long or endless search.

**Two-sided acceptance sorts couples (Becker 1973).** If everybody prefers "more X" (β_X > 0),
high-X people accept and are accepted by high-X people, while low-X people are only accepted
by low-X people: couples become positively assorted on X even without any taste for similarity.
A taste for similarity (β_similar > 0) would also assort, by a different route; the genes tell
which one evolved.

**Predictions (before running; MODEL.md C5 completed):**
1. **β_age becomes strongly negative** (prefer younger partners): a man paired with a woman past
   42 has no more children, so attraction to young partners has a large fitness advantage. Births
   depend only on the woman's age, so selection acts mainly through men; because genes are shared
   by both sexes, women's preference moves too (a correlated response).
2. Couples become **similar in age** as a by-product (young people accept each other), even if
   β_gap stays near 0.
3. **θ settles at an intermediate value** (too picky = no partner, not picky = poor partner).
4. **β_wealth and β_wage stay weak** in this world: parents' money barely helps children (they
   leave home with nothing, inheritance comes at ~50) except during famines. So wealth-assortative
   mating should be weak — that comes later with altruism (step 3), as an A/B test.
5. β_happy and β_similar: neutral, drift.
6. Early generations: fertility drops (random-ish mating with older singles), then recovers as
   β_age evolves.

**Terms (love):** the symbols of the rule, one sentence each (the app's teacher says these).
- `A_ij` — how attractive candidate j looks to i.
- `β_i,x` — i's gene for feature x: how much i cares about it (it can be negative).
- `z_x(j)` — candidate j's feature x, in standard deviations from today's singles.
- `ε_ij` — chemistry: a normal draw no gene controls; it sets the scale of every β.
- `θ_i` — i's pickiness: i accepts j only if A_ij is above it.

## A12. Children as a decision: desire, family need, care fatigue (v2 step 3a)
**Why (F-003):** with births independent of means, nothing raised births when food was plentiful,
so the population drifted instead of settling. Births become a decision that weighs a desire
against money and fatigue.

**Desire gene δ.** A new gene g_δ; δ = σ(g_δ) ∈ (0, 1). Founders g_δ ~ N(g_δ0, σ_g0²).

**Family need** (adults only; minors have none). With n_c = number of one's living children
(any age):
  s_family = s_f0 + (1 − s_f0) · (1 − exp(−n_c / k_f)),   weight w_fam = w_f0 · δ.
Diminishing: the first child brings the most. A childless adult has s_family = s_f0 (not 0: an
unfulfilled wish, not a catastrophe). The weight joins the others in the normalization ω_k = w_k/Σw.

**Care fatigue.** Every child under a_care = 13 needs c₀ units of effort per day; loads add up:
C = c₀ · n_<13 in the household. The household splits C between its adults (t_i, Σ t_i = C):
for a couple it tries the shares {0, 0.1, …, 1} of the load for one partner and keeps the split
that maximizes the sum of their best effort utilities (A6, with care included below); a single
parent carries everything. Fatigue becomes
  F ← F + f_work · k · (e + t) − r_rest · F,   steady state F* = (f_work/r_rest) · k · (e + t),
and effort levels with F* ≥ 1 are excluded, so **care crowds out paid work**: e ≤ r_rest/(f_work k) − t.
If the care load alone is beyond what is sustainable (k t ≥ 1 even at e = 0), its cost keeps rising:
the fatigue term ln(1 − F*) is continued beyond F* = 0.99 by its tangent,
  ln(0.01) − (F* − 0.99)/0.01,
a continuous, convex extension. (Capping F* at 0.99 made any overload cost the same, so the optimal
split dumped all the care on one partner, who collapsed — found with the stable founders, D-014.)
Retired people can care too (they have no work to lose). Who cares is not coded: if one partner
cares more, it is because that split costs the household less (comparative advantage).

**Birth decision.** Each day a couple whose woman is aged 20–42 has a child with probability
  (p_max / 365) · σ( ΔU / s_b ) · [t − t_last ≥ G],
  ΔU = Σ_parents A(γ_i, L − age_i) · ω_fam,i [ln s_family(n_i + 1) − ln s_family(n_i)]   (joy, for life)
       − A(γ̄, 18) · λ · p_food                                                      (one more mouth, 18 years)
       + Σ_parents A(γ_i, 13) · [U*_i(t_i + c₀/2) − U*_i(t_i)]                              (more care, 13 years)
with A(γ, T) = (1 − γ^T)/(1 − γ) the discounted number of years (γ = yearly patience of the parent,
trait P; L = life_horizon). **A child is a durable good** (like possessions, D-006): the joy lasts
the parents' whole life while the care lasts 13 years and the food 18, so the decision compares
present values, not daily flows. (A version comparing daily flows undervalued children: with the
joy counted for one day against one day of care, second children almost never came.)
where U*_i(t) = max over effort of parent i's effort utility (A6) with care load t (for a retired
parent: the fatigue term only). Each parent **re-optimizes their effort** after the birth, so the
care cost is the loss of their best utility — lower paid effort (lost wage × λ) plus the extra
fatigue — not the fatigue they would suffer if they kept working as hard. (A first version kept
effort fixed: parents working at e ≈ 0.8 then looked close to exhaustion, the care cost exploded
and second children almost never came — TFR ≈ 1.4.)
Daily terms are in ln H per day (the units of everything the household optimizes), so ΔU is in
"ln H per day × years". ΔU > 0 means "a child now makes us better off"; s_b sets how sharply the
probability reacts. Patient parents (high P) weigh the long joy more.
**The gap (D-021).** [·] is 1 if true, else 0; t_last is the day of the mother's last birth (−∞ if none,
whoever the father, even if that baby died) and G = 270 days. At a constant daily probability p the mean time between two births goes
from 1/p to G + 1/p − 1 (the first possible day is t_last + G, then a geometric wait): births are mostly postponed, lost only if the
mother reaches 42 or the couple changes its mind. G = 0 is the rule of v1.7. It applies to both birth modes.
- Dear food or a tight budget (high λ) → fewer births; cheap food → more births: the
  **two-sided regulation** missing in F-003.
- Young children already at home → a big care cost (the log is convex near exhaustion) →
  **birth spacing** should emerge.
The old rule stays available: `family.birth_mode: random` (p_b · s_s^ζ).

**Predictions (before running):**
1. The population settles to an equilibrium instead of drifting (two-sided regulation).
2. Births are spaced: fewer short intervals (< 2 years) than the exponential distribution of the
   old random rule.
3. δ is selected upward (Price Z > 3): those who want children have more.
4. In couples the partner with the lower wage takes more of the care.
5. Parents are no longer less happy than the childless on average (the family need compensates).

**Terms (children):** the symbols of the rule, one sentence each (the app's teacher says these).
- `P_birth` — the daily probability that a fertile couple has a child.
- `p_max` — the yearly probability for a couple that clearly wants a child.
- `σ` — the logistic curve: it turns ΔU into a probability.
- `s_b` — how sharply the probability reacts to ΔU.
- `G` — the days a mother waits after a birth before another child can come.
- `t − t_last` — the days since the mother's last birth.
- `ΔU` — how much better off one more child makes the parents, in present value.
- `A(γ, T)` — the discounted number of years in T years for patience γ.
- `ω_fam` — the weight of the family need, w_f0 δ before normalization (δ = desire, a gene).
- `Δ ln s_fam` — the joy of one more child: the first child brings the most.
- `λ p_food` — the cost of one more mouth per day, at the household's value of money.
- `ΔU*` — the best utility a parent loses with more care (less paid work, more fatigue).

## A13. Altruism: sacrifice, gifts, bequests (v2 step 3b)
**Altruism gene α.** A new gene g_α; α = σ(g_α) ∈ (0, 1). Founders g_α ~ N(g_α0, σ_g0²). It sets how
much a parent's children count in the parent's decisions, through three channels
(`altruism.enabled: true`; with `false` the three channels are switched off and the household weighs
every member equally, as in v1 — the inheritance *law* of A8 applies in both cases):
1. **Sacrifice.** The household maximizes Σ_members m_i ln H_i with m_i = 1 for adults and
   m_i = ᾱ for minors (ᾱ = mean α of the household's adults). Food: member i is fed down to
   h†_i = clip(1 + ε − m_i ω_h u / ((1 − γ_d) λ p_food)) — with low α, children are the first to go
   hungry when money is short. Shared comfort and security are valued with the weighted head
   count Σ m_i instead of n.
2. **Gift when leaving home.** A child turning 18 receives ᾱ_parents × (household money / n) and
   ᾱ_parents × (household possessions K / n) — α times their per-member share of the family's
   money and goods — instead of leaving with nothing. (Money alone was tiny — ≈ 1 coin — because
   households save little; their wealth is mostly possessions.)
3. **Bequest motive.** A coin kept by a household with living children has, with probability π,
   its value passed to the heirs: π = probability that all the household's adults die within the
   year (Gompertz). Its value becomes security + ᾱ π λ, so the Euler condition gives
   F_s · MU_s = λ (1 − ᾱ π) and the money kept is
   m' = n m_ref max(0, ln((1 − s_floor)(1 + F_s ω_s / (m_ref λ (1 − ᾱ π))))).
   The closer to death, the more a kept coin is a coin for one's children: old parents save more.

**Predictions (before running):**
1. α is selected upward (Z > 3) in world B (enabled): gifts and bequests help one's descendants.
2. **Partner wealth starts to pay off**: with gifts, a child of a richer couple starts adult life
   with money. Prediction: β_wealth is no longer selected against (Z ≥ −1) in world B, while it
   stays negative in world A (disabled) as in F-004 — and young singles are no longer the poorest, so
   the age–wealth correlation among singles drops.
3. Intergenerational wealth persistence rises in B (parent–child wealth rank correlation > A).
4. Within couples, wealth correlation rises above ≈ 0 in B (the beginning of homogamy).

**Terms (gifts):** the symbols of the rule, one sentence each (the app's teacher says these).
- `ᾱ` — the mean altruism of the parents (a gene): how much their children count.
- `M / n` — the household's money per member.
- `K / n` — the household's possessions per member.
- `π` — the probability that all the household's adults die within the year.
- `ᾱπ` — the share of a kept coin's worth that is a gift to the children: altruism times the chance it is passed on.
- `m'` — the money kept: a kept coin may become a bequest, so old parents keep more.

In code: `lifecycle.leaving_gift(ᾱ, M, K, n)` = (ᾱ M / n, ᾱ K / n), called by the life-cycle system.

## A14. Education bought by parents (v2 step 5)
**Why (F-005):** parents' money bought only food and comfort, which barely change a child's
descendants, so altruism lost (Hamilton) and wealth did not matter in love. Education gives money a
channel to the next generation: tuition → diploma and skill → wage → resources and fertility.

**Levels.** E ∈ {0, 1, 2}: none; secondary (ages 15–18, T₁ = 3 years); higher (18–22, T₂ = 4 years,
the student stays in the parents' household, does not work and is not on the love market).
**Diploma premium** (permanent): the wage becomes
  w = w₀ (1 + κ_S S + κ_E E) (0.5 + 0.5 e),
and a school leaver starts work with skill S₀ + s_E E (a head start that fades as skill converges
to S*, A6 — the diploma premium does not fade).

**Tuition.** Each student costs the household c_E per day (secondary c₁, higher c₂), paid from the
household's money before the daily spending decision; it leaves the world (ledger flow "tuition").
**Credit constraint:** no loans — if the household cannot pay today, the student drops out (keeping
the levels already completed).

**Passing.** At the end of each school year the student passes with probability
  σ((I − I_th) / s_pass)
(I = intelligence); a failed year ends schooling at the last completed level.

**Decision (parents).** At 15 (for E = 1) and at 18 if E = 1 was completed (for E = 2), the parents'
household enrols the child with probability σ(ΔU_E / s_e), where, in present values (A12, A13),
  ΔU_E = ᾱ · λ̄ · κ_E w₀ ē · A(γ̄, R − a_E)                     the child's extra wage for a working life
       − λ · c_E · A(γ̄, T_E)                                    tuition paid by the parents
       − [E = 2] · ᾱ · λ̄ · w_child · A(γ̄, T₂)                   the wage the child does not earn while studying
- ᾱ, γ̄ = mean altruism and patience of the household's adults; ē = 0.75 (the effort factor
  0.5 + 0.5e at e ≈ 0.5); a_E = age at which the child would start working (18 or 22);
  w_child = w₀ (1 + κ_S S₀ + κ_E) ē.
- **λ̄ = the median shadow price of money among working households today**: the child's future
  extra income is valued at a typical adult's λ, while the tuition costs the parents their **own** λ.
  A rich household (low λ) finds tuition cheap; a poor one (high λ) finds it dear: wealth matters,
  without any rule saying "the rich educate their children". Only altruistic parents (α > 0) gain
  from the child's future at all.

**Predictions (before running; world with education vs F-005 world B without):**
1. Children of richer households (lower λ) are educated more; some intelligent children of poor
   households are not ("wasted talent").
2. Wealth persistence parent → child rises (rank correlation above the 0.02–0.06 of F-005).
3. α is no longer selected against (Z > −1), possibly upward: education is a gift that buys descendants.
4. β_wage and/or β_wealth rise compared with F-005 (a partner's resources now pay off for children).
5. Couples become correlated in wealth/education (homogamy above F-005's ≈ 0.05).
6. A Mincer-like return: each level raises wages by about κ_E / (1 + κ_S S̄) ≈ 15–20 %.

**Terms (school):** the symbols of the rule, one sentence each (the app's teacher says these).
- `P_pass` — the probability of passing a school year.
- `I` — intelligence, a trait.
- `I_th` — the intelligence at which a student passes half the time.
- `s_pass` — how sharply passing depends on intelligence.
- `ΔU_E` — how much enrolling the child is worth to the parents, in present value.
- `ᾱ` — the parents' mean altruism: only altruists gain from the child's future.
- `λ̄` — a typical working household's value of money, used for the child's future wage.
- `λ` — the parents' own value of money: the poorer, the dearer the tuition.
- `κ_E` — the wage premium of one diploma level.
- `c_E` — the tuition per day.

## A15. Personal luck (option, D-020)
Every random event of a day compares a uniform number u with a probability. With
`sim.luck: stream` (the default) all the u's come from one sequence, in the order they are asked
for. With `sim.luck: personal` each person carries their own dice:

  u(i, s, t) = hash(seed, dice, s, t, κ_i) / 2^64  ∈ [0, 1)

- **κ_i**, the person's key: hash(founder's number) for a founder, hash(κ_mother, birth rank) for a
  baby. It does not depend on how many people exist, only on the line of descent.
- **s**, what the draw is for: work, death, birth, sex, school, the search for a partner.
- **t**, the day. The hash is SplitMix64, so u needs no memory.
- **Meetings** depend on two people. The pair's hash q(i, j, t) ranks the singles; the searcher meets
  the n_meet smallest, a uniform draw without replacement. The taste noise ε_ij ~ N(0, 1) comes from
  two pair hashes (Box–Muller: √(−2 ln(1−u₁)) cos 2πu₂). The day's order of searchers is the order
  of their u's.
- **Genes:** a baby's Mendelian draws come from a generator seeded with hash(seed, dice, κ_baby).
- **Founders** are drawn from the one sequence in both cases: same seed, same founders.
- **`sim.dice`** (0, 1, 2…): same founders, other dice. Two worlds with different dice are twins by
  birth and strangers by luck: the baseline of any twin comparison.

The laws do not change: each u is still uniform and independent of the others. What changes is the
**coupling** of two worlds. For an outcome of variance σ² in each world and correlation ρ between twins,

  Var(X′ − X) = 2σ²(1 − ρ)

so the closer the twins stay, the fewer seeds show the effect of a rule. Twins still separate: a
probability p moved to p′ changes an event only when u falls between them (probability |p′ − p|),
but each changed event moves other people's probabilities (food price, the pool of singles).

**Checks.** (1) `stream` reproduces past histories exactly; (2) two worlds with the same config are
identical; (3) a person added, removed or changed moves nobody else's u; (4) over paired seeds, births, deaths,
population, happiness and wealth inequality agree between the two lucks (`analysis/luck_check.py`,
paired |t| < 3 for each).

## A16. The village hall (option, D-027)
**Why:** the game The Mayor (`mayor/`) needs money to spend, so somebody must tax. `village.enabled: false`
is the default: no rule below exists and every history stays the same, number for number.

**Tax.** Every day the hall takes a share τ of each wage; pensions are not taxed:
  take-home pay = (1 − τ) w,   R = τ Σ_i w_i.
Workers know it. Wherever a decision values a *worker's* wage, a coin earned is worth (1 − τ) λ: the two money terms of U(e) in
A6 (so also the split of care and the cost of a child, A12), and the wages a diploma brings or delays (A14).
With C9.3's notation the best effort solves
  (1 − τ) λ g(e*) + j / (1 + j e*) = ω_F k / (1 − k e* + ε).
**Two forces.** 1 − τ pulls effort down; but the home is poorer, so λ rises and pushes it up. When the money
leaves the village the two nearly cancel. When it comes back as help, λ stays low and only the first is left: people ease off.

**Spending.** The mayor sets two shares of all wages W = Σ_i w_i: b_land and b_help. Then each day, with T the hall's coins:
  T ← T + (τ − b_land − b_help) W − (r / 365) max(0, −T).
What is not spent stays in the hall: T > 0 is the **grain store**. What is overspent is borrowed: T < 0 is **debt**, at interest r per year.
- **Land:** with ℓ the people the cleared land already feeds, ℓ ← ℓ + b_land W / c(ℓ), c(ℓ) = c_land (1 + s_land ℓ / N_ref), and
  N_ref + ℓ takes the place of N_ref in the price of food. The best fields are cleared first (Ricardo), so each person more costs more:
  X coins in all feed ℓ = (N_ref / s_land)(√(1 + 2 s_land X / (c_land N_ref)) − 1) people, a square root in the long run.
- **Help:** B = b_help W raises the poorest homes to one level L, like water filling a valley:
    g_h = n_h max(0, L − m_h / n_h),   Σ_h g_h = B.
  Since every home under L ends at L, no other way of sharing B lifts the poorest home higher.

**Harvest.** Each year has a quality q: q = q_bad with probability p_bad, else 1. The price of A10 becomes
  p = p₀ (N / (q (N_ref + ℓ)))^η.
q is drawn from hash(seed, dice, year), so twin worlds have the same weather.
**Grain store.** In a bad year the hall pays the difference with the price of a normal year, p_n = q^η p, for one ration
per person, while it has coins:
  p_food = p − min(max(T, 0), N (p − p_n)) / N.

**Bankruptcy.** Let Y be a year of wages (a moving average of W over a year, times 365). When T < −D Y nobody lends any more:
the event `bankrupt` is logged once. The engine goes on; the game stops there. In years of wages, the debt d = −T / Y follows
  d′ = r d + (b_land + b_help − τ),   so   d(t) = ((b − τ) / r)(e^{r t} − 1) from d = 0,
if wages stay the same: a gap of 10 % of wages reaches D = 1 after ln(1.5) / 0.05 = 8.1 years. A debt stops growing only when τ ≥ b + r d.

**Books.** The hall's coins are outside the homes' ledger (A9), which gains two flows: `tax` (out) and `help` (in). The hall
has its own balance, checked with the other invariants: T = taxes − land − help − bread − interest. In a household's year
(A9.1), Y is net of tax and includes help.

**Terms (village):** the symbols of the rule, one sentence each (the app's teacher says these).
- `τ` — the share of every wage the hall takes.
- `T` — the hall's coins: above 0 a grain store, below 0 a debt.
- `r` — the interest on the debt, per year.
- `b_land` — the share of all wages spent on clearing land.
- `b_help` — the share of all wages given to the poorest homes.
- `c_land` — the coins it takes to feed the first person more at the base price.
- `ℓ` — the people the cleared land feeds, on top of N_ref.
- `s_land` — how fast land gets dearer as the good fields run out.
- `L` — the level the poorest homes are raised to.
- `q` — the year's harvest, 1 in a normal year.
- `D` — the debt, in years of wages, at which nobody lends any more.

## A9. Accounting and invariants
Money is not conserved (open economy, D-002). Instead an exact **ledger** must hold every day:
  Δ(total money) = wages + pensions − food − comfort − tuition − estates lost (− tax + help, with a village hall: A16)
(inheritance and tax are transfers inside the world). Checked every day, along with:
money ≥ 0, h ∈ [0, h_max], F, S, traits ∈ [0,1], couples symmetric, every living person in a living
household, every living household non-empty, dead people in no household, children's parents
exist, inheritance distributes 100% of an estate.

### A9.1 A household's year (app panel Z5)
The ledger above adds up the whole world. The same count, for one household over one year, says where
its money went. No rule changes: these are sums of flows that already exist, so the same seed gives
the same history. For a household alive at the end of the year:

  m₁ = m₀ + Y + X + B − F − C − T − G

**Terms (a household's year):**
- `m₀` — the money in the house when the year begins (0 for a home founded during the year; the
  founders' endowment in year 0).
- `Y` — earned: wages and pensions of the members.
- `X` — inherited: shares of estates, and of the inheritance tax when τ > 0.
- `B` — brought: the money that comes in with a person. The gift a child leaves home with (seen from
  the new home), or the money of the household that moves in when a couple forms.
- `F` — food, split into `F_c`, what the minors ate, and F − F_c, what the adults ate.
- `C` — comfort bought. It is shared by everybody in the house, so it is not split by person.
- `T` — tuition.
- `G` — given to children who leave home (A13).
- `m₁` — the money left when the year ends.

F_c = Σ_days p_food Σ_minors q_i, with q_i the units member i ate that day and p_food that day's price.
**What the children cost** is F_c + T. It is a lower bound: it leaves out their share of comfort and the
wages not earned while caring for them (A12).
**Saved** over the year is s = m₁ − m₀. It can be negative.

Why B is needed: a home changes members. When a couple forms, one household absorbs the other, whose
row disappears. The absorbed money is B for the one that stays, and what the other earned and spent
before that day is not in its year. A household dissolved during the year has no row at all.

Goods (K) stay outside the count, as in A9: only money is balanced.

**Check:** |m₀ + Y + X + B − F − C − T − G − m₁| ≤ 1e-7 · max(1, m₀ + Y + X + B) for every living
household at each yearly snapshot (`invariants.check_household_year`). A broken balance is a bug, like the ledger's.

**Seen in a prototype** (60 years, N0 = 500, seed 42; so not predictions): the largest error after
year 0 is about 1e-11 coins; every existing column is identical bit for bit; `yearly.parquet` grows by 8 %.
From year 10 on, food takes 46 % of what is earned (16 % is the minors' food), comfort 53 %, tuition 0.9 %,
gifts under 0.1 %. In homes with children, 47 % of the food is theirs. Almost nothing is saved.

---

# Part C — v2 design: evolution of character, love and children (in progress)

Goal (owner, 2026-11-30): behaviours such as "people pair with people of their own milieu" or
"parents sacrifice for their children and leave an inheritance" must **emerge**, not be coded.
Principle: **we code perception, not opinion.** People can perceive things (a candidate's
wealth, wage, happiness, age, character); how much they *care* about each is a gene, centred on
0 at the start. Differential reproduction then shapes the genes. Evolution rewards only
**descendants** — not happiness, not wealth — which is itself something to study.

Steps (each with its prediction checked before the next):
1. **Genome + measuring selection** (implemented: A2 and the Price equation below).
2. **Malthusian limit** so that success is relative and the population stays bounded.
3. **Children as a decision** (desire δ, altruism α, care fatigue, gifts, bequests).
4. **Two-sided love market** (preference genes β, pickiness θ) and the A/B experiment.

## C1. Measuring selection: the Price equation
For a gene z and a cohort of parents with fitness w_i (number of children reaching 18):
  Δz̄ = Cov(w, z)/w̄  +  E(w · Δz)/w̄
Δz̄ = mean gene of the children (each child counted once per parent) − mean gene of the parents.
First term = **selection** (do carriers of high z have more surviving children?); second term =
**transmission** (mutation, and the partner's gene: with random mating it is ≈ 0 on average).
The identity is exact; the code checks it. Selection gradient (Lande–Arnold): β_z = Cov(w/w̄, z)/Var(z).

### C1.1 What the digest measures, generation by generation (app milestone M5)
Written once per run by `analysis/digest.py` (files `digest/genes.parquet`, `gradients.parquet`),
with the functions of `analysis/evolution.py` (one place for the math). Parameters: `digest.*`
in `config/app.yaml` (PARAMETERS.md Part C).

**Generations.** Cohort k = the people born in [t_k, t_k + L) (L = `gen_years` = 30) who reached
18 (a `leave_home` event, or already 18 when first seen); t_0 = the first birth year, so the
founders are generation 0. A cohort counts only if its children had time to reach 18
(t_k + L ≤ end − 60) and it holds at least `min_cohort` people. Within cohort k, for parent i:
- w_i = number of i's children who reached 18 (fitness);
- n = cohort size, w̄ = mean of w, Var w = (1/n) Σ (w_i − w̄)²;
- for a gene z: z̄ = mean of z, V = (1/n) Σ (z_i − z̄)² (moments of the cohort itself, not estimates
  of a larger population: the cohort *is* the population).

**Price split, term by term.** With Δz_i = (mean gene of i's counted children) − z_i (0 if w_i = 0):
  S = Cov(w, z)/w̄  (selection),   T = E(w · Δz)/w̄  (transmission),   Δz̄ = S + T,
and Δz̄ = (Σ_i Σ_{c child of i} z_c)/(Σ_i w_i) − z̄ (a child whose two parents are both in the
cohort is counted twice, once per parent). The identity holds to rounding error.

**Is S more than chance?** If w were independent of z (no selection), S would be a mean of n
products with standard error
  se = √(Var w · V / n) / w̄,   so   z = S / se   (a z-score for this generation).
Over the K generations the S_k are nearly independent (different parents), so they add up:
  Z_g = Σ_k S_k / √(Σ_k se_k²).
|Z_g| ≥ `z_flag` (= 3, owner's choice) flags gene g as selected: three standard errors happen by
chance about once in 370 genes.

**Drift funnel.** Under pure drift each parent passes a given gene copy to c_i ~ Binomial(w_i, ½)
of its counted children, so the effective size of generation k is (haploid Wright–Fisher with
variable family size)
  N_e = n · E[c]² / Var c = n · (w̄/2)² / (w̄/4 + Var w/4),
and the mean of a neutral gene walks with Var(z̄_{k+1} − z̄_k) ≈ V_k / N_e,k. After k generations
  D_g(k) = z̄_k − z̄_0   stays within ±2σ_k,   σ_k = √(Σ_{j<k} V_j / N_e,j),
about 95 % of the time (σ_0 = 0: the funnel opens from the founders). The **effect against
drift** of gene g is r_g = |D_g(K−1)| / (2σ_{K−1}), "times the drift band": above 1, the mean left
the funnel.

**Joint gradients (Lande & Arnold 1983).** Genes travel together (drift, assortative mating), so a
gene can look selected only because it rides with a selected one. In each generation, regress
relative fitness on every gene at once:
  w_i / w̄ = a + Σ_g β_g x_ig + e_i,   x_ig = (z_ig − z̄_g) / √V_g   (standardised in the cohort),
by ordinary least squares. β_g = change of relative fitness for one standard deviation of gene g,
the other genes held fixed (direct selection); its standard error comes from s²(XᵀX)⁻¹ with
s² = RSS / (n − G − 1) (G genes, one intercept); t_g = β_g / se_g; R² = share of the variance of
w/w̄ that all genes together explain. A gene with V_g = 0 is left out of that generation's fit.

**Verdicts (the findings' flags).** A gene with |Z_g| ≥ `z_flag` gets the claim "gene g was
selected (for or against)", *supported*; the others share one claim, "they stay within drift",
also *supported* when each |Z_g| < `z_flag`. Both are *not testable yet* when fewer than 2
generations count.

**Breeding bench (app Z2).** No new rule: the children of two chosen parents are `breed_n` draws of
A2's own `genetics.inherit` with the run's μ and σ_m, from a generator seeded with `breed_seed`
(the same parents always give the same children). The look-alikes are the 5 people of the C5.5
population whose 7 traits are nearest (Euclidean distance) to the children's median traits.

## C2. Malthusian limit (step 2) — implemented, see A10.

## C3. Children (step 3)
- Desire δ, family need, birth decision and care fatigue: **implemented in A12 (step 3a).**
- **Love need** for people in a couple, weight from W (gene) — not yet.
- **Altruism α**: **implemented in A13 (step 3b).**

## C4. Love (step 4) — implemented, see A11.

## C5. Predictions written before coding
1. α and δ rise from a random start; lines with α ≈ 0 die out.
2. Pickiness θ converges to an intermediate value.
3. β_wealth becomes positive only in a world where parents' resources help their children
   (world B, not world A), and only after α has risen.
4. Wealth correlation within couples rises over generations; mobility falls (dynasties appear).
5. The character with the most descendants is not the happiest.
6. With care fatigue: births get spaced, couples are worth more than singles, and the
   partner with the lower wage takes more of the care.

### C5.5 How prediction 5 is tested (digest `winners.parquet`, app panel P3)
**Who.** People born in [burn, end − 60] who reached 18 (burn = the summary's burn-in, so their
lives and their children's childhoods are inside the run): n people. For each:
- descendants w_i = children who reached 18 (as in C1.1);
- wealth R_i = mean over i's adult years (age ≥ 18) of i's within-year rank of money_pc + K_pc
  among everyone alive (0 = poorest, 1 = richest; the wealth of the Gini, A9);
- happiness H̄_i = mean of H over i's adult years.

**Winners.** For each criterion c the winners W_c are the m = round(q·n) people with the highest
value (q = `winners_top` = 10 %); ties at the cut are broken at random (seed `tie_seed`), so a
tie never favours an id.

**Their character.** For each trait T = σ(g) (I, D, A, W, P, C, G), the winners' shift in standard
deviations of everyone:
  d_c,T = (mean of T over W_c − mean of T over all) / sd(T over all),
  se = √((n − m) / (m (n − 1)))   (the s.e. of the mean of m people drawn at random from the n, in sd units).
|d| > 2 se says the winners of c have a different character from the rest.

**Are the winners the same people?** Overlap O_c,c' = |W_c ∩ W_c'| / m: about q if the two criteria
were independent, 1 if the same people win both. Spearman ρ between the criteria (correlation of
ranks, ties sharing their mean rank) says the same over everyone, not only the top.

**Verdict (the z-rule of C5.6).** Read the prediction as "having many descendants does not go with
being among the happiest": the descendants' winners are among the happiest *less often than chance*.
If the two criteria were independent, the m descendants' winners would be m draws without
replacement from n people of whom m are happiness winners, so |W_d ∩ W_h| is hypergeometric:
  mean = m·c,   variance = m·c(1 − c)·(n − m)/(n − 1),   with c = m/n (the chance overlap, ≈ q).
Divided by m, the overlap O = |W_d ∩ W_h| / m has mean c and
  se_O = √( c(1 − c)(n − m) / (m (n − 1)) )
(the (n − m)/(n − 1) is the finite-population correction: drawing all n people would leave no noise).
The effect, signed so that the prediction says e > 0, is
  e = c − O_descendants,happiness,   z = e / se_O,
and the verdict follows C5.6: *supported* when z ≥ `z_flag`, *refuted* when z ≤ −`z_flag` (the
people with the most descendants are clearly *more* often among the happiest than chance),
*undecided* between; *not testable yet* when n < `min_cohort`. Spearman ρ (above) is reported
next to it in the card's text. (Until 2026-12-04 the rule was "supported when O < ½": it compared
O with a fixed share instead of with chance, so it almost never refuted.)

### C5.6 How the other predictions are tested (digest `hypotheses.parquet`, app panels P5 and P6)
Every prediction of C5, of A11 (love) and of `ANALYSIS.md` (hypotheses) becomes one **test**: a
function of the run's logs that returns an effect e, its standard error se, the score z = e / se,
and a verdict. Written by `analysis/hypotheses.py`, one function per test, read by one detector
(`analysis/detectors/hypotheses.py`). Parameters: `hypotheses.*` and `digest.z_flag` in
`config/app.yaml`.

**One verdict rule for all.** Each test is written so that the prediction says "e > 0". Then
- *supported* when z ≥ z_flag (3): the effect is in the predicted direction and three standard
  errors away from none;
- *refuted* when z ≤ −z_flag: the effect is clearly the other way;
- *undecided* when |z| < z_flag: this run cannot tell (a new verdict, shown like "not testable
  yet" but with its own word, so "the data cannot tell" is never confused with "nothing to test");
- *not testable yet* when the run lacks what the test needs (too few people: fewer than
  `min_cohort`; or the test compares two worlds, which a single run cannot do).
A test with two parts (a and b) is supported when both are, refuted when either is, not testable
yet when neither can be tested, undecided otherwise (a part this run cannot test next to a
supported one leaves the test open). Why a z-score and not a p-value: it is the same "times the noise" language as the
genes' Z of C1.1, and a sign tells the direction.

**Independence.** A person appears in many years; treating person-years as independent would
shrink se about √(years) times too much. So every test below uses **one observation per person
(or per couple, per household)**: the mean of its values over the years that count.

**C5.1 α and δ rise.** e = the pooled selection score of C1.1, Z_g, for g = altruism and then
g = d_child (two parts; se = 1 since Z is already a z-score). The second half of the sentence
("lines with α ≈ 0 die out") needs the lineage of every founder: it waits for M8 (The people).

**C5.2 θ settles at an intermediate value: stabilizing selection.** In each generation k of C1.1,
regress relative fitness on the standardised pickiness x = (θ − θ̄)/sd(θ) and its square:
  w_i / w̄ = a + β x_i + (γ/2) x_i² + e_i   (OLS; Lande & Arnold's quadratic gradient γ).
γ < 0 means fitness is highest at an inside value x* = −β/γ (the curve bends down): too picky
and not picky enough both leave fewer children. Pool the generations by inverse variance:
  γ̂ = Σ_k γ_k / se_k² / Σ_k 1/se_k²,   se = 1 / √(Σ_k 1/se_k²).
e = −γ̂ (the prediction says γ < 0). Part b: the optimum lies inside the last generation's range,
q5 ≤ x* ≤ q95 (a check, reported in the text; not a z-score).

**C5.3 β_wealth becomes positive only in world B.** Compares two worlds (with and without
parents' resources helping their children): *not testable yet* in one run (it needs two worlds: M11's Atlas).
The run's own Z of b_wealth is reported in the card's text.

**C5.4 Dynasties appear.** Eras of `mobility.era_years` (100) years, as in ANALYSIS.md.
- a. *Wealth correlation within couples rises.* For each couple formed (`pairs.parquet`: the two
  partners' wealth per member of their households just before pairing), Spearman ρ of the two
  wealths among the couples of an era (the era of the year the couple formed; an era with fewer
  than `min_cohort` couples is skipped, and the first and last remaining eras are compared). With Fisher's z(ρ) = atanh ρ, se ≈ 1/√(n − 3):
  e = z(ρ_last era) − z(ρ_first era),   se = √(1/(n_first − 3) + 1/(n_last − 3)).
- b. *Mobility falls.* The rank slope of `mobility.json` (child's rank on parents' rank), last era
  minus first era, se = √(se_first² + se_last²) from the two OLS fits (the slope's se is added to
  `mobility.json`). Eras with too few pairs are skipped; fewer than two eras → not testable yet.

**C5.5** is tested as written above (winners), with the same verdict rule: e = c − O, z = e / se_O.

**C5.6 With care fatigue…** three parts, three cards:
- a. *Births get spaced.* "With" compares two worlds: *not testable yet* (M11's Atlas).
- b. *Couples are worth more than singles.* Adults 25–60: each person's mean H over the years in a
  couple and over the years single (people with both kinds of years). e = mean of the paired
  differences, se = their sd / √n (a paired comparison: each person is their own control, so
  character does not bias it).
- c. *The partner with the lower wage takes more of the care.* Couple-years with a child under
  a_care in the household and both partners working (wage_mean > 0 that year; years with equal
  wages are left out: there is no lower-wage partner); for each couple, the share of its years in
  which the lower-wage partner has the higher care_mean (equal care counts ½); s = mean over
  couples of that share. Under "care
  does not follow wages" s = ½: e = s − ½, se = sd of the couples' shares / √n.

**A11 (love) predictions.** 1. β_age negative: e = −Z_b_age (C1.1). 2. Couples similar in age:
e = mean |age_a − age_b| of the first era minus the last era's (se = √(sd₁²/n₁ + sd₂²/n₂); eras of
the year the couple formed, skipped below `min_cohort` couples, as in C5.4 a).
4. β_wealth and β_wage stay weak: supported when |Z| < z_flag for both, refuted when either is
beyond (this is a "no effect" prediction: its verdict word is "within drift" when supported).
5. β_happy and β_similar drift: the same "no effect" test (each gene is one part, e = Z_g, se = 1).
3 is C5.2 (its row on the board repeats C5.2's numbers). 6 (fertility dips then
recovers) waits for a test of shape over time (later).

**ANALYSIS 1: the poor work harder, because money is worth more to them.** Two parts, one for each
half of the sentence. Worker-years: adult_age ≤ age < retire_age with a wage that year.
- a. *The poor work harder.* One point per person: x = mean within-year wealth rank (0 poorest,
  1 richest), y = mean effort. OLS y = a + b x: e = −b (the prediction says effort falls with wealth),
  se = OLS se of b.
- b. *Because money is worth more to them.* The effort rule (A6) weighs the wage by the household's
  shadow price λ. Each person is compared with themselves, as in C5.6 b:
  - the worker-years with no care load (`care_mean` = 0);
  - need ν = the within-year rank of `lambda_mean` among that year's workers (all of them, with or
    without care);
  - ν and effort each lose their mean over the kept worker-years of the same whole age;
  - for a person with at least 2 · `hypotheses.need_min_years` kept years, sorted by ν: d = mean
    effort of the upper half minus mean effort of the lower half (the middle year of an odd count is
    left out);
  - e = mean of d over the people, se = sd(d) / √n.
  A run with no λ or no care logged, or fewer than `min_cohort` such people: *not testable yet*.
- **Why the same person.** Discipline raises effort (0.87 sd per sd, F-010) and wealth together, so
  between people the rich work more. At the same character the sign of part a flips (below).
- **Why the same age.** The young have more need and more reason to build skill (Γ in A6).
- **Why no care load.** A young child raises the need for money and adds a care load that tires
  (A12), and care crowds paid effort out. Over all the years part b is the sum of the two.
- **What the prototype had shown** (2026-12-22, every one of the 258 runs on disk, before this was
  written, so none of it is a prediction):
  - a is refuted in 239 runs, undecided in 16, supported in 3;
  - a with the seven traits held fixed (effort on wealth rank and the traits) is supported in 258;
  - b over all the years is supported in 247 and refuted in 8: worlds with a doubled care load, a
    doubled Gompertz slope or half the weight of rest;
  - b as written above is supported in 258, with d from +0.05 to +0.18 and z from 30 to 113.
- **Limits.** Partners share λ, so their two d are not independent: z is overstated by at most √2.
  Part b speaks for the years without a child to care for (61 % of the worker-years in the default
  world); the card gives the all-years d beside it.
- **The verdict** follows the rule for two parts: where a is refuted the test is refuted. The poor do
  not work harder in this world, although need makes each person work harder.

**ANALYSIS 2: head starts fade when skill does not compound, and persist when it does.** The head start is the skill a
diploma gives on the first day of work, S_start = S₀ + s_E E (A14).
- **What the rule says.** With constant effort e, a small gap between two skills shrinks, close to the long-run skill,
  at the yearly rate
    α = 0:  L e + δ_S (1 − e),        α = 1:  L e − δ_S (1 − e)   (when L e > δ_S (1 − e)).
  With L = δ_S = 0.3 and e = 0.8 half of a gap is gone in 2.3 years, against 3.9 years. With α = 1 the gap first grows,
  because more skill learns faster while S is far below its long-run value S* = 1 − δ_S (1 − e) / (L e). That value does
  not depend on the start. So a head start never lasts forever for 0 ≤ α ≤ 1, and "persist" can only mean "for long".
- **What is left.** Everyone who left home after the burn-in, read τ whole years after leaving (`leave_home` event):
    S_i(τ) = c + ρ(τ) · S_start,i + a · x_i + Σ_T b_T · T̃_i + noise,
  with x the exact time since leaving and the seven traits standardised. ρ(τ) is the share of the head start that is
  left. Its se adds the residuals of one family (one mother) before squaring.
- **The test.** ANALYSIS.md says "within a few years": τ = `hypotheses.head_start_years` = 5, and the question is
  whether half is left. One run has one α, so it tests the half of the sentence that speaks of its own world:
    α = 0:  e = ½ − ρ(5)  (it fades),        α > 0:  e = ρ(5) − ½  (it persists),        se = se of ρ(5).
  It is one row, not two parts: a part that a run can never test would leave every run undecided.
  A run with no diplomas, no `leave_home` event, no trait logged, or fewer than `min_cohort` such people: *not testable
  yet*.
- **The horizon decides the verdict for α > 0**, so the card also gives ρ at the years `hypotheses.head_start_shown`.
- **What the prototype had shown** (2026-12-22, every one of the 258 runs on disk, before this was written, so none of it
  is a prediction):

  | α | runs | mean ρ(5) | mean ρ(20) | verdict at 5 years |
  |---|---|---|---|---|
  | 0 | 212 | 0.04 | −0.08 | 212 supported |
  | 0.25 | 6 | 0.19 | −0.08 | 6 refuted |
  | 0.5 | 22 | 0.50 | 0.06 | 20 undecided, 2 refuted |
  | 0.75 | 6 | 0.91 | 0.12 | 6 supported |
  | 1 | 12 | 1.20 | 0.55 | 12 supported |

- **Limits.** Diplomas are not drawn at random: the parents' money and the pupil's intelligence decide them. The traits
  held fixed remove the second, not the first. Effort is not held fixed, so ρ includes what a diploma does to effort.
  The head start in wealth of a rich home is another question (F-011).

**ANALYSIS 5: Engel's law and a concave money–happiness curve.**
- a. *Engel.* One point per household: f = Σ food / Σ income over its years, x = ln(mean income
  per member) (households with a positive income). OLS f = a + b x: e = −b.
- b. *Concave.* One point per adult: H̄ and the mean wealth per member relative to that year's
  median, r̄ (years whose median is 0 are left out). OLS H̄ = a + b r̄ + c r̄²: e = −c (a curve that flattens has c < 0). Reported too:
  R² of H̄ on ln r̄ against R² on r̄ (the log fits better if the curve is ≈ log).

**ANALYSIS 6: rich but unhappy.** The people of C5.5, one point each. Lifetime happiness H̄ and
wealth rank R are each regressed on the seven standardised traits together, as in ANALYSIS.md
"Character and work" (`character.directions`):
  Ỹ_i = Σ_T b^Y_T · T̃_i + noise,   Y = R then H̄.
- a. *The ambitious get rich.* e = b^R_A, ambition's coefficient on the wealth rank; se = its OLS se.
- b. *And stay unhappy.* e = −b^H_A, minus ambition's coefficient on lifetime happiness.
Fewer than `min_cohort` people, or a run with no ambition gene: *not testable yet*.
- **Why the seven traits together.** Traits correlate by chance in a finite population (up to 0.11 in
  the 300-year runs, where independent traits would give 0.02), and discipline is worth three times
  what ambition is. In a slope on ambition alone, discipline's effect leaks in. Measured on the 45
  distinct 300-year runs on disk (2026-12-22): the z of the two traits no rule reads (W and C) have a
  spread of 1.23 with one trait at a time and 0.98 with the seven together. Clustering the se by
  family leaves 1.19: the leak is a bias, not a noise.
- **What it does not test.** The sentence of ANALYSIS.md also says "comparing people" and "simple, warm
  people with modest means are among the happiest". Envy needs neighbours (A4: θ = 0, not built) and
  warmth is read by no rule (A2), so neither is tested, and the card says so.
- **Part a is partly written in the rules.** Wealth is money plus possessions, and ambition raises the
  weight of comfort (A2), so the spending rule (A5) buys more possessions. The wealth rank is kept
  because it is the wealth of C5.5 and of every panel.
- **Prediction for the reference run** of `verify-lifesim findings` (150 years, 1000 founders, seed 42),
  written 2026-12-22 before running it: *supported*. Its cohort is about 600 people, born in years
  60 to 90, which gives an expected z near 3.9 for each part against a threshold of 3, so *undecided*
  on one part would be no surprise.
  **Result** (same day, 531 people): a *supported*, b = +0.206, z = +5.4; b *undecided*, b = −0.113,
  z = +2.9. The whole test is *undecided* on that run: the prediction missed by 0.1 of z on part b.

**The other hypotheses of ANALYSIS.md** (3, 4, 7, 9; 8 is gone with sectors, D-002) are
listed on the board as *not testable yet*, each with what it waits for (an experiment between
worlds, or a test not written yet), so the board shows every prediction ever made.

## C6. Theory against the runs (app T7)
A few rules have a closed-form prediction. The app draws it under what the runs of the current
world did (one faint line per seed), so the owner sees where the formula holds and where it
breaks. A prediction is a pure function of the run's config, plus, when the theory needs one, a
quantity the run measured (named below). Nothing is fitted to the runs.

**1. Neutral gene variance (genes, A2 and C1.1).** For a gene that does not change the number of
children, one generation of haploid copying loses a share 1/N_e of the variance by drift (the
children copy a finite sample of the parents) and mutation adds μσ_m² (a mutation happens with
probability μ and adds a variance σ_m²):
  V_{k+1} = V_k (1 − 1/N_e,k) + μ σ_m²,
- V_k — the variance of the gene in generation k (the digest's cohort variance, C1.1);
- N_e,k — the effective size of generation k, measured by the digest (C1.1, from the spread of
  family sizes): the run supplies it, the formula does not guess it;
- μ, σ_m — the mutation probability and size of the run's config (A2).
The predicted path starts at the founders' measured V_0 and follows the recursion. Its fixed
point is V* = N̄_e μ σ_m², with N̄_e the harmonic mean of the N_e,k (drift multiplies the
factors (1 − 1/N_e,k), so the harmonic mean is the right average). Why this shape: a geometric
approach to V* with a relaxation time of about N_e generations — with N_e ≈ 800, μ = 0.02 and
σ_m = 0.2, V* ≈ 0.6 and ten generations move V by about 1 % of the gap, so the prediction is
"nearly flat, very slowly down towards V*". What the runs show: V_k of the two dormant genes W
and C (A2: inherited, used by no rule, so truly neutral), one line per seed and gene.

**2. Malthusian population (food_price, A10).** With η > 0 the population stops growing where the
food price p* makes the net reproduction rate 1; inverting p = p₀ (N/N_ref)^η gives
  N* = N_ref · (p*/p₀)^{1/η}.
A10's estimate of the positive check gives p*/p₀ between 1.5 and 1.7 (app parameter
`theory.p_ratio`), so the prediction is a band N_ref·1.5^{1/η} … N_ref·1.7^{1/η}. It was derived
for births that ignore money (ζ = 0, random births); with births decided by the couple (A12) the
band is the old estimate, and the board shows how far it holds. With η = 0 there is no limit and
no prediction. What the runs show: the population N(t) of each seed, year by year
(`digest/yearly_totals.parquet`).

**3. Gompertz survival (mortality, A7).** In a stationary population (constant births) where
nobody starves, the dead of a year are spread over ages like the lifetimes, so the share of the
dead who reached age a equals the survival curve
  S(a) = exp(−(a_G / b_G)(e^{b_G a} − 1)).
What the runs show: among the deaths after the burn-in (`summary.burn_share`, as the summary), the
share who died at age ≥ a, per seed (`events.parquet`, type `death`, value = age). Starvation
pulls the runs below S(a) at working ages; a growing population has relatively more young dead,
a shrinking one more old dead. A run whose logs were deleted has no events: its line is missing.

## C7. The ripple: one pass along the arrows (app T5)
**Question.** "If I move this parameter, which other rules shift, and which way?" — answered
without running a world, by recomputing each downstream rule **once**, for one typical person.

**The graph.** One node per rule; an arrow A → B when a variable A writes is read by B (the
registry's inputs and outputs, checked against the systems' READS / WRITES: the meadow's paths,
T1). It has cycles (effort → fatigue → effort, spending → hunger → spending).

**The typical person of the run** (the starting values x⁰). In the shown year, the people of
working age (18 ≤ age < R) of the run's `yearly.parquet`; each variable is the median of its
column over them, taken separately (a "median person", not a real one):
- hunger h, fatigue is not logged (it starts at the steady state F* of the fatigue rule, capped at 1), skill S,
  effort e, care t, wage w_med, value of money λ, age, the seven traits, the genes of desire,
  altruism, taste for wealth and pickiness, diploma E (rounded);
- the household: size n (rounded, ≥ 1), money m, possessions K = κ·n with κ the median of K_pc,
  aspiration a, income per day y⁰ = hh_income_year / 365, food eaten per member and day
  φ⁰ = hh_food_year / (365 · p · n), children born n_c;
- the world: food price p (the year's mean, `yearly_totals`), population N (the year's), N_e of the
  last generation of the digest (C1.1; 1000 when there is none).

**One measure per rule** y_k = f_k(cfg, x), computed by the model's own function (the same one the
rule's curve calls), and the variables it updates for the rules after it:

| rule | measure y at the typical person | updates |
|---|---|---|
| wage | wage w = wage(S, E, e) | wage; the day's money M = m + y⁰ · w / w_med |
| spending | λ of the household's day (one_household with M, K, a, p) | λ; φ = food bought per member |
| security | s_s(m / n, p) | – |
| hunger | hunger after 30 days eating φ, from h | hunger h |
| fatigue | steady fatigue F* = (f_work / r_rest) k (e + t) | fatigue F = min(1, F*) (the work system keeps F in [0, 1]) |
| mortality | chance of dying within the year at the age and hunger | – |
| food_price | p = p₀ (N / N_ref)^η | price p |
| happiness | H from the four satisfactions (h, F, K/n vs a, m/n) and e | – |
| comfort | s_c = (1 + κ) / (2 + κ + a) | – |
| love | chance of accepting a candidate of average features | – |
| children | chance of a birth within a year (A12 at λ, p, n_c) | – |
| gifts | money kept m′ by a parent of the typical age at λ (A13) | – |
| effort | expected effort Σ_e e · P(e) of the softmax (A6) | effort e |
| skill | skill after one more year at effort e, from S | skill S |
| school | chance of enrolling in secondary at λ (λ̄ = the year's median λ, kept) | – |
| genes | V* = N_e μ σ_m² (C6) | – |

The inequality-and-mobility notion is a measure of the run, not a rule: it is never recomputed.

**The order (one pass, no feedback).** Start at the rule s whose schoolroom holds the slider.
Order the rules by their distance from s along the arrows (breadth-first: s at 0, the rules it
feeds at 1, the rules those feed and not yet reached at 2, …; ties in the registry's order). Each
rule is computed **once**, at its first distance, reading the variables as they stand: updated by
the rules before it in this pass, else x⁰. An arrow back to a rule already computed is not
followed: there is no loop and no fixed point, so the answer is "the first-order effect of the
change, carried along the arrows once". Rules not reachable from s are not recomputed: they keep
their value, whatever the slider.

**Before and after.** The same pass is done twice from the same x⁰: with the run's config
(y⁰_k) and with the config moved by the sliders (y¹_k). So the comparison holds everything equal
except the parameter, and a rule upstream of s, or unrelated to it, cannot change. A parameter
that several rules read themselves (Φ is read by the wage, and through w₀ = Φ p₀ by effort,
children and school) moves each of them directly too, at its own place in the order. The shift of
rule k is the symmetric relative change
  r_k = (y¹_k − y⁰_k) / max(|y⁰_k|, |y¹_k|)   (r_k = 0 when both are 0),
bounded by ±1 when the sign does not flip and readable as a percentage. The hut shows ↑ when
r_k ≥ θ, ↓ when r_k ≤ −θ, and nothing in between ("no change"), with θ = `ripple.threshold`
= 0.01 (1 %). The room's own rule s gets its shift too. A state slider (the person on the
board) does not ripple: it changes one person, not the world.

## C8. The test tube: one household alone (app T6)
**Question.** "What does a day of this family look like under the real rules?" The owner builds
one household (adults, children, traits, money) and the **real engine** — `World` and every
system in its daily order, unchanged — runs that household alone for a few years.

**Initial conditions** (`founders.mode: household`, like D-014 these are not rules):
- one or two adults; two adults are a couple (a woman and a man, partners in one household);
  each with an age, the seven traits (gene g = ln(T / (1 − T)), T clipped to [0.01, 0.99]), skill
  S, diploma E; their other genes are 0 (desire, altruism, love tastes at ½);
- 0 to 6 children with their ages, living at home, the adults as mother and father; their genomes
  are drawn by the model's own `genetics.inherit` from the adults (one adult: from that adult
  twice) with the tube's seed;
- the household's money m and possessions K; the aspiration a = K / n, as the founders.

**What runs, what is frozen, and why the rules stay intact.**
- **The food price**: the market's population is frozen at N_m (`malthus.N_market`; empty in a
  normal world, where N is the number of people alive). A10 is unchanged, only its input is
  fixed: p = p₀ (N_m / N_ref)^η. By default N_m is the current run's population in the shared
  year, so the household faces that year's price; with η = 0 it is p₀. Without this, a household
  of four would make food almost free (N = 4 ≪ N_ref).
- **Work and pensions**: wages and pensions come from the outside economy (A6) and do not depend
  on how many people live: a household alone earns exactly what it would earn in the world.
- **The love market is switched off** (`pairing`): alone there is nobody to meet; the couple, if
  any, was formed before the tube.
- **Everything else runs**: needs, care, work, pension, education, spending, aspiration,
  happiness, mortality (Gompertz and starvation: someone can die), births (a couple can decide a
  child, A12), lifecycle (a child of 18 who is not a student leaves home: it then lives outside
  the tube, still simulated but no longer drawn or logged). Two rules read the world and see
  only this one: school enrolment's λ̄ (the median λ of working households) is the household's
  own λ, and an inheritance tax has no other household to go to.
- **Stops** after `testtube.years` years (3 by default, at most `testtube.years_max` = 10) or
  when nobody of the household is alive.
- **Checked**: the ledger every day and the invariants (A9) every day.

**Logged each day** (after every system ran): the food price; the household's money m,
possessions K, aspiration a, λ, the day's income, food and comfort spending; for each member
present: age, hunger after eating h, fatigue F, effort e, care t, wage, happiness H, school
level; and the day's events (births, deaths, leaving home, school, retirement).
**Reproducible**: one seed; the same household, seed and run give the same days.

## C9. Lessons: what follows from a rule (app, D-022)
A lesson takes a rule of Part A and works out, line by line, something it does not say openly.
**No rule changes here.** Each derivation below is a numbered list the app reads and shows one
line at a time: a sentence, then its formula in LaTeX. Its result is tested against the model's
own functions, so the algebra cannot drift from the code.

### C9.1 Food: how many people can the land feed?
Two results, from A3 (hunger), A10 (food price) and A6 (wage).

**Derivation (food.starve):** how long can someone eat too little?
1. Every morning hunger rises by r. — `h \rightarrow h + r`
2. Eating the share φ of a day of food takes back only φ·r. — `h \rightarrow h + r - \varphi\, r`
3. So each day leaves the same small debt behind. — `\Delta h = r\,(1 - \varphi)`
4. Starting from zero, the debts add up in a straight line. — `h_d = d \; r\,(1 - \varphi)`
5. Starving begins when the line reaches the threshold. — `d \; r\,(1 - \varphi) \ge h_{starve}`
6. Divide, and round up to a whole day. — `d^* = \left\lceil \frac{h_{starve}}{r\,(1 - \varphi)} \right\rceil`

- φ — the share of a day of food eaten each day, below 1 (at φ ≥ 1 hunger stays 0: no d*);
- d — days since the person last had enough; h_d — hunger after eating on day d;
- r, h_starve — the parameters `needs.r_h` and `needs.h_starve` (A3); the ceiling h_max is far above.

Why this shape: hunger has no recovery term, so a shortage never settles, it accumulates. **There
is no "a bit too little" that lasts**: halving the shortage 1 − φ only doubles the time. With the
default values, eating 80 % gives 18 days and 90 % gives 36. From day d* the starvation hazard of
A7 applies every day: it is the day the danger starts, not the day of death.

**Derivation (food.land):** when is the land full for one family?
1. A family of n needs n days of food every day. — `\text{cost} = n\, p`
2. It can pay as long as its wages W cover that. — `n\, p \le W`
3. So there is a highest price it can bear. — `p^* = \frac{W}{n}`
4. The price is set by how many people share the land. — `p_0 \left(\frac{N}{N_{ref}}\right)^{\eta} \le \frac{W}{n}`
5. Divide by the base price, then take the power 1/η. — `\frac{N}{N_{ref}} \le \left(\frac{W}{n\, p_0}\right)^{1/\eta}`
6. This is the largest population this family can live with. — `N^* = N_{ref} \left(\frac{W}{n\, p_0}\right)^{1/\eta}`

- W — the family's wages per day, Σ w(S, E, e) over those who work (A6); n — everyone who eats;
- W/(n p₀) — days of food each member can buy when food is at its base price;
- N_ref, η, p₀ — A10. With η = 0 the price never moves and there is no N*.

Why it matters: wages are anchored to p₀, not to p (A10), so a crowd makes every family poorer in
food without touching its coins. **The land is not full at one number: it is full at a different N*
for each family**, first for those with many mouths and low wages. With the default values, two
parents without a diploma (S = e = 0.7, w = 2.89 each) and three children have N* = 1,156; the
same couple with no child has 2,890. It leaves out savings, which let a family eat for a while above
its N*, and effort, which it can raise (A6).

**Checked in the world.** N > N* for a home is the same statement as: its income buys less than one
day of food per member. So for each home and year
  ρ = (income of the year) / (365 · n · p̄),   p̄ = the year's mean food price,
and the prediction is that **hunger appears where ρ < 1 and not above**. Measured on
`yearly.parquet`: a home is hungry when a member's `hunger_mean` is above 0; the share of hungry
homes is drawn against ρ, one point per bin, each world's seeds as whiskers. Kept: years after the
burn-in, homes present the year before with as many members (otherwise the income covers part of a
year, or n changed). Bins with fewer than `lesson.food.min_homes` homes are left empty.
Expected departures, both from what the formula leaves out: some homes below 1 are not hungry (they
eat their savings), and some just above 1 are (ρ is a yearly mean: it hides the bad months, and a
home also buys some comfort).
**Seen before this was written** (three worlds of 150 years, N₀ = 600, seeds 1–3): the share of
hungry homes is 40–70 % for ρ in 0.95–1, 23–43 % in 1–1.05, 7–11 % in 1.05–1.1, about 1 % in
1.1–1.2 and at most 0.4 % above. Fewer than 0.1 % of people live below 1: almost every family keeps
above it. The board is therefore a description, not a new test.

### C9.2 Money: what is one more coin worth?
Two results, from A4 (security) and A5 (spending).

**Derivation (money.coin):** how fast does a coin lose its worth?
1. Money kept makes one feel safer, less and less. — `s_s = 1 - (1 - s_{floor})\, e^{-x}, \quad x = \frac{m}{n\, m_{ref}}`
2. Happiness counts its logarithm, so a coin is worth the slope of that. — `v(x) \propto \frac{d}{dx} \ln s_s`
3. Take the slope. — `v(x) \propto \frac{(1 - s_{floor})\, e^{-x}}{1 - (1 - s_{floor})\, e^{-x}}`
4. Divide top and bottom by the exponential. — `v(x) \propto \frac{1}{\frac{e^{x}}{1 - s_{floor}} - 1}`
5. Compare with the first coin ever saved, at x = 0. — `\frac{v(0)}{v(x)} = \frac{e^{x} / (1 - s_{floor}) - 1}{1 / (1 - s_{floor}) - 1}`
6. Tidy up: this is how many times less the same coin is worth. — `\frac{v(0)}{v(x)} = \frac{e^{x} - (1 - s_{floor})}{s_{floor}}`

- m — money kept by the household, n its members; m_ref = N_sec · p_food (A4): N_sec days of food;
- x — savings in units of N_sec days of food per member; v(x) — what one more coin kept brings to ln H;
- s_floor — how safe one feels with nothing saved (`needs.s_floor`). At s_floor = 0 the first coin is
  worth infinitely more than any other and the ratio does not exist.

Why this shape: the exponential says safety fills up like a glass, the logarithm says a gain counts
in proportion to what one already feels. Together the worth of a coin falls faster than
exponentially at first, then by a factor e for every further N_sec days saved. With the default
values, a coin is worth 4.4 times less (2e − 1) to someone with 30 days of food saved than to someone
with nothing, and 13.8 times less at 60 days. ω_s and the horizon F_s of A5 multiply every v(x)
alike, so they cancel.

**Derivation (money.share):** why do the poor spend a larger share on food?
1. The best split is where one more coin is worth the same everywhere. — `v_{food} = v_{comfort} = v_{kept} = \lambda`
2. A missing meal is worth far more than anything else, so food is served first. — `v_{food} \gg v_{comfort},\ v_{kept} \quad \text{while hungry}`
3. But a full plate is enough: n members need n days of food, rich or poor. — `\text{food} = n\, p`
4. Divide by the money M they have. — `\frac{\text{food}}{M} = \frac{n\, p}{M}`
5. When M is too small to feed everyone, everything goes on food. — `\frac{\text{food}}{M} = \min\!\left(1,\ \frac{n\, p}{M}\right)`

- M — the money the household can use that day; p — the price of a day of food;
- each member wakes one day hungry (h = r_h), as in a home that ate enough the day before.

Why it matters: this is **Engel's law**, the oldest regularity of household budgets, and no rule
says it. It comes from one asymmetry: hunger can be filled, comfort and safety only fill up more and
more slowly. Three members with 5 coins at p = 1 spend 60 % on food; with 50 coins, 6 %.

**Checked in the world.** The same home-years as C9.1, with ρ the days of food its income buys per
member. If everyone eats enough and no more, the share of the income spent on food is 1/ρ. The board
draws the mean measured share per bin of ρ, seeds as whiskers, over min(1, 1/ρ).
Expected departure: near ρ = 1, homes that also buy some comfort or eat their savings.
**Seen before this was written** (the three worlds of C9.1): the two agree to 0.01 in every bin above
ρ = 1 (0.85 at 1.1–1.2, 0.54 at 1.75–2, 0.31 at 3–4); just below 1 the measured share is about 0.92.

### C9.3 Work: why do some people work harder?
Two results, from A6 (skill, effort) and A3 (fatigue).

**Derivation (work.skill):** where does skill settle?
1. Practice builds skill, faster when much is left to learn. — `\text{learned} = L\, e\,(1 - S)`
2. Coasting loses some of it. — `\text{lost} = \delta_S\,(1 - e)\, S`
3. Skill stops moving when the two are equal. — `L\, e\,(1 - S) = \delta_S\,(1 - e)\, S`
4. Put everything with S on one side. — `L\, e = S\,\big(L\, e + \delta_S\,(1 - e)\big)`
5. Divide. The starting skill is nowhere in the answer. — `S^* = \frac{L\, e}{L\, e + \delta_S\,(1 - e)}`

- L = L₀(0.5 + I) — learning speed; δ_S — how fast skill fades; e — effort, held constant;
- valid for `skill.alpha` = 0 (the default). With α > 0 the past matters more and S* has no such form.

Why this shape: the equation is linear in S, so whatever the start, the distance to S* shrinks by the
same fraction every year, L e + δ_S(1 − e) (about 30 % a year with the default values). **Skill
remembers a few years, not a childhood.** With I = 0.5, L = δ_S and S* = e exactly: seven tenths of
the full effort ends at a skill of 0.7.

**Derivation (work.effort):** how hard does someone choose to work?
1. A little more effort raises the pay, and each coin is worth λ. — `\lambda\, \frac{\partial w}{\partial e}`
2. It also builds skill, which raises every later pay. — `+\ \lambda\, \frac{\partial}{\partial e}\!\left[\frac{\partial w}{\partial S}\, \Gamma\, \Delta S\right]`
3. And work itself brings some joy. — `+\ \frac{j}{1 + j\, e}`
4. But it tires, and more and more as one nears exhaustion. — `\text{cost} = \frac{\omega_F\, k}{1 - k\, e + \varepsilon}`
5. The best effort is where the last bit brings as much as it costs. — `\lambda\, g(e^*) + \frac{j}{1 + j\, e^*} = \frac{\omega_F\, k}{1 - k\, e^* + \varepsilon}`
6. A coin worth more lifts the left side only, so the crossing moves right. — `\lambda \uparrow \ \Rightarrow\ e^* \uparrow`

- g(e) — the first two gains, in coins: today's pay and the future pay Γ years make of the skill learned;
- k = k₀(1.5 − D) — how tiring effort is for this person; ω_F — the weight of rest; no care load here;
- if the cost is above the gain from e = 0 on, the answer is e* = 0.

Why it matters: **nobody is written as hard-working**. The same person works more when a coin is
worth more to the home (it is poor, or has many mouths), when discipline makes work less tiring, or
when more years are left to profit from what is learned. With the default values, S = 0.7, 35 years
old and average traits: e* = 0.59 at λ = 0.05, 0.73 at 0.07, 0.92 at 0.2, and 0 at 0.03. The model
then picks among 11 levels with a little noise (β_e), so a real choice falls near e*.

**Checked in the world** (work.skill). For each worker aged 30 to R − 1 after the burn-in, S* is
computed from this year's mean effort and the person's intelligence, and the board draws the mean
real skill per bin of S*, over the line S = S*. Expected departure: skill lags behind when effort
changes, so the points lean towards the middle (too high at low S*, too low at high S*).
**Seen before this was written** (same worlds): 0.24 for S* in 0.1–0.2, 0.49 in 0.4–0.5, 0.75 in
0.7–0.8, 0.96 above 0.9; and people without a diploma stand within 0.02 of the others in every bin above 0.1,
although the diploma gave the others a head start.

### C9.4 School: when is a diploma worth its price?
Two results, from A14.

**Derivation (school.price):** how poor can parents be and still lean towards school?
1. A diploma adds a little to every day's wage. — `b = \kappa_E\, w_0\, \bar e`
2. The child earns it from the end of school to retirement, far years counting less. — `b\, A(\bar\gamma,\ R - a_E)`
3. Parents feel it through their altruism, at the usual worth of a coin. — `\text{gain} = \bar\alpha\, \bar\lambda\, b\, A(\bar\gamma,\ R - a_E)`
4. They pay the school every day, with their own coins. — `\text{price} = \lambda\, c_E\, A(\bar\gamma,\ T_E)`
5. They lean towards school while the gain is above the price. — `\bar\alpha\, \bar\lambda\, b\, A(\bar\gamma, R - a_E) > \lambda\, c_E\, A(\bar\gamma, T_E)`
6. So a coin may be worth at most this many times the usual. — `\left(\frac{\lambda}{\bar\lambda}\right)^* = \frac{\bar\alpha\, b\, A(\bar\gamma, R - a_E)}{c_E\, A(\bar\gamma, T_E)}`

- λ — what a coin is worth to these parents, λ̄ — to the median working household; their ratio says
  how much poorer than usual they feel; A(γ, T) — T years, discounted (A12);
- ᾱ, γ̄ — the parents' altruism and patience; c_E, T_E — tuition a day and years of the level.

Why this shape: both sides are λ-priced coins over a number of years, so only ratios survive. With
the default values the limit is 4.6 for secondary school (ᾱ = 0.5, P = 0.5): **a small daily gain
over 47 years outweighs a price paid for 3**. At the limit the choice is a coin flip, not a wall
(s_e). Higher education has one more cost, the wages not earned while studying, felt whatever the
parents' own λ: with average patience ΔU is negative whatever their altruism, and only the
patient lean towards it. What the parents' sum leaves out is the risk of failing: the rule does not look at it.

**Derivation (school.finish):** what is the chance to finish?
1. Each year is passed with a chance that depends on intelligence. — `q = \sigma\!\left(\frac{I - I_{th}}{s_{pass}}\right)`
2. A failed year ends school, so the second year needs both. — `q \cdot q = q^2`
3. And so on, for the T years of the course. — `P = q^{T}`
4. An easy-looking chance shrinks fast. — `0.73^{3} = 0.39`

- I_th, s_pass — `education.I_th`, `education.s_pass`; the numbers are those of I = 0.3.

Why it matters: a power turns a gentle slope into a filter. At I = 0.3 one passes 73 years in 100 but
finishes 39 courses in 100; at I = 0.5, 95 and 86.

**Checked in the world** (school.price). For each child who turned 15 during a year after the
burn-in: enrolled = in secondary school at the end of that year, against r = λ/λ̄ of that year (the
home's yearly mean λ over the median of the homes with a working adult). The formula's line is the
mean, over the same children, of σ(ΔU / s_e) with their own parents' altruism and patience. The
sentence below also compares the share who had finished by 18 with q³ (school.finish).
Expected departures: λ moves from day to day while parents decide on one day, so a yearly mean
smears the curve; homes above r = 4 are few.
**Seen before this was written** (same worlds): about 57 % enrol for r below 3, 51 % between 3 and
6, 36 % above 6 (the formula: from 60 % down to 54, 50 and 44 %). Finished: 0–3 % for I below 0.2 and 91–93 % for I in 0.5–0.7,
within 0.08 of q³ in every bin and usually below it (some families can no longer pay).

### C9.5 Love: how long until two people say yes?
Two results, from A11, for people whose tastes have no preference (every β = 0): only the spark ε decides.

**Derivation (love.evening):** what is the chance that a search ends with a couple?
1. You like someone when the spark beats your pickiness. — `a = P(\varepsilon > \theta)`
2. It takes two: the other must like you as well. — `q = a \cdot a = a^2`
3. So a meeting fails with the chance left. — `1 - q`
4. All n meetings of the search fail together with this chance. — `(1 - q)^n`
5. At least one succeeds the rest of the time. — `s = 1 - (1 - q)^n`

- a — the chance that one says yes; with θ = 0, ε ~ N(0, 1) gives a = ½ and q = ¼;
- n — `love.n_meet`, candidates met in one search (fewer when singles are few).

**Derivation (love.wait):** how long does a single wait?
1. A single goes looking p times a year, and each search succeeds with chance s. — `p\, s \ \text{couples a year, started by each single}`
2. A couple ends two waits: the one who searched and the one who was found. — `r = 2\, p\, s`
3. Every day the same small share of the singles leaves. — `\frac{dW}{dt} = -\,r\, W`
4. So the share still waiting melts away. — `W(t) = e^{-r t}`
5. And the mean wait is the inverse of the rate. — `\bar t = \frac{1}{r} = \frac{1}{2\, p\, s}`

- p — `love.p_search`, searches a year; W(t) — share still single t years after starting to look.
- Step 2 supposes as many single women as single men, both searching.

Why this shape: saying yes is squared, so **pickiness costs twice**: at a = ½ a meeting works one
time in four, at a = ¼ one time in sixteen. A constant chance has no memory: someone alone for three
years waits as long again, on average, as someone who just started. With the default values
s = 0.763 and the mean wait is 239 days; half have found someone after 166.

**Checked in the world** (love.wait). Everyone who left home after the burn-in and at least
`lesson.love.years` before the end: the share not yet in a couple t years later, over W(t) = e^{−rt}
with a = ½. Expected departure: a long tail. Real people have tastes and pickiness in their genes,
so some are often refused; and when one sex has fewer singles, the others wait.
**Seen before this was written** (same worlds): half are in a couple after 0.43–0.44 year (formula:
0.45), but the mean wait is 1.2–1.7 years (formula: 0.66) and 12–17 % are still alone after 3 years
(formula: 1 %). So the formula gets the first half and misses the tail.

### C9.6 Children: why have one more?
Two results, from A12.

**Derivation (children.years):** how long do eighteen years feel from today?
1. Next year counts a little less than this one. — `1,\ \gamma`
2. Each further year loses the same share again. — `1,\ \gamma,\ \gamma^2,\ \dots,\ \gamma^{T-1}`
3. Add the T years. — `A = 1 + \gamma + \gamma^2 + \dots + \gamma^{T-1}`
4. Multiply by γ: the same sum, shifted by one. — `\gamma A = \gamma + \gamma^2 + \dots + \gamma^{T}`
5. Subtract, and almost everything cancels. — `A - \gamma A = 1 - \gamma^{T}`
6. Divide. — `A(\gamma, T) = \frac{1 - \gamma^{T}}{1 - \gamma}`

- γ = γ_min + (γ_max − γ_min) P — patience per year; T — years. With P = 0.5, γ = 0.9475 and 18 years
  of food weigh like 11.8 years of today's; with γ → 1, A → T.

**Derivation (children.stop):** when does one more child cost more than its joy?
1. A child fills the wish for a family, the next one a little less. — `\Delta_n = \omega_{fam} \ln \frac{s_{fam}(n + 1)}{s_{fam}(n)}`
2. The joy lasts as long as the parents live. — `\text{joy}_n = \sum_{\text{parents}} A(\gamma,\ L - a)\, \Delta_n`
3. One more mouth is fed for 18 years. — `\text{food} = A(\gamma, 18)\, \lambda\, p`
4. And cared for during 13: less work, more fatigue. — `\text{care}_n = \sum_{\text{parents}} A(\gamma, 13)\, \big(U^*_n - U^*_{n+1}\big)`
5. Another child makes the parents better off while joy wins. — `\text{joy}_n > \text{food} + \text{care}_n`
6. The joy keeps falling, the food does not: they lean to stop at the first n where it loses. — `N^* = \min\{\, n : \text{joy}_n \le \text{food} + \text{care}_n \,\}`

- n — children already there, all under 13 in the lesson; U*_n — a parent's best effort utility while
  caring for n children (A12); L − a — the years the parent expects to live (`family.life_horizon`).

Why this shape: joy is a logarithm of something that fills up, so it falls by more than half from
the first child to the second, while the food bill is the same for each. The rule itself is softer:
below zero ΔU makes a birth rare, not impossible (s_b). For two parents of 28 and 30 with average traits and
skill 0.6, a coin worth λ = 0.05 and food at 1.2: the first child brings 6.7 against a cost of 2.5,
the second 2.7 against 2.2, the third 1.3 against 1.9, so N* = 2; at λ = 0.02 N* = 3, at λ = 0.1 N* = 1.
**A dearer coin means fewer children**: food and lost work are paid in coins, joy is not.

**Checked in the world** (children.stop). For each couple and year after the burn-in (woman 20 to 41 at
the end of the year), P = 365 · P_birth from that year's state (A12), and the births of the next
year. After a birth the couple waits G days (D-021), so the expected births of the year are
P / (1 + P · G/365) once there is a child, and 1 − e^{−P} before (nobody is waiting yet, and a second
birth rarely fits in the same year). The board draws births per couple and year by number of
children already there, over the mean of that prediction for the same couples.
Expected departure: the state (money, care, food price) moves within the year.
**Seen before this was written** (same worlds): 0.36–0.37 births a year without children (predicted
0.36), 0.13–0.16 with one (0.14–0.16), 0.03 with two (0.03), 0.02 with three (0.01–0.02).

### C9.7 Happiness: why doesn't more always feel better?
Two results, from A3–A4 (aspiration, happiness).

**Derivation (happiness.habit):** how long until something new feels ordinary?
1. What you are used to moves towards what you have. — `a \rightarrow a + \lambda_a\,(\kappa - a)`
2. So each day closes the same share of the gap. — `\text{gap} \rightarrow (1 - \lambda_a)\, \text{gap}`
3. After d days this much of it is left. — `\text{gap}_d = (1 - \lambda_a)^d\, \text{gap}_0`
4. Half of it is gone when — `(1 - \lambda_a)^d = \tfrac{1}{2}`
5. Take logarithms, and round up to a whole day. — `d^* = \left\lceil \frac{\ln 2}{-\ln(1 - \lambda_a)} \right\rceil`

- κ — possessions per member, held at their new level; a — what one is used to;
- λ_a = λ₀(0.5 + A) — how fast one gets used to it: the ambitious sooner.

Why it matters: the size of the gain is nowhere in the answer. **A palace becomes ordinary as fast
as a chair**: with A = 0.5, half of the way in 139 days. Once a = κ, comfort is worth
s_c = (1 + κ)/(2 + 2κ) = ½, for the rich and the poor alike.

**Derivation (happiness.weakest):** can plenty make up for an empty plate?
1. Happiness multiplies the needs, each with its weight. — `H = \prod_k s_k^{\,\omega_k}, \quad \sum_k \omega_k = 1`
2. When every need is met at the same level s, so is happiness. — `H = s`
3. Let one need, food, fall to a lower level z. — `H = s^{\,1 - \omega_h}\, z^{\,\omega_h}`
4. Compared with before, happiness is multiplied by this. — `\frac{H}{s} = \left(\frac{z}{s}\right)^{\omega_h}`
5. An average would only have lost a slice; a product can fall to nothing. — `z \rightarrow 0 \ \Rightarrow\ H \rightarrow 0`

- s, z — satisfactions between 0 and 1 (the code adds ε = 0.01 to each, so H never quite reaches 0);
- ω_h — the weight of food among the needs: 0.43 for average traits, without the family need; not at work (e = 0).

Why this shape: a sum lets one need buy another, a product does not. With the other needs at 0.8 and food at
0.1, H = 0.34; the weighted average would say 0.50.

**Checked in the world** (happiness.habit). For each home and year after the burn-in, s_c is computed
from its possessions and aspiration, and drawn against possessions per member. If people get used
to what they have, every point stands at ½. The dashed line is what comfort would be if everyone were used to
the median home's possessions. Expected departure: above ½ for homes still growing, below for those losing
or sharing with a new member.
**Seen before this was written** (same worlds): 0.50–0.51 on average for homes with 50 to 1,600 per
member, 0.48 below 50 and 0.53–0.55 for the very few above 1,600.

### C9.8 Ageing and death: how long is a life?
Two results, from A7, for someone who always eats enough (no starvation).

**Derivation (ageing.double):** how many years double the risk of dying?
1. The risk of dying grows by the same factor every year. — `\mu(a) = a_G\, e^{b_G a}`
2. Wait d more years. — `\mu(a + d) = a_G\, e^{b_G a}\, e^{b_G d}`
3. Compare: the age cancels. — `\frac{\mu(a + d)}{\mu(a)} = e^{b_G d}`
4. It has doubled when — `e^{b_G d} = 2`
5. Take the logarithm. — `d^* = \frac{\ln 2}{b_G}`

- a_G — the risk a year at age 0 (`mortality.a_G`), b_G — its growth (`mortality.b_G`).

**Derivation (ageing.median):** by what age is half of a generation gone?
1. In a short time dt, a share μ dt of those alive dies. — `\frac{dS}{da} = -\,\mu(a)\, S`
2. So the logarithm of the survivors adds up the risks. — `\ln S(x) = -\int_0^x a_G\, e^{b_G a}\, da`
3. The sum of an exponential is an exponential. — `\ln S(x) = -\frac{a_G}{b_G}\left(e^{b_G x} - 1\right)`
4. Half are left when — `\frac{a_G}{b_G}\left(e^{b_G x} - 1\right) = \ln 2`
5. Solve for the age. — `x^* = \frac{1}{b_G} \ln\!\left(1 + \frac{b_G \ln 2}{a_G}\right)`

- S(x) — the share of people born together still alive at age x.

Why this shape: adding up a risk that doubles every 8.2 years, almost all of the sum lies in the last
few doublings. So **halving the risk at every age adds only about one doubling time**, 8 years, to
the median life of 75. The curve of survivors stays flat for decades, then falls quickly.

**Checked in the world** (ageing.median). A life table: for each 5-year age class after the burn-in,
M = deaths of old age / person-years lived in that class (one per person and yearly snapshot), and
S(x) = exp(−5 Σ M). Starvation deaths leave the table without counting as deaths of old age, so
the check is about the same risk as the formula. The formula's line is S(x) of step 3.
Expected departure: noise among the very old, who are few.
**Seen before this was written** (same worlds): 0.74–0.77 alive at 65 (formula 0.745), 0.49–0.51 at 75
(0.502), 0.20 at 85 (0.199).

### C9.9 Genes: which characters spread?
Two results, from A2, with the drift of C1.

**Derivation (genes.lost):** how easily does luck lose a gene?
1. A child copies each gene from one parent or the other, by a coin flip. — `P(\text{copied}) = \tfrac{1}{2}`
2. So one child misses it with the same chance. — `P(\text{missed}) = \tfrac{1}{2}`
3. Each child is a new flip. — `P(\text{all } n \text{ miss it}) = \left(\tfrac{1}{2}\right)^{n}`

- one parent carries a gene nobody else has; n — the number of children; mutations (μ) are left out.

**Derivation (genes.drift):** how far does an average gene move by luck alone?
1. The next generation copies N parents at random. — `\bar z' = \text{mean of } N \text{ random copies}`
2. The mean of N draws wobbles by the spread divided by N. — `\mathrm{Var}(\bar z' - \bar z) = \frac{V}{N}`
3. The next generation starts from there and wobbles again. — `\mathrm{Var}_2 = \frac{V}{N} + \frac{V}{N}`
4. After G generations the wobbles have added up. — `\mathrm{Var}_G = \frac{G\, V}{N}`
5. The typical distance is the square root. — `\sigma_G = \sqrt{\frac{G\, V}{N}}`

- V — the gene's variance among people (founders: 1), taken as constant: true while G is much smaller than N;
- N — the parents who count, N_e of C1.1: fewer than the people, because some have many children
  and others none.

Why it matters: a gene that does nothing still moves, by √G, so luck looks like progress. **A
character has spread for a reason only when it moved further than luck does**: beyond 2σ, which
luck passes one time in twenty. With 300 parents, ten generations move an idle gene by about 0.18 of
the spread between people.

**Checked in the world** (genes.drift). Two genes enter no rule except likeness in love: warmth and contentment
(`theory.neutral_genes`). From the digest: D_g(k), the move of the mean since the founders, for each
idle gene and seed. The board draws the root mean square of D at each generation, whiskers from the
smallest to the largest |D|, over σ_k = √(Σ V_j / N_e,j) averaged over seeds in the same way. The
sentence names the genes that selection moved (|Z| ≥ `digest.z_flag` with the same sign in every seed).
Expected departure: few points (two genes times the seeds), so the measured line is rough.
**Seen before this was written** (same worlds, 3 generations after the founders): 6 × 3 idle moves, all but
two within 2σ; desire for children and discipline flagged in the three worlds.

---

# Part B — full target model (original design; partly superseded)

Note (D-002): food production, sectors, market prices and sector choice (§7.1, §7.5, §8) are
**removed** for now: wages come from outside and prices are fixed. They may return as a
"market" module.

---

## 1. State of a person

| Symbol | Meaning | Range |
|---|---|---|
| age | age in years | ≥ 0 |
| h | hunger (0 = full, 1 = starving) | [0,1] |
| l | loneliness (0 = connected, 1 = very lonely) | [0,1] |
| F | fatigue | [0,1] |
| K | comfort stock (possessions) | ≥ 0 |
| a | comfort aspiration (reference level) | ≥ 0 |
| m | money (individual or household) | ≥ 0 (no debt in v1) |
| E | education level: 0 none, 1 basic, 2 advanced | {0,1,2} |
| q | school quality (public 0 / private 1) | {0,1} |
| S | skill | [0,1] |
| job | sector (food / comfort) or unemployed; career level ℓ ∈ {0..4} | |
| partner, b | partner id and bond strength | b ∈ [0,1] |
| health | health multiplier on mortality | > 0 |
| traits | I, D, A, W, P, C, G (see §2) | [0,1] each |
| family | parent ids, children ids | |

---

## 2. Personality traits → parameters

Each trait is a number in [0,1], drawn at birth (§10). Each one plugs into exactly one place:

| Trait | Symbol | Enters the model as | Formula |
|---|---|---|---|
| Intelligence | I | learning speed; school success | L = L₀ (0.5 + I) |
| Discipline | D | effort cost (low D = lazy) | k = k₀ (1.5 − D) |
| Ambition | A | aspiration adaptation speed; weight on comfort | λ_a = λ₀ (0.5 + A), w_c = w_c0 (0.5 + A) |
| Warmth | W | weight of love need; bond growth | w_l = w_l0 (0.5 + W) |
| Patience | P | discount factor (Bellman) | γ = γ_min + (γ_max − γ_min) P |
| Contentment | C | strength of comparison to neighbors | θ = θ₀ (1 − C) |
| Engagement | G | intrinsic enjoyment of work | j = j₀ G |

Labels ("ambitious", "lazy", "simple and loving") are just regions of this 7-D space.

---

## 3. Needs dynamics (per day)

- **Hunger:** h ← clip(h + r_h − food_eaten, 0, 1). Food units are measured in hunger points.
  Food **saturates**: eating cannot push h below 0, so extra food is worthless.
  Starvation: each day with h ≥ h_starve multiplies mortality (§9) and reduces health.
- **Loneliness:**
  - single: l ← l + r_l − (socialized ? s_soc : 0)
  - in a couple: l ← l − r_bond · b · (time together)
- **Fatigue:** F ← clip(F + k·e·f_work − r_rest·(rested ? 1 : ρ_base), 0, 1).
  Burnout: if F > F_burn for more than T_burn days → health shock + forced rest.
- **Comfort:** K ← K(1 − δ_K) + purchases_comfort (possessions wear out).
- **Aspiration (hedonic treadmill):** a ← a + λ_a (K − a). Ambitious people's "enough" rises faster.

---

## 4. Satisfaction and happiness

Satisfaction of each need, all in [0,1]:

- s_food = 1 − h
- s_love = 1 − l
- s_rest = 1 − F
- s_security = 1 − exp(−m / m_ref), where m_ref = cost of food for N_sec days
- s_comfort = σ( ln((1+K)/(1+a)) − θ · ln((1+K̄_nbr)/(1+K)) + c₀ )
  (felt comfort = comfort relative to aspiration, minus envy toward neighbors' average K̄_nbr)

**Happiness** is a weighted geometric mean (one very bad need ruins it; good food cannot
compensate loneliness):

  H = exp( Σ_k w_k ln(s_k + ε) / Σ_k w_k ) · (1 + j·e_today)

The last factor is the intrinsic enjoyment of work for engaged people (G high).
Smoothed happiness (mood) H̃ ← H̃ + λ_H (H − H̃) is what other modules read.

---

## 5. Urgency curves (what matters *now*)

Urgency u_k = how much reducing need k by one unit is worth right now.

| Need | Urgency | Shape |
|---|---|---|
| Hunger | u_h = w_h · h² / (1 − h + ε) | negligible when mildly hungry, → ∞ near starvation |
| Loneliness | u_l = w_l · l | grows steadily, never explodes |
| Fatigue | u_F = w_F · F² / (1 − F + ε) | like hunger, milder weight |
| Comfort | u_c = w_c / (1 + K) | diminishing returns, never zero |
| Security | u_s = w_s · exp(−m / m_ref) / m_ref | high when savings are low |

The Maslow-like hierarchy emerges from these shapes.

---

## 6. Decisions

### 6.1 Discrete choices: softmax (logit / quantal response)
For a set of actions with utilities U_a:

  P(a) = exp(β U_a) / Σ_b exp(β U_b)

β = rationality (β → ∞: always the best action; β = 0: random).
Utility of an action = Σ_k u_k · (expected reduction of need k by the action) − costs.

### 6.2 Daily routine
Each day, for each adult:
1. **Work (mandatory if employed).** Choose effort e ∈ [0,1] (§7.2).
2. **Free time:** softmax over {rest, socialize, be with partner, extra odd jobs (if poor or unemployed), search for a job (if unemployed)}.
3. **Spending:** allocate money coin by coin to the use with the highest marginal value per
   coin, until no use is worth more than keeping the coin (saving):
   - food: u_h · (hunger reduced per coin) = u_h / p_food
   - comfort: u_c / p_comfort
   - gift to partner / date: u_l · (bond gain per coin)
   - saving: value of a coin tomorrow, γ_day · v_m (security motive via u_s)
   Because food saturates and its urgency dominates when hungry, poor households spend almost
   everything on food and rich ones a small share (**Engel's law should emerge**).

### 6.3 Value of money (shadow price)
  v_m = max over uses of (marginal utility per coin)
This is the "borrowed" value of money: high when hungry and poor, low when everything is
covered. It drives effort and job choices.

### 6.4 Long-horizon choices: Bellman equation
For education, savings and career decisions, people evaluate the future:

  V(s) = max_a [ r(s,a) + γ · E V(s') ]

v1: closed-form approximations (discounted expected income, §8).
v2: value iteration on a discretized state grid (hunger, money, education, partner) to
compute V exactly; plot V to visualize "how good it is to be in each situation".
Patience γ comes from trait P. Planning horizon and γ create the **scarcity trap**: a hungry
poor teenager's present urgency outweighs future gains from school.

---

## 7. Work, effort, skill and careers

### 7.1 Output and income
Two sectors: **food** and **comfort goods**. A worker's daily output:

  y = A_sector · prod · (0.5 + 0.5 e)
  prod = (1 + κ_E · cred(E,q) + κ_S · S) · m_ℓ

- cred(E,q) = credential value of the diploma (higher for advanced, bonus for private school)
- m_ℓ = career-level multiplier
- **Meritocracy knob:** the ratio κ_S / κ_E (pay follows skill vs. pay follows diploma)

Income = p_sector · y (workers sell their output at the market price, §8). Money only moves
between people, so total money is conserved.

### 7.2 Effort choice
Daily effort maximizes:

  v_m · p · ∂y/∂e · e  +  V_S · ∂S/∂e  +  j·e  −  k·e²  −  u_F·(fatigue added)

Ignoring fatigue, the closed form is

  e* = clip( (v_m · p · ∂y/∂e + V_S · (L(1−S) + δ_S S) + j) / (2k), 0, 1 )

where V_S ≈ value of one unit of skill = discounted future income gain × v_m.
Consequence: since v_m is larger for the poor, **the poor rationally work harder**.
(Optionally pick e by softmax over levels {0, 0.25, 0.5, 0.75, 1} to keep it probabilistic.)

### 7.3 Skill dynamics (use it or lose it)
Per year (divide by 365 per day):

  dS/dt = L · S^α · e · (1 − S) − δ_S · (1 − e) · S

- first term: learning by working, faster if intelligent; S^α is the **compounding knob**
  (α = 0: no compounding; α > 0: skill begets skill, "Matthew effect")
- second term: skills erode when coasting
- with α = 0 the long-run skill is S* = L e / (L e + δ_S (1 − e)), **independent of the
  starting point**: a good school gives a head start, effort decides where you end up.

### 7.4 Career levels and promotions
Levels ℓ = 0..4, multiplier m_ℓ. Level ℓ+1 requires E ≥ req(ℓ+1). Yearly promotion chance:

  P(promote) = σ( π₀ + π_S · (μ S + (1 − μ) cred) + π_e · ē − π_ℓ · ℓ )

μ ∈ [0,1] = meritocracy of promotions; ē = average effort over the year.
Demotion / firing: yearly probability rising with very low effort and low skill.

### 7.5 Sector choice (occupations emerge)
Once a year, each worker may switch sector by softmax over expected income in each sector
(as observed among neighbors and family) minus a switching cost. Combined with prices (§8),
this gives a self-correcting supply of farmers vs. comfort producers, and possibly
**cobweb cycles** if people react with a lag.

### 7.6 Unemployment
Daily job search success: σ(φ₀ + φ_S S + φ_E E) per search. Job loss is a luck shock (§11).

---

## 8. Markets and prices

For each good g (food, comfort), daily:

  p_g ← p_g · exp( η_g · (D_g − Q_g) / Q_g )

D = quantity people wanted to buy, Q = quantity produced (unsold food spoils; unsold comfort
goods may be stocked). Shortage → price up → that sector pays more → more workers choose it.
Food demand is inelastic (necessity), so food shortages cause sharp price spikes.

---

## 9. Life cycle

- **Childhood (0 → 15):** consumes food paid by the household; no work.
- **Education (15 → 15+years):** §10.
- **Work life:** until retirement age R.
- **Retirement:** no work; lives on savings and support from children (family solidarity:
  children transfer money if a parent's s_food falls below a threshold, with probability ∝ W).
- **Mortality (Gompertz):** daily hazard μ(age) = (a_G · e^(b_G · age) / 365) · health · starvation_mult.
  Doctors / healthcare are out of scope for v1.

---

## 10. Education, birth and inheritance

### 10.1 Education choice (at 15, and again at the end of basic level)
Options E ∈ {stop, basic, advanced} and school quality q ∈ {public, private}.

  NPV(E,q) = Σ_t γ^t · v_m · (Ê[wage | E] − Ê[wage | current]) − tuition(E,q) − forgone wages

- Ê[wage | E] is estimated **only from people the teenager knows** (family + neighbors within
  radius R_info): limited information, realistic mistakes.
- **Credit constraint:** the household must be able to pay tuition now (no loans in v1).
- **Aspiration bonus:** + ν if E ≥ parents' education.
- Choice by softmax over options with feasible cost.
- Success: P(pass a year) = σ((I + 0.3 q − threshold_E) / s_pass).
- Starting skill when leaving school: S₀ = s_E + q · s_q.

### 10.2 Births
Couples with bond b > b_child, both aged 20–42, have a yearly birth probability
  P(birth) = p_b · (0.5 + W̄) · s_security(household)
(v1 choice; the sign of the money effect is itself an experiment).
A child costs c_child per day.

### 10.3 Trait inheritance
For each trait: T_child = clip( ρ_T · mean(T_parents) + (1 − ρ_T) · 0.5 + N(0, σ_T²), 0, 1 ).
ρ_T < 1 gives **regression to the mean** (Galton).

### 10.4 Inheritance of wealth
At death: partner receives everything if alive; otherwise money and possessions are split
**equally among living children** (big families dilute fortunes). Optional knob: inheritance
tax τ redistributed equally to everyone.

---

## 11. Love

- **Meeting:** each "socialize" action meets n_meet random single adults (from the neighborhood).
- **Compatibility:** c_ij = 1 − mean |T_i − T_j| over traits (people like similar people).
- **Pairing:** mutual acceptance with probability
  P = σ( α₀ + α_c c_ij + α_H (H̃_i + H̃_j)/2 + α_m · (gifts / attractiveness of means) )
  Happier people are more attractive: this creates the **loneliness trap** feedback loop.
- **Bond:** db/dt = g_b (0.5 + W̄) · (time together + gift value) − d_b · b.
  Break-up if b < b_min.
- **Benefits:** couples form one household: pooled money, shared food (risk pooling against
  bad days), loneliness falls.
- Measurable: **assortative mating** (do rich marry rich?) and its effect on inequality.

---

## 12. Luck (random shocks)

| Shock | Rate | Effect |
|---|---|---|
| Illness | p_ill per year (× age factor) | cannot work n_ill days, costs c_ill, health ↓ |
| Job loss | p_fire per year (higher if low effort/skill) | unemployed |
| Windfall | p_wind per year | money × (1 + Pareto-distributed gain) |
| Harvest / sector shock | daily noise on A_sector: A ← A · exp(N(0, σ_A²)) | prices move |

Even among identical people, multiplicative luck alone generates inequality (econophysics).

---

## 13. Invariants (checked every tick)
- Total money is conserved (except explicit inheritance tax redistribution, also conserving).
- No negative money, food, possessions; all needs, traits, S, b ∈ [0,1].
- Ages only increase; dead people take no actions; couples are symmetric.
- Every child has existing parents (or is a founder); inheritance distributes 100% of the estate.

---

## 14. Mean-field view (for the math)
Aggregating agents gives macro variables x = (population, food price, comfort price, mean
skill, mean H, Gini, share in each sector, …). Expected behavior:
dx/dt = f(x), with the agent model's stochastic deviations ~ 1/√N.
- Derive f by hand for simple cases (e.g., sector shares + prices) and compare with simulation.
- Estimate the Jacobian J = ∂f/∂x from simulation data (small perturbations); its graph is the
  "who affects whom" map, its eigenvalues give stability / cycles / collapse, its eigenvectors
  the modes that move together (e.g., "unhappiness + inequality").
- Feedback loops: reinforcing (wealth → education → wealth; happiness → love → happiness)
  vs. balancing (labor supply → price → wage → labor supply).
