# Life Sim — parameters (starting values)

All values are **first guesses** to be tuned. Every one should live in a config file.
Rates are per day unless marked /yr. Section numbers refer to `MODEL.md`.

# Part A — v1 parameters (implemented; the values in `config/default.yaml`)

| Section | Name | Value | Meaning (MODEL.md Part A) |
|---|---|---|---|
| sim | n0, years, seed | 1000, 150, 42 | founders, run length, RNG seed |
| sim | luck, dice | stream, 0 | where the dice come from (A15): `stream` = one sequence; `personal` = each person's own, so twin worlds stay comparable. `dice` ≠ 0 (personal only): same founders, other luck |
| founders | mode, a_max | stable, 100 | founding population (A1, D-014): stationary age pyramid with families; `young` = v1 |
| founders | couple_share, ages, gap | 0.75, 22–75, N(2, 3²) | women already in a couple; partner of closest age + gap |
| founders | max_kids, skill, K_pc | 3, 0.6, 200 | children per founding couple (if viable); equal adult skill; equal possessions per person |
| life | adult_age, R | 18, 65 | leave home / start work; retirement |
| genetics | σ_g0, μ, σ_m | 1.0, 0.02, 0.2 | founders' gene s.d.; mutation probability per gene per birth; mutation s.d. (A2, D-008) |
| genetics | σ_pref, θ₀ | 0.5, 0 | founders' preference genes ~ N(0, σ_pref²); mean pickiness (A11) |
| family | birth_mode, p_max, s_b | decision, 0.5 /yr, 1.0 | births decided (A12); max yearly birth probability; utility scale (ln H/day × years) |
| family | birth_gap | 270 days | least time between two births of a mother (A12, D-021); 0 = v1.7 |
| family | w_f0, s_f0, k_f, life_horizon | 2.0, 0.3, 2, 75 | family need weight (× δ); satisfaction without children; children scale; years of joy (present value) |
| care | c₀, a_care | 0.3, 13 | care effort per child under a_care per day; age of autonomy |
| altruism | enabled | true | sacrifice + gifts (money and possessions) + bequest motive driven by α (A13); false = world A |
| education | enabled, κ_E, s_E | true, 0.3, 0.15 | education (A14); diploma premium per level in the wage; head start in skill per level |
| education | c₁, c₂, T₁, T₂, ages | 0.3, 0.8 (× p₀/day), 3, 4 y, 15 and 18 | tuition per day; durations; decision ages |
| education | I_th, s_pass, s_e, ē | 0.2, 0.1, 0.5, 0.75 | pass probability σ((I − I_th)/s_pass); decision scale; effort factor used to value a diploma |
| genetics | g_α0 | 0 | founders' mean altruism gene (α = σ(gene)) |
| genetics | g_δ0 | 0 | founders' mean desire gene (δ = σ(gene)) |
| village | enabled | false | the village hall (A16), used by the game The Mayor; off, no history changes |
| village | tau, land, help | 0, 0, 0 | share of wages taxed; shares of all wages spent on land and on the poorest homes |
| village | c_land | 5000 coins | land to feed one more person at the base price (at 2500 land wins every election, at 10000 one in two: prototype, 2026-12-23) |
| village | land_slope | 1.0 | the next field costs c_land (1 + land_slope · ℓ / N_ref): without it, "tax 8 %, all on land" lasts 70 to 80 years |
| village | interest, debt_max | 0.05 /yr, 1 year of wages | cost of the debt, and where nobody lends any more |
| village | p_bad, q_bad | 0.2, 0.85 | how often the harvest is bad, and how bad (bread × 1.18 with η = 1, × 1.38 with η = 2) |
| love | mode, p_search, n_meet | market, 1.0 /yr, 5 | love market (A11) or `random` placeholder; searches per year; candidates per search |
| love | age_min, age_max | 18, 200 | who is in the market: adults, **no upper age limit** (age preference must emerge) |
| needs | r_h, h_starve, h_max | 0.25, 0.9, 5 | hunger rise per day = one food unit; starvation threshold; hunger cap (h > 1 = food deficit) |
| needs | f_work, r_rest, k₀ | 0.10, 0.10, 1.0 | fatigue: steady state F* = (f_work/r_rest)·k·e = k·e |
| needs | δ_K, λ₀ | 0.002, 0.005 | possessions wear; aspiration speed |
| needs | N_sec, s_floor, T_sec | 30, 0.5, 30 | security scale (days of food), satisfaction at zero savings, security horizon (days) |
| needs | ε | 0.01 | floor in ln(s + ε) |
| weights | w_h, w_F, w_c0, w_s | 1.0, 0.5, 0.4, 0.4 | need weights (comfort × (0.5 + A)) |
| prices | p₀ = p_food, p_comfort | 1, 1 | base food price (wages and pensions anchored to it); comfort price |
| malthus | η, N_ref | 1.0, 1000 | food price p_food(t) = p₀ (N/N_ref)^η (A10, D-010); η = 0 = fixed price |
| economy | **Φ** | **2.0** | subsistence ratio: full-effort base wage in days of food |
| economy | κ_S, pension, pension_indexed, m₀ | 1.0, 0.6, true, 30 | skill premium; pension = 0.6 × Φ × food price (1.2 days of food, indexed: D-013); founders' money |
| skill | L₀, δ_S, α, S₀ | 0.3, 0.3, 0, 0.1 | /yr learning, /yr decay, compounding, starting skill |
| effort | β_e, levels, j₀ | 200, 11, 0.2 | softmax rationality (utility in ln H/day), grid, joy of work |
| effort | γ_min, γ_max | 0.90, 0.995 | /yr patience range |
| mortality | a_G, b_G, μ_starve | 1e-4, 0.085, 0.03 | Gompertz (/yr); extra daily hazard when starving |
| family | p_pair, pair_age_max | 0.3 /yr, 45 | partner search |
| family | p_b, ages, ζ | 0.15 /yr, 20–42, 0 | births; money effect exponent |
| family | τ | 0 | inheritance tax |
| solver | λ_min, λ_max, iters, λ_init | 1e-6, 1000, 40, 0.1 | bisection on ln λ |

