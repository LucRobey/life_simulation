# The Keeper: rules and score

You are the island's gentle god for 80 years. Every ten years a messenger brings three cards; you play one (or
let them be), bet on what it will do, and watch ten years go by.

## What you control
**Only the island's rules.** A card moves one ladder of the config by one step, from now on: `LADDERS` in
`game.py`. The systems read these numbers every day, so nothing is wrapped or scripted. No person is ever touched.
One number differs from the lab's island for the whole game: η = 2 instead of 1 (`malthus.eta`), so bread gets dearer
faster with every mouth, and the island stays small enough to look at. Values used only at the founding (founders, first
genes, first coins) are not cards.

## Three islands, the same dice
With personal luck (MODEL A15) each person has their own dice, whatever the others do. So we can run
- **your island**, with all your cards;
- **its twin**, copied the day you choose, living the same ten years *without this season's card*;
- **the untouched island**, which never had a keeper (shown at the end).

`effect of the card = your island − its twin`. It holds two things: what the rule does, and the accidents that grow
from it (a baby who exists on one island only). A change that alters nothing gives a twin equal to the last digit, so
the difference always comes from the card; but on about 110 people the *size* of it is partly luck.

## The bet
Before the ten years, one tap: will this number be **lower, about the same or higher** than if you had not played the
card? "About the same" means a difference smaller than the number's **luck band** (`NUMBERS`), about one standard
deviation of the same card's effect from one test island to the next. A right bet gives **10 points**, always: with
three answers, blind guessing earns 3.3 on average, so 8 bets measure understanding.
- **Rounded first.** The difference is taken between the two numbers as the page shows them (0.77 against 0.73 is 0.04), so
  anyone can check a bet by eye.
- **Which number?** Any link of the card's chain that is not obvious (`questions`): the one asked least so far, then the
  longest ago. A question comes back only when the card has nothing else to ask.
- **The race.** During the ten years two pegs hike the number: you and the twin. The twin's path is as wide as the luck
  band, so ending on it is a tie. Births, deaths and diplomas are counted from the first of the ten years.
- **Card or luck?** After the bet the page says how often each answer came out when the card was played alone on six
  test islands. When your island disagrees with the usual answer, it says luck (or your earlier cards) did it.
- **The chain** is what usually happens. A link that did not happen here is told as "Usually … But not here."

## Favours (the game's own rule, not the model's)
In the model wages and pensions come from an outside economy: some cards are free lunches. So each card has a price in
favours, set by hand: roughly, the more it helped in the tests, the dearer. Cards that hurt (or ask people to work longer or wait) give
favours back. You start with 5, get 1 each new season, 1 more for playing nothing, and pay 2 to see three other cards.
You can **stake 1 to 3 favours on a bet**: right, they come back doubled; wrong, they are gone. Someone who guesses blindly loses
a third of what they stake on average; someone who understands the cards earns their next cards. With 2 a season,
sensible play ended with favours to spare and betting well changed no star; with 1 it does (tables below).

## The mission and the score
`score = mission points (0–100) + 10 × right bets (0–80) + favours left`

`mission points = 100 · clip((v − v0) / (v3 − v0), 0, 1)`
- `v`: the mission's number on your island (at the end; hunger deaths add up over the last 40 years), rounded to the decimal the page shows;
- `v0`: what an island without a keeper reached on average in the tests, so **doing nothing is worth about nothing**;
- `v3`: the third star, what careful play reaches on a good island.
"No empty bowls" counts only the last 40 years; the first 40 are shown as a rehearsal. So an early disaster can be made
good (measured below).
A straight line, because each person fed or each point of equality should count as much as the next one. Stars are the
three lines of `MISSIONS`. "Fill the island" counts only if happiness is 72 or more (about what an untouched island reaches): otherwise crowding alone would win.

**What each card did to the wish** (end page): `mark = your island − its twin` on the mission's number, after that card's own
ten years; hunger deaths count from season 5 on. These marks are already computed for the seasons. They do not add up exactly to
`your island − the untouched island`: a card goes on working after its ten years, and mixes with later cards. When the two
sums differ, the page gives both.

## What each card really does (measured)
Your island minus its twin after ten years, card played alone on six settled islands of about 110 people (seeds 1 to 6, year
10 to 20): mean ± standard deviation. `python -m keeper.game` measures it again.

