# The Mayor: rules and maths

The model's equations (tax, land, help, harvest, store, debt) are in `docs/MODEL.md` A16. This file has what only the game adds.

## A game
- The village is The Keeper's: 110 founders, η = 2, personal luck. The first year nobody rules.
- **Three dials**, each 0 to 40 of every 100 coins earned: tax τ, land b_land, help b_help. They can change every year.
  What is not spent goes to the grain store; what is overspent is borrowed at 5 % a year.
- **An election every ten years**, eight at most. The game ends when you are voted out, when the debt passes a year of the
  village's wages (bankrupt), or after the eighth election. The score is the number of years in office.

## The rival's village
On each election day the village is copied and its hall closed: no tax, no spending, no store, no debt. The cleared land
stays. Both villages have the same dice and the same weather (A15, A16). So each term is judged on that term alone, and a
debt weighs on you only.

## The vote
```
V = Σ_{i in A} σ((H_i − H'_i) / s) / (|A| + |D|),   s = 0.01
```
- A: adults alive in your village. H_i is a person's mean happiness over the last year, H'_i the same person's in the rival's village.
- D: adults dead here and alive there. Each counts as a vote against. Someone alive only here counts as a vote for.
- V is rounded to 0.1 % and must be **above** 50 %. Doing nothing without debt gives exactly 50.0 %, and loses.
- Every voter has a counterpart: nobody born since the last election is 18.
- V is the expected share, not a draw: the luck of a ballot would hide what the budget did.

**Polls** give the same V at the end of each year, except in the last two years before the vote.

## Whole games by automatic mayors
`python -m mayor.balance`, 2026-12-23. Budgets are (tax, land, help). Years in office on villages 1, 2 and 3.

| Mayor | Years in office | How it ends |
|---|---|---|
| Nothing (0, 0, 0) | 10, 10, 10 | voted out at exactly 50 % * |
| Tax and hoard (20, 0, 0) | 10, 10, 10 | voted out (31 to 33 %) * |
| Help only (20, 0, 20) | 30, 10, 10 | voted out, nobody starves * |
| Overspend (5, 15, 15) | 4, 4, 4 | bankrupt * |
| No tax, land and a little help on credit | 10, 10, 10 | voted out (39 to 50 %) * |
| Half and half (20, 10, 10) | 70, 10, 10 | voted out |
| Much land (20, 20, 0) | 20, 30, 30 | voted out |
| A little land (8, 8, 0) | 20, 50, 80 | voted out twice, never on village 3 |
| Land, help and a store (28 or 20, 10, 10) | 10, 10, 30 | voted out |
| Gifts on credit before each vote | 19, 20, 19 | wins the first election with 62 to 69 %, then bankrupt |
| Foresight: tries 7 budgets each term, keeps the best | 70, 80, 80 | never voted out on villages 2 and 3 |

\* played before land became dearer with each field; the first three and the bankruptcies hardly depend on it.

What these games say:
- **It can be won.** A mayor who sees the future lasts 70 to 80 years without borrowing. Allowed to borrow, the same mayor won twice
  on village 2, then lost: with that debt no budget could win any more.
- **No fixed budget wins everywhere**, and the same budget meets different luck: harvests differ from village to village.
- **Land wins votes, help saves lives.** Land works at once for everybody; help is paid by the middle, who are many.
- **Credit buys an election** and is paid in the next term.
- Without the rising price of land, (8, 8, 0) lasted 70, 80 and 80 years: a game that needed no thought.

## Honest limits
- Three villages are few: a single row can move a lot with other seeds.
- Happiness averages the living in the last year only, so gifts just before a vote pay more than gifts early on.
- The store helps in bad years but costs votes in good ones. In a term without a bad harvest it is money lost.
- The rival's debt is simply forgiven. A real successor would inherit it.
