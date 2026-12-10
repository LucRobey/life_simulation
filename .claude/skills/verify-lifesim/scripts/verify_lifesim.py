"""Verification helper for Life Sim: drives the real CLI and the real app, and writes evidence.

Run from the repository root (works in PowerShell and bash):

    python .claude/skills/verify-lifesim/scripts/verify_lifesim.py doctor
    python .claude/skills/verify-lifesim/scripts/verify_lifesim.py engine        [--years 30 --n0 300 --seed 42]
    python .claude/skills/verify-lifesim/scripts/verify_lifesim.py determinism   [--years 10 --n0 200 --seed 7]
    python .claude/skills/verify-lifesim/scripts/verify_lifesim.py app           [--run <run dir>]
    python .claude/skills/verify-lifesim/scripts/verify_lifesim.py findings      [--years 150 --n0 1000 --seed 42]  (slow)
    python .claude/skills/verify-lifesim/scripts/verify_lifesim.py all           (doctor, engine, determinism, app, cleanup)
    python .claude/skills/verify-lifesim/scripts/verify_lifesim.py golden-record engine|findings   (owner approval only)
    python .claude/skills/verify-lifesim/scripts/verify_lifesim.py cleanup

Every command writes .verify/evidence/<stamp>/report.md and report.json and prints the path.
Scratch runs live in .verify/scratch/<stamp>/ and are deleted by cleanup; evidence is never deleted.
Exit code: 0 = every check passed, 1 = a check failed, 2 = incomplete (a check was skipped or has no reference).
"""
from __future__ import annotations

import argparse
import datetime
import json
import math
import os
import platform
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
ROOT = SKILL.parents[2]
VERIFY = ROOT / ".verify"
GOLDEN = SKILL / "golden"
CHAPTERS = ["cover", "rules", "worlds", "years", "people", "findings", "bets", "workbench"]
REL_TOL = 1e-9          # cross-machine float noise is ~1e-12 relative; a model change is far larger
ABS_TOL = 1e-12
# summary.json keys that describe the machine or the code version, not the model's output
NOT_COMPARED = {"runtime_s", "commit", "dirty", "logs_deleted", "summary_version"}

PASS, FAIL, SKIP = "pass", "fail", "skipped"


# ---------------------------------------------------------------- evidence
class Report:
    def __init__(self, command: str, stamp: str):
        self.command, self.stamp = command, stamp
        self.dir = VERIFY / "evidence" / stamp
        self.dir.mkdir(parents=True, exist_ok=True)
        self.checks: list[dict] = []
        self.started = time.time()

    def add(self, feature: str, check: str, result: str, method: str, detail: str = "", evidence: str = ""):
        self.checks.append(dict(feature=feature, check=check, result=result, method=method,
                                detail=detail, evidence=evidence))
        mark = {PASS: "PASS", FAIL: "FAIL", SKIP: "SKIP"}[result]
        print(f"  [{mark}] {feature} / {check}: {detail}".rstrip(": "), flush=True)
        return result == PASS

    def status(self) -> int:
        results = {c["result"] for c in self.checks}
        return 1 if FAIL in results else 2 if SKIP in results or not results else 0

    def write(self) -> Path:
        code = self.status()
        verdict = {0: "ALL CHECKS PASSED", 1: "FAILED", 2: "INCOMPLETE (see skipped checks)"}[code]
        meta = {"command": self.command, "stamp": self.stamp, "verdict": verdict, "exit_code": code,
                "seconds": round(time.time() - self.started, 1), "git": git_state(),
                "python": sys.version.split()[0], "platform": platform.platform(), "checks": self.checks}
        (self.dir / "report.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        lines = [f"# verify-lifesim: {self.command}", "",
                 f"**Verdict: {verdict}**  ", f"Commit {meta['git']['commit']} (dirty: {meta['git']['dirty']}), "
                 f"Python {meta['python']}, {meta['platform']}, {meta['seconds']} s", "",
                 "| Feature | Check | Result | Detail | How it was checked | Evidence |",
                 "|---|---|---|---|---|---|"]
        for c in self.checks:
            row = [c["feature"], c["check"], c["result"].upper(), c["detail"], c["method"], c["evidence"]]
            lines.append("| " + " | ".join(str(x).replace("|", "/").replace("\n", " ") for x in row) + " |")
        (self.dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"\n{verdict}. Evidence: {self.dir / 'report.md'}")
        return self.dir


