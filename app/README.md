# Life Sim app

A local web app to explore the rules and the runs of Life Sim, styled as **Wooden World**: a toy
island on your desk, full of wooden pegs, that reacts to the mouse. It tells the story of one
experiment in six chapters, and **the island is the page**.

**Status:** design decided (D-016 the look, D-018 the story and layout). Nothing built yet:
the build starts at milestone M0 of [`../docs/APP.md`](../docs/APP.md) §10.

| File | What it is |
|---|---|
| [CLAUDE.md](CLAUDE.md) | the rules and read order for agents |
| [VISION.md](VISION.md) | the feeling, the audience, the five laws |
| [LAYOUT.md](LAYOUT.md) | the story (six chapters on one island), the page skeleton, each chapter |
| [DESIGN.md](DESIGN.md) | every visual and interaction rule |
| [IDEAS.md](IDEAS.md) | the owner's taste: reactions to the mockups, 110 graded ideas, the reserve |
| [static/design/reference/mockup.html](static/design/reference/mockup.html) | **the approved mockup**: what the app must look and feel like |
| [static/design/styleguide.html](static/design/styleguide.html) | living style guide of the design system |
| [static/design/archive/](static/design/archive/README.md) | earlier explorations, not used, kept for ideas |
| [../docs/APP.md](../docs/APP.md) | what the app computes, the data contract, the build order |

See them:
```
python -m http.server 8767 --directory app/static
```
then open http://localhost:8767/design/reference/mockup.html (the mockup) or
http://localhost:8767/design/styleguide.html (ES modules need a server, not `file://`).

History of the choices: `docs/archive/` (art directions, first room ideas, the panel menu),
`static/design/archive/` (playground, layout proposals), decisions D-015 to D-018.
