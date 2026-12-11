"""The launch form and its pure rules (docs/APP.md 6): fields, validation, run ids, sweeps, estimate.

Nothing here touches the disk except reading config/default.yaml and asking git whether the
working tree is dirty. The queue (app/jobs.py) uses these functions before it queues anything.
"""
from __future__ import annotations

import itertools
import re
import statistics
import subprocess
from pathlib import Path

import yaml

from . import ROOT
from .catalog import _fmt, flatten, world_label

DEFAULT_CONFIG = ROOT / "config" / "default.yaml"
# the known enums of the model (founders.py, systems/births.py, systems/pairing.py)
CHOICES = {
    "founders.mode": ["stable", "young"],
    "family.birth_mode": ["decision", "random"],
    "love.mode": ["market", "random"],
    "sim.luck": ["stream", "personal"],
}
# set by the form's own fields, never as a knob
OWN_FIELDS = {"sim.seed": "the seeds", "sim.years": "Years", "sim.n0": "N0"}
LINE = re.compile(r"^(?P<indent>\s*)(?P<key>[A-Za-z_][A-Za-z0-9_]*):(?P<value>[^#]*)(?:#\s?(?P<help>.*))?$")
SAFE = re.compile(r"[^A-Za-z0-9._-]+")


class InvalidLaunch(ValueError):
    """A launch request the queue refuses (unknown key, wrong type, too many knobs...)."""


# ---------------------------------------------------------------- the form
def field_type(key: str, default) -> str:
    if key in CHOICES:
        return "select"
    if isinstance(default, bool):
        return "bool"
    if isinstance(default, int):
        return "int"
    if isinstance(default, float):
        return "float"
    return "text"


def form(config_path=DEFAULT_CONFIG) -> list[dict]:
    """One group per section of the config, one field per key, help = the YAML inline comment."""
    path = Path(config_path)
    flat = flatten(yaml.safe_load(path.read_text(encoding="utf-8")))
    sections: list[dict] = []
    current = None
    for line in path.read_text(encoding="utf-8").splitlines():
        m = LINE.match(line)
        if not m:
            continue
        name, value, help_ = m["key"], m["value"].strip(), (m["help"] or "").strip()
        if not m["indent"] and value == "":
            current = {"name": name, "help": help_, "fields": []}
            sections.append(current)
            continue
        if current is None or not m["indent"]:
            continue
        key = f"{current['name']}.{name}"
        if key not in flat:
            continue
        f = {"key": key, "name": name, "default": flat[key], "type": field_type(key, flat[key]), "help": help_}
        if key in CHOICES:
            f["choices"] = CHOICES[key]
        if key in OWN_FIELDS:
            f["own_field"] = True
        current["fields"].append(f)
    return [s for s in sections if s["fields"]]