# ---------------------------------------------------------------- helpers
def git_state() -> dict:
    def git(*a):
        try:
            r = subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, timeout=10)
            return r.stdout.strip() if r.returncode == 0 else None
        except (OSError, subprocess.SubprocessError):
            return None
    status = git("status", "--porcelain")
    return {"commit": git("rev-parse", "--short", "HEAD"), "dirty": None if status is None else bool(status)}


def env() -> dict:
    e = dict(os.environ)
    e["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + e.get("PYTHONPATH", "")
    e["PYTHONIOENCODING"] = "utf-8"
    return e


def run_cmd(args: list[str], log: Path, timeout: float = 3600) -> tuple[int, float]:
    """Run a command from the repo root, save its command line, stdout and stderr to log."""
    t0 = time.time()
    with open(log, "w", encoding="utf-8") as f:
        f.write("$ " + " ".join(args) + "\n\n")
        f.flush()
        p = subprocess.run(args, cwd=ROOT, env=env(), stdout=f, stderr=subprocess.STDOUT, timeout=timeout)
        f.write(f"\n[exit code {p.returncode}]\n")
    return p.returncode, time.time() - t0


def rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT)).replace("\\", "/")
    except ValueError:
        return str(path)


def numbers_close(a, b) -> bool:
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(float(a), float(b), rel_tol=REL_TOL, abs_tol=ABS_TOL)
    return a == b


def simulate(rep: Report, feature: str, out: Path, years: float, n0: int, seed: int, extra=()) -> bool:
    """The real user path: python -m lifesim run, then summary.py and digest.py (README 'Run it')."""
    out.parent.mkdir(parents=True, exist_ok=True)
    log = rep.dir / f"{feature}-{out.name}-run.log"
    code, secs = run_cmd([sys.executable, "-m", "lifesim", "run", "--years", str(years), "--n0", str(n0),
                          "--seed", str(seed), "--out", str(out), *extra], log)
    ok = rep.add(feature, f"run {out.name} exits cleanly", PASS if code == 0 else FAIL,
                 "python -m lifesim run; exit code 0 and 'done' printed",
                 f"exit {code}, {secs:.0f} s, years={years:g} n0={n0} seed={seed}", rel(log))
    if not ok:
        return False
    meta = json.loads((out / "meta.json").read_text(encoding="utf-8"))
    rep.add(feature, f"run {out.name} invariants", PASS if meta.get("invariant_errors") == 0 else FAIL,
            "MODEL.md A9 invariants are checked every simulated day; meta.json invariant_errors must be 0",
            f"invariant_errors={meta.get('invariant_errors')}, final_pop={meta.get('final_pop')}", rel(out / "meta.json"))
    for script in ("summary", "digest"):
        log = rep.dir / f"{feature}-{out.name}-{script}.log"
        code, secs = run_cmd([sys.executable, f"analysis/{script}.py", str(out)], log)
        if not rep.add(feature, f"{script}.py on {out.name}", PASS if code == 0 else FAIL,
                       f"python analysis/{script}.py <run>; exit code 0", f"exit {code}, {secs:.1f} s", rel(log)):
            return False
    return meta.get("invariant_errors") == 0


def compare_numbers(rep, feature, check, got: dict, ref: dict, method: str, evidence: str):
    keys = sorted((set(got) | set(ref)) - NOT_COMPARED)
    diffs = [(k, ref.get(k), got.get(k)) for k in keys if not numbers_close(got.get(k), ref.get(k))]
    table = rep.dir / f"{feature}-{check.replace(' ', '_')}-diff.md"
    with open(table, "w", encoding="utf-8") as f:
        f.write("| key | reference | now | relative change |\n|---|---|---|---|\n")
        for k in keys:
            a, b = ref.get(k), got.get(k)
            r = (abs(b - a) / max(abs(a), 1e-300)) if isinstance(a, (int, float)) and isinstance(b, (int, float)) else ""
            f.write(f"| {k} | {a} | {b} | {r if r == '' else f'{r:.2e}'} |\n")
    detail = (f"{len(keys)} numbers equal within rel {REL_TOL:g}" if not diffs else
              f"{len(diffs)} of {len(keys)} differ, e.g. " +
              "; ".join(f"{k}: {a} -> {b}" for k, a, b in diffs[:3]))
    return rep.add(feature, check, PASS if not diffs else FAIL, method, detail, f"{rel(table)} {evidence}".strip())