| Card (setting) | favours | people | hunger deaths | bread | days saved | effort | happiness | richest fifth, % |
|---|---|---|---|---|---|---|---|---|
| Clear the wild wood (N_ref 110 → 150) | -3 | +6.2 ± 3.9 | -0.5 ± 1.4 | -0.39 ± 0.02 | +15.1 ± 2.5 | -7.2 ± 0.8 | +3.1 ± 0.4 | -2.0 ± 1.4 |
| Let the wood grow back (N_ref 110 → 85) | +3 | -19.7 ± 3.7 | +17.2 ± 4.1 | +0.12 ± 0.10 | -2.4 ± 2.7 | +1.2 ± 2.1 | -1.8 ± 0.5 | -0.6 ± 1.4 |
| Boats full of orders (Phi 2 → 2.5) | -3 | +3.3 ± 1.8 | -0.2 ± 1.0 | +0.06 ± 0.04 | +4.3 ± 1.9 | -3.0 ± 0.9 | +1.3 ± 0.4 | -1.7 ± 1.1 |
| The boats stay away (Phi 2 → 1.7) | +3 | -4.7 ± 3.6 | +4.8 ± 5.0 | -0.08 ± 0.06 | -1.9 ± 2.6 | +1.1 ± 1.1 | -0.8 ± 0.3 | +1.2 ± 2.1 |
| Thick soup for the old (pension 0.6 → 1) | -2 | +1.0 ± 1.1 | -0.2 ± 1.0 | +0.02 ± 0.02 | +2.7 ± 1.9 | -0.5 ± 0.6 | +0.4 ± 0.2 | -2.9 ± 0.9 |
| Thin soup for the old (pension 0.6 → 0.3) | +4 | -9.0 ± 2.9 | +18.5 ± 2.8 | -0.15 ± 0.05 | +7.1 ± 1.8 | -3.3 ± 1.5 | +1.5 ± 0.6 | -2.6 ± 3.0 |
| A village nursery (c0 0.3 → 0.1) | -2 | +6.3 ± 3.7 | +2.5 ± 2.8 | +0.11 ± 0.07 | -2.9 ± 2.4 | +6.1 ± 1.1 | +0.3 ± 0.4 | +2.3 ± 2.7 |
| A healer moves in (a_G 0.0001 → 4e-05) | -1 | +4.5 ± 3.3 | +1.0 ± 3.3 | +0.09 ± 0.06 | -3.5 ± 3.0 | +1.3 ± 1.4 | -0.9 ± 0.5 | +1.7 ± 1.5 |
| Rest your bones (R 65 → 58) | -1 | -0.3 ± 0.5 | +1.5 ± 1.2 | -0.01 ± 0.01 | -4.7 ± 1.5 | -0.6 ± 2.6 | +0.3 ± 0.2 | +1.7 ± 3.0 |
| A few more harvests (R 65 → 72) | +2 | +0.2 ± 0.4 | +0.0 ± 0.0 | +0.00 ± 0.01 | +3.1 ± 1.2 | -0.4 ± 1.0 | -0.2 ± 0.1 | -2.0 ± 1.2 |
| Pay the craft (kappa_S 1 → 2) | -3 | +2.5 ± 1.4 | -0.3 ± 0.8 | +0.05 ± 0.03 | +9.9 ± 1.6 | +0.3 ± 0.8 | +1.5 ± 0.1 | -1.7 ± 1.7 |
| Same pay for all (kappa_S 1 → 0.2) | +2 | -12.2 ± 4.4 | +12.5 ± 5.8 | -0.21 ± 0.07 | -6.6 ± 3.8 | -12.0 ± 2.6 | -0.3 ± 0.2 | +0.6 ± 2.8 |
| Better tools (f_work 0.1 → 0.075) | -4 | +4.7 ± 1.6 | -0.2 ± 1.6 | +0.08 ± 0.03 | +4.1 ± 3.0 | +18.7 ± 1.4 | +2.1 ± 0.2 | -0.3 ± 1.5 |
| Songs in the fields (j0 0.2 → 0.6) | -4 | +0.3 ± 1.0 | -0.5 ± 1.2 | +0.01 ± 0.02 | +2.7 ± 2.1 | +6.8 ± 0.6 | +4.1 ± 0.4 | +1.3 ± 1.3 |
| The mainland hires scholars (kappa_E 0.3 → 1) | -2 | -0.2 ± 1.9 | +0.2 ± 1.6 | -0.00 ± 0.03 | +0.9 ± 1.1 | -1.9 ± 0.6 | +0.4 ± 0.4 | +2.2 ± 2.4 |
| Storks on every roof (p_max 0.5 → 1) | -1 | +2.8 ± 1.3 | +0.2 ± 0.4 | +0.05 ± 0.03 | -2.6 ± 1.9 | +0.7 ± 0.6 | -0.3 ± 0.2 | +1.8 ± 1.9 |
| No hurry, storks (p_max 0.5 → 0.2) | +1 | -5.3 ± 1.2 | -0.5 ± 1.2 | -0.09 ± 0.02 | +6.4 ± 2.8 | -1.4 ± 0.9 | +0.2 ± 0.2 | -3.5 ± 1.7 |

