"""The Mayor's own server: python -m mayor [--port 8790] [--saves DIR] [--no-browser], then http://127.0.0.1:8790"""
from pathlib import Path

from keeper import __main__ as keeper

from . import game

HERE = Path(__file__).resolve().parent


class Handler(keeper.Handler):
    """The Keeper's server with another game; /isle/... is The Keeper's island, engine link and saved games."""
    saves = keeper.Saves(HERE / "saves")
    game, api, root = game, "/api/mayor/", HERE / "static"
    shared = {"/kit/": keeper.KIT, "/isle/": keeper.HERE / "static"}


if __name__ == "__main__":
    keeper.serve(Handler, "mayor", "The Mayor", 8790, HERE)