def stamp() -> str:
    return datetime.datetime.now().strftime("%Y%m%d-%H%M%S")


# ---------------------------------------------------------------- features
def doctor(rep: Report) -> bool:
    f = "doctor"
    ok = rep.add(f, "python >= 3.10", PASS if sys.version_info >= (3, 10) else FAIL, "sys.version_info",
                 sys.version.split()[0])
    for mod in ("numpy", "pyarrow", "matplotlib", "yaml"):
        try:
            __import__(mod)
            rep.add(f, f"import {mod}", PASS, "import in this interpreter", "")
        except Exception as exc:  # noqa: BLE001
            ok = rep.add(f, f"import {mod}", FAIL, "import in this interpreter", repr(exc)) and ok
    try:
        import playwright  # noqa: F401
        rep.add(f, "playwright (screenshots)", PASS, "import playwright", "screenshots available")
    except Exception:  # noqa: BLE001
        rep.add(f, "playwright (screenshots)", SKIP, "import playwright",
                "not installed: app screenshots will be skipped (pip install playwright; python -m playwright install chromium)")
    for p in ("config/default.yaml", "src/lifesim/__main__.py", "analysis/summary.py", "analysis/digest.py", "app/__main__.py"):
        ok = rep.add(f, f"{p} exists", PASS if (ROOT / p).exists() else FAIL, "path check from repo root", "") and ok
    ignored = ".verify/" in (ROOT / ".gitignore").read_text(encoding="utf-8")
    rep.add(f, ".verify/ is git-ignored", PASS if ignored else FAIL, "line '.verify/' in .gitignore",
            "evidence and scratch runs never get committed" if ignored else "add '.verify/' to .gitignore")
    gs = git_state()
    rep.add(f, "git state", PASS, "git rev-parse / git status --porcelain",
            f"commit {gs['commit']}, uncommitted changes: {gs['dirty']}")
    for name in ("engine", "findings"):
        g = GOLDEN / f"{name}.json"
        if g.exists():
            d = json.loads(g.read_text(encoding="utf-8"))
            rep.add(f, f"reference '{name}'", PASS, "golden file present",
                    f"recorded {d['recorded']} at commit {d['commit']} on {d['platform']}", rel(g))
        else:
            rep.add(f, f"reference '{name}'", SKIP, "golden file present",
                    f"none yet: run golden-record {name} once the owner approves the current model", rel(g))
    return ok


def engine(rep: Report, scratch: Path, years, n0, seed) -> Path | None:
    f = "engine"
    out = scratch / "runs" / f"verify_engine_s{seed}"
    if not simulate(rep, f, out, years, n0, seed):
        return None
    got = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    shutil.copy(out / "summary.json", rep.dir / "engine-summary.json")
    g = GOLDEN / "engine.json"
    if not g.exists():
        rep.add(f, "matches reference numbers", SKIP, "summary.json compared with golden/engine.json",
                "no reference recorded yet (golden-record engine, owner approval)", "engine-summary.json")
        return out
    ref = json.loads(g.read_text(encoding="utf-8"))
    if ref["params"] != {"years": years, "n0": n0, "seed": seed}:
        rep.add(f, "matches reference numbers", SKIP, "summary.json compared with golden/engine.json",
                f"reference was recorded with {ref['params']}; rerun engine with those parameters")
        return out
    compare_numbers(rep, f, "matches reference numbers", got, ref["summary"],
                    f"every summary.json number vs golden/engine.json (recorded {ref['recorded']}, commit "
                    f"{ref['commit']}), relative tolerance {REL_TOL:g}. A difference means the model's output changed.",
                    "engine-summary.json")
    return out