Calibration history (2026-11-30): Φ 2.5 → 1.6 → 2.0 (2.5 made everyone rich and money
irrelevant); δ_S 0.05 → 0.3 (everyone reached S ≈ 1); f_work 0.08 → 0.05 → 0.10 (at 0.05
everyone worked at e = 1). See `Work History/logs/2026-11-30.md`.

# Part B — original parameter list (full target model)

## World
| Name | Value | Meaning |
|---|---|---|
| N0 | 2000 | initial population (adults of mixed ages + children) |
| seed | 42 | RNG seed |
| tick | 1 day | time step |
| years | 200 | default run length (~6–8 generations) |
| R_info | 20 people | how many neighbors a person "sees" for wage information |

## Needs (§3–5)
| Name | Value | Meaning |
|---|---|---|
| r_h | 0.25 | hunger increase per day (one food unit = 0.25) |
| h_starve | 0.9 | starvation threshold |
| r_l | 0.01 | loneliness increase per day when single |
| s_soc | 0.05 | loneliness reduction from socializing |
| r_bond | 0.03 | loneliness reduction per day with partner (× b) |
| f_work, r_rest, ρ_base | 0.08, 0.15, 0.3 | fatigue gain / recovery |
| F_burn, T_burn | 0.85, 30 days | burnout threshold and duration |
| δ_K | 0.002 | daily depreciation of possessions |
| λ₀ | 0.005 | base aspiration adaptation speed |
| N_sec | 60 days | savings target used for security |
| w_h, w_l0, w_F, w_c0, w_s | 1.0, 0.6, 0.5, 0.4, 0.4 | need weights (before traits) |
| θ₀ | 0.5 | base strength of neighbor comparison |
| λ_H | 0.05 | mood smoothing |
| β | 10 | rationality in softmax |

