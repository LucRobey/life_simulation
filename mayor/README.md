# The Mayor

A game on the real Life Sim engine, as an app of its own. You run the money of a village of about 110 people: a tax on
work, land to clear, help for the poorest, a grain store, a debt. Every ten years people vote by comparing their life with
the life they would have had without you. Rules, maths and measured tables: [RULES.md](RULES.md). Decision:
[D-027](../Work%20History/decisions/D-027-the-mayor.md). The model's own equations: `docs/MODEL.md` A16.

**Start it:** double-click `Mayor.cmd` (Windows), or from the project's folder:

```
python -m mayor                  # opens http://127.0.0.1:8790
python -m pytest -q -n auto mayor/tests
python -m mayor.balance          # whole games by automatic mayors (minutes)
```

- **Your games** are small files in `mayor/saves/` (not in git): the seed, a budget per year and the elections.
- **What it shares:** the engine (`src/lifesim`), the app's drawing kit, and The Keeper's island, server and saved games.
- **Files:** `game.py` (the game), `balance.py` (automatic mayors), `__main__.py` (server), `static/` (the page).
