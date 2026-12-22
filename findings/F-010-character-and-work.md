# F-010 — Character and work: discipline pays in everything, and nine tenths of work is done for money

**Date:** 2026-12-22 · **Model:** v1.8 · **Runs:** `runs/spaced_s{42,7,11}`, the default world, 1000 founders, 300 years.
No new run. **Math:** `docs/ANALYSIS.md`, "Character and work".
**To reproduce every number below:** `python analysis/character.py runs findings/img`.

This answers two research questions of `docs/CONTEXT.md`. Question 5: which characters end happiest and richest, and
are they the same? Question 3: does work make people happy, and for whom?

Every number is the mean of the three runs. "sd" after it is the spread between the runs.

## Predictions (written before the script, commit `bcbd1b2`)
A throwaway prototype had already shown the trait coefficients, the cosine between happiness and wealth, and the
rank correlation of −0.13 between effort and happiness. Those were seen, not predicted. Six things were predicted:

| # | Prediction | Result |
|---|---|---|
| 1 | Within one life, the years with more work are the less happy ones | holds: slope −0.275, and −0.097 with age removed |
| 2 | Between people, those who work more are happier | **fails as written: slope 0.000.** Holds once people are compared at the same ages: +0.075 |
| 3 | More than 80 % of all work is done for money | holds: 91 % |
| 4 | The work done lowers happiness directly in more than 60 % of the worker-years | holds, and far beyond: 97.6 % |
| 5 | Work beyond the free effort rises with the need for money | holds: 0.635 in the lowest fifth of λ, 0.787 in the highest |
| 6 | With the birth decade removed, discipline stays first and ambition keeps opposite signs | holds: no coefficient moves by more than 0.012 |

## Question 5: which characters end happy, rich, with descendants
The people are the 2,778 to 2,872 per run of MODEL C5.5. One regression per outcome holds the seven traits together.
A coefficient is the sd of the outcome that one sd of the trait is worth.

![what each trait is worth](img/F-010-traits.png)

| Trait | Lifetime happiness | Wealth rank | Descendants |
|---|---|---|---|
| Discipline | **+0.36** | **+0.37** | **+0.23** |
| Engagement | **+0.25** | +0.09 | −0.01 |
| Ambition | **−0.12** | **+0.12** | −0.02 |
| Intelligence | +0.03 | +0.11 | +0.03 |
| Patience | −0.05 | +0.07 | +0.02 |
| Warmth (placebo) | −0.00 | −0.00 | −0.00 |
| Contentment (placebo) | −0.00 | −0.01 | +0.00 |

- **Discipline is worth the most in all three.** No other trait reaches half of it for wealth or for descendants.
- **Ambition is the one trait that separates rich from happy.** It has the same size and opposite signs, in every run.
- **Engagement makes people happy and evolution cannot see it.** Its coefficient on descendants is −0.01 with a spread
  of 0.02 between the runs.
- **The happiest and the richest are similar characters, not the same.** The cosine between the two directions is 0.73
  (sd 0.02). Two unrelated directions in 7 dimensions give 0 with a spread of 0.38. Written as happiness = 0.80 × wealth
  + rest, the rest is +0.19 engagement, −0.21 ambition, −0.10 patience: the character that is happier at the same
  wealth.
- **Wealth and descendants reward the same character, in different people.** The two directions have a cosine of 0.87.
  Yet the richest tenth and the tenth with the most descendants share 2 to 4 % of their members, where chance gives
  10 %. Wealth is counted per member of the household, so each child lowers it.
- **Prediction 5 of MODEL C5 goes the other way.** It said the character with the most descendants is not the
  happiest. The tenth with the most descendants holds 24 to 28 % of the happiest tenth, against 10 % by chance.

## Question 3: does work make people happy, and for whom
The effort rule (MODEL A6) has two terms with money and two without. The two without are the direct payoff of work,
g(e; t) = ln(1 + j e) + ω_F [φ(F*(e + t)) − φ(F*(t))], in units of ln H. Its maximum e° is the free effort: what a
person would give if money were worth nothing. The worker-years are the 161,127 to 163,166 per run of full work after
year 100.

