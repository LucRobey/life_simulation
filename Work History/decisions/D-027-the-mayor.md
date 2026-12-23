# D-027 — The Mayor: a village hall in the model, a game of its own
**Date:** 2026-12-23 · **Status:** Accepted

## Context
The owner wants a game where you are the mayor of the village, with a tax and money to spend. A prototype on six
islands tested the idea before the plan. The owner approved the plan and asked for bankruptcy on top of it.

## Decision
- The model gains a village hall (MODEL A16): tax on wages, land, help for the poorest, grain store, bad harvests, debt.
  Off by default: histories without it do not change.
- The Mayor is a separate app in `mayor/`, built on The Keeper's parts.
- An election every ten years: each adult compares their life with their own life in a twin village without a hall.
- You lose when voted out, or when the debt passes a year of the village's wages.
- What is not spent goes to the grain store, what is overspent is borrowed: two dials for spending, not three.

## Left out, after testing
- School paid by the village: invisible. Sharing the tax equally: wins at any rate, even 90 %.
- Voting on "is my life better than before?": cannot be lost, habits adapt and the dead do not vote.
