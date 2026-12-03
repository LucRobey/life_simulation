# The app: vision

Read this first, then [`LAYOUT.md`](LAYOUT.md) (the story and the pages) and [`DESIGN.md`](DESIGN.md). What the app *does* (rooms, API, runs) is
planned in [`docs/APP.md`](../docs/APP.md); this file says what it should *feel like*.

## In one sentence
**A toy world on your desk.** The owner leans over a small wooden island full of little
people and plays God: he changes the rules, lets time run, and watches families, love, money
and death appear on their own.

**The story it tells** (decided, D-018): one experiment as a loop of six chapters, on one island:
the rules → a new world → the years → the people → the findings → the next bet → the rules again.
**The world is the page:** you find things on the island and read them on paper.

## Why it exists
Life Sim is a personal research project: simple mathematical rules, and complex social
patterns that emerge from them, in the spirit of Conway's Game of Life. The app is where those
patterns are **seen, played with and understood**. It is not a dashboard. Numbers matter,
but they are shown *through* the world (houses, pegs, graves, flowers) before they are shown
as figures.

## Who it is for
One person, the owner, on his own machine, for fun and for research. No accounts, no
marketing, no onboarding. It can be playful, dense and surprising, but it must never lie
about the data.

## The feeling we want
| We want | We avoid |
|---|---|
| A **board game** or **diorama**: wooden pegs, small houses, an island floating on the sea | A corporate dashboard: grids of KPI tiles, default chart libraries, grey sidebars |
| **Alive**: something always breathes (waves, bobbing islands, wandering pegs) | Frozen screens that wait for a click |
| **God's hand**: the mouse is a presence the world reacts to | A cursor that only shows tooltips |
| **Warm, matte, pastel**, light from the top-left | Neon, glow, pure black, hard shadows |
| **Every mark is data**: house sizes follow inequality, graves follow deaths | Decoration that means nothing, or invented numbers shown as real |
| **Original**: our own pegs, islands and boards | Copying the look of an existing game or website |
| **A tool you can work in**: equations, graphs you make yourself, comparisons, search | A tour that only shows what it wants to show, or a picture above a dashboard |

## The five laws (from the art-direction board, `docs/archive/art-directions.html`)
1. **The world is alive.** Every page has idle motion, even a menu.
2. **Simple shapes, complex patterns.** Each person is a peg drawn with almost nothing. The
   beauty comes from the crowd.
3. **God's cursor.** Every page has at least one direct manipulation by the mouse: scrub time,
   lift, wake, pin, tilt. A hover tooltip alone does not count.
4. **Every mark is data.** Each visual mapping is written in the page's legend.
5. **One meaning, one color.** Money, food, love and each family keep their color in every room.

## Pages
Decided (D-018) and described in [`LAYOUT.md`](LAYOUT.md): a cover and six chapters (The rules, A
new world, The years, The people, The findings, The next bet) as signs hanging from a branch,
plus a workbench. Each chapter is one big stage; every object has an inside (tooltip, sheet,
room). The reference mockup is `static/design/reference/mockup.html`.

## History of the choice
`docs/archive/art-directions.html` (five directions) → `docs/archive/two-styles.html` (Pixel
Garden vs Wooden World, three pages) → **Wooden World** chosen
([D-016](../Work%20History/decisions/D-016-wooden-world.md)) → playground and graded ideas
(`IDEAS.md`) → two stories compared, then `static/design/reference/mockup.html` → **one story on one
island, the world is the page** ([D-018](../Work%20History/decisions/D-018-world-is-the-page.md)).
