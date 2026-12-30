# The Keeper

A game on the real Life Sim engine, as an app of its own. Every ten years you play one card that changes one rule of an
island of about 110 people, and bet on what it will do. A twin island without your card shows whether you were right.
Rules, maths and measured tables: [RULES.md](RULES.md). Decision: [D-026](../Work%20History/decisions/D-026-keeper-separate-app.md).

**Start it:** double-click `Keeper.cmd` (Windows), or from the project's folder:

```
python -m keeper                 # opens http://127.0.0.1:8780
python -m pytest -q -n auto keeper/tests
```

- **Your games** are small files in `keeper/saves/` (not in git): the seed, the mission and your choices. The cover offers
  to go on with the last one, and lists them all.
- **What it shares:** it runs `src/lifesim` and `config/default.yaml` as they are, and reads the main app's drawing kit
  (`app/static/lib`, `theme`, `fonts`). It never writes there, nor in `runs/`. The main app does not know about it.
- **Files:** `game.py` (cards, bets, missions), `engine.py` (a small island), `__main__.py` (server and saves), `static/` (the page).
  The prototypes in `play/` use `engine.py` and `static/engine.js` too.