![free effort and the effort given](img/F-010-plane.png)

- **Work lowers happiness directly for almost everyone.** g is negative in 97.6 % of the worker-years, with a mean of
  −0.119. The spread of ln H between worker-years is 0.142, so the direct cost of a year's work is 0.84 of that spread.
  The joy of work adds 0.076 and the fatigue of the same work removes 0.195.
- **The first unit of work is pleasant for 28 % of the worker-years**, and for 34 % with no child to care for. They are
  the disciplined and engaged corner of the left panel. Below the dashed line the free effort is zero.
- **People give ten times their free effort.** The mean free effort is 0.07 and the mean effort given is 0.80. Work
  beyond the free effort is 91 % of all work (sd 0.9 point). Even in the most engaged third, the free effort is 0.19,
  the effort given is 0.83, and g is negative in 93 % of the years.
- **The effort given follows discipline, not engagement.** The right panel is striped vertically. One sd of discipline
  is worth +0.87 sd of a person's mean effort, one sd of engagement +0.13.

### The same question has two answers
![happiness against effort](img/F-010-effort.png)

Over all worker-years, effort and happiness have a rank correlation of −0.12. That number mixes two links of opposite
sign.

| Comparison | Slope of happiness on effort | z per run | Correlation |
|---|---|---|---|
| Within one life | −0.275 | −88, −99, −96 | −0.52 |
| Within one life, age removed | −0.097 | −26, −34, −31 | −0.26 |
| Within one life, age removed, care held fixed (added after) | −0.177 | −52, −60, −61 | −0.47 |
| Between people, as predicted | +0.000 | +0.1, +0.9, −0.9 | +0.00 |
| Between people, age removed (added after) | +0.075 | +19, +21, +17 | +0.27 |
| Between people with 40 worker-years, nothing removed (added after) | +0.078 | +15, +16, +13 | +0.27 |

- **Between people, those who work more are happier.** They are the disciplined: the left panel is flat up to an
  effort of 0.8 and rises steeply above it.
- **Within one life, the years with more work are the less happy years.** The middle panel falls through zero in every
  run.
- **Why prediction 2 failed as written.** A run holds people seen only young and people seen only old. Every life has
  the same three ages:

  | Age | Effort | Care load | Happiness | λ |
  |---|---|---|---|---|
  | 19–29 | 0.86 | 0.11 | 0.59 | 7.0 |
  | 30–44 | 0.86 | 0.15 | 0.64 | 8.2 |
  | 45–63 | 0.70 | 0.04 | 0.74 | 1.8 |

  A person seen only before 45 has much effort and little happiness, whatever their character. That link is negative
  and cancelled the positive one between characters. Comparing people at the same ages, or keeping only whole working
  lives, gives +0.08 either way. These two checks were added after the result and are not predictions.

## Why (the math)
**1. The need for money sets the effort, the character sets the free effort.** The first term of the effort rule is
λ · w(e): the wage weighed by the household's shadow price of money. Cut by fifths of λ within each year:

| Fifth of λ | Effort | Free effort | Beyond it | g | Happiness | Care load |
|---|---|---|---|---|---|---|
| lowest | 0.77 | 0.13 | 0.64 | −0.05 | 0.71 | 0.01 |
| 2 | 0.77 | 0.09 | 0.68 | −0.08 | 0.69 | 0.04 |
| 3 | 0.80 | 0.06 | 0.74 | −0.11 | 0.67 | 0.09 |
| 4 | 0.83 | 0.05 | 0.78 | −0.15 | 0.64 | 0.15 |
| highest | 0.83 | 0.04 | 0.79 | −0.21 | 0.61 | 0.21 |

The households that need money most are those with young children: the care load goes from 0.01 to 0.21. Care also
tires, so it lowers the free effort while the need for money raises the effort given. This is the within-life link:
the years with children are years of more work and less happiness.

**2. Care and paid work compete for the same fatigue.** Within one life a person who gives 0.1 more effort carries 0.04
less care (slope −0.415). With the care load held fixed, the slope of happiness on effort goes from −0.097 to −0.177:
the raw slope understates the cost of a year's extra work, because that year has less care in it.

