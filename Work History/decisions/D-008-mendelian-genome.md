# D-008 — Mendelian genome (DNA) instead of averaged traits
**Date:** 2026-11-30 · **Status:** Accepted (supersedes the trait rule of D-007/A2)

## Context
The owner wants characters and behaviours to evolve: those that produce more descendants
should spread. The v1 rule T_child = ρ·mean(parents) + (1−ρ)·0.5 + noise averaged the parents
(halving genetic variance each generation) and pulled every trait back to 0.5, so evolution was
impossible.

## Decision
Each person has genes on the real line; trait = sigmoid(gene). A child copies each gene from the
mother or the father (½ each) and mutates with probability μ = 0.02 (N(0, 0.2²)). Founders'
genes ~ N(0, 1). Selection is measured with the Price equation (`analysis/evolution.py`).

## Consequences
Variance is kept across generations; neutral genes drift as Wright–Fisher predicts (tested).
Future preference genes (love, children) plug into the same genome.
