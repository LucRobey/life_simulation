"""Whole games by automatic mayors: is there a move that always wins? python -m mayor.balance [--seeds 1 2 3] [--players mix idle]"""
import argparse
import copy
import json
from multiprocessing import Pool

from .game import YEARS, Game


def careful(g):
    """Land and help, a store for bad years, and more land when bread is dear."""
    d = -g.last["hall"]["coins"] / max(g.last["hall"]["wages"], 1)
    return (28, 10, 10) if d > -.15 else (20, 10, 10)


def fixed(*b):
    return lambda g: b


def borrower(g):
    """No tax, land on credit; pays back only when the debt frightens."""
    d = -g.last["hall"]["coins"] / max(g.last["hall"]["wages"], 1)
    return (0, 8, 2) if d < .6 else (30, 5, 5)


def last_minute(g):
    """Tax and save for seven years, give everything away before the vote."""
    return (15, 5, 5) if len(g.now.lived) < 7 else (10, 10, 25)


PLAYERS = {"idle": fixed(0, 0, 0), "land": fixed(20, 20, 0), "small land": fixed(8, 8, 0), "help": fixed(20, 0, 20), "half and half": fixed(20, 10, 10), "small mix": fixed(10, 5, 5),
           "big mix": fixed(40, 20, 20), "saver": fixed(20, 0, 0), "careful": careful, "borrower": borrower, "spendthrift": fixed(5, 15, 15), "last minute": last_minute}


TRIES = ((0, 0, 0), (8, 8, 0), (20, 20, 0), (10, 5, 5), (20, 10, 10), (4, 4, 0), (6, 0, 6))         # no credit: greedy on credit, it wins twice and drowns


def foresight(g):
    """The best a mayor could do with one budget per term: tries each on a copy of the village, keeps the best election."""
    if not g.now.lived:
        best = None
        for b in TRIES:
            c = copy.copy(g)
            c.now, c.rival, c.budgets, c.hist = g.now.twin(), g.rival, list(g.budgets), list(g.hist)
            for _ in range(YEARS):
                c.year(b)
                if c.over:
                    break
            else:
                share = c.vote()["share"]
                if best is None or share > best[0]:
                    best = (share, b)
        g.plan, g.best = best[1], best
    return g.plan


PLAYERS["foresight"] = foresight


def play(job):
    name, seed = job
    g, shares, starved, rival = Game(seed), [], 0, 0
    while not g.over:
        for _ in range(YEARS):
            y = g.year(PLAYERS[name](g))
            if g.over:
                starved += sum(int(x["numbers"]["starved"]) for x in g.now.lived)
                break
        else:
            v = g.vote()
            shares.append(v["share"])
            starved += v["starved"]
            rival += v["starved_rival"]
    return {"player": name, "seed": seed, "years": len(g.budgets), "end": g.over, "terms": len(shares), "shares": shares, "starved": starved, "rival": rival,
            "people": g.last["numbers"]["people"], "coins": g.last["hall"]["coins"], "feeds": g.last["hall"]["feeds"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="*", default=[1, 2, 3, 4])
    ap.add_argument("--players", nargs="*", default=list(PLAYERS))
    ap.add_argument("--jobs", type=int, default=4)
    args = ap.parse_args()
    with Pool(args.jobs) as pool:
        for r in pool.imap_unordered(play, [(p, s) for p in args.players for s in args.seeds]):
            print(json.dumps(r), flush=True)


if __name__ == "__main__":
    main()
