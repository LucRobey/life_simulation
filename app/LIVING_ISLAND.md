# The living island: layout and motion rules (M19, D-023)

**Status: approved by the owner (2026-12-22).** The owner chose "Build all of it" from the mockup
`static/design/liveworld/` on 2026-12-22. This file says exactly what will be built. The story, the six
chapters, the rooms and every panel stay as they are in `LAYOUT.md`. When a step is built, its rules move
into `LAYOUT.md` §3 and `DESIGN.md` §5, §6, §8.
**Built:** step 1 (2026-12-22): §1 is now `LAYOUT.md` §3 and `DESIGN.md` §8. Step 2 (2026-12-22): §2.1 to 2.3, 2.5 and §3.1, 3.2, 3.4 are now `LAYOUT.md`
§3.6 and `DESIGN.md` §2.4, §5, §6. Step 3 (2026-12-22): the camera (§3.5) is now `LAYOUT.md` §3.5b; "Live it"
plays in The people too. Step 4 (2026-12-22): §2.4, §2.5 and the change of chapter (§3.3)
are now `LAYOUT.md` §3.5c and §4. Step 5 (2026-12-22): the night (§3.6), A new world from above and The next bet are now `LAYOUT.md` §4.
All five steps are built.

## 1. Layout
1. **The island fills the window.** Nothing is written under it and the page never scrolls.
2. **The branch menu** stays on the left, over the sea. A sign shows its chapter's name; the status line shows
   only on the current sign. Search, and the running jobs when there are any, stay under the signs.
3. **One title card**, at the top left: chapter, title, question. It never covers the island.
4. **Top right:** the current subject (D-022), then the world, seed and year. A click on the world opens the
   list of worlds, as today.
5. **The year bar**, at the bottom centre, in The years, The people and The findings:
   - the slider carries a hill, the curve of one number over the whole run, and the peg walks on it;
   - four numbers under it (people alive, happiness, Gini of wealth, food price); a click changes the hill;
   - "Compare" opens "Compare with" and "Show the seeds", which draw on the hill too;
   - The people adds its "Show me" chips in a row above the bar.
6. **Bottom right:** "How to read" (each mark drawn, with one sentence), "Everything here" (the chapter's plain
   list) and the way to the next chapter. They replace the paragraphs under the stage.
7. **Small windows:** under 900 px the signs become a row at the top and a sheet rises from the bottom.

## 2. The village
1. **Streets.** Homes stand along three ring streets around a square, joined by six straight ones. A household
   keeps its place for its whole life. If a run needs more places than the streets hold, a street is added
   outside and everything is drawn smaller; homes never overlap.
2. **Public places** stand round the square with a hanging picture sign (loaf, book, coin, child, crown).
   The newspaper stand is on the square too. The graveyard is in the east, the field in the west.
3. **Happiness colours** keep the same five colours and the same order, but cover H from 0.4 to 0.95 instead of
   0 to 1: the cuts are 0.51, 0.62, 0.73 and 0.84. Both ends are parameters in `config/app.yaml`, the legend
   gives the cuts, and every chapter uses the same ones. The legend's wrong "red low, green high" becomes
   "blue low, coral high".
4. **Huts** of The rules carry their name, and their roof has the topic's colour. Paths show only for the hut
   you point at: coloured for what it feeds, white for what feeds it.
5. **Flags** stand round the square, grouped by topic, over a paler village.

## 3. Motion
Every movement is one of three kinds. "How to read" says which walks are only decoration.

| Kind | What moves | Where it comes from |
|---|---|---|
| **An event of the run** | a birth, a death, a move to another home, a new or a closed home, a richer or poorer home | the yearly log, one year against the next |
| **A change of view** | chapters, lenses, the camera, sheets | your click |
| **Decoration** | walks to school, the field and the square; waves, smoke, trees | nothing: it carries no data |

1. **Play has two speeds.** "Live it": 4 s a year, with the seasons and every event. "Fast": about 9 years a
   second, no events drawn. Nothing plays until you press it.
2. **Events of a lived year:** a newborn hops out with a heart; someone who dies rises and fades; someone who
   changes household walks there by the streets; a home bounces when its condition changes. A person who joins
   or leaves the followed homes for one we do not follow comes and goes by the pier. At most 14 words float at once.
3. **Chapters change on the same island:** what leaves sinks from the square outwards, then what comes rises
   the same way, in about 1.5 s. A new world is the camera moving up until your island is one of many.
4. **A lens** pulls the island into three islets in about 1 s; each home travels to its class.
5. **The camera** goes to the person or home you click and follows them; a dotted thread ties them to their
   sheet. The wheel zooms, dragging moves, Esc goes back.
6. **Night** is only on the cover. A window is lit when the household ate enough that year.
7. **Calm:** under an open room nothing moves. With "reduce motion" set on the computer, every change is instant,
   the seasons, walks and idle motion stop, and the events of a year are given in words.
8. **Speed:** a full village must stay at 50 frames a second or more on the owner's PC. If it does not, smoke and
   decoration go first.

## 4. Order of work
Each step is one pull request that leaves the app working, with tests and `verify-lifesim`.

| Step | What you get |
|---|---|
| 1 | The full window: menu, title, top right, year bar, "How to read", "Everything here" |
| 2 | The years: streets, colours, "Live it", all the lenses |
| 3 | The people: camera, thread, "Show me", the lifted island and its roots in the new frame |
| 4 | The rules and The findings: named huts, paths, flags, the test tube and the lever rack |
| 5 | The cover at night with the subjects, A new world from above, The next bet |

Steps 1 and 2 start from the subjects work (PR 2), because both change the caption and the cover.

## 5. What does not change
The model, the runs, the server's numbers, the sheets' boards, the rooms and My workbench. The addresses of
pages keep working, so bookmarks still open.