def determinism(rep: Report, scratch: Path, years, n0, seed) -> bool:
    import pyarrow.parquet as pq
    f = "determinism"
    a, b = scratch / "runs" / f"verify_det_a_s{seed}", scratch / "runs" / f"verify_det_b_s{seed}"
    if not (simulate(rep, f, a, years, n0, seed) and simulate(rep, f, b, years, n0, seed)):
        return False
    ok = True
    for table in ("daily", "yearly", "events", "pairs"):
        ta, tb = pq.read_table(a / f"{table}.parquet"), pq.read_table(b / f"{table}.parquet")
        same = ta.equals(tb)
        ok = rep.add(f, f"{table}.parquet identical", PASS if same else FAIL,
                     "two runs with the same seed; pyarrow Table.equals (exact, every cell)",
                     f"{ta.num_rows} rows" if same else f"{ta.num_rows} vs {tb.num_rows} rows, contents differ") and ok
    sa = json.loads((a / "summary.json").read_text(encoding="utf-8"))
    sb = json.loads((b / "summary.json").read_text(encoding="utf-8"))
    keys = sorted(set(sa) - NOT_COMPARED)
    same = all(sa.get(k) == sb.get(k) for k in keys)
    return rep.add(f, "summary.json identical", PASS if same else FAIL, "exact equality of every model number",
                   f"{len(keys)} numbers") and ok


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def http(url: str, method="GET", timeout=60):
    req = urllib.request.Request(url, method=method, data=b"{}" if method == "POST" else None,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8") or "null")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8"))
        except Exception:  # noqa: BLE001
            return e.code, None


def app(rep: Report, scratch: Path, run_dir: Path | None) -> bool:
    f = "app"
    runs = scratch / "runs"
    if run_dir is None:
        run_dir = runs / "verify_app_s3"
        if not simulate(rep, f, run_dir, 10, 200, 3):
            return False
    elif run_dir.parent != runs:                       # app reads a runs folder: copy the run into ours
        runs.mkdir(parents=True, exist_ok=True)
        shutil.copytree(run_dir, runs / run_dir.name, dirs_exist_ok=True)
        run_dir = runs / run_dir.name
    port = free_port()
    log_path = rep.dir / "app-server.log"
    log = open(log_path, "w", encoding="utf-8")
    proc = subprocess.Popen([sys.executable, "-m", "app", "--port", str(port), "--runs", str(runs)],
                            cwd=ROOT, env=env(), stdout=log, stderr=subprocess.STDOUT)
    (scratch / "server.pid").write_text(str(proc.pid))
    base = f"http://127.0.0.1:{port}"
    ok = True
    try:
        ready, t0 = None, time.time()
        while time.time() - t0 < 60 and proc.poll() is None:
            try:
                code, cat = http(base + "/api/catalog", timeout=5)
                if code == 200:
                    ready = cat
                    break
            except OSError:
                pass
            time.sleep(0.5)
        if not rep.add(f, "server ready", PASS if ready is not None else FAIL,
                       "python -m app --port <free> --runs .verify/scratch/<stamp>/runs; poll GET /api/catalog",
                       f"{base} in {time.time() - t0:.1f} s" if ready is not None else "no answer in 60 s",
                       rel(log_path)):
            return False
        text = json.dumps(ready)
        run_id = run_dir.name
        ok = rep.add(f, "catalog lists the run", PASS if run_id in text else FAIL,
                     "GET /api/catalog contains the run folder name", run_id) and ok
        api = {"chapters": f"/api/chapters?run={run_id}", "hypotheses": f"/api/hypotheses?run={run_id}"}
        api.update({f"scene/{c}": f"/api/scene/{c}?run={run_id}" for c in CHAPTERS})
        answers = {}
        for name, path in api.items():
            code, body = http(base + path)
            answers[name] = {"status": code, "body": body}
            bad = code != 200 or (isinstance(body, dict) and "error" in body)
            ok = rep.add(f, f"GET {name}", FAIL if bad else PASS, f"GET {path}: status 200, no 'error' key",
                         f"status {code}" + (f", error: {body.get('error')}" if isinstance(body, dict) and "error" in body else ""),
                         "app-api.json") and ok
        (rep.dir / "app-api.json").write_text(json.dumps(answers, indent=1)[:5_000_000], encoding="utf-8")
        ok = screenshots(rep, base, run_id) and ok
    finally:
        proc.terminate()                                  # kill only the server this run started
        try:
            proc.wait(10)
        except subprocess.TimeoutExpired:
            proc.kill()
        log.close()
        (scratch / "server.pid").unlink(missing_ok=True)
    return ok


