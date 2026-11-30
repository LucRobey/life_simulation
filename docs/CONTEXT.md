# Life Sim — context and vision

## What this is
A simulation of a small society of ordinary lives, inspired by YouTube channels like
*Petri Planet* and *Simulated Worlds*, but with a different emphasis:

- **Math-driven.** Every behavior comes from explicit equations: need dynamics, urgency curves,
  utilities, probabilistic choice (softmax), dynamic programming (Bellman equation), market
  price adjustment, skill accumulation. The owner loves the math and wants to understand,
  predict and analyze it, not just watch it.
- **Emergent, not scripted.** We code individual rules. Occupations, inequality, social classes,
  happiness gaps and family dynasties must *emerge*.
- **Built to be studied.** The fun part is running the world, then spending time analyzing what
  happened, finding patterns, and explaining them mathematically.

This document covers **only this first simulation** ("a life": needs, love, money, work,
education, family, luck, personality). Countries, politics, wars, maps are out of scope.

## Core research questions
1. **Do rich families stay rich?** How mobile is the society across generations, and which
   rules (inheritance, school cost, meritocracy, luck) change that?
2. **Does money make people happy?** What is the shape of the money→happiness relationship,
   and does it flatten?
3. **Does work make people happy?** For whom? Does it depend on personality?
4. **Can a poor, intelligent, hard-working child catch up with a rich, coasting one?** How often,
   and how fast?
5. **Which personalities end up happiest? Richest? Are they the same?**

## Key ideas from the design discussion
- **Individuals are random, crowds are predictable.** Each person chooses with probabilities
  (softmax). With N people, deviations from the average shrink like 1/√N (≈2% at N=2000), so
  aggregate behavior should follow mean-field equations. Where it doesn't (herding, small
  groups, feedback loops), that is emergence and worth studying.
- **Priorities come from the shape of urgency curves**, not from if/else rules. Hunger urgency
  explodes near starvation; loneliness grows steadily. Maslow's pyramid falls out of the curves.
- **Money has no value of its own.** Its value is borrowed from what it can buy. Value flows
  backward along chains (happiness ← food ← money ← work ← school), which makes multi-step
  reasoning ("I need money, so I need a job, so maybe school") emerge. Formally: the Bellman
  equation with a per-person patience γ.
- **Food saturates, comfort doesn't.** Food is a necessity (you can only eat so much). Comfort
  (possessions, a nicer life) has diminishing but never-ending returns, plus adaptation and
  comparison with neighbors. This is what makes extra money meaningful.
- **Work is mandatory if you have a job; effort is a choice.** Effort raises pay and skill but
  costs fatigue and time for love. Because money is worth more to the poor, the poor rationally
  work harder: a built-in catch-up force.
- **Intelligence ≠ education ≠ skill.** Intelligence is innate (learning speed). Education is a
  diploma, largely bought by parents (head start + credential). Skill grows with effort and
  decays without it, and its long-run level depends on effort, not on the starting point.
- **Personality is a vector of numbers**, each mapped to a parameter in the equations
  (intelligence, discipline, ambition, warmth, patience, contentment, engagement). Labels like
  "ambitious" or "lazy" are regions of trait space.
- **"Everything affects everything"** is formalized as the Jacobian matrix of the aggregate
  system: who affects whom and how strongly. Its eigenvalues tell whether the society is
  stable, cycling or collapsing. The influence graph can be generated from the modules'
  declared reads/writes.

## Influence graph (current scope)

```mermaid
graph LR
  Study --> Skill
  Study --> Credential
  Intelligence --> Skill
  Effort --> Skill
  Skill --> Wage
  Credential --> Wage
  Effort --> Wage
  Wage --> Money
  Money --> Food
  Money --> Comfort
  Money --> Savings
  Money --> Gifts
  Gifts --> Love
  Food --> Happiness
  Comfort --> Happiness
  Love --> Happiness
  Savings --> Happiness
  Effort -->|fatigue| Happiness
  Happiness -.->|feedback| Effort
  Happiness -.->|feedback| Love
  Love -->|food sharing| Food
  Money -->|inheritance| Children[Next generation]
  Money -->|tuition| Study
```

## Layers of the model

| Layer | Contents |
|---|---|
| Outcome | Happiness |
| Needs (what people feel) | Survival (hunger), love (loneliness), comfort, security, rest (fatigue) |
| Resources (what people have) | Food, money, possessions, education, skill |
| Decision engine (how they choose) | Urgency curves → value of things → softmax choice / Bellman |
| Actions (what they do) | Work (+ effort level), study, buy, socialize, be with partner, rest |
| World (what connects them) | Market prices, births & families, inheritance, luck |

## Design principles (architecture)
- Entity–Component–System style: people are IDs with data components; **systems** (modules)
  run each tick and declare reads/writes. Modules can be turned off and tested alone with stubs.
- A **needs registry**: each module registers the needs it provides; happiness combines whatever
  is registered, so new modules extend happiness without rewriting it.
- Seeded RNG, config files, invariant checks, event log + snapshots, analysis in notebooks.

## Roadmap (suggested, flexible)
The owner wants to work by interest ("two weeks on happiness, then food…"), not by rigid
layers. A sensible start:
1. **Minimal world:** people age, get hungry, buy food, work (fixed effort), die. Engine,
   logging, invariants, simple charts.
2. Needs + urgency + softmax daily choices; happiness.
3. Effort choice, skill dynamics, career levels, prices.
4. Education choice at 15 (expected returns, credit constraint, limited information).
5. Love, couples, children, inheritance.
6. Personality traits wired into all parameters; trait inheritance.
7. Luck/shocks; full analysis toolkit (mobility matrix, λ₂, Gini, Engel curves…).
Later: Bellman value iteration for planning, learning agents, other fields (health, social
influence, cooperation, crime, migration).
