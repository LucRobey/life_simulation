# F-011: Catching up. The rich child's lead ends the day they leave home

**Date:** 2026-12-22 · **Model:** v1.8 · **Runs:** `runs/spaced_s{42,7,11}` (the default world, α = 0) and
`runs/alpha18_1.0_y300_s{42,7,11}` (the same world, α = 1), 1000 founders, 300 years. No new run.
**Math:** `docs/ANALYSIS.md`, "Catching up".
**To reproduce every number below:** `python analysis/catchup.py runs findings/img`.

This answers research question 4 of `docs/CONTEXT.md`: can a poor, intelligent, hard-working child catch up with a
rich, coasting one? How often, and how fast?

**Answer.** Yes, by age 19 or 20. At 30 the poor able one is wealthier in 55 % of the pairs and better paid in 76 %.
The speed does not come from work. A child who leaves home loses the family's wealth, and at the same character almost
nothing of a rich home is left two years later.

Every number is the mean of three runs. The children are the 4,187 to 4,322 per run who were 12 after year 100. The
poor able are 125 to 176 per run, the rich coasting 292 to 336.

## Predictions (written before the script, commit `2c88bbb`)
A throwaway prototype had already shown the chances by age and the head start by age. Those were seen, not predicted.

| # | Prediction | Result |
|---|---|---|
| 1 | At 19 to 21, the head start is above 0.4 among those still at home and below 0.2 among those who left | **half fails**: 0.32 at home, 0.02 gone. The contrast is there, the threshold was too high |
| 2 | On each person's own date, leaving takes more than half of the head start | holds in every run: 0.47 before, 0.17 after |
| 3 | The gift grows with origin, and three years later less than half of the head start is left | holds: z above 32, then 0.17 falls to 0.01 |
| 4 | In the wage lead of the poor able, skill and effort count for them and the diploma against them | **half fails**: skill and effort do, the diploma counts for nothing (−0.001, its sign changes between runs) |
| 5 | Skill counts for more than effort in that lead | **fails**: +0.080 for skill, +0.087 for effort |

## How often, and how fast
![chance by age](img/F-011-chance.png)

| Age | 16 | 18 | 19 | 22 | 30 | 40 | 50 | 60 |
|---|---|---|---|---|---|---|---|---|
| more wealth | 0.06 | 0.33 | 0.51 | 0.59 | 0.55 | 0.51 | 0.59 | 0.70 |
| higher wage | | | | 0.76 | 0.76 | 0.78 | 0.84 | 0.87 |

- **The odds are even at 19, 20 and 19** in the three runs. The se of one run is 0.03 to 0.04.
- **Between 20 and 50 the wealth lead is small.** It is 0.51 to 0.59, against 0.76 to 0.84 for the wage.
- **The lead grows after 50**, to 0.70 at 60.
- **The dip at 40 is not explained.** It is about 2 se below the values around it. The poor able live in larger
  households at that age (3.53 people against 3.26), which divides their wealth more. The script does not test whether
  that is enough.

## Why so fast: leaving home
The head start h is the wealth rank a child of the richest home has above a child of the poorest, at the same seven
traits.

![leaving home](img/F-011-leaving.png)

- **The drop follows the person's own date.** One year before leaving h is 0.47. At the first yearly row after, it is
  0.17, then 0.05, then 0.02.
- **Students show that age is not the cause** (check added after the results). Those who left before 19 fall from 0.50
  at 17 to 0.04 at 19. Those who stayed until 20 or later still have 0.37 at 19, and fall from 0.25 at 21 to 0.03 at 23.
- **The rule behind it.** A leaver receives the parents' altruism times one member's share of the home (A13). The gift
  is 236 coins and goods for the richest fifth of origins and 90 for the poorest. Goods wear out at 0.2 % a day, so
  48 % of them are left after one year and 11 % after three.
- **The head start was already shrinking before.** It goes from 0.68 at 14 to 0.49 at 17, because the homes themselves
  change rank.

## Where the wage lead comes from
At 30 the poor able earn 0.172 more in ln wage, about 19 %.

| Part of the gap of ln wage | Poor able minus rich coasting | Poorest fifth minus richest fifth |
|---|---|---|
| skill | +0.080 | −0.048 |
| effort | +0.087 | −0.057 |
| diploma | −0.001 | −0.020 |
| remainder | +0.006 | −0.003 |
| **total** | **+0.172** | **−0.127** |

- **The rich home buys no diploma lead here.** A pupil passes a school year with a chance that rises with intelligence,
  and the poor able were chosen intelligent.
- **Poor children as a group stay behind.** Without choosing on character, a child of the poorest fifth earns more than
  one of the richest fifth in 35 % of the pairs. Skill and effort make most of that gap, the diploma a sixth.
- **Character explains the group's wealth gap.** At 30, h is 0.02 at the same traits. The poorest homes raise children
  with less of the traits that pay, and those traits are inherited.

## When skill compounds (α = 1)
![head start by age](img/F-011-head-start.png)

- **The head start fades at the same moment.** h is 0.07 at 19, against 0.05 with α = 0.
- **A little more may remain in the twenties.** At 25 h is 0.055 against 0.025. The difference is about 2 se, below the
  3 se this project asks for. It is gone at 40 in both worlds.
- **Even odds come at 19, 25 and 19.** The poor able still earn more in 75 % of the pairs at 30, and their lead in
  ln wage is 0.42 instead of 0.17. Compounding widens the gap between characters, not between homes.

## How far to trust it
- **Errors are by family.** Siblings share a home, so their errors are added before squaring. On made-up worlds with no
  head start, z has a spread of 1.
- **The placebos do nothing.** Warmth and contentment, read by no rule, give t values of sd 0.79 (α = 0) and 1.03
  (α = 1).
- **"Coasting" means low discipline**, which is fixed at birth, not low effort in a given year.
- **Being poor is relative.** The poorest fifth of homes is still a home where the child lived to 12.
- **Students are not drawn at random.** Their parents could pay and they passed. The early and late groups are compared
  each with itself over time, not with one another.
- **One world, one knob.** Three seeds of the default world and three with α = 1.

## What's next
- **AN.2 is on the hypothesis board.** Done on 2026-12-22 (MODEL C5.6, "ANALYSIS 2", digest v9). It asks the question of
  this finding about skill instead of wealth: how much of the skill lead given by a diploma is left five years after
  leaving home? With α = 0 the mean is 4 %, and all 212 runs say that the lead fades. With α = 1 it is 120 %, because
  the lead first grows, and all 12 runs say that it persists. Weak compounding is not enough: α = 0.25 leaves 19 %
  (6 runs refuted) and α = 0.5 leaves 50 % (20 of 22 undecided). After 20 years 55 % is left with α = 1, and 25 %
  after 30. So a head start in skill can last for decades, while the one in wealth ends on leaving home in both worlds.
- **A choice for the owner.** Nothing a family owns lasts beyond the gift, so rich homes cannot stay rich through their
  children. F-006 reached the same point from the other side: wealth earns nothing. An asset that lasts and is handed
  down would be the rule to add.