## Work and skill (§7)
| Name | Value | Meaning |
|---|---|---|
| A_food, A_comfort | 1.0, 1.0 | sector productivity |
| κ_E, κ_S | 0.5, 1.0 | credential vs. skill weight in productivity (meritocracy) |
| m_ℓ | 1.0, 1.3, 1.7, 2.2, 3.0 | career-level multipliers |
| req(ℓ) | 0, 0, 1, 1, 2 | education needed for each level |
| L₀ | 0.3 /yr | base learning speed |
| δ_S | 0.05 /yr | skill decay when coasting |
| α | 0 | skill compounding exponent |
| k₀ | 1.0 | base effort cost |
| j₀ | 0.2 | max intrinsic enjoyment of work |
| μ | 0.7 | meritocracy of promotions |
| π₀, π_S, π_e, π_ℓ | −3, 3, 2, 0.5 | promotion logistic coefficients |
| switch_cost | 0.2 | cost of changing sector |

## Markets (§8)
| Name | Value | Meaning |
|---|---|---|
| η_food, η_comfort | 0.1, 0.05 | price adjustment speed |
| p_food₀, p_comfort₀ | 1.0, 1.0 | initial prices |

## Life cycle and education (§9–10)
| Name | Value | Meaning |
|---|---|---|
| R | 65 | retirement age |
| a_G, b_G | 0.0001, 0.085 /yr | Gompertz mortality (risk doubles every ~8 years) |
| tuition | basic 0.5, advanced 1.5 × daily wage-equivalent per day; private × 3 | school costs |
| years_E | basic 3, advanced +5 | school durations |
| s_E | 0.1, 0.3, 0.5 | starting skill by education |
| s_q | 0.1 | private school skill bonus |
| ν | 0.2 | aspiration bonus for matching parents' education |
| s_pass | 0.15 | spread of pass probability |
| p_b | 0.15 /yr | base birth probability |
| b_child | 0.6 | bond needed for children |
| c_child | 0.3 food units/day | cost of a child |
| ρ_T, σ_T | 0.5, 0.15 | trait heritability and noise |
| τ | 0 | inheritance tax (knob) |

## Love (§11)
| Name | Value | Meaning |
|---|---|---|
| n_meet | 3 | people met per socialize action |
| α₀, α_c, α_H, α_m | −4, 4, 2, 0.5 | pairing logistic coefficients |
| g_b, d_b | 0.02, 0.005 | bond growth / decay |
| b_min | 0.2 | break-up threshold |

## Luck (§12)
| Name | Value | Meaning |
|---|---|---|
| p_ill | 0.05 /yr | illness probability |
| n_ill, c_ill | 20 days, 10 | illness duration and cost |
| p_fire | 0.03 /yr | base job-loss probability |
| p_wind | 0.005 /yr | windfall probability |
| σ_A | 0.02 | daily sector productivity noise |

## Traits (§2)
Drawn independently ~ Beta(2,2) for founders (bell-shaped on [0,1]).
| Name | Value |
|---|---|
| γ_min, γ_max | 0.90, 0.995 (per year) |

# Part C — app settings (`config/app.yaml`, docs/APP.md)

These never enter the model: they only change how the app reads, summarises and shows runs.

