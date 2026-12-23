# The Dynasty Race: rules and maths

Eight newborns of a **recorded** world, born one after the other. You draft three, the Statistician drafts three, two stay
free. Then their real lives are replayed as a race. The page computes no life: the engine (`src/lifesim`) ran before, in
worlds of 400 founders for 130 years, and `play/draft_data.py` packed what happened.

**What the player controls.** Only the team. No decision of the model is replaced: this is a game of prediction, not of power.

## A round (3-4 minutes)
1. **The goal is drawn**: *richest at 40* (money and goods per person at home), *happiest life* (sum of the year's happiness
   H up to 60), *most grandchildren* (born before the runner would be 75; a child counts a tenth, so children only break ties),
   *rose furthest* (place among 100 villagers at 40 minus place at birth). Dead before 40 = last, in the two races to 40.
2. **Draft**, in the order A B B A A B: the first pick is worth something, the double turn pays it back. You start every other round.
3. **At 18 and at 30** the race stops and every card is updated. One move each time: **swap** one runner for a free one, or give your
   only **double**, or nothing. You move first, then the Statistician. The dead are never offered in a swap, nor doubled.
4. The finish, the points, and one card: your moves judged, then what actually decided it.

## Points
The first of the eight brings 10, then 6, 4, 2, 1, 0, 0, 0; a doubled runner brings twice its points. **Why this shape:** the steps
shrink (4, 2, 2, 1, 1), because places in the middle of a crowd are mostly noise while the top is what one bets on; and three
modest runners (6 + 4 + 2) can beat one winner (10), so a team is worth building. More points than the Statistician = a win.

**Equal results share the place, and its points** (1, 2, 2, 4...). Two runners of the same year who marry have one purse, so at 40
they own the same to the coin; before, their number in the file decided who got 4 points and who got 2. With grandchildren, an equal
count goes first to who reached it at the younger age; same age too (a couple with the same children) = same place. The page says so on the
goal, at each stop (the cards give the age at the last child) and in the final card. Why not the
average of the two places' points? "Both 3rd, both 4" needs no explanation and no half points. It happens in 27 % of all crops for richest
at 40, 46 % for grandchildren, never in the two other races.

**Your moves, judged by the finish.** gain = your points − your points in the same round with that one move undone (the double: given
to the best other runner). The rest is replayed: your other move stays, and the Statistician answers again by his rule, so the winner may change.
The card also prints what the forecast said at that age, because a good bet can lose.

**Why one double, at the same price at 18 and at 30?** Doubling early costs knowledge, doubling late costs the swap you would have
made. Two players with the same regression, one doubling at 18 then swapping at 30, the other swapping at 18 then doubling at 30,
are even: the early doubler wins 48-49 % of rounds, 1-2 % are draws (3999 crops). Paying x3 at 18 made "early" win 54-58 %: no longer a choice.

**Score of a round** = your points + 10 for a win + 2 per win already in the streak (10 at most). The win bonus is one first place;
the streak rewards doing it again, capped so that one lucky evening does not make the record unreachable.

**Your eye** (the fairest number) = the share of the 55 other possible teams that your three final runners beat, before doubling.
Luck averages out: random picks tend to 50, whoever the rival is.

## The Statistician
For each goal and each age k (0, 18, 30) it is a ridge regression of the **final place** y (0-100, how many of 100 lives did worse):
  ŷ = ȳ + Σ_j b_j (x_j − x̄_j) / s_j,   b = (ZᵀZ + 5 I)⁻¹ Zᵀ(y − ȳ).
The x_j are what the cards show, nothing hidden: at birth bread price, sex, six traits, wealth of the home, older siblings, the
parents' diplomas; later also wealth, wage, skill, effort, diploma, school, partner, children, home, happiness, parents.
- **Out of sample:** for a round of world w it is fitted on the *other* worlds only. It never saw the lives it bets on.
- **It drafts** the highest ŷ left. **It moves** on expected points: 4000 draws of its own past errors added to each ŷ, ranked,
  averaged. At 18 it swaps if that gains more than 1 point, otherwise it doubles; at 30 it doubles if it still can, or swaps
  (for 0.05 point at least). When it cites a trait, the trait is on the card, softly ("a bit clever") if near the middle.
- **How predictable is a life?** R²(k) = 1 − Σ(y − ŷ)² / Σ(y − ȳ)², on the living at age k, always out of sample, over *all* eligible
  newborns (not only the packed rounds). What is left is not only dice: it is everything a straight line on the card cannot see.

## Rounds are chosen, and we say so
All newborns of year 3 or later whose race fits in the 130 years are cut into separate crops of 8. For each goal we keep the
quarter where the **leader changes most often after 18** (at least two leaders; at most 3 deaths before the end in races to 40, 6 in the
others), then draw 15 at random. The lives are untouched, but these rounds have more overtakes than a crop at random:
after 18 the leader changes 7.6 times instead of 4.5 (richest), 2.5 instead of 1.5 (happiest), 7.7 instead of 5.1 (grandchildren), 5.6
instead of 3.6 (rose furthest). The page's
About says it too, and the table below compares both.

## What the crier and the labels claim
- A line about the lead is said only of whoever leads at that instant, and is dropped after 2 s. A death interrupts everything.
- **The last change of leader** comes before all other news and waits up to 6 s for a death to be read. Its words are those of any other
  lead change, so they do not give the end away. A second wedding always names the partner who was lost.
- **At the stops** a card has room for two or three traits: those with the largest term in the Statistician's forecast at birth; in the
  grandchildren race the wish for children comes first.
- **Jumps and crashes**: wealth at least doubled or halved (and moved by 60 coins), or 25 places moved, within one or two years. The label names the
  event of that life nearest in time (15 months at most). That is timing, not a cause: the record does not say why, and we do not guess.
- **Pace**: childhood takes 3 seconds; when no place has changed for 3 seconds time runs 2.5 times faster (››), never in the last 3 years.

## Is it fair?
Everybody plays against the Statistician, alternating who starts. 16 worlds, every separate crop (1197 for the races to 40, 909
for the happiest life, 696 for the grandchildren); in each, the Statistician had been fitted on the 15 other worlds. Random,
richest and poorest double their first pick at 18. Share of rounds **won** (in brackets: on the 15 packed rounds, only 30-60 games, so noisy):

| player | richest at 40 | happiest life | grandchildren | rose furthest |
|---|---|---|---|---|
| random picks | 32 % (30) | 20 % (27) | 29 % (32) | 22 % (25) |
| always the richest home | 34 % (27) | 24 % (37) | 29 % (27) | 7 % (7) |
| always the poorest home | 29 % (43) | 17 % (17) | 27 % (37) | 45 % (53) |
| random picks, then the Statistician's moves | 39 % (33) | 31 % (42) | 38 % (37) | 30 % (28) |
| the Statistician's twin | 50 % | 50 % | 51 % | 50 % |
| someone who knows the future | 90 % (83) | 81 % (80) | 89 % (97) | 83 % (83) |
| his three first choices beat ... % of the other teams | 65 | 76 | 67 | 77 |
| R² at birth, 18, 30 | .07 .10 .14 | .17 .23 .47 | .09 .11 .38 | .19 .33 .38 |

Reading it: guessing still wins about one round in four, a player as good as the regression wins one in two, and the family's money
is nearly useless as a guide, except to rise: there, betting on the poorest almost equals the regression (regression to the mean).
`python -m play.draft_data table --runs DIR` prints it again; `record` with seeds 101-116 rebuilds the worlds (they are not in Git).