Dropped, because nobody could see them (same test, with η = 1): inheritance tax τ 0 → 0.8 (0.0 on every number; on test
island 1, inheritances were 4 events in 30 years), free school (adults with a diploma +0.5 points), dear school (−1.6),
cheap comfort goods, harvest balls (more meetings), faster learning. School is played through the diploma's pay instead.

## Can you win? (whole games)
"Sensible" picks the affordable card that helps the mission most. Each cell: average value; stars island by island;
average mission points.
These two tables were made before bets were judged on rounded numbers; that changes a rare borderline bet, and they were not run again.

**Six islands the star lines were drawn on (seeds 103 to 108)**

| Mission | untouched | random play | sensible, no stakes | sensible, stakes 3 on the usual answer |
|---|---|---|---|---|
| Fill the island (150, 190, 230) | 108; stars 0 0 0 0 0 0; 1 points | 116; stars 0 1 0 0 0 0; 7 points | 213; stars 2 1 0 0 0 0; 22 points | 250; stars 2 3 1 3 3 3; 89 points |
| No empty bowls (4, 2, 0) | 6; stars 0 1 3 1 0 0; 33 points | 10; stars 0 0 1 1 1 0; 24 points | 2; stars 2 2 2 3 1 2; 78 points | 2; stars 2 2 2 3 2 1; 78 points |
| A fairer island (37, 34, 31) | 40; stars 0 0 0 0 0 0; 16 points | 40; stars 0 0 1 1 0 0; 18 points | 33; stars 3 2 3 2 0 1; 71 points | 33; stars 3 2 3 2 0 0; 71 points |
| Glad to be here (75, 79, 83) | 73; stars 0 0 0 0 0 0; 5 points | 73; stars 0 0 1 0 0 0; 11 points | 77; stars 2 0 1 0 2 1; 46 points | 80; stars 1 1 2 2 2 2; 69 points |
| **All stars** | **5 of 72** | **7 of 72** | **32 of 72** | **47 of 72** |

**Four fresh islands, run once after every number was fixed (seeds 401 to 404)**

| Mission | untouched | random play | sensible, no stakes | sensible, stakes 3 on the usual answer |
|---|---|---|---|---|
| Fill the island (150, 190, 230) | 121; stars 0 0 0 0; 4 points | 147; stars 0 1 0 0; 21 points | 228; stars 0 2 2 2; 66 points | 290; stars 3 3 3 3; 100 points |
| No empty bowls (4, 2, 0) | 10; stars 0 0 0 0; 4 points | 28; stars 0 0 0 0; 0 points | 2; stars 1 2 3 1; 68 points | 2; stars 1 2 2 3; 75 points |
| A fairer island (37, 34, 31) | 44; stars 0 0 0 0; 0 points | 47; stars 0 0 1 0; 8 points | 35; stars 1 2 1 0; 57 points | 35; stars 1 2 1 0; 57 points |
| Glad to be here (75, 79, 83) | 72; stars 0 0 0 0; 0 points | 72; stars 0 0 0 0; 4 points | 79; stars 2 1 2 1; 65 points | 80; stars 2 2 1 2; 69 points |
| **All stars** | **0 of 48** | **2 of 48** | **23 of 48** | **31 of 48** |

"No empty bowls" after two harmful cards on purpose, then sensible play without stakes: stars 3 2 3 3 1 3 on the first
six islands, 2 2 1 0 on the fresh ones. An early disaster can be made good, not always.

"The children of the poor rise" was tried and left out: counting the poorer half's children who left home with a diploma,
the share stays near 40 % whether nobody plays, someone plays at random, or someone plays well.

## Honest limits
- "Fill the island" and "A fairer island" depend on luck and on the hand: the same sensible play earns from 0 to 3 stars.
- The purse is tight: a player who never stakes, or loses stakes, meets hands with one affordable card.
- Test islands are few (6), so a single ± is itself rough.
- The chain under a result is written in advance from the model's rules; its numbers are this game's.
- Happiness is the model's: it averages the living, so a card that kills can raise it.
- "Songs in the fields" raises happiness partly by definition (the model multiplies happiness by the joy of work).

## Speed
One year costs about 0.35 to 0.5 s natively, several times more in a browser alone. So only needed worlds live: the twin starts while
you read the last result, your island as soon as you look at a card's bet, the untouched island in what time is left,
and "let them be" needs no second island. If the engine is behind, the years take up to 3 s each instead of freezing. A reload asks the
server for the game; if it is gone (the app was closed), the same choices are lived again from the seed: 18 s for three seasons (2026-12-23, cloud machine).
