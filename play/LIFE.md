# One life: the rules of the game

You are one peg on an island of 70 people, from your 18th birthday to your grave. The engine (`src/lifesim`,
`docs/MODEL.md`) runs the whole island. You take five decisions of **one** person; everything else, your partner and
your children included, still follows the model. Code: `play/life.py`; page: `play/static/life/`.

## What you decide, and what it replaces

| You decide | The model's own decision | What your choice does, exactly |
|---|---|---|
| **How hard to work**, 0 to 10 | A6: each day a level e of the grid {0, 0.1 … 1} is drawn, almost always the best of U(e) | your level replaces the drawn one. Levels the body cannot hold for ever (F* ≥ 1) stay forbidden, as in A6: you get the highest allowed one |
| **Who to say yes to** | A11: i accepts j if A_ij > θ_i, and takes the best A_ij | your ranking replaces A_ij > θ_i. When you go looking (once a year on average) you ask people one after the other; each answers by the model (A_ji > θ_j). When somebody else picks you, you say yes or no |
| **A child or not** | A12: daily odds (p_max/365) · sigmoid(ΔU/s_b) | sigmoid(…) becomes 1 (trying) or 0 (not trying). Age limits and the birth gap stay |
| **Save or enjoy** | A5: the home's money is split where one more coin is worth the same everywhere | the home's comfort weight is multiplied by f and its savings weight divided by f, f = 4 (enjoy), 1 (the model's way), ¼ (save). The split is still solved exactly, food keeps its weight, and the budget still closes |
| **School** | A14: a child enrols at 15 and 18 with odds sigmoid(ΔU/s_e) | yes = 1, no = 0. At 18, if you finished school, you answer for yourself (in the model your parents do) |

Two small rules go with these choices. **A no stands**: somebody who asked you and got a no is told no again, quietly, for 5 years; those you
left at a dance, for 3 (they are not shown to you either). A life shared with somebody since wipes the slate. You look about once a year, but
the others look too, so without this rule one stubborn suitor fills your twenties. And when a close relative
in another home goes two days without food while you hold more than 30 days of your own needs, you may **send coins**: a plain transfer
between two homes, booked as the model books the gift to a child who leaves (A9.1, A13). Nothing is created.

Nothing else is touched: the same founders, prices, luck, wages, care split and deaths. All money goes through the ledger
and the engine's invariants are checked every year.

## One rule the game adds: close kin never meet
In the engine as it is, the pool of A11 can hold a brother, a sister or a parent. In this game, **parents, children, full and
half siblings never meet as candidates**. It is the game's own rule, not the model's: one switch in `play/life.py`
(`KIN_NEVER_MEET`), applied to **everyone in both worlds**, by dropping them from the pool before anybody is met. Whether the
model itself should have this rule is a question for its owner. With the switch off, the twin is bit for bit the plain
engine; with it on, bit for bit an engine that carries this one rule (both tested).

## Your twin

The same world, the same seed, the same personal dice (A15), **with no hand on it**: the engine as it is, plus the kin
rule above (tested). Your childhood is shared; the two worlds part on your 18th birthday, at your first different choice.
A die belongs to a person, a purpose and a day. So the day old age takes you is the same in both lives, unless hunger
comes first: you and your twin have the same time, and only what you do with it differs.

## The score: happy years

    happy years = Σ H(d) / 365,   over the days d you live as an adult

H is the model's happiness (A4): a product, H = Π s_k^ω_k · (1 + j e), of how well each need is met (food, rest,
comfort, security, family), each to the power of how much it matters to *you*, times the joy of work.
- **Why a sum, not a mean:** a mean would reward a short happy life; with the sum, starving at 40 costs the years lost.
- **Why divide by 365:** one year at H = 1 is worth one. "61 years lived, 41 happy years" can be said aloud.
- **Why the difference with the twin:** some are born with easier characters. Your twin has your body, your island and your
  luck, so *you − twin* is the part that comes from choices.

**Can the mathematics be beaten?** Yes. The model's people do not maximise lifetime H. They choose each day by the price of
money λ, they value a child by a present value, and they pick partners by inherited taste. Good for each day is not
always best for a life. The measured scores of simple strategies are at the end of this page.

