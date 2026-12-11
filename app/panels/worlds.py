"""A new world (M9, docs/APP.md 9.1, LAYOUT.md 4.2): the sea of worlds, R1-R4.

The scene says what exists and what it means; the page (static/chapters/worlds.js) places it.
- One islet per comparable world; the islets of an experiment stand in a row ordered by the value of
  their knob(s), the reference world at the default's value. Scratch worlds and worlds of an older
  model version are on the notice board only.
- One house per run, by the state of its job (app/jobs.py, the other half of M9): a run in the
  catalog is `done` (or `failed`) unless its job is still `queued`, `running` or `digesting`; a job
  whose run is not in the catalog yet stands on its world's islet, or on a new islet when its world
  does not exist yet. `cancelled` and `interrupted` jobs have no house (the notice board lists them).
- Every world, run and job has an object with its sheet, worded here: the page never words a number.

jobs = a list of dicts {id, run_id, world, label, seed, state, progress, years, n0, lines, created}
(Queue.snapshot()); a job may also give its config diff as `set` (key -> value), otherwise its world's
knobs are read from its world label ("family.tau = 0.3 · 300 years").
"""
from __future__ import annotations

from pathlib import Path

import yaml

from .. import ROOT
from ..catalog import _fmt, flatten, folder_bytes
from ..scenes import context, has_digest, n_, plural, x_
from . import atlas

HEADLINE_NAMES = {"pop_mean": "People alive (mean)", "gini_wealth": "Gini of wealth",
                  "mean_H": "Mean happiness", "lambda2": "λ₂, memory of origin"}
HEADLINE_SHORT = {"pop_mean": "people", "gini_wealth": "Gini", "mean_H": "happiness", "lambda2": "λ₂"}
BUILDING = ("queued", "running", "digesting")
STATE_WORDS = {"queued": "waiting for a builder", "running": "being built", "digesting": "the roof goes on",
               "done": "finished", "failed": "failed", "interrupted": "interrupted", "cancelled": "cancelled"}
SIZE_KEYS = ("sim.years", "sim.n0", "sim.seed")


# ---------------------------------------------------------------- words
def mb(b) -> str:
    """A size on disk in words: 165 MB, 1.4 GB, 32 kB."""
    if b is None:
        return "–"
    if b >= 1e9:
        return f"{b / 1e9:.1f} GB"
    return f"{b / 1e6:.0f} MB" if b >= 1e6 else f"{b / 1e3:.0f} kB"


def pm(stat) -> str:
    """A headline number over seeds: mean ± sd (the sd needs two seeds or more)."""
    if not stat:
        return "not known yet"
    m, sd = stat["mean"], stat.get("sd")
    if abs(m) >= 100:
        return n_(m) + (f" ± {n_(sd)}" if sd is not None else "")
    if sd is None:
        return f"{m:.2f}"
    return f"{m:.2f} ± " + (f"{sd:.2f}" if sd >= 0.01 or sd == 0 else f"{sd:.1g}")


def knob_words(values: dict) -> str:
    """The knobs of a world, short, for its sign: 'tau = 0.3', 'mode = young', 'default'."""
    if not values:
        return "default"
    return " · ".join(f"{k.split('.')[-1]} = {_fmt(v)}" for k, v in sorted(values.items()))


def _order_key(v):
    """Numbers by value, then strings alphabetically (a knob may be an enum: founders.mode)."""
    if isinstance(v, (bool, int, float)):
        return (0, float(v), "")
    return (1, 0.0, str(v))


def parse_label(label) -> dict:
    """'family.tau = 0.3 · 300 years' -> {'family.tau': 0.3} (the knobs of a job's world)."""
    out = {}
    for part in str(label or "").split(" · "):
        if " = " in part and not part.startswith("N0"):
            k, v = part.split(" = ", 1)
            try:
                v = yaml.safe_load(v)
            except yaml.YAMLError:
                pass
            out[k.strip()] = v
    return out


def job_values(job: dict) -> dict:
    for key in ("set", "diff", "overrides"):
        if isinstance(job.get(key), dict):
            return {k: v for k, v in job[key].items() if k not in SIZE_KEYS}
    return parse_label(job.get("world") or job.get("label"))


def trash_summary(runs_dir) -> dict:
    """What lies in runs/_trash (docs/APP.md 7): the number of trashed runs and their size."""
    root = Path(runs_dir) / "_trash"
    items = [p for p in root.iterdir() if p.is_dir()] if root.is_dir() else []
    return {"n": len(items), "bytes": sum(folder_bytes(p) for p in items)}