**3. Why discipline pays three times.** The cost of effort is k = k₀ (1.5 − D). A disciplined person tires less from
the same load, so the effort rule gives them more effort (+0.87 sd), which gives wage and skill. Over the worker-years
they are also happier at work (+0.24 sd) while carrying more of the care (+0.40 sd of care load). The same low cost
of load serves paid work and child care, which fits wealth and descendants rewarding the same character.

**4. Why ambition splits wealth and happiness.** Ambition raises the weight of comfort, w_c = w_c0 (0.5 + A), and
speeds up aspiration, λ_a = λ₀ (0.5 + A) (MODEL A2, A3). A higher weight of comfort makes the spending rule (A5) buy
more possessions, and possessions count in wealth. Comfort satisfaction, (1 + κ) / (2 + κ + a), compares possessions with aspiration, and their aspiration catches up
faster. This is the "rich but unhappy" character of hypothesis AN.6, here as two coefficients of opposite sign.

**5. Why engagement is invisible to evolution.** Engagement enters happiness as the factor 1 + j₀ G e and enters the
effort rule as ln(1 + j e). It moves effort a little (+0.13 sd) and happiness a lot (+0.25 sd). The model's fitness is
the number of descendants (MODEL Part C), and engagement's coefficient on it is −0.01. A trait can make its carriers
happier for 300 years without spreading.

## How reliable
- **The standard errors hold.** Warmth and contentment are read by no rule. Their 18 t values have an sd of 0.95 and a
  largest |t| of 1.89, as draws of N(0, 1) would. Relatives sharing genes and homes did not shrink the errors.
- **The same people as the app.** The top-tenth overlaps recomputed by the script equal those of `winners.parquet` in
  the three runs (0.235, 0.282, 0.259 for descendants and happiness).
- **The direct payoff is the model's.** Two tests hold g equal to `labor.effort_utilities` at λ = 0 and to the ratio of
  two `happiness.happiness`. Each formula of the script was broken on purpose once, and a test failed each time.
- **The payoffs are upper bounds.** The log holds the year's mean effort and g is concave, so the true mean payoff of a
  year is at or below the one given. The 97.6 % is a lower bound.
- **Part of question 5 is written in the rules.** Engagement multiplies happiness and discipline divides fatigue by
  construction. What the rules do not say: that discipline outweighs engagement, that ambition costs as much happiness
  as it earns wealth, that discipline also pays in descendants through care, and that engagement earns no descendants.
- **The 91 % belongs to the default world.** It depends on the joy of work j₀ = 0.2 and the weight of rest w_F = 0.5.
  Three runs of one world say nothing about other values.
- **Three checks came after the result.** Age removed, whole working lives and care held fixed were added to explain
  prediction 2. They are marked "added after" above and in `docs/ANALYSIS.md`.

## What's next
- **AN.6 on the hypothesis board.** Done on 2026-12-22 (MODEL C5.6, "ANALYSIS 6", digest v7). "Rich but unhappy" is
  supported in the 51 runs on disk that have a complete cohort, which are 45 distinct histories in 17 worlds: z from
  4.8 to 12.6 for wealth and from 5.7 to 11.1 for happiness. The 207 hundred-year runs have too few people. The card
  says that envy and warmth are not tested.
- **AN.1 has its second half.** Done on 2026-12-22 (MODEL C5.6, "ANALYSIS 1", digest v8). "The poor work harder"
  stays refuted by wealth rank (z about −11): between people the rich work more, because discipline raises effort
  and wealth together. The cause of the sentence is now part b: at the same age, in years with no child to care for,
  a person gives +0.09 more effort in the half of their years when the household needs money most (z = +71). Part b
  is supported in all 258 runs on disk. Over all the years, care included, it is +0.04 in the default world and
  negative in 8 runs of worlds with heavy care or short lives.
- **How much work is for money, against j₀ and w_F.** An Atlas line on each knob would show where the 91 % falls, and
  whether a world exists where most people work for pleasure.
- **Not looked at:** happiness in retirement on its own, and the same questions in a world with skill compounding (α > 0).
