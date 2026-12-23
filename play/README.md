# play/: Life Sim, to play (prototypes)

Four ways to make the simulation fun, built in one night to be compared (2026-12-23). Prototypes: the engine, the config
and the app are untouched, and nothing here is part of the app until the owner chooses.

| | What you do | Rules and maths |
|---|---|---|
| One life | live one person's life; the same person on autopilot is your rival | [LIFE.md](LIFE.md) |
| The Keeper | change one rule every ten years, bet on what it really does; a twin island tells | its own app now: [keeper/](../keeper/README.md) |
| The Dynasty Race | draft three recorded newborns against a statistician | [DRAFT.md](DRAFT.md) |
| The film | watch: one true story found in a run | [FILM.md](FILM.md) |

```
python -m play                                   # http://127.0.0.1:8770, the real engine on this computer
python -m play --film <film.mp4>                 # with the film
python -m play.build_web --out <folder>          # a copy that needs no server (the same Python, in the browser)
python -m pytest -q -n auto play/tests
```

A game is `play/<name>.py` (`call(method, args)`, standard library and NumPy only) and `play/static/<name>/`.
It replaces one decision or one parameter of the model and nothing else.