def rates(cat: dict, settings: dict) -> dict:
    """The launch form's estimate (docs/APP.md 6): median seconds and kB per (year x 1000 founders)
    over the summarised runs of the current version that still have their logs; the config's
    values when there is none."""
    import numpy as np
    done = [r for r in cat["runs"].values() if r["comparable"] and not r["scratch"] and r["summary"] and not r["logs_deleted"]
            and not r["failed"] and r.get("runtime_s") and r.get("years") and r.get("n0")]
    if not done:
        return {"sec_per_year_k": float(settings["jobs"]["sec_per_year_k"]),
                "kb_per_year_k": float(settings["jobs"]["kb_per_year_k"]), "from": "the defaults (no finished run yet)"}
    unit = np.array([r["years"] * r["n0"] / 1000 for r in done], dtype=float)
    sec = np.median([r["runtime_s"] for r in done] / unit)
    kb = np.median([r["bytes"] / 1000 for r in done] / unit)
    return {"sec_per_year_k": float(sec), "kb_per_year_k": float(kb), "from": plural(len(done), "finished run")}


def _default_values(default_config=None) -> dict:
    with open(default_config or ROOT / "config" / "default.yaml", encoding="utf-8") as f:
        return flatten(yaml.safe_load(f))


# ---------------------------------------------------------------- the scene
def scene(cat: dict, jobs, run: dict | None, world: dict | None, settings: dict, runs_dir,
          default_config=None) -> dict:
    jobs = [j for j in (jobs or []) if isinstance(j, dict)]
    default = _default_values(default_config)
    W, R = cat["worlds"], cat["runs"]
    cur = world["id"] if world else None
    max_workers = int(settings["jobs"]["max_workers"])

    by_run = {}                                     # which job built which run (the latest one wins)
    for j in sorted(jobs, key=lambda j: str(j.get("created") or "")):
        if j.get("run_id"):
            by_run[j["run_id"]] = j

    def values_of(w):
        return {k: v for k, v in w["diff"].items() if k not in SIZE_KEYS}

    def run_entry(r):
        j = by_run.get(r["id"])
        state, progress = ("failed", None) if r["failed"] else ("done", 1.0)
        if j and j.get("state") in BUILDING:
            state = j["state"]
            progress = 1.0 if state == "digesting" else float(j.get("progress") or 0)
        elif j and j.get("state") == "failed":
            state, progress = "failed", j.get("progress")
        return {"id": r["id"], "object": f"run:{r['id']}", "seed": r["seed"], "state": state, "progress": progress,
                "failed": state == "failed", "logs_deleted": r["logs_deleted"], "job": j.get("id") if j else None,
                "years": r["years"]}

    def job_entry(j):
        state = j.get("state")
        return {"id": j.get("run_id") or f"job-{j.get('id')}", "object": f"job:{j.get('id')}", "seed": j.get("seed"),
                "state": state, "progress": 1.0 if state == "digesting" else float(j.get("progress") or 0),
                "failed": state == "failed", "logs_deleted": False, "job": j.get("id"), "years": j.get("years")}

    entries = {}
    for wid, w in W.items():
        entries[wid] = {"id": wid, "label": w["label"], "short": knob_words(values_of(w)), "experiment": None,
                        "knobs": w["knobs"], "values": values_of(w), "current": wid == cur, "pending": False,
                        "scratch": w["scratch"], "comparable": w["comparable"], "years": w["years"], "n0": w["n0"],
                        "typical": w["typical"], "headline": w["headline"], "bytes": w["bytes"],
                        "runs": [run_entry(R[rid]) for rid in w["runs"]]}

    # jobs whose run is not in the catalog yet: a house on their world's islet, a new islet if needed
    label_of = {w["label"]: wid for wid, w in W.items() if w["comparable"] and not w["scratch"]}
    loose = [j for j in jobs if j.get("run_id") not in R]
    for j in loose:
        if j.get("state") not in BUILDING + ("failed",):
            continue
        name = j.get("world") or j.get("label") or "a new world"
        wid = name if name in W and W[name]["comparable"] and not W[name]["scratch"] else label_of.get(name)
        if wid is None:
            wid = f"new: {name}"
            if wid not in entries:
                vals = job_values(j)
                entries[wid] = {"id": wid, "label": name, "short": knob_words(vals), "experiment": None,
                                "knobs": sorted(vals), "values": vals, "current": False, "pending": True,
                                "scratch": False, "comparable": True, "years": j.get("years"), "n0": j.get("n0"),
                                "typical": None, "headline": {k: None for k in settings["catalog"]["headline"]},
                                "bytes": 0, "runs": []}
        entries[wid]["runs"].append(job_entry(j))
    for e in entries.values():
        e["n_seeds"] = len(e["runs"])
        e["runs"].sort(key=lambda r: (r["seed"] is None, r["seed"] if r["seed"] is not None else 0, r["id"]))

    # experiments: their worlds in a row by the knobs' values (the reference at the default's value)
    experiments = [{"id": ex["id"], "label": ex["label"], "knobs": ex["knobs"], "years": ex["years"], "n0": ex["n0"],
                    "reference": ex["reference"], "worlds": list(ex["worlds"])} for ex in cat["experiments"]]
    for wid, e in entries.items():
        if not e["pending"] or not e["knobs"] or len(e["knobs"]) > int(settings["catalog"]["max_knobs"]):
            continue
        ex = next((x for x in experiments if x["knobs"] == e["knobs"] and x["years"] == e["years"]
                   and x["n0"] == e["n0"]), None)
        if ex is None:
            ref = next((b for b in cat["baselines"] if (W[b]["years"], W[b]["n0"]) == (e["years"], e["n0"])), None)
            label = " × ".join(e["knobs"]) + f" · {_fmt(e['years'])} years · N0 = {_fmt(e['n0'])}"
            ex = {"id": label, "label": label, "knobs": e["knobs"], "years": e["years"], "n0": e["n0"],
                  "reference": ref, "worlds": [ref] if ref else []}
            experiments.append(ex)
        ex["worlds"].append(wid)
    for ex in experiments:
        ex["worlds"].sort(key=lambda wid: tuple(_order_key(entries[wid]["values"].get(k, default.get(k)))
                                                for k in ex["knobs"]))
        for wid in ex["worlds"]:
            if entries[wid]["experiment"] is None:
                entries[wid]["experiment"] = ex["id"]

    # the islets, in a stable order: experiments, then the other worlds, then the new ones
    sea = []
    for wid in [w for ex in experiments for w in ex["worlds"]] + cat["baselines"] + cat["other_worlds"] + list(entries):
        e = entries[wid]
        if wid not in sea and e["comparable"] and not e["scratch"]:
            sea.append(wid)
    building = sum(1 for j in jobs if j.get("state") in BUILDING)
    busy = sum(1 for j in jobs if j.get("state") in ("running", "digesting"))
    trash = trash_summary(runs_dir)
    job_of = {j.get("id"): j for j in jobs}

    # objects: every world, run and job has a sheet
    objects = []
    for wid, e in entries.items():
        done = sum(1 for r in e["runs"] if r["state"] == "done")
        heads = list(e["headline"].items())
        e["sign"] = [e["short"], f"{plural(e['n_seeds'], 'seed')} · Gini {pm(e['headline'].get('gini_wealth'))}"]
        tip = (f"{done} of {plural(e['n_seeds'], 'run')} finished"
               + "".join(f" · {HEADLINE_SHORT.get(k, k)} {pm(s)}" for k, s in heads if s))
        if e["current"]:
            claim = "The world you are in: every chapter opens its typical seed."
        elif W.get(wid, {}).get("sealed"):
            e["sign"][1] = f"{plural(e['n_seeds'], 'seed')} · sealed"
            claim = "Sealed: this world holds the answer to a bet. Place it and reveal it in The next bet."
        elif e["pending"]:
            claim = "A new world: its houses are going up. Its numbers are known once a roof is on."
        elif not e["comparable"]:
            claim = "A world of an older model version: not comparable with the worlds on the sea."
        elif e["scratch"]:
            claim = "Scratch runs: test folders whose name starts with '_'. The notice board lists them; the sea does not."
        else:
            claim = "A world: every run here has the same rules, only the seed differs."
        n_known = max([s["n"] for s in e["headline"].values() if s] or [0])
        rows = [[HEADLINE_NAMES.get(k, k), pm(s)] for k, s in heads]
        rows += [["Seeds", f"{done} finished of {e['n_seeds']}"], ["On disk", mb(e["bytes"])]]
        if e["years"] is not None:
            rows.append(["Each run", f"{x_(e['years'], 0)} years from {x_(e['n0'] or 0, 0)} founders"])
        objects.append({"id": f"world:{wid}", "kind": "islet", "world": wid, "label": e["label"], "tip": tip,
                        "sheet": {"title": e["label"], "claim": claim, "facts": rows,
                                  "note": f"Headline numbers: mean ± standard deviation over the "
                                          f"{plural(n_known, 'seed')} with a summary, after the burn-in. The typical "
                                          f"seed is the run closest to the world's median: every chapter shows it."},
                        "opens": {"depth": "sheet"}})
        for r in e["runs"]:
            catalog_run = None if r["object"].startswith("job:") else R.get(r["id"])
            objects.append(_run_object(r, e, catalog_run, job_of.get(r["job"]), runs_dir))
    housed = {r["job"] for e in entries.values() for r in e["runs"] if r["job"] is not None}
    for j in loose:                               # interrupted jobs have no house: the notice board lists them
        if j.get("id") in housed or j.get("state") in ("done", "cancelled"):
            continue
        objects.append(_run_object(job_entry(j), {"label": j.get("world") or j.get("label") or "a new world"},
                                   None, j, runs_dir))
    objects.append({"id": "plot", "kind": "plot", "label": "The empty plot", "tip": "Click to build a new world here",
                    "sheet": {"title": "Build a new world", "claim": "Change the rules, choose the seeds: one house goes "
                              "up per run, its walls rising with the years done.",
                              "note": f"At most {max_workers} runs are built at once; the others wait their turn."},
                    "opens": {"depth": "sheet"}})
    trash_tip = f"{plural(trash['n'], 'run')} · {mb(trash['bytes'])}" if trash["n"] else "empty"
    objects.append({"id": "trash", "kind": "crate", "label": "The trash", "tip": trash_tip,
                    "sheet": {"title": "The trash",
                              "claim": (f"{plural(trash['n'], 'trashed run')}, {mb(trash['bytes'])}. Nothing is erased "
                                        "until you empty it.") if trash["n"] else "The trash is empty.",
                              "note": "A run in the trash can be restored; emptying the trash erases it for good."},
                    "opens": {"depth": "sheet"}})

    scope = atlas.telescope(cat, default_config)           # B9: only when there is an experiment to look at
    if scope:
        objects.append(scope)

    # the notice board: everything, grouped
    groups = [{"title": f"Experiment: {ex['label']}", "items": [_item(entries[w]) for w in ex["worlds"]]}
              for ex in experiments]
    placed = {w for ex in experiments for w in ex["worlds"]}
    for title, ids in (("Default worlds", [w for w in cat["baselines"] if w not in placed]),
                       ("Other worlds", [w for w in cat["other_worlds"] if w not in placed]),
                       ("New worlds being built", [w for w, e in entries.items() if e["pending"] and w not in placed]),
                       ("Scratch runs", list(cat["scratch"])),
                       ("Older model versions", [w for w, e in entries.items() if not e["comparable"]])):
        if ids:
            groups.append({"title": title, "items": [_item(entries[w]) for w in ids]})
    queue = [o for o in objects if o["kind"] == "house" and o.get("job") is not None and o["state"] != "done"]
    if queue:
        groups.append({"title": "The queue", "items": [{"label": o["label"], "value": o["tip"], "open": o["id"]}
                                                       for o in queue]})
    groups.append({"title": "On the shore", "items": ([{"label": "The atlas", "value": scope["tip"], "open": "atlas"}] if scope else []) + [{"label": "The empty plot", "value": "build a new world", "open": "plot"},
                                                      {"label": "The trash", "value": trash_tip, "open": "trash"}]})
    scratch_runs = [r for w in cat["scratch"] for r in W[w]["runs"]]
    bulk = {"scratch": {"runs": scratch_runs, "bytes": sum(R[r]["bytes"] for r in scratch_runs)},
            "older": {"runs": list(cat["older"]["runs"]), "bytes": cat["older"]["bytes"]}}
    objects.append({"id": "board", "kind": "board", "label": "The notice board",
                    "tip": "Every world, run and job on this machine, as a plain list",
                    "sheet": {"title": "The notice board",
                              "claim": f"{plural(len(R), 'run')} in {plural(len(W), 'world')}, {mb(cat['bytes_total'])} "
                                       f"on disk; the trash holds {mb(trash['bytes'])}.",
                              "worlds_board": groups},
                    "opens": {"depth": "sheet"}})
    legend = ("one islet per world, one house per run (a seed). A house's walls rise with the years done, with "
              "scaffolding while it runs; the roof goes on while its summary and digest are written; grey cracked "
              "walls: it failed; a pause sign: it waits. Islets of one experiment stand in a row by their knob's "
              "value; the coral flag marks the world you are in; builders with nothing to do fish from the shore."
              + (" The telescope looks along an experiment." if scope else ""))
    return {"context": context(run, world, None),
            "status": plural(len(sea), "world") + (f" · {n_(building)} being built" if building else "")
                      + f" · {mb(cat['bytes_total'])}",
            "legend": legend, "worlds": [entries[w] for w in sea], "experiments": experiments,
            "plot": {"id": "plot", "years": int(settings["jobs"]["years"]), "seeds": list(settings["jobs"]["seeds"]),
                     "rates": rates(cat, settings)},
            "trash": trash, "idle_builders": max(0, max_workers - busy), "max_workers": max_workers,
            "busy": busy, "waiting": sum(1 for j in jobs if j.get("state") == "queued"),
            "interrupted": sum(1 for j in jobs if j.get("state") == "interrupted"), "bulk": bulk,
            "objects": objects, "lists": groups}


