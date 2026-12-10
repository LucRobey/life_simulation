# App chapters

The owner explores runs in the local app: a menu of eight chapters (`config/chapters.yaml`). Each chapter draws its island from `/api/scene/<chapter>`, and its caption names the chapter.

## Sub-features

- `app-ready` the server starts and answers `GET /api/catalog`.
- `app-catalog` the catalog lists the run.
- `app-api` `GET /api/chapters`, `/api/hypotheses` and `/api/scene/<chapter>` for the 8 chapters answer 200 without an `error` key.
- `app-render` each chapter, opened at `#/<chapter>?run=<id>`, shows its caption (`#captitle`) with no page error and no console error. Expected captions: cover "The story so far", rules "The rules", worlds "A new world", years "The years", people "The people", findings "The findings", bets "The next bet", workbench "My workbench".

## How to get to it (user POV)

- `python -m app`, then open http://127.0.0.1:8766/ and click a chapter in the branch menu, or type the address `#/<chapter>?run=<id>`.

## Driving it with verify_lifesim.py

Preconditions:

- `doctor` passes. Playwright with Chromium is installed for `app-render`.
- The run opened has `summary.json` and `digest/`. The helper computes them for a fresh run.

- **Start.** Run `python .claude/skills/verify-lifesim/scripts/verify_lifesim.py app`. The row `server ready` is PASS with the port and the time it took.
- **API.** The rows `GET chapters`, `GET hypotheses` and `GET scene/<chapter>` are PASS. The bodies are in `app-api.json`.
- **Render.** The rows `chapter <id> renders` are PASS with the expected caption. The screenshots are `app-chapter-<id>.png`.
- **A specific run.** Add `--run runs/<folder>` to open one of the owner's runs. It is copied into scratch, and the original is never modified.
- **Proof.** Look at the screenshots of the chapters the change touched, not only at the PASS rows: a chapter can render without errors and still draw the wrong thing.

## Gotchas

- The server keeps a job queue. Runs it finds marked as running become "interrupted" at start. That is why the helper always uses its own runs folder.
- The canvas draws after the caption appears. The helper waits 0.8 s more before the screenshot. Increase this if screenshots show a half-drawn island.
- The PASS rows prove the chapter loads. They don't prove the numbers drawn are right: compare them with `summary.json` when a change touches a panel.