| Section | Name | Value | Meaning |
|---|---|---|---|
| server | port, open_runs | 8766, 3 | local port (127.0.0.1 only); full runs kept in memory |
| jobs | max_workers | 8 | runs computed in parallel |
| jobs | n0 | 1000 | the launch form's default number of founders (owner, 2026-12-04) |
| jobs | years, seeds | 300, [42, 7, 11] | the launch form's defaults: the reference worlds' length and the usual three seeds (owner, 2026-12-04) |
| jobs | sec_per_year_k, kb_per_year_k | 3.8, 180 | estimate per (year × 1000 people) when no reference run exists (fstable_s42: 1,141 s, 51 MB for 300 years) |
| summary | burn_share, burn_years_max | 0.4, 100 | burn-in = min(burn_years_max, burn_share × years); summaries use the years after it |
| summary | mobility_min_pairs | 50 | fewer parent–child pairs → mobility numbers are null |
| summary | adult_age, retire_age | 18, 65 | adults (age ≥ 18) for happiness, λ and food share; workers (18 ≤ age < 65) for effort |
| summary | hunger_threshold, unhappy_threshold, edu_age | 0.5, 0.5, 25 | a hungry person-year; an unhappy adult person-year; age from which edu_share counts |
| digest | quantiles, wealth_groups | 0.1/0.5/0.9, 5 | per-year quantiles of every yearly column; wealth fifths (rank of money + possessions) |
| digest | gen_years, min_cohort | 30, 50 | genes (MODEL C1.1): a generation = parents born in a 30-year window who reached 18; a generation (or the C5.5 population) needs 50 people |
| digest | z_flag | 3 | a gene is flagged as selected when its pooled \|Z\| ≥ 3 (owner's choice) |
| digest | winners_top, tie_seed | 0.1, 0 | winners (MODEL C5.5) = top 10 % of a criterion, ties broken at random with this seed; prediction 5 is judged by z_flag like the others (overlap against chance) |
| digest | breed_seed, breed_n, breed_bins | 7, 400, 24 | breeding bench (Z2): seed of the children drawn by `genetics.inherit`, how many, bars of each gene's histogram |
| digest | complete_years | 60 | a cohort is complete when it ends 60 years before the run's end, so its children reached 18 (MODEL C1.1, P2; was a hidden number) |
| digest | age_groups | 18, 40, 65 | B4: age groups 0–17, 18–39, 40–64, 65+ (18 and 65 are `summary.adult_age` and `retire_age`) |
| digest | hist_bins, hist_range, hist_log_ratio | 24, 0.005–0.995, 20 | B3: 24 bins between the run's 0.5 % and 99.5 % quantiles of a column (zeros apart), in ln c when positive, hi / lo > 20 and the median falls in the first equal bin (ANALYSIS.md M10) |
| look | happiness | 0.4, 0.95 | the five happiness colours split this range of H equally (cuts 0.51, 0.62, 0.73, 0.84), in every chapter: people live between those values, so 0 to 1 painted nearly everyone the same colour (owner, 2026-12-22) |
| look | live_seconds, fast_years, words_max | 4, 9, 14 | Play: "Live it" spends 4 s on a year and draws its events, "Fast" passes 9 years a second without them; at most 14 floating words at once |
| look | zoom_person, zoom_max | 2.4, 4.5 | the camera: a followed person is shown 2.4 times closer than the whole island; the wheel stops at 4.5 times |
| mobility | rank_bins | 10 | B5: equal-count bins of the parents' rank for the rank–rank curve |
| compare | min_seeds | 3 | B8: the seed band and Welch's d need 3 seeds per world: with 2, \|d\| ≥ 3 happens by chance about 1 time in 10 (owner, 2026-12-04) |
| relation | bins, log_ratio, window | 15, 20, 10 | P4: 15 equal-count bins of x; log axis when q99 / q1 > 20 and the median falls in the first equal bin; "around the shared year" = 10 years |
| landscape | bins, map_bins, min_cell | 8, 6, 30 | P2: 8 bins of a trait; 6 × 6 two-trait map; cells under 30 people blank |
| personality | bins, min_cell, thirds | 6, 30, ⅓–⅔ | P8: 6 × 6 map of two chosen traits; cells under 30 blank; traits cut in thirds |
| customs | fertile_years | 22 | P7: birth spacing and first-birth age drop windows ending in the last 22 years (still-fertile mothers censor them) |
| mobility | era_years | 100 | an era of the mobility matrix = 100 years of the children's birth years (ANALYSIS.md) |
| mobility | min_pairs | 200 | an era with fewer parent–child pairs says "too few families" and gives no numbers |
| mobility | child_age, adult_ages | 10, 35–45 | parents' wealth rank when the child is 10; the child's rank = mean over ages 35–45 |
| hypotheses | couple_ages | 25–60 | MODEL C5.6 b: the ages at which a person's years in a couple and single are compared |
| hypotheses | need_min_years | 2 | MODEL C5.6, ANALYSIS 1 b: worker-years a person needs in each half of their years (the needier half and the other) |
| hypotheses | head_start_years, head_start_shown | 5, [1, 3, 5, 10, 20, 30] | MODEL C5.6, ANALYSIS 2: the years after leaving home at which half of a diploma's skill lead must be gone (α = 0) or left (α > 0); the years the card shows |
| lenses | sample_every | 10 | the homes of The years' lenses are the households whose id is a multiple of 10, followed for life |
| lenses | money, happiness, hunger, family | ½–2, 0.6–0.75, 0–0.1, 1–3 | the two lines that cut each lens into three islets (ANALYSIS.md "Lenses"); genes and wage use the founders' thirds, education its levels, age `summary.adult_age` and `retire_age` |
| lenses | home_conditions | ¼, ½, 2, 3 | a home of the sample is a ruin below ¼ of the year's median wealth per member, a shack below ½, a house, a nice house from 2×, a manor from 3× (DESIGN.md §5) |
| lenses | stay_window | 20 years | an islet's expected stay 1 / (1 − P_kk) pools the moves of the last 20 years (ANALYSIS.md "Lenses") |
| people | roots_thick | 3 | the family roots draw parents, grandparents and great-grandparents (≤ 14) one by one; each great-great-grandparent (≤ 16) starts a bundle of everyone behind them, thickness ∝ √n (ANALYSIS.md "The people"). The island's sample is `lenses.sample_every` |
| people | roots_children, soil_years | 8, 50 | children on the island's edge before "+n"; a line in the soil every 50 birth years |
| people | fates.birth, fates.rank, fates.traits | 10, 0.05, 0.15 | two fates (Z8): alike = born ≤ 10 years apart, parents' rank at age 10 ≤ 0.05 apart, traits ≤ 0.15 apart (Euclidean); fstable_s42 has 49 such pairs |
| people | casting.min_members | 3 | the casting (Z7): a line's mean adult rank in one generation counts only when at least 3 of its members have one (APP.md §9.3) |
| people | river_strands, search_max | 60, 20 | the family river (Z3) draws the 60 strands nearest the person in hand in full, the rest thin and grey; the search (Z9) returns at most 20 people |
| catalog | max_knobs | 2 | an experiment varies at most this many parameters |
| catalog | headline | pop_mean, gini_wealth, mean_H, lambda2 | a world's four headline numbers (mean ± spread over seeds) |
| catalog | typical_min_runs | 3 | summarised runs needed to pick the typical seed by z-scores; fewer → lowest seed |
| gazette | years_per_issue | 10 | years per front page |
| gazette | short_max | 4 | short stories under the lead |
| gazette | boy_seconds, flip_seconds | 3, 4 | the paper boy's sign stays 3 s; the time-lapse shows each page 4 s |
| gazette | min_rungs, min_line | 2, 3 | the climb and the fall: a lineage's mean wealth fifth moves by ≥ 2 within the issue, lineages with ≥ 3 members alive at both ends |
| gazette | adult_age | 18 | rags to riches: born in the poorest fifth, in the richest fifth at 18 or older |
| gazette | rules | climb, fall, rags, hungry, inheritance, oldest, couple, diploma, boom, record_price, record_pop, record_gini, record_births | the Gazette's rules; on a tie of score the earlier one wins |
| scene | people_per_house, people_per_peg | 40, 40 | the cover: one house and one peg per 40 people of the last year (at least one house per wealth fifth) |
| scene | deaths_per_grave, grave_years | 10, 10 | one grave per 10 deaths over the last 10 years |
| scene | trees_max | 12 | trees on the cover = round(12 × mean happiness of the year) |
| scene | house_sizes | 0.6, 1.6 | a wealth fifth's houses are huts below 0.6 × everyone's mean wealth, manors above 1.6 ×, houses between |
| theory | p_ratio | 1.5, 1.7 | T7 (MODEL C6.2): A10's estimate of p*/p₀ for the positive check; the Malthusian band N_ref · (p*/p₀)^{1/η} |
| theory | neutral_genes | W, C | T7 (MODEL C6.1): the dormant genes drawn against the neutral variance |
| theory | ages | 0–110 | T7 (MODEL C6.3): the ages of the survival board |
| ripple | threshold | 0.01 | T5 (MODEL C7): a rule's sign shows ↑ / ↓ when its symmetric relative change is at least 1 % |
| ripple | hunger_days | 30 | T5: the hunger rule's measure is the hunger after this many days eating φ |
| testtube | years, years_max | 3, 10 | T6 (MODEL C8): the tube's default and longest run |
| testtube | kids_max | 6 | children the builder can add |
| testtube | seed | 1 | the tube's default seed ("another day of luck" adds 1) |
| testtube | kids_ages | 9, 4 | the ages of the builder's default children: as many as the run's typical household has beyond its adults |
| testtube | days_per_second | 12 | the pace at which the room plays the days |
| newborn | babies | 8 | G2 (ANALYSIS "Adopt a newborn"): babies in a deal |
| newborn | age, peers, top | 50, 5, 0.8 | "rich" = wealth rank above 0.8 at 50 among people at most 5 years older or younger |
| newborn | years_per_second | 5 | the pace of the race |
| newborn | strategies | wealth, +I, +D, −A, +G | the simple strategies scored after the race (+X / −X: the most / least of trait X) |
| bets | questions | skill.alpha at 0.25, 0.5, 0.75, 1 (300 years, N₀ 1000) | G1 (ANALYSIS "The Betting Book"): offered, and sealed, before their worlds exist |
| bets | outcomes | Gini of wealth 0–1, happiness 0–1, people 0–3000, λ₂ 0–0.5 | what can be bet on, with the board's fixed axis |
| atlas | tip_values, tip_spreads | 6, 3 | B9 (ANALYSIS "The Atlas"): a tipping point needs this many values of the knob, and a step above this many seed spreads |
| screen | factor, years, n0, seeds, beyond, placebo, knobs, outcomes | 2, 100, 1000, [42, 7, 11], 3, family.p_pair, 28 knobs, [pop_mean, gini_wealth, mean_H, rank_corr_parent_child] | T9 (ANALYSIS "Which knobs matter"): the two worlds per knob (default ÷ and × factor), their runs, the luck threshold in sd, the knob no rule reads, the knobs screened, the numbers of `summary.json` screened (the rank correlation, not λ₂: F-009) |
| character | runs, work_ages, min_years, cohort_years, need_groups, full_life_years, age_bands | spaced_s42/s7/s11, [19, 64], 5, 10, 5, 40, [19, 30, 45, 64] | F-010 (ANALYSIS "Character and work"): the runs `analysis/character.py` reads; a worker-year (19 ≤ age < 64); worker-years a person needs to count; the birth window of the robustness step; groups of the need for money; worker-years of a whole working life; the three ages of a working life |
| catchup | runs, runs_compounding, origin_age, tail, ages, wage_age, leaver_ages, late_from, event_years | spaced_s42/s7/s11, alpha18_1.0_y300_s42/s7/s11, 12, 0.2, [14, 60], 30, [19, 21], 20, [−3, 10] | F-011 (ANALYSIS "Catching up"): the runs `analysis/catchup.py` reads with α = 0 and α = 1; the age at which a child's origin is read; the share of children called poor, and rich; the ages compared; the age of the wage split; the ages at which some have left home and students have not; the age from which a leaver is late; the years around leaving home |
| lesson | food.days | 60 | the food lesson (MODEL C9.1): days drawn after someone starts eating too little (the board stretches to the answer when it is later) |
| lesson | food.n_max | 3000 | the food lesson: the largest population on the board of the family's food bill |
| lesson | food.bins | 0.8, 0.9, 0.95, 1, 1.05, 1.1, 1.2, 1.35, 1.5, 1.75, 2 | the check of C9.1: edges of ρ, the days of food a home's income buys per member |
| lesson | food.min_homes | 20 | the check: a bin with fewer home-years is left empty |
| lesson | money.days, m_max | 60, 200 | the money lesson (C9.2): days of food saved, and coins of the day, on its two boards |
| lesson | money.bins, min_homes | 0.9 to 4 (11 edges), 20 | its check: edges of ρ; a bin with fewer home-years is left empty |
| lesson | work.age, ages | 35, [30, 65] | the work lesson (C9.3): the worker of question 2; the ages of the check (and before R) |
| lesson | work.bins, min_people | 0 to 1 by 0.1, 20 | its check: edges of S*; worker-years a bin needs |
| lesson | school.ratio_max, lam_bar | 10, 0.07 | the school lesson (C9.4): how far λ/λ̄ goes on the board, and the λ̄ it is drawn at (only the ratio matters) |
| lesson | school.bins, min_people, low_I | 0 to 10 (9 edges), 20, 0.3 | its check: edges of λ/λ̄; children a bin needs; the sentence speaks of children below this intelligence |
| lesson | love.years, step, min_people | 5, 0.25, 20 | the love lesson (C9.5): years followed after leaving home, years between two points, leavers a seed needs |
| lesson | children.n_max, ages, skill | 6, [28, 30], 0.6 | the children lesson (C9.6): children on the board; the two parents of question 2 |
| lesson | children.kids, min_couples | 4, 100 | its check: couples with up to this many children; couple-years a point needs |
| lesson | happiness.days, kappa | 400, [400, 800] | the happiness lesson (C9.7): days drawn; possessions per member before and after the change |
| lesson | happiness.bins, min_homes | 0 to 3200 (8 edges), 20 | its check: edges of possessions per member; home-years a bin needs |
| lesson | ageing.age, band, min_years | 30, 5, 100 | the ageing lesson (C9.8): the person of question 1; years per class of the life table; person-years a class needs |
| lesson | genes.generations, kids | 20, 8 | the genes lesson (C9.9): generations, and children, on its two boards |
| experiment | pairs, pairs_max, years, n0 | 5, 40, 100, 1000 | the experiment room (ANALYSIS "The experiment room"): pairs of twin worlds by default and at most; years and founders of its worlds |
| experiment | beyond, tell | 3, 4 | I = d̄ ± 3e; S* is the number of pairs at which m = 4e |
| experiment | outcomes: m | people alive and births a year 5 % of the base; mean happiness and Gini of wealth 0.01; mean effort and adults with a diploma 0.02; parent–child rank correlation 0.05 | the smallest change worth noticing, per number (owner, 2026-12-22); `reach` = how far the guess's slider goes |
| experiment | questions | malthus.N_ref 2000, family.tau 0.7, skill.delta_S 0.15, education.c1 0, love.p_search 0.5, care.c0 0.15, needs.lambda0 0.01, mortality.b_G 0.08, genetics.g0_alpha 1 | the ready question of each subject (food to genes): the knob, its new value and the number watched; `more` = other knobs offered beside those of the subject's rules |
| patterns | seeds, min_years | 3, 100 | the pattern search (ANALYSIS "The pattern search"): worlds it needs, and their shortest length |
| patterns | adult_ages, child_ages | [25, 60], [8, 18] | the ages an adult fact and a childhood fact are averaged over (the end is not included) |
| patterns | decade | 10 | years of birth ranked together |
| patterns | same | 0.8 | two life facts whose mean \|r\| is above this count as one |
| patterns | alpha | 0.05 | the false-discovery rate of the search, and the chance shared by the M confirmations |
| patterns | floor, explains | 0.1, 0.5 | the weakest mean \|r\| worth a card; the share of a link a fact must explain to be named |
| patterns | facts | 24 facts | each fact's words for a card's sentence and its subjects, in the order of a life: the first fact of a pair is the sentence's subject |

**The test tube's own config** (MODEL C8, never in `config/default.yaml`): the app copies the
run's config and sets `founders.mode: household`, `founders.household` (the household built by
the owner: members, money, possessions), `malthus.N_market` (the market's frozen population;
absent in normal worlds, where the market counts the living), `sim.invariants_every: 1`; the
system `pairing` is switched off.