def _item(e: dict) -> dict:
    done = sum(1 for r in e["runs"] if r["state"] == "done")
    return {"label": e["label"], "value": f"{done} of {plural(e['n_seeds'], 'seed')} finished · {mb(e['bytes'])}"
            + (" · the world you are in" if e["current"] else ""), "open": f"world:{e['id']}"}


def _run_object(r: dict, e: dict, run: dict | None, job: dict | None, runs_dir) -> dict:
    """A run's sheet: who it is (seed, version, commit, config, size), its state, its last lines when
    it failed, and which chapters can open it."""
    state, seed = r["state"], r["seed"]
    years = (run or {}).get("years") or (job or {}).get("years") or 0
    pct = (r["progress"] or 0) * 100
    if state == "running":
        claim = (f"Being built: year {n_((r['progress'] or 0) * years)} of {x_(years, 0)}. "
                 "The walls rise with the years done.")
        tip = f"{STATE_WORDS[state]} · {pct:.0f} %"
    elif state == "queued":
        claim, tip = "Waiting for a free builder: it starts when a run before it is done.", STATE_WORDS[state]
    elif state == "digesting":
        claim, tip = "Its years are done; its summary and digest are being written, so the roof goes on.", STATE_WORDS[state]
    elif state == "failed":
        claim, tip = "This run failed. Its last lines are below; its folder is kept for debugging.", "failed"
    elif state == "done":
        claim = f"Finished: {x_(years, 0)} years." + (" Its logs were deleted: only its summary is left."
                                                      if r["logs_deleted"] else " It opens in every chapter.")
        tip = "finished" + (" · logs deleted" if r["logs_deleted"] else "")
    else:
        claim = f"This job was {STATE_WORDS.get(state, state)}: it waits until you resume the queue."
        tip = STATE_WORDS.get(state, str(state))
    rows = []
    if run:
        commit = (run.get("commit") or "unknown")[:10] + (" (uncommitted changes)" if run.get("dirty") else "")
        diff = "; ".join(f"{k} = {_fmt(v)}" for k, v in sorted(run["diff"].items())) or "the default"
        rows = [["Seed", str(seed)], ["Years · founders", f"{x_(run['years'] or 0, 0)} · {x_(run['n0'] or 0, 0)}"],
                ["Model version", str(run.get("version"))], ["Commit", commit],
                ["Config against the default", diff], ["On disk", mb(run["bytes"])], ["Folder", run["id"]]]
        if run.get("created"):
            rows.append(["Created", str(run["created"]).replace("T", " ")[:16]])
        if run.get("runtime_s"):
            rows.append(["Run time", f"{run['runtime_s'] / 60:.0f} minutes"])
    elif job:
        rows = [["Seed", str(seed)], ["Years · founders", f"{x_(job.get('years') or 0, 0)} · {x_(job.get('n0') or 0, 0)}"],
                ["State", STATE_WORDS.get(state, str(state))], ["Job", str(job.get("id"))]]
        if job.get("run_id"):
            rows.append(["Folder", str(job["run_id"])])
        if job.get("created"):
            rows.append(["Queued", str(job["created"]).replace("T", " ")[:16]])
    chapters = []
    if run and state == "done" and not run.get("sealed") and has_digest(Path(runs_dir) / run["id"]):
        chapters = ["cover", "years", "findings"] + ([] if run["logs_deleted"] else ["people"])
    lines = [str(x) for x in list((job or {}).get("lines") or [])[-50:]] if state == "failed" else []
    return {"id": r["object"], "kind": "house", "label": f"{e['label']}, seed {seed}", "tip": tip,
            "run": run["id"] if run else None, "bytes": run["bytes"] if run else 0, "job": r["job"],
            "state": state, "progress": r["progress"],
            "world": e.get("id"), "chapters": chapters, "lines": lines,
            "cancellable": state in ("queued", "running") and r["job"] is not None,
            "sheet": {"title": f"Seed {seed}", "claim": claim, "facts": rows,
                      "note": "A run is one folder: one config, one seed, one history." if run
                              else None if state == "failed" else "Its folder appears when its years are done."},
            "opens": {"depth": "sheet"}}