## What the page shows
- The five jars: width = ω_k (how much this need matters to you), level = s_k (how well it is met).
- Before a choice: consequences from the engine's own functions (pay, where fatigue settles, skill in five years, care,
  tuition), never the total. After it, "Why?" shows the equation's terms with your numbers and what the model would do.
- What coins mean: "48 coins = 24 days of food" is coins / (meals of the home + fees), at today's price.
- The mark **feeds everyone** under the effort slider: the lowest level whose pay, added to what the others of the home earn, covers
  105 % of its meals and fees today. Tomorrow's prices, and the others' work, move: it is a floor, not a promise.
- Warnings. With need n and income y (coins a day), money M lasts M/(n − y) days. Life stops when this falls under 90 days, and again
  under 15; when somebody of the home has gone two days unfed and there are not even coins for one day (somebody who comes in
  hungry to a home that can feed them is no alarm); and again 30, 60, then 120 days later if hunger lasts.
- **Rest left**, and the share of the care that is yours. A12 gives a couple's care to whoever loses least, so nearly all of it goes to one of the
  two, and it may swing from day to day with the price of money λ. No single day tells the truth. So before each choice a copy of your home alone
  (each level of work, with and without one more baby) lives a year by the engine's own systems, and the card shows the mean once fatigue has
  settled. It cannot know a birth, a death or somebody coming or leaving. Measured against what your rest was one year later, home unchanged:
  0.04 off on average over 18 cases (3 islands; it was 0.18 with one day's care), 0.04 over 11 births for the rest said "with one more baby";
  the worst case, a home without a coin that fell apart and recovered, was 0.26 off.
  "Rest" compared with your twin's is the mean of the last two months.
- On days when the children fall to you, your body may stop you below the level you chose: pay and rest count the effort really done.
- A suitor "brings" the coins and the things of the home they run: exactly what the merged home gets. What the model's people see is the wealth
  per head of that home (A11), shown under "Why?".
- An orphan may be sent to live with you (A8): you are told, with the mouths, care and rest it changes.
- Invented: names, the places of the homes, walks, seasons, the dance at the square. All the rest is the run.
- After your death the island goes on for 25 years; your grave has flowers while a descendant of yours is alive.

## How hard is it? Measured
*(Measured before a no stood for years and before the rehearsed care: the order should hold, the decimals may not.)*

Thirteen lives from the deck, on 10 islands, each lived to the grave by simple robots. Twins: 41.2 happy
years on average. A win is more than half a happy year above the twin, a draw is within half a year.

| Strategy | Happy years | Against the twin | Wins / draws / losses | Died before their time |
|---|---|---|---|---|
| Sensible: work as hard as leaves half the rest, more to keep 25 % above the table's needs; up to 3 children when they can be fed | 43.1 | +1.9 | 10 / 1 / 2 | 1 |
| Imitate: the island's median effort, the island's mean number of children | 41.3 | +0.1 | 3 / 4 / 6 | 0 |
| Only the page: the mark on the slider (at least 5), a child when 20 % would be left over | 40.9 | −0.3 | 8 / 1 / 4 | 1 |
| Protect your rest, two children, never look at the table | 37.0 | −4.2 | 6 / 2 / 5 | 2 |
| Always 5, no children | 35.3 | −5.9 | 2 / 0 / 11 | 0 |
| The mark, and a child whenever it can just be fed | 35.0 | −6.2 | 5 / 1 / 7 | 4 |
| Random effort, purse, partner and children | 27.0 | −14.2 | 1 / 0 / 12 | 7 |
| Always the maximum, always trying for a child | 26.2 | −15.0 | 2 / 0 / 11 | 6 |
| Never work, always trying for a child | 17.6 | −23.6 | 1 / 0 / 12 | 10 |

So attention wins, often by a few happy years, and living with no margin can cost a life: families die of the last child they
could just feed. No strategy here wins every time. The robots do not send gifts, and answer hunger at their next review (91 days
at the soonest) where you are asked at once. The deck holds only people whose twin dies between 62 and 92, checked again with the kin rule.
