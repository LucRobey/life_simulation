# Life Sim app

A local web app to see the rules, the results and the families of Life Sim, styled as
**Wooden World**: a toy island on your desk, full of wooden pegs, that reacts to the mouse.

**Status:** design system in place, no rooms or server yet.

| File | What it is |
|---|---|
| [VISION.md](VISION.md) | the feeling, the audience, the five laws |
| [DESIGN.md](DESIGN.md) | every visual and interaction rule |
| [CLAUDE.md](CLAUDE.md) | the hard rules and read order for agents |
| [static/design/styleguide.html](static/design/styleguide.html) | living style guide (serve `app/static`, then open `/design/styleguide.html`) |
| [static/design/playground.html](static/design/playground.html) | playground of fun ideas (village, storks, earthquake, sinking islands, tree-T titles…), exploration only |
| [../docs/APP.md](../docs/APP.md) | what the app does: server, run catalog, rooms, milestones |

See the style guide:
```
python -m http.server 8767 --directory app/static
```
then open http://localhost:8767/design/styleguide.html (ES modules need a server, not `file://`).

How the choice was made: `docs/design/art-directions.html`, then `docs/design/two-styles.html`,
then [D-016](../Work%20History/decisions/D-016-wooden-world.md).
