# D-014 — Stable founding population with families
**Date:** 2026-12-02 · **Status:** Accepted (replaces the founders of D-007; `founders.mode: young` keeps the old start)

## Context
Founders were 1000 single adults aged 18–40: they all paired and had children at the same time,
producing a baby boom and echo waves of period ≈ 32 years (F-001), and a long burn-in.

## Decision
Founders' ages follow the stationary population c(a) ∝ S(a) (dominant Leslie eigenvector);
75 % of women 22–75 start in a couple with a man of close age; children are attached to plausible,
**viable** parents (the couple can feed everyone under the care constraints) and inherit their genes.
Everyone is still equal: m₀ coins and 200 units of possessions per person, skill 0.6 per adult, no
education. Found on the way and fixed in the model itself: the fatigue cost is continued beyond
F* = 0.99 by its tangent (overload must keep costing more, otherwise all care was dumped on one partner).

## Consequences
No founding famine (first version: ~145 starvation deaths in weeks, then ~25), births steady from
year 1. Unit tests keep the simple young start by default (`tests/conftest.py`).
