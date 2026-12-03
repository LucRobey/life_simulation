# Life Sim app

A local web app to see the rules, the results and the families of Life Sim, styled as
**Wooden World**: a toy island on your desk, full of wooden pegs, that reacts to the mouse.

**Status:** design system in place; story and layout decided (D-018); no real page or server yet.

| File | What it is |
|---|---|
| [VISION.md](VISION.md) | the feeling, the audience, the five laws |
| [LAYOUT.md](LAYOUT.md) | the story (six chapters on one island), the page skeleton, each chapter |
| [DESIGN.md](DESIGN.md) | every visual and interaction rule |
| [IDEAS.md](IDEAS.md) | the owner's grades of 110 explored ideas |
| [static/design/proposal-b4.html](static/design/proposal-b4.html) | **the reference mockup of the app**: branch menu, the island as the page, schoolroom, family roots, workbench (`proposal-a`, `-b`, `-b2`, `-b3` are the earlier steps) |
| [CLAUDE.md](CLAUDE.md) | the hard rules and read order for agents |
| [static/design/styleguide.html](static/design/styleguide.html) | living style guide (serve `app/static`, then open `/design/styleguide.html`) |
| [static/design/playground.html](static/design/playground.html) | playground of fun ideas (village, day/night, storks, hiking the curve, tree-T titles…), exploration only |
| [static/design/playground-2.html](static/design/playground-2.html) | more toys: wedding, wealth tide, worn paths, family tree, twin worlds, bets, Gazette, bread balance |
| [static/design/layouts-2.html](static/design/layouts-2.html) | bolder layout concepts: sea menu, desk interface, pop-up book, lighthouse, crates… |
| [static/design/review.html](static/design/review.html) | review board: grade every exploration idea 0–10 with a note, export "My notes" for Claude |
| [../docs/APP.md](../docs/APP.md) | what the app does: server, run catalog, rooms, milestones |

See the style guide:
```
python -m http.server 8767 --directory app/static
```
then open http://localhost:8767/design/styleguide.html, or `/design/proposal-b4.html` for the
reference mockup (ES modules need a server, not `file://`).

How the choice was made: `docs/design/art-directions.html`, then `docs/design/two-styles.html`,
then [D-016](../Work%20History/decisions/D-016-wooden-world.md) (the look) and
[D-018](../Work%20History/decisions/D-018-world-is-the-page.md) (the story and the layout).
