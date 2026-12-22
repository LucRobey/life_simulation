# D-022 — Subjects across the chapters, each with an interactive maths lesson
**Date:** 2026-12-22 · **Status:** Accepted (owner: "Approve, food lesson first")

## Context
The owner wants someone who sees the app for the first time to understand it: choose a subject (food, love, money…), get an
interactive maths lesson, run experiments easily and search for emerging patterns.

## Decision
- Nine subjects; each of the 17 rules belongs to exactly one. A subject is a way across the six chapters, which stay as they are (D-018).
- A lesson has five steps: look, build the rule, guess then try, work it out, check it in the world. It is a room of The rules.
- Its maths is derived in `docs/MODEL.md` C9 first and tested against the model's functions. No rule of the model changes.
- Order: the subjects and the food lesson; the owner tries it; then the other eight lessons, the experiment room, the pattern search.

Spec: `docs/APP.md` §9.12, `app/LAYOUT.md` §3.5.
