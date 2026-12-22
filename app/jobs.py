"""The queue of runs launched from the app (docs/APP.md 6).

One job = one run = one subprocess `python -m lifesim run ... --out runs/_running/<job_id>`
(PYTHONPATH=src, sys.executable). At most jobs.max_workers at once. A reader thread parses the
CLI's `  year  N  pop  P` lines into progress and keeps the last 50 lines. On success the folder
is renamed runs/<run_id> and a second subprocess writes summary.json and digest/. Every state
change rewrites runs/_jobs.json. The simulation never runs inside the server process.

States: queued, running, digesting, done, failed, cancelled, interrupted.
"""
from __future__ import annotations

import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import threading
from collections import deque
from pathlib import Path

from . import ROOT, launch

PROGRESS = re.compile(r"^\s*year\s+(\d+)\s+pop\s+(\d+)")
N_LINES = 50
FINAL = {"done", "failed", "cancelled", "interrupted"}
DIGEST_CODE = ("import sys; p = sys.argv[1]; import summary, digest; "
               "summary.write(p); print('[summary] written', flush=True); "
               "digest.write(p); print('[digest] written', flush=True)")


def now() -> str:
    return datetime.datetime.now().isoformat(timespec="seconds")


class Queue:
    """The queue of one runs folder. `start()` recovers after a restart (running -> interrupted,
    their _running folders removed; queued jobs wait for `resume()`)."""

    def __init__(self, runs_dir, settings: dict, python: str = sys.executable, config_path=launch.DEFAULT_CONFIG,
                 on_change=None):
        self.runs_dir = Path(runs_dir)
        self.settings = settings
        self.python = python
        self.config_path = Path(config_path)
        self.on_change = on_change              # called after a run appears or disappears (catalog refresh)
        self.lock = threading.RLock()
        self.jobs: dict[str, dict] = {}
        self.procs: dict[str, subprocess.Popen] = {}
        self.lines: dict[str, deque] = {}
        self.paused = False
        self.started = False
        self.stopping = False
        self._n = 0
        self._load()

    # ---------------------------------------------------------------- disk
    @property
    def file(self) -> Path:
        return self.runs_dir / "_jobs.json"

    @property
    def running_dir(self) -> Path:
        return self.runs_dir / "_running"

    def _load(self):
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        for j in data.get("jobs", []):
            self.jobs[j["id"]] = j
            self.lines[j["id"]] = deque(j.get("lines") or [], maxlen=N_LINES)
        self._n = data.get("counter", len(self.jobs))
        self.paused = bool(data.get("paused", False))

    def _save(self):
        """Rewrite runs/_jobs.json (atomically: a temporary file then a replace)."""
        with self.lock:
            data = {"counter": self._n, "paused": self.paused,
                    "jobs": [{**j, "lines": list(self.lines.get(j["id"], []))} for j in self.jobs.values()]}
            self.runs_dir.mkdir(parents=True, exist_ok=True)
            tmp = self.file.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(data, indent=1), encoding="utf-8")
            os.replace(tmp, self.file)

    def start(self):
        """Server start: running jobs become interrupted and their _running folders are removed;
        a digesting job keeps its run (listed with "summary missing"); queued jobs wait."""
        with self.lock:
            changed = False
            for j in self.jobs.values():
                if j["state"] in ("running", "digesting"):
                    if j["state"] == "running":
                        self._rmtree(self.running_dir / j["id"])
                    j["state"], j["ended"] = "interrupted", now()
                    changed = True
            if any(j["state"] == "queued" for j in self.jobs.values()):
                self.paused, changed = True, True
            self.started = True
            if changed:
                self._save()

    # ---------------------------------------------------------------- public
    def taken(self) -> set[str]:
        """Run ids already used: run folders, trashed runs, and jobs that will still make one."""
        names = set()
        if self.runs_dir.is_dir():
            names |= {p.name for p in self.runs_dir.iterdir()}
            trash = self.runs_dir / "_trash"
            if trash.is_dir():
                names |= {p.name.split("__")[0] for p in trash.iterdir()}
        names |= {j["run_id"] for j in self.jobs.values() if j["state"] not in ("cancelled", "interrupted")}
        return names

    def preview(self, body: dict, cat: dict | None = None) -> dict:
        runs = launch.plan(body, self.settings, self.taken(), self.config_path)
        est = launch.estimate(len(runs), runs[0]["years"], runs[0]["n0"], self.settings, launch.rates(cat or {}))
        worlds = list(dict.fromkeys(r["world"] for r in runs))
        return {"runs": runs, "worlds": worlds, "estimate": est}

    def submit(self, body: dict) -> list[dict]:
        """Validate then queue the runs of a launch request (InvalidLaunch if anything is wrong)."""
        with self.lock:
            runs = launch.plan(body, self.settings, self.taken(), self.config_path)
            made = []
            for r in runs:
                self._n += 1
                jid = f"j{datetime.datetime.now():%Y%m%d%H%M%S}-{self._n:04d}"
                job = {"id": jid, "run_id": r["run_id"], "world": r["world"], "label": r["label"],
                       "seed": r["seed"], "years": r["years"], "n0": r["n0"], "set": r["set"],
                       "state": "queued", "progress": 0.0, "created": now(), "started": None,
                       "ended": None, "returncode": None, "error": None}
                self.jobs[jid] = job
                self.lines[jid] = deque(maxlen=N_LINES)
                made.append(job)
            self.paused = False
            self._save()
            self._pump()
            return [self._public(j) for j in made]

    def resume(self) -> list[dict]:
        """The owner's "resume queue": interrupted jobs are queued again and the queue runs."""
        with self.lock:
            for j in self.jobs.values():
                if j["state"] == "interrupted":
                    if (self.runs_dir / j["run_id"]).exists():
                        continue                     # an interrupted digest: the run is there already
                    j.update(state="queued", progress=0.0, started=None, ended=None, returncode=None, error=None)
                    self.lines[j["id"]].clear()
            self.paused = False
            self._save()
            self._pump()
            return self.snapshot()

    def cancel(self, job_id: str) -> dict:
        """Terminate a running job and remove its _running folder; a queued job just leaves."""
        with self.lock:
            j = self.jobs.get(job_id)
            if j is None:
                raise KeyError(job_id)
            if j["state"] not in ("queued", "running"):
                raise ValueError(f"The job is {j['state']}: only a queued or running job can be cancelled.")
            j["state"], j["ended"] = "cancelled", now()
            proc = self.procs.pop(job_id, None)
        if proc is not None:
            _kill(proc)
        self._rmtree(self.running_dir / job_id)
        with self.lock:
            self._save()
            self._pump()
        return self._public(j)

    def snapshot(self) -> list[dict]:
        """[{id, run_id, world, label, seed, state, progress, years, n0, lines, created}], oldest first."""
        with self.lock:
            return [self._public(j) for j in self.jobs.values()]

    def running_count(self) -> int:
        with self.lock:
            return sum(j["state"] in ("running", "digesting") for j in self.jobs.values())

    def wait(self, timeout: float | None = None) -> bool:
        """Block until no job is queued, running or digesting (tests and scripts). -> True if idle."""
        import time
        end = None if timeout is None else time.time() + timeout
        while True:
            with self.lock:
                busy = any(j["state"] in ("running", "digesting") or (j["state"] == "queued" and not self.paused)
                           for j in self.jobs.values())
            if not busy:
                return True
            if end is not None and time.time() > end:
                return False
            time.sleep(0.05)

    def shutdown(self):
        """Kill every subprocess this queue started (the server is stopping)."""
        with self.lock:
            self.stopping = True                # the reader threads leave the states as they are
            procs = list(self.procs.values())
            self.procs.clear()
        for p in procs:
            _kill(p)

    # ---------------------------------------------------------------- inside
    def _public(self, j: dict) -> dict:
        return {"id": j["id"], "run_id": j["run_id"], "world": j["world"], "label": j["label"],
                "seed": j["seed"], "state": j["state"], "progress": j["progress"], "years": j["years"],
                "n0": j["n0"], "set": j["set"], "lines": list(self.lines.get(j["id"], [])), "created": j["created"]}

    def _pump(self):
        """Start queued jobs while fewer than max_workers subprocesses run."""
        with self.lock:
            if self.paused or self.stopping:
                return
            busy = sum(j["state"] in ("running", "digesting") for j in self.jobs.values())
            for j in self.jobs.values():
                if busy >= self.settings["jobs"]["max_workers"]:
                    break
                if j["state"] == "queued":
                    self._launch(j)
                    busy += 1

    def _env(self) -> dict:
        env = dict(os.environ)
        paths = [str(ROOT / "src"), str(ROOT / "analysis")]
        if env.get("PYTHONPATH"):
            paths.append(env["PYTHONPATH"])
        env["PYTHONPATH"] = os.pathsep.join(paths)
        env["PYTHONUNBUFFERED"] = "1"
        return env

    def _popen(self, cmd) -> subprocess.Popen:
        flags = subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
        return subprocess.Popen(cmd, cwd=ROOT, env=self._env(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace",
                                bufsize=1, creationflags=flags)

    def _launch(self, j: dict):
        out = self.running_dir / j["id"]
        self._rmtree(out)
        self.running_dir.mkdir(parents=True, exist_ok=True)
        cmd = launch.command(j, out, self.python, self.config_path)
        j.update(state="running", started=now(), progress=0.0)
        try:
            proc = self._popen(cmd)
        except OSError as e:
            j.update(state="failed", ended=now(), error=str(e))
            self.lines[j["id"]].append(f"could not start: {e}")
            self._save()
            return
        self.procs[j["id"]] = proc
        self._save()
        threading.Thread(target=self._follow, args=(j["id"], proc), daemon=True).start()

    def _read(self, job_id: str, proc: subprocess.Popen, years: float | None):
        for line in proc.stdout:
            line = line.rstrip("\r\n")
            with self.lock:
                self.lines[job_id].append(line)
                m = PROGRESS.match(line)
                if m and years:
                    self.jobs[job_id]["progress"] = min(1.0, int(m[1]) / float(years))
        proc.wait()

    def _follow(self, job_id: str, proc: subprocess.Popen):
        """The reader thread of one job: progress, then the end (rename + digest, or failure)."""
        j = self.jobs[job_id]
        self._read(job_id, proc, j["years"])
        with self.lock:
            self.procs.pop(job_id, None)
            if j["state"] == "cancelled" or self.stopping:
                return
            j["returncode"] = proc.returncode
            src = self.running_dir / job_id
            target = self._target(j)
            if src.exists():
                os.replace(src, target)
            if proc.returncode != 0:
                self._mark_failed(j, target)
                self._save()
                self._changed()
                self._pump()
                return
            j.update(state="digesting", progress=1.0)
            self._save()
        self._changed()
        dproc = self._popen([self.python, "-c", DIGEST_CODE, str(target)])
        with self.lock:
            self.procs[job_id] = dproc
        self._read(job_id, dproc, None)
        with self.lock:
            self.procs.pop(job_id, None)
            if self.stopping:
                return
            if dproc.returncode == 0:
                j.update(state="done", ended=now())
            else:
                j.update(state="failed", ended=now(), error="the summary or the digest failed")
                self._write_failed(j, target)
            self._save()
            self._pump()
        self._changed()

    def _target(self, j: dict) -> Path:
        """runs/<run_id>, with the next free suffix if a folder of that name appeared meanwhile."""
        base, i = j["run_id"], 1
        while (self.runs_dir / j["run_id"]).exists():
            j["run_id"], i = f"{base}_{launch._suffix(i)}", i + 1
        return self.runs_dir / j["run_id"]

    def _mark_failed(self, j: dict, target: Path):
        last = self.lines[j["id"]][-1] if self.lines[j["id"]] else ""
        j.update(state="failed", ended=now(), error=last or f"exit code {j['returncode']}")
        target.mkdir(parents=True, exist_ok=True)
        if not (target / "meta.json").exists():
            from lifesim.sim import VERSION
            meta = {"seed": j["seed"], "years": j["years"], "n0": j["n0"], "version": VERSION,
                    "created": j["created"], "error": f"the run stopped with exit code {j['returncode']}"}
            (target / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        if not (target / "config.yaml").exists():
            import yaml
            from lifesim.config import load
            cfg = load(self.config_path)
            for k, v in j["set"].items():
                sec, key = k.split(".", 1)
                cfg[sec][key] = v
            cfg["sim"]["seed"] = j["seed"]
            (target / "config.yaml").write_text(yaml.safe_dump(cfg.to_dict(), sort_keys=False), encoding="utf-8")
        self._write_failed(j, target)

    def _write_failed(self, j: dict, target: Path):
        if target.is_dir():
            (target / "failed.json").write_text(json.dumps(
                {"job": j["id"], "returncode": j["returncode"], "error": j["error"],
                 "lines": list(self.lines[j["id"]])}, indent=1), encoding="utf-8")

    def _changed(self):
        if self.on_change is not None:
            try:
                self.on_change()
            except Exception:  # noqa: BLE001 — a refresh must never stop the queue
                pass

    @staticmethod
    def _rmtree(path: Path):
        """Remove a folder; a killed process may hold its files a moment longer on Windows."""
        import time
        for _ in range(50):
            if not path.exists():
                return
            shutil.rmtree(path, ignore_errors=True)
            time.sleep(0.1)


def _kill(proc: subprocess.Popen):
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=10)
