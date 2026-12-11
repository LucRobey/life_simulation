# D-021 — A mother's births are at least 270 days apart (model v1.8)
**Date:** 2026-12-11 · **Status:** Accepted

## Context
The birth rule never looked at the date of the last birth: in the three v1.7 reference runs 13–14 % of
births came less than 270 days after the mother's previous one, some within days.

## Decision
- `family.birth_gap: 270` (days): after a birth the mother has none for that long (`docs/MODEL.md` A12).
  0 = the v1.7 rule, bit for bit. It holds if the baby dies, and counts the children of the founding.
- On by default: `VERSION` becomes `v1.8-birth-gap`. Older runs stay readable but are never mixed with new ones.
- New reference worlds: 300 years, N0 = 1000, seeds 42, 7, 11 (`runs/spaced_s*`); the twin worlds are run again.
- Not done: the siblings drawn at the founding may still be too close; no pregnancy as a state (no effect on work).

## Evidence before building
Twins with and without the gap (personal luck, 100 years, N0 = 1000, 5 seeds), prediction written first
(2–6 % fewer births): births 1980 → 1892 (−4.5 %), mean population −2.3 %, deaths of hunger −17 %,
mean happiness +0.002 ± 0.001 (sd over the pairs).