def git_dirty(root=ROOT) -> bool | None:
    """True when `git status --porcelain` is not empty; None when git cannot tell."""
    try:
        r = subprocess.run(["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return bool(r.stdout.strip()) if r.returncode == 0 else None


# ---------------------------------------------------------------- validation
def coerce(key: str, value, defaults: dict):
    """The value as the type of the default; InvalidLaunch on an unknown key or a wrong type."""
    if key in OWN_FIELDS:
        raise InvalidLaunch(f"'{key}' is set by the form's own field ({OWN_FIELDS[key]}), not as a parameter.")
    if key not in defaults:
        raise InvalidLaunch(f"There is no parameter called '{key}'.")
    d = defaults[key]
    v = value
    if isinstance(v, str) and not isinstance(d, str):
        try:
            v = yaml.safe_load(v)
        except yaml.YAMLError:
            raise InvalidLaunch(f"'{value}' is not a valid value for {key}.") from None
    if key in CHOICES:
        if v not in CHOICES[key]:
            raise InvalidLaunch(f"{key} must be one of {', '.join(CHOICES[key])}, not '{value}'.")
        return v
    if isinstance(d, bool):
        if not isinstance(v, bool):
            raise InvalidLaunch(f"{key} is true or false, not '{value}'.")
        return v
    if isinstance(d, int):
        if isinstance(v, float) and v.is_integer():
            v = int(v)
        if isinstance(v, bool) or not isinstance(v, int):
            raise InvalidLaunch(f"{key} is a whole number, not '{value}'.")
        return v
    if isinstance(d, float):
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise InvalidLaunch(f"{key} is a number, not '{value}'.")
        return float(v)
    if isinstance(d, str):
        if not isinstance(v, str) or not v:
            raise InvalidLaunch(f"{key} is a word, not '{value}'.")
        return v
    raise InvalidLaunch(f"{key} cannot be set from the form.")


def _whole(name: str, value, lo: int) -> int:
    if isinstance(value, str):
        value = value.strip()
        value = int(value) if re.fullmatch(r"-?\d+", value) else value
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if isinstance(value, bool) or not isinstance(value, int) or value < lo:
        raise InvalidLaunch(f"{name} must be a whole number of at least {lo}, not '{value}'.")
    return value


def default_flat(config_path=DEFAULT_CONFIG) -> dict:
    return flatten(yaml.safe_load(Path(config_path).read_text(encoding="utf-8")))


# ---------------------------------------------------------------- run ids and labels
def world_diff(values: dict, years: int, n0: int, defaults: dict) -> dict:
    """The config diff of a launched world, as the catalog will see it (sim.seed ignored)."""
    diff = {k: v for k, v in values.items() if defaults.get(k) != v}
    if defaults.get("sim.years") != years:
        diff["sim.years"] = years
    if defaults.get("sim.n0") != n0:
        diff["sim.n0"] = n0
    return diff


def safe(text: str) -> str:
    return SAFE.sub("-", str(text)).strip("-") or "run"


def short_label(diff: dict) -> str:
    """The world's short label for a folder: 'default', or each knob as <last key part><value>;
    then _n0<N> when N0 is not the default one (years go in the run id's _y part)."""
    knobs = [k for k in sorted(diff) if k not in ("sim.years", "sim.n0")]
    out = "_".join(safe(f"{k.split('.')[-1]}{_fmt(diff[k])}") for k in knobs) or "default"
    return out + (f"_n0{_fmt(diff['sim.n0'])}" if "sim.n0" in diff else "")


def run_id(label: str, years, seed: int, taken) -> str:
    """<label>_y<years>_s<seed>, then _b, _c... while the id is taken (APP.md 6)."""
    base = f"{safe(label)}_y{safe(_fmt(years))}_s{seed}"
    rid, i = base, 1
    while rid in taken:
        rid = f"{base}_{_suffix(i)}"
        i += 1
    return rid


def _suffix(i: int) -> str:
    """1 -> b, 2 -> c, ... 25 -> z, 26 -> ba ..."""
    out = ""
    while True:
        i, r = divmod(i, 26)
        out = "abcdefghijklmnopqrstuvwxyz"[r] + out
        if i == 0:
            return out


# ---------------------------------------------------------------- the plan of a launch
def plan(body: dict, settings: dict, taken=(), config_path=DEFAULT_CONFIG) -> list[dict]:
    """The runs a launch request makes: the cartesian product of the sweep's lists x seeds.

    body = {label?, seeds: [..] | n_seeds, years, n0, set: {key: value}, sweep: {key: [values]}}.
    Returns [{run_id, world, label, seed, years, n0, set: {key: value}}]; InvalidLaunch if wrong.
    """
    defaults = default_flat(config_path)
    j = settings["jobs"]
    years = _whole("Years", body.get("years", j["years"]), 1)
    n0 = _whole("N0", body.get("n0", j.get("n0", defaults.get("sim.n0", 1000))), 1)
    if body.get("n_seeds") not in (None, ""):
        seeds = list(range(1, _whole("The number of seeds", body["n_seeds"], 1) + 1))
    else:
        raw = body.get("seeds", j["seeds"])
        if isinstance(raw, str):
            raw = [s for s in re.split(r"[\s,;]+", raw) if s]
        if not isinstance(raw, list) or not raw:
            raise InvalidLaunch("Give at least one seed.")
        seeds = [_whole("A seed", s, 0) for s in raw]
        if len(set(seeds)) != len(seeds):
            raise InvalidLaunch("A seed is given twice.")
    fixed = {k: coerce(k, v, defaults) for k, v in (body.get("set") or {}).items()}
    sweep = body.get("sweep") or {}
    if len(sweep) > settings["catalog"]["max_knobs"]:
        raise InvalidLaunch(f"A sweep varies at most {settings['catalog']['max_knobs']} parameters.")
    lists = []
    for k, vals in sweep.items():
        if isinstance(vals, str):
            vals = [v for v in re.split(r"[\s,;]+", vals) if v]
        if not isinstance(vals, list) or not vals:
            raise InvalidLaunch(f"Give a list of values for the sweep of {k}.")
        if k in fixed:
            raise InvalidLaunch(f"{k} is both set and swept.")
        lists.append([(k, coerce(k, v, defaults)) for v in vals])
    label = (body.get("label") or "").strip()
    out, taken = [], set(taken)
    for combo in itertools.product(*lists) if lists else [()]:
        values = {**fixed, **dict(combo)}
        diff = world_diff(values, years, n0, defaults)
        world = world_label(diff)
        if label:
            short = safe(label) + ("_" + short_label(dict(combo)) if combo else "")
        else:
            short = short_label(diff)
        for seed in seeds:
            rid = run_id(short, years, seed, taken)
            taken.add(rid)
            out.append({"run_id": rid, "world": world, "label": label or world, "seed": seed,
                        "years": years, "n0": n0, "set": values})
    return out


def command(run: dict, out_dir, python: str, config_path=DEFAULT_CONFIG) -> list[str]:
    """python -m lifesim run --config ... --seed S --years Y --n0 N --set k=v ... --out <dir>."""
    cmd = [python, "-m", "lifesim", "run", "--config", str(config_path), "--seed", str(run["seed"]),
           "--years", str(run["years"]), "--n0", str(run["n0"])]
    for k, v in run["set"].items():
        cmd += ["--set", f"{k}={yaml.safe_dump(v, default_flow_style=True).strip().removesuffix('...').strip()}"]
    return cmd + ["--out", str(out_dir)]


# ---------------------------------------------------------------- the estimate
def rates(cat: dict) -> dict:
    """Median seconds and bytes per (year x person) over the summarised, comparable, non-scratch,
    non-failed runs of the catalog; None when there is no such run."""
    sec, byt = [], []
    for r in cat.get("runs", {}).values():
        if not r.get("comparable") or r.get("scratch") or r.get("failed") or r.get("summary_missing"):
            continue
        if r.get("logs_deleted"):
            continue
        yn = (r.get("years") or 0) * (r.get("n0") or 0)
        if yn <= 0:
            continue
        if r.get("runtime_s"):
            sec.append(r["runtime_s"] / yn)
        if r.get("bytes"):
            byt.append(r["bytes"] / yn)
    return {"sec_per_year_n0": statistics.median(sec) if sec else None,
            "bytes_per_year_n0": statistics.median(byt) if byt else None, "n_reference": len(sec)}


def estimate(n_runs: int, years: float, n0: int, settings: dict, rate: dict | None = None) -> dict:
    """Time and disk of a launch (APP.md 6): per run = rate x years x n0; the time of n runs is
    divided by min(max_workers, n). Without reference runs: jobs.sec_per_year_k and kb_per_year_k
    per (year x 1000 people)."""
    j = settings["jobs"]
    rate = rate or {}
    sec = rate.get("sec_per_year_n0") or j["sec_per_year_k"] / 1000
    byt = rate.get("bytes_per_year_n0") or j["kb_per_year_k"] * 1000 / 1000
    per_run_s = sec * years * n0
    parallel = max(1, min(j["max_workers"], n_runs))
    return {"runs": n_runs, "seconds": per_run_s * n_runs / parallel if n_runs else 0.0,
            "bytes": byt * years * n0 * n_runs, "per_run_seconds": per_run_s, "parallel": parallel,
            "basis": "reference runs" if rate.get("sec_per_year_n0") else "default rate",
            "n_reference": rate.get("n_reference", 0)}


def params(settings: dict, cat: dict | None = None, config_path=DEFAULT_CONFIG, dirty=None) -> dict:
    """GET /api/params: the form, its defaults, the estimate's inputs and the git state."""
    j = settings["jobs"]
    defaults = default_flat(config_path)
    dirty = git_dirty() if dirty is None else dirty
    return {
        "sections": form(config_path),
        "defaults": {"label": "", "years": j["years"], "seeds": list(j["seeds"]),
                     "n0": j.get("n0", defaults.get("sim.n0"))},
        "max_knobs": settings["catalog"]["max_knobs"],
        "max_workers": j["max_workers"],
        "estimate": {"sec_per_year_k": j["sec_per_year_k"], "kb_per_year_k": j["kb_per_year_k"],
                     **rates(cat or {})},
        "dirty": dirty,
        "dirty_note": ("the code has uncommitted changes; these runs cannot be reproduced exactly later"
                       if dirty else None),
    }