def screenshots(rep: Report, base: str, run_id: str) -> bool:
    f = "app"
    try:
        from playwright.sync_api import sync_playwright
    except Exception:  # noqa: BLE001
        for c in CHAPTERS:
            rep.add(f, f"chapter {c} renders", SKIP, "Playwright: open #/<chapter>?run=<id>, wait for the caption",
                    "playwright not installed")
        return True
    ok = True
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
        for c in CHAPTERS:
            errors.clear()
            shot = rep.dir / f"app-chapter-{c}.png"
            try:
                page.goto(f"{base}/#/{c}?run={run_id}", wait_until="networkidle", timeout=60_000)
                page.wait_for_function("document.querySelector('#captitle') && "
                                       "document.querySelector('#captitle').textContent.trim().length > 0",
                                       timeout=30_000)
                page.wait_for_timeout(800)                # let the canvas finish its first draw
                title = page.inner_text("#captitle").strip()
                page.screenshot(path=str(shot))
                good = not errors
                ok = rep.add(f, f"chapter {c} renders", PASS if good else FAIL,
                             "Playwright: open #/<chapter>?run=<id>, wait for #captitle text, no page or console errors",
                             f"caption '{title}'" + ("" if good else f"; {len(errors)} errors: {errors[0][:160]}"),
                             shot.name) and ok
            except Exception as exc:  # noqa: BLE001
                try:
                    page.screenshot(path=str(shot))
                except Exception:  # noqa: BLE001
                    pass
                ok = rep.add(f, f"chapter {c} renders", FAIL,
                             "Playwright: open #/<chapter>?run=<id>, wait for #captitle text",
                             f"{type(exc).__name__}: {str(exc)[:160]}", shot.name) and ok
        browser.close()
    return ok


def findings(rep: Report, scratch: Path, years, n0, seed, record=False):
    import pyarrow.parquet as pq
    f = "findings"
    out = scratch / "runs" / f"verify_findings_s{seed}"
    if not simulate(rep, f, out, years, n0, seed):
        return None
    t = pq.read_table(out / "digest" / "hypotheses.parquet").to_pydict()
    verdicts = {i: {"verdict": v, "z": z, "text": tx}
                for i, v, z, tx in zip(t["id"], t["verdict"], t["z"], t["text"])}
    (rep.dir / "findings-verdicts.json").write_text(json.dumps(verdicts, indent=1), encoding="utf-8")
    if record:
        return verdicts
    g = GOLDEN / "findings.json"
    if not g.exists():
        rep.add(f, "verdicts match reference", SKIP, "digest/hypotheses.parquet verdicts vs golden/findings.json",
                "no reference recorded yet (golden-record findings, owner approval)", "findings-verdicts.json")
        return verdicts
    ref = json.loads(g.read_text(encoding="utf-8"))
    if ref["params"] != {"years": years, "n0": n0, "seed": seed}:
        rep.add(f, "verdicts match reference", SKIP, "golden/findings.json",
                f"reference was recorded with {ref['params']}; rerun with those parameters")
        return verdicts
    flips = [(k, ref["verdicts"][k]["verdict"], verdicts.get(k, {}).get("verdict"))
             for k in ref["verdicts"] if verdicts.get(k, {}).get("verdict") != ref["verdicts"][k]["verdict"]]
    rep.add(f, "verdicts match reference", PASS if not flips else FAIL,
            "every hypothesis-board verdict (digest/hypotheses.parquet) vs golden/findings.json",
            f"{len(ref['verdicts'])} verdicts unchanged" if not flips else
            f"{len(flips)} changed: " + "; ".join(f"{k} {a} -> {b}" for k, a, b in flips[:4]),
            "findings-verdicts.json")
    return verdicts


