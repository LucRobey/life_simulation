# D-020 — Personal luck: each person carries their own dice
**Date:** 2026-12-11 · **Status:** Accepted

## Context
Twin Worlds (G3) compares two worlds with the same seed and one rule changed. Today one sequence of
random numbers feeds everything, so one extra death shifts every later draw and the twins share
little more than chance. `docs/REPORTING.md` §4 proposed one sequence per system. A prototype
(N0 = 400, 60 years, 2 seeds, skill.alpha 0 against 0.5) measured what founders keep in common:

| | one sequence | per system | per system and day | per person | unrelated luck |
|---|---|---|---|---|---|
| same first spouse | 10 % | 17 % | 15 % | 47 % | 2 % |
| same day of death | 0 % | 2 % | 41 % | 96 % | 0 % |
| children, correlation | 0.54 | 0.47 | 0.64 | 0.82 | 0.44–0.57 |

## Decision
- A draw is a function of who it is for, what for, and the day: `docs/MODEL.md` A15.
- It is an option, `sim.luck: personal`; the default `stream` keeps every past history bit for bit,
  so `VERSION` does not change (the laws are the same, only the source of the dice).
- `sim.dice` gives the same founders other dice: the "unrelated luck" that twins are compared with.
- One sequence per system is dropped: it barely helps.

## Consequences
- A world with personal luck is another world for the app (`sim.luck` is a knob), never mixed with the old ones.
- A baby's key follows its mother: its twin can have another father (the page must say so).
- Twins drift apart over generations: twin worlds last about 100 years, not 300.

## Evidence (2026-12-11)
- `stream` replays the first 40 years of `fstable_s42` (N0 = 1000) identically: events, daily, yearly, pairs.
- Same laws, `python analysis/luck_check.py 12 60 400` (rule chosen before: |t| < 3 for all five; largest 1.15):

| outcome | stream | personal | difference ± s.e. | t |
|---|---|---|---|---|
| births per 1000 a year | 22.64 | 22.64 | +0.01 ± 0.27 | +0.02 |
| deaths per 1000 a year | 10.32 | 10.30 | −0.02 ± 0.19 | −0.11 |
| mean population | 579.4 | 578.2 | −1.1 ± 6.4 | −0.18 |
| mean happiness | 0.7462 | 0.7467 | +0.0005 ± 0.0004 | +1.15 |
| Gini of money at year 60 | 0.501 | 0.511 | +0.010 ± 0.018 | +0.53 |

- Speed: 185 s a run against 197 s for `stream` (same machine load).