def golden_record(rep: Report, scratch: Path, which: str, a) -> None:
    gs = git_state()
    head = {"recorded": datetime.date.today().isoformat(), "commit": gs["commit"], "dirty": gs["dirty"],
            "platform": platform.platform(), "python": sys.version.split()[0]}
    GOLDEN.mkdir(exist_ok=True)
    if which == "engine":
        out = engine(rep, scratch, a.years, a.n0, a.seed)
        if out is None:
            return
        summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
        data = {**head, "params": {"years": a.years, "n0": a.n0, "seed": a.seed},
                "summary": {k: v for k, v in summary.items() if k not in NOT_COMPARED}}
    else:
        verdicts = findings(rep, scratch, a.years, a.n0, a.seed, record=True)
        if verdicts is None:
            return
        data = {**head, "params": {"years": a.years, "n0": a.n0, "seed": a.seed}, "verdicts": verdicts}
    path = GOLDEN / f"{which}.json"
    path.write_text(json.dumps(data, indent=1), encoding="utf-8")
    rep.add("golden", f"recorded {which}", PASS, "wrote the current output as the new reference",
            f"commit {gs['commit']}, dirty {gs['dirty']}; commit this file with a message saying why", rel(path))


def cleanup(rep: Report | None = None) -> None:
    """Delete scratch runs created by this skill; stop a server it left running. Evidence stays."""
    scratch_root = VERIFY / "scratch"
    if not scratch_root.exists():
        return
    for d in scratch_root.iterdir():
        pid_file = d / "server.pid"
        if pid_file.exists():                              # a server this skill started and did not stop
            try:
                pid = int(pid_file.read_text())
                if os.name == "nt":
                    subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
                else:
                    os.kill(pid, 15)
            except (ValueError, OSError):
                pass
        shutil.rmtree(d, ignore_errors=True)
    if rep:
        rep.add("cleanup", "scratch removed", PASS if not any(scratch_root.iterdir()) else FAIL,
                "delete .verify/scratch/*; evidence folder kept", rel(scratch_root))


# ---------------------------------------------------------------- CLI
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="verify_lifesim", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["doctor", "engine", "determinism", "app", "findings", "all",
                                        "golden-record", "cleanup"])
    ap.add_argument("which", nargs="?", choices=["engine", "findings"], help="for golden-record")
    ap.add_argument("--years", type=float)
    ap.add_argument("--n0", type=int)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--run", type=Path, help="app: an existing run folder to open instead of a fresh one")
    ap.add_argument("--keep", action="store_true", help="keep scratch runs (for debugging)")
    a = ap.parse_args(argv)
    defaults = {"engine": (30, 300, 42), "determinism": (10, 200, 7), "findings": (150, 1000, 42)}
    key = a.which if a.command == "golden-record" else a.command
    if key in defaults:
        y, n, s = defaults[key]
        a.years = float(a.years if a.years is not None else y)
        a.n0 = a.n0 if a.n0 is not None else n
        a.seed = a.seed if a.seed is not None else s
    if a.command == "golden-record" and not a.which:
        ap.error("golden-record needs 'engine' or 'findings'")
    if a.command == "cleanup":
        rep = Report("cleanup", stamp())
        cleanup(rep)
        rep.write()
        return rep.status()

    st = stamp()
    scratch = VERIFY / "scratch" / st
    scratch.mkdir(parents=True, exist_ok=True)
    rep = Report(a.command + (f" {a.which}" if a.which else ""), st)
    print(f"verify-lifesim {rep.command}  (evidence: {rel(rep.dir)})")
    try:
        if a.command == "doctor":
            doctor(rep)
        elif a.command == "engine":
            engine(rep, scratch, a.years, a.n0, a.seed)
        elif a.command == "determinism":
            determinism(rep, scratch, a.years, a.n0, a.seed)
        elif a.command == "app":
            app(rep, scratch, a.run.resolve() if a.run else None)
        elif a.command == "findings":
            findings(rep, scratch, a.years, a.n0, a.seed)
        elif a.command == "golden-record":
            golden_record(rep, scratch, a.which, a)
        elif a.command == "all":
            if doctor(rep):
                y, n, s = defaults["engine"]
                out = engine(rep, scratch, float(y), n, s)
                y, n, s = defaults["determinism"]
                determinism(rep, scratch, float(y), n, s)
                app(rep, scratch, out)
    finally:
        if not a.keep:
            shutil.rmtree(scratch, ignore_errors=True)
    rep.write()
    return rep.status()


if __name__ == "__main__":
    sys.exit(main())
