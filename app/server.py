"""The app's local server: standard library only, bound to 127.0.0.1 (docs/APP.md 3, 5).

Routes (milestone M0):
  GET  /api/catalog                 runs -> worlds -> experiments (app/catalog.py)
  POST /api/runs/<id>/summarise     writes summary.json, returns it
  POST /api/runs/<id>/digest        writes digest/, returns its meta
  GET  /api/chapters?run=<id>       the chapters (config/chapters.yaml), each with its sign's
                                    status line, and the default world and run (M2)
  GET  /api/scene/<chapter>?run=<id>&year=<y>   what the island shows (app/scenes.py, APP.md 8.6);
                                    The years also takes &lens=<money|...|genes>&gene=<I..G> (M7b);
                                    worlds = the sea of worlds with the queue's jobs (app/panels/worlds.py, M9)
  GET  /api/lens/<lens>?run=&gene=  The years through one lens: islets, crossings, homes and people
                                    placed on stable slots (app/panels/lenses.py, B10, M7b)
  GET  /api/lens/<lens>/story/<id>?run=&gene=   a followed person's life in the sample, in this lens
  GET  /api/series/<id>?run=&split=1   a series over the years, median and band (app/panels/years.py, M4)
                                    M10: split=none|rich_poor|fifths|age|sex (B4; 1 = rich_poor),
                                    seeds=1&compare=<world id> (B8, app/panels/seeds.py)
  GET  /api/dist/<column>?run=&group=all|sex_0|sex_1   B3: a column's distribution, year after year (M10)
  GET  /api/seeds?run=&compare=<world id>   B8: the seeds table of the run's world (and another's), Welch's d
  GET  /api/relation/columns?run=   P4: the columns the relation explorer can draw, by topic, and its choices
  GET  /api/relation?run=&x=&y=&group=&years=&year=&compare=   P4: y against x, binned, clustered se, slope
  GET  /api/landscape?run=&trait=&trait2=&half=   P2: the fitness landscape of a trait (or a map of two)
  GET  /api/gazette?run=[&issue=<k>]   B7 (M11): the Gazette's issue list, or issue k (app/panels/gazette.py)
  GET  /api/customs?run=            P7: the customs over generations, with their trend
  GET  /api/generations?run=&column=   P7: a column's lifetime adult mean by generation
  GET  /api/personality?run=&outcome=&x=&y=   P8: the seven traits by third and the map of two
  GET  /api/rules/<id>?run=<id>     a rule's schoolroom: equation, terms, sliders, doors, section (M3)
  GET  /api/rules/<id>/curve?run=&view=&<key>=<value>   its curve for slider values ("what if")
  GET  /api/rules/<id>/person?run=&year=&k=   a real person of the run put on the board
  GET  /api/rules/mobility/matrix?run=   the run's mobility matrix per era (digest/mobility.json, M6)
  GET  /api/rules/<id>/theory?run=  T7: the rule's prediction under the runs of the run's world (MODEL C6, M12)
  GET  /api/rules/<id>/ripple?run=&year=&<param>=  T5: one pass downstream for the typical person (MODEL C7, M12)
  GET  /api/testtube?run=&year=     T6: the family builder's defaults (the run's typical household, M12)
  POST /api/testtube?run=           T6: one household run alone by the real engine, day by day (MODEL C8)
  GET  /api/genes/fate/<gene>?run=&year=  P1: a gene's mean in its drift funnel, z, Price split (M5)
  GET  /api/genes/gradients?run=     P1: joint selection gradients, generation x gene
  GET  /api/winners?run=             P3: winners by criterion (MODEL.md C5.5)
  GET  /api/hypotheses?run=          P6: the hypothesis board, every prediction and its verdict (MODEL.md C5.6, M7)
  GET  /api/genes/breed?run=&mother=<id|random>&father=<id|random>&year=&n=&draw=   Z2: breeding bench
  GET  /api/runs/<id>/roots/<pid>   The people: the family roots laid out (app/panels/roots.py, Z1, M8)
  GET  /api/runs/<id>/thread/<pid>?gene=<k>   one gene's copy followed down to a founder, with its knots (Z6)
  GET  /api/runs/<id>/person/<pid>  Z4: a life (name, dates, traits, yearly path, needs, events, story) (M8)
  GET  /api/runs/<id>/household/<hh>   Z5: every year of a house: its money, its members, λ (app/panels/household.py)
  GET  /api/runs/<id>/family/<pid>?depth=&measure=   Z3: the family river of the founder's family
  GET  /api/runs/<id>/casting       Z7: the casting cards; /fates?a=&b= Z8 two fates; /search?q= Z9
  GET  /api/runs/<id>/newborns?year=&draw=   G2: eight babies of a year, nothing about their future (M13)
  POST /api/runs/<id>/newborns/reveal        G2: {year, draw, question, pick} -> who won, the race, the strategies
  GET  /api/bets?question=<id>      G1: a question of the Betting Book: its worlds' x, the outcomes, your bets (M13)
  POST /api/bets {question, outcome, guess, why}   POST /api/bets/reveal {id}   both answer like the GET
  GET  /api/twins?set=&seed=&founder=   G3: one founder's two lives in twin worlds, and what the twins say (M14)
  GET  /api/experiments?subject=    what can be asked about a subject, and what was (app/panels/experiment.py, APP.md 9.13, M20)
  GET  /api/experiments/<id>        its finished pairs; its answer once every pair is there
  POST /api/experiments/preview {knob, value, pairs}   POST /api/experiments {subject, knob, value, outcome, guess, pairs}
  POST /api/experiments/<id>/pairs {pairs}   POST /api/experiments/<id>/missing
  GET  /api/patterns?run=&subject=   the pattern search: few | measuring | ready, the guesses, the cards (app/panels/patterns.py, M21)
  GET  /api/patterns/board?run=&x=&y=&q=   one link's lines, a world each; q = among people alike in that fact
  GET  /api/atlas?experiment=&outcome=   B9: one number along an experiment's knob, or over its two (app/panels/atlas.py, M15, M16)
                                    a sealed world's numbers leave no route, its runs answer 423 (APP.md 9.6)
  GET  /api/screen                  T9: each knob at half and double, its effect on the headline numbers (app/panels/screen.py, M17)
  GET  /api/subjects                the nine subjects (app/subjects.py, M18); /<id>?run= what the app holds about one
  GET  /api/lessons/<id>?run=&year=   a subject's maths lesson (app/lessons/, MODEL.md C9, M18)
  GET  /api/lessons/<id>/try/<k>?run=&guess=&<slider>=   question k's board and answer, only for a guess
  GET  /api/lessons/<id>/check?run=   the lesson's result against the runs of the run's world
  GET  /api/params                  the launch form from config/default.yaml, defaults, estimate inputs, dirty (M9)
  GET  /api/jobs                    the queue: {jobs: Queue.snapshot(), paused, running, max_workers}
  POST /api/jobs                    queue a launch {label?, seeds | n_seeds, years, n0, set: {}, sweep: {}}
  POST /api/jobs/preview            the same body, nothing queued: runs, world labels, estimate
  POST /api/jobs/<id>/cancel        POST /api/jobs/resume
  POST /api/runs/<id>/delete        {"mode": "logs" | "all"}; POST /api/runs/delete {mode, runs: [] | group}
  GET  /api/trash                   POST /api/trash/<name>/restore   POST /api/trash/empty
  GET  /<path>                      static files from app/static ("/" -> index.html)

Every run id from the browser is checked against the catalog before any file access.
Errors are {"error": "plain sentence"} with a 4xx status. NaN is sent as null.
"""
from __future__ import annotations

import json
import mimetypes
import threading
import time
import traceback
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from . import ROOT, catalog, rules, scenes

STATIC = Path(__file__).resolve().parent / "static"
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".mjs": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".json": "application/json", ".svg": "image/svg+xml", ".woff2": "font/woff2", ".ttf": "font/ttf",
         ".png": "image/png", ".md": "text/plain; charset=utf-8"}
CATALOG_TTL = 2.0      # seconds a catalog is reused before looking at the run folders again


class ApiError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


class App:
    def __init__(self, runs_dir, static_dir=STATIC, settings: dict | None = None, version: str | None = None,
                 bets_file=None):
        from settings import app_settings
        self.runs_dir = Path(runs_dir)
        self.static_dir = Path(static_dir).resolve()
        self.settings = settings or app_settings()
        self.version = version
        self.chapters_file = scenes.CHAPTERS_FILE
        self._catalog, self._raw, self._looked, self._bets = None, None, 0.0, None
        self._scanner = catalog.Scanner()
        self._request = threading.local()                      # .began: when this thread's request arrived
        self._kept, self._kept_for, self._kept_lock = OrderedDict(), None, threading.Lock()     # scene answers (kept_scene)
        self.warm_up, self._warm = False, set()                # python -m app sets warm_up; the runs already warmed
        self._bets_lock = threading.Lock()
        from .panels import bets, experiment
        self.bets_file = Path(bets_file) if bets_file else bets.default_file(self.runs_dir)
        self._book_lock = threading.Lock()
        self.experiments_file = experiment.default_file(self.runs_dir)
        self._lock = threading.Lock()
        self._jobs = None
        from .panels.patterns import Lives
        self.lives = Lives(self.settings)

    # ---- the queue (M9, app/jobs.py): built on first use; python -m app calls jobs.start()
    @property
    def jobs(self):
        with self._lock:
            if self._jobs is None:
                from .jobs import Queue
                self._jobs = Queue(self.runs_dir, self.settings, on_change=self.forget_catalog)
            return self._jobs

    def forget_catalog(self):
        with self._lock:
            self._catalog = None

    # ---- catalog
    def catalog(self, fresh: bool = False) -> dict:
        """The runs as they are on disk now (fresh) or at most CATALOG_TTL ago. Looking costs one listing per run
        folder; the catalog is built again only when a run or the bets changed. One request looks once, and a request
        that waited while another one looked takes that answer: the look began after it arrived, so it is fresh enough."""
        asked = getattr(self._request, "began", None) or time.perf_counter()
        with self._lock:
            old = asked >= self._looked if fresh else time.perf_counter() - self._looked > CATALOG_TTL
            if self._catalog is None or old:
                from .panels import bets
                looked = time.perf_counter()
                changed = self._scanner.look(self.runs_dir) or self._raw is None \
                    or self._raw["version"] != (self.version or catalog.current_version())
                if changed:
                    self._raw = catalog.build(self.runs_dir, version=self.version, settings=self.settings, scanner=self._scanner)
                book = bets.read(self.bets_file)
                if changed or self._catalog is None or book != self._bets:
                    self._catalog = bets.seal(self._raw, book, self.settings)     # G1: sealed worlds
                    self._bets = book
                self._looked = looked
            return self._catalog

    def raw_catalog(self, fresh: bool = True) -> dict:
        """The catalog with the sealed worlds' numbers: for the Betting Book only (app/panels/bets.py)."""
        self.catalog(fresh)
        return self._raw

    SEALED = "This world is sealed: it holds the answer to a bet. Reveal it in The next bet."

    def open_run(self, run: dict) -> None:
        if run.get("sealed"):
            raise ApiError(423, self.SEALED)

    def open_world(self, cat: dict, world_id: str | None) -> None:
        if world_id and (cat["worlds"].get(world_id) or {}).get("sealed"):
            raise ApiError(423, self.SEALED)

    def run_dir(self, run_id: str) -> Path:
        """The folder of a run listed in the catalog; never a path built from a raw string."""
        runs = self.catalog(fresh=True)["runs"]
        if run_id not in runs:
            raise ApiError(404, f"There is no run called '{run_id}'.")
        self.open_run(runs[run_id])
        return self.runs_dir / runs[run_id]["id"]

    # ---- chapters and scenes
    def default_run(self, cat: dict) -> str | None:
        """The run a chapter shows when none is asked: the typical seed of the largest default
        world (most years × N₀, so a short test world never replaces the reference), else of any
        comparable world, else of a scratch world."""
        def size(wid):
            w = cat["worlds"].get(wid) or {}
            return -float(w.get("years") or 0) * float(w.get("n0") or 0)
        order = sorted(cat["baselines"], key=size) + [w for e in cat["experiments"] for w in e["worlds"]] + cat["other_worlds"] + cat["scratch"]
        for wid in order:
            w = cat["worlds"].get(wid)
            if w and w.get("typical"):
                return w["typical"]
        return next((rid for rid, r in cat["runs"].items() if not r.get("sealed")), None)

    def current(self, run_id: str | None):
        """-> (run entry, world entry, run folder) for the asked run or the default one."""
        cat = self.catalog(fresh=True)
        run_id = run_id or self.default_run(cat)
        if run_id is None:
            return None, None, None
        if run_id not in cat["runs"]:
            raise ApiError(404, f"There is no run called '{run_id}'.")
        run = cat["runs"][run_id]
        self.open_run(run)
        world = next((w for w in cat["worlds"].values() if run_id in w["runs"]), None)
        return run, world, self.runs_dir / run["id"]

    def chapters(self, run_id=None) -> dict:
        chapters = scenes.load_chapters(self.chapters_file)
        run, world, run_dir = self.current(run_id)
        cover = None
        if run_dir is not None and scenes.has_digest(run_dir):
            years = scenes.digest_years(run_dir)
            cover = scenes.cover_status(scenes.village(run_dir, int(years[-1]), self.settings))
        out = []
        for c in chapters:
            status = (cover or "no digest yet") if c["id"] == "cover" else (
                "ready" if c.get("built") else f"built in {c['milestone']}")
            if c["id"] == "findings" and c.get("built") and run_dir is not None and scenes.has_digest(run_dir):
                from .panels import findings
                status = findings.run_status(run_dir)
            if c["id"] == "bets" and c.get("built"):
                status = self.bets_scene(run, world)["status"]
            if c["id"] == "worlds" and c.get("built"):
                status = self.worlds_scene(run_id)["status"]
            out.append({k: c.get(k) for k in ("id", "sign", "title", "question", "todo", "bridge",
                                               "milestone", "built", "bench", "soon")} | {"status": status})
        return {"chapters": out, "look": self.settings["look"], "run": run["id"] if run else None, "world": world["id"] if world else None}

    def scene(self, chapter_id: str, run_id=None, year=None, lens=None, gene=None) -> dict:
        chapters = scenes.load_chapters(self.chapters_file)
        chapter = next((c for c in chapters if c["id"] == chapter_id), None)
        if chapter is None:
            raise ApiError(404, f"There is no chapter called '{chapter_id}'.")
        if chapter["id"] == "worlds" and chapter.get("built"):
            return self.worlds_scene(run_id)
        run, world, run_dir = self.current(run_id)
        if run is None:
            raise ApiError(409, "There is no run yet. Launch one from the command line: python -m lifesim.")
        has = scenes.has_digest(run_dir)
        if chapter["id"] == "bets" and chapter.get("built"):
            return self.bets_scene(run, world, scenes.pick_year(scenes.digest_years(run_dir), year) if has else None)
        if chapter["id"] == "years":
            if not has:
                raise ApiError(409, f"The run '{run['id']}' has no digest yet: compute it from the world chip.")
            try:
                out = scenes.years_scene(run_dir, run, world, self.settings, year, lens, gene)
            except LookupError as e:
                raise ApiError(409, str(e)) from None
            return self.with_worlds(out, run)
        if chapter["id"] == "findings" and chapter.get("built"):
            from .panels import findings
            if not has:
                raise ApiError(409, f"The run '{run['id']}' has no digest yet: compute it from the world chip.")
            try:
                return self.with_worlds(findings.scene(run_dir, run, world, self.settings, year), run)
            except LookupError as e:
                raise ApiError(409, str(e)) from None
        if chapter["id"] == "people":
            from .panels import people
            if not has:
                raise ApiError(409, f"The run '{run['id']}' has no digest yet: compute it from the world chip.")
            try:
                return self.with_worlds(people.scene(run_dir, run, world, self.settings, year), run)
            except LookupError as e:
                raise ApiError(409, str(e)) from None
        if chapter["id"] == "workbench":
            y = scenes.pick_year(scenes.digest_years(run_dir), year) if has else None
            return scenes.workbench(run, world, y)
        if chapter["id"] == "rules":
            y = scenes.pick_year(scenes.digest_years(run_dir), year) if has else None
            from .panels import screen as SC
            return rules.meadow(run, world, y, run_dir, SC.rack(self.catalog(), self.settings))
        if chapter["id"] == "cover":
            if not has:
                raise ApiError(409, f"The run '{run['id']}' has no digest yet: compute it from the world chip.")
            return scenes.cover(run_dir, run, world, self.settings, year)
        y = scenes.pick_year(scenes.digest_years(run_dir), year) if has else None
        return scenes.building(chapter, chapters, run, world, y)

    KEPT = ("cover", "years", "people", "findings")          # the scenes that only read the run and the catalog
    KEEP = 16                                                # answers kept, about 2 MB each

    def kept_scene(self, chapter_id: str, query: dict):
        """A scene's answer, kept in memory while no run changed: going back to a chapter costs one look at the folders."""
        cat, key, kept = self.catalog(fresh=True), (chapter_id, tuple(sorted(query.items()))), chapter_id in self.KEPT
        with self._kept_lock:
            if self._kept_for is not cat:
                self._kept.clear()
                self._kept_for = cat
            if kept and key in self._kept:
                self._kept.move_to_end(key)
                return self._kept[key]
        scene = self.scene(chapter_id, query.get("run"), query.get("year"), query.get("lens"), query.get("gene"))
        answer = self.json(scene)
        with self._kept_lock:
            if kept and self._kept_for is cat:
                self._kept[key] = answer
                while len(self._kept) > self.KEEP:
                    self._kept.popitem(last=False)
        self.warm(scene.get("context"))
        return answer

    def warm(self, context: dict | None) -> None:
        """Prepare the big chapters of a run in the background once it is first shown, so the first click on them is quick."""
        run = (context or {}).get("run")
        if not self.warm_up or not run or run in self._warm:
            return
        self._warm.add(run)
        year = context.get("year")
        query = {"run": run} | ({} if year is None else {"year": str(year)})

        def work():
            for chapter_id in self.KEPT:
                try:
                    self.kept_scene(chapter_id, query)
                except Exception:  # noqa: BLE001 — the click itself will say what is wrong
                    pass
        threading.Thread(target=work, daemon=True).start()

    def with_worlds(self, scene: dict, run: dict) -> dict:
        """What the year bar can add to its hill (B8): the seeds of the run's world, the worlds to compare with."""
        from .panels import seeds as SD
        cat = self.catalog()
        w = SD.world_of(cat, run["id"])
        scene["seeds"] = SD.seed_runs(cat, w, self.runs_dir) if w else []
        scene["compare"] = [c for c in SD.compare_list(cat, w, self.runs_dir) if not cat["worlds"][c["id"]].get("sealed")]
        return scene

    def bets_scene(self, run=None, world=None, year=None) -> dict:
        from .panels import bets, twins
        return bets.scene(self.raw_catalog(fresh=False), bets.read(self.bets_file), self.settings, run, world, year,
                          twins.mirror(self.catalog()))

    def twins(self, query: dict) -> dict:
        """G3 (M14, APP.md 9.8): a founder's life in two worlds that share their dice, and what the twins say."""
        from .panels import twins as TW
        try:
            return TW.room(self.catalog(), self.runs_dir, query.get("set"), query.get("seed"), query.get("founder"))
        except KeyError:
            raise ApiError(404, "There is no such twin world, seed or founder.") from None
        except ValueError:
            raise ApiError(400, "A seed and a founder are whole numbers.") from None
        except LookupError as e:
            raise ApiError(409, str(e)) from None

    def experiments(self, method: str, parts: list[str], query: dict, body: bytes | None) -> dict:
        """The experiment room (M20, APP.md 9.13)."""
        from .panels import experiment as X
        try:
            data = json.loads(body.decode("utf-8")) if body else {}
            if not isinstance(data, dict):
                raise ValueError("The request body is a JSON object.")
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ApiError(400, "The request body is not JSON.") from None
        with self._book_lock:
            cat, book = self.catalog(fresh=True), X.read(self.experiments_file)
            try:
                if method == "GET" and not parts:
                    return X.ask(query.get("subject") or "", cat, self.job_list(), book, self.settings)
                if method == "POST" and parts == ["preview"]:
                    return X.cost(cat, self.job_list(), X.draft(data, self.settings), self.settings)
                if method == "POST" and not parts:
                    x = X.create(data, book, cat, self.settings)
                    book.append(x)
                else:
                    x = X.find(book, parts[0])
                if method == "POST" and parts[1:] == ["pairs"]:
                    if X.latest(x) is None:
                        raise X.Waiting("Read the answer of the pairs already asked first.")
                    x["pairs"] = X.pairs_of(data.get("pairs"), self.settings, x["pairs"])
                if method == "POST":
                    if x["version"] != cat["version"]:
                        raise X.Waiting(f"This experiment is about model {x['version']}; the model is now {cat['version']}.")
                    X.write(self.experiments_file, book)                 # written down before its first world starts
                    for request in X.bodies(cat, self.job_list(), x):
                        self.jobs.submit(request)
                    if self.jobs.paused and X.progress(cat, self.job_list(), x)["busy"]:
                        self.jobs.resume()                               # its worlds wait in a queue stopped by a restart
                if X.latest(x) is None:
                    r = X.look(cat, x, self.settings)
                    if r:
                        x["looks"].append(r)
                        X.write(self.experiments_file, book)
                out = X.room(x, cat, self.job_list(), self.settings)
                out["progress"]["stopped"] = bool(out["progress"]["busy"] and self.jobs.paused)
                return out
            except X.Waiting as e:
                raise ApiError(409, str(e)) from None
            except StopIteration:
                raise ApiError(404, "There is no such subject, number or experiment.") from None
            except KeyError as e:
                raise ApiError(400, f"The question is not complete: {e.args[0]} is missing.") from None
            except ValueError as e:
                raise ApiError(400, str(e)) from None

    def atlas(self, query: dict) -> dict:
        """B9 (M15, M16, APP.md 9.5): one number of summary.json along one knob, or over two."""
        from .panels import atlas as AT
        try:
            return AT.room(self.catalog(), self.settings, query.get("experiment"), query.get("outcome"))
        except KeyError:
            raise ApiError(404, "The atlas has no such experiment or number.") from None
        except LookupError as e:
            raise ApiError(409, str(e)) from None

    def patterns(self, parts: list[str], query: dict) -> dict:
        """The pattern search (M21, APP.md 9.14)."""
        from .panels import patterns as PT
        subject = self.subject(query["subject"]) if query.get("subject") else None
        run, _, _ = self.current(query.get("run"))
        if run is None:
            raise ApiError(404, "There is no world yet: build one in A new world.")
        try:
            if parts:
                return PT.board(self.catalog(), run, self.runs_dir, self.lives, query.get("x"), query.get("y"), query.get("q") or None)
            return PT.room(self.catalog(), run, self.runs_dir, self.lives, subject)
        except KeyError:
            raise ApiError(404, "The search has no such fact.") from None
        except LookupError as e:
            raise ApiError(409, str(e)) from None

    def screen(self) -> dict:
        """T9 (M17, APP.md 9.11): which knobs matter."""
        from .panels import screen as SC
        try:
            return SC.room(self.catalog(), self.settings)
        except LookupError as e:
            raise ApiError(409, str(e)) from None

    def bets(self, method: str, parts: list[str], query: dict, body: bytes | None) -> dict:
        """G1 (M13, APP.md 9.6): a question of the Betting Book; placing a bet; revealing one."""
        from .panels import bets as BT
        with self._bets_lock:
            cat, book = self.raw_catalog(), BT.read(self.bets_file)
            qid = query.get("question")
            try:
                if method == "POST":
                    data = json.loads(body.decode("utf-8")) if body else {}
                    if parts == []:
                        book = BT.place(cat, book, self.settings, data)
                        qid = data["question"]
                    else:
                        book = BT.reveal(cat, book, self.settings, data["id"])
                        qid = next(b["question"] for b in book if b["id"] == data["id"])
                    BT.write(self.bets_file, book)
                    self.forget_catalog()
                return BT.question(cat, book, self.settings, qid)
            except BT.Waiting as e:
                raise ApiError(409, str(e)) from None
            except KeyError as e:
                if method == "GET" or e.args[:1] == (qid,):
                    raise ApiError(404, "The Betting Book has no such question.") from None
                raise ApiError(400, "That bet is not one of the book's.") from None
            except (ValueError, TypeError):
                raise ApiError(400, "That bet is not complete: one number per world, inside the board.") from None

    def job_list(self) -> list[dict]:
        """The queue's jobs (app/jobs.py, M9) if this app has a queue, else none."""
        q = getattr(self, "jobs", None)
        return list(q.snapshot()) if q is not None and hasattr(q, "snapshot") else []

    def worlds_scene(self, run_id=None) -> dict:
        """A new world (M9): the sea of worlds; it needs no run (the current world may not exist yet)."""
        from .panels import worlds
        cat = self.catalog(fresh=True)
        try:
            run, world, _ = self.current(run_id)
        except ApiError:                                       # a run kept by the browser was deleted
            run, world, _ = self.current(None)
        return worlds.scene(cat, self.job_list(), run, world, self.settings, self.runs_dir)

    def rule(self, notion_id: str, part: str | None, query: dict) -> dict:
        from . import notions
        if notion_id not in notions.BY_ID:
            raise ApiError(404, f"There is no rule called '{notion_id}'.")
        run, _, run_dir = self.current(query.get("run"))
        if part is None:
            return rules.rule(notion_id, run_dir)
        try:
            if part == "curve":
                return rules.rule_curve(notion_id, query, run_dir)
            if part == "person":
                if run_dir is None:
                    raise ApiError(409, "There is no run yet to take a person from.")
                k = int(query.get("k") or 0)
                return rules.rule_person(notion_id, run_dir, query.get("year"), k)
            if part == "matrix" and notions.BY_ID[notion_id].board == "matrix":
                return rules.rule_matrix(run_dir)
            if part == "theory":
                return rules.rule_theory(notion_id, self.world_runs(run), run_dir, self.settings)
            if part == "ripple":
                from . import ripple
                return ripple.rule_ripple(notion_id, query, run_dir, self.settings, rules.base_config(run_dir))
        except (KeyError, LookupError) as e:
            raise ApiError(409, str(e).strip("'\"")) from None
        except ValueError:
            raise ApiError(400, "A slider value is not a number.") from None
        raise ApiError(404, "Unknown address.")

    def subjects(self, parts: list[str], query: dict) -> dict:
        """M18 (APP.md 9.12): the nine subjects, or what the app holds about one."""
        from . import subjects as SB
        if not parts:
            return SB.listing()
        self.subject(parts[0])
        return SB.subject(parts[0], self.current(query.get("run"))[2])

    def subject(self, subject_id: str) -> dict:
        from . import subjects as SB
        try:
            return SB.find(subject_id)
        except StopIteration:
            raise ApiError(404, f"There is no subject called '{subject_id}'.") from None

    def lesson(self, parts: list[str], query: dict) -> dict:
        """M18 (APP.md 9.12): a lesson, the answer to one of its questions, or its check in the world."""
        from . import lessons as LS
        s = self.subject(parts[0])
        if s["id"] not in LS.LESSONS:
            raise ApiError(404, f"The lesson about {s['title'].lower()} is not written yet.")
        run, _, run_dir = self.current(query.get("run"))
        if run is None or not scenes.has_digest(run_dir):
            raise ApiError(409, "This run has no digest yet: compute it from the world chip.")
        try:
            if len(parts) == 1:
                return LS.lesson(s, run_dir, self.settings, query.get("year"))
            if parts[1:] == ["check"]:
                return LS.check(s, self.world_runs(run), run_dir, self.settings, self.burn(run))
            if len(parts) == 3 and parts[1] == "try" and parts[2] in map(str, range(len(LS.LESSONS[s["id"]].tries))):
                return LS.answer(s, int(parts[2]), run_dir, self.settings, query)
        except LookupError as e:
            raise ApiError(409, str(e)) from None
        except ValueError:
            raise ApiError(400, "Make a guess first: a number on the slider.") from None
        raise ApiError(404, "Unknown address.")

    def world_runs(self, run: dict | None) -> list:
        """[(seed, folder)] of the digested runs of the run's world (T7), the run itself first."""
        if run is None:
            return []
        from .panels import seeds as SD
        cat = self.catalog()
        w = SD.world_of(cat, run["id"])
        rows = SD.seed_runs(cat, w, self.runs_dir) if w else [{"run": run["id"], "seed": run.get("seed")}]
        rows = sorted(rows, key=lambda r: (r["run"] != run["id"], r["seed"] if r["seed"] is not None else 0))
        return [(r["seed"], self.runs_dir / cat["runs"][r["run"]]["id"]) for r in rows]

    def series(self, sid: str, query: dict) -> dict:
        from .panels import years
        run, _, run_dir = self.current(query.get("run"))
        if run is None or not scenes.has_digest(run_dir):
            raise ApiError(409, "This run has no digest yet: compute it from the world chip.")
        compare = query.get("compare") or None
        self.open_world(self.catalog(), compare)
        try:
            out = years.series(run_dir, sid, years.split_name(query.get("split")), self.settings["digest"]["age_groups"])
        except KeyError:
            raise ApiError(404, f"There is no series called '{sid}'.") from None
        except LookupError as e:
            raise ApiError(409, str(e)) from None
        if query.get("seeds") in ("1", "true") or compare:
            from .panels import seeds as SD
            try:
                return SD.follow(out, self.catalog(), run["id"], self.runs_dir, self.settings,
                                 query.get("seeds") in ("1", "true"), compare)
            except KeyError:
                raise ApiError(404, f"There is no world called '{compare}'.") from None
        return out

    def seeds_table(self, query: dict) -> dict:
        """B8 (M10): the seeds table of the run's world, compared with another world."""
        from .panels import seeds as SD
        run, _, _ = self.current(query.get("run"))
        if run is None:
            raise ApiError(409, "There is no run yet.")
        self.open_world(self.catalog(), query.get("compare"))
        try:
            return SD.table(self.catalog(), run["id"], self.settings, query.get("compare") or None)
        except KeyError:
            raise ApiError(404, f"There is no world called '{query.get('compare')}'.") from None

    def burn(self, run: dict) -> float:
        from summary import burn_years
        return burn_years(float(run.get("years") or 0), self.settings["summary"])

    def relation(self, parts: list[str], query: dict) -> dict:
        """P4 (M10): the relation explorer's columns, or one relation (app/panels/relations.py)."""
        from .panels import relations as RL
        run, _, run_dir = self.current(query.get("run"))
        if run is None or not scenes.has_digest(run_dir):
            raise ApiError(409, "This run has no digest yet: compute it from the world chip.")
        if parts == ["columns"]:
            return RL.columns(run_dir)
        other_dir = other_burn = None
        if query.get("compare"):
            cat = self.catalog()
            self.open_world(cat, query["compare"])
            w = cat["worlds"].get(query["compare"])
            if w is None or not w.get("typical"):
                raise ApiError(404, f"There is no world called '{query['compare']}'.")
            o = cat["runs"][w["typical"]]
            other_dir, other_burn = self.runs_dir / o["id"], self.burn(o)
        try:
            return RL.relation(run_dir, query.get("x") or "", query.get("y") or "", query.get("group") or "everyone",
                               query.get("years") or "burn", self.settings, self.burn(run), query.get("year"),
                               other_dir, other_burn)
        except KeyError as e:
            raise ApiError(404, f"There is no column called '{str(e).strip(chr(39))}'.") from None
        except ValueError:
            raise ApiError(400, "The group or the years are not one of the explorer's choices.") from None
        except FileNotFoundError:
            raise ApiError(409, "This run's yearly logs were deleted: the relation explorer needs them.") from None
        except LookupError as e:
            raise ApiError(409, str(e)) from None

    ROOMS = ("landscape", "customs", "generations", "personality")

    def room(self, what: str, query: dict) -> dict:
        """The findings' rooms of M10: P2 landscape, P7 customs and generations, P8 personality."""
        from .panels import findings
        run, _, run_dir = self.current(query.get("run"))
        if run is None or not scenes.has_digest(run_dir):
            raise ApiError(409, "This run has no digest yet: compute it from the world chip.")
        try:
            if what == "landscape":
                return findings.landscape(run_dir, self.settings, query.get("trait") or "theta",
                                          query.get("trait2") or None, query.get("half") or "all")
            if what == "customs":
                return findings.customs_room(run_dir, self.settings)
            if what == "generations":
                return findings.by_generation(run_dir, self.settings, query.get("column") or "H_mean")
            return findings.personality(run_dir, self.settings, query.get("outcome") or "wealth",
                                        query.get("x") or None, query.get("y") or None)
        except KeyError as e:
            raise ApiError(404, f"There is no gene or column called '{str(e).strip(chr(39))}'.") from None
        except ValueError:
            raise ApiError(400, "The half, or the outcome, is not one of the room's choices.") from None
        except FileNotFoundError:
            raise ApiError(409, "This run's yearly logs were deleted: this board needs them.") from None
        except LookupError as e:
            raise ApiError(409, str(e)) from None

    def gazette(self, query: dict) -> dict:
        """B7 (M11): the Gazette's issue list, or one issue (app/panels/gazette.py)."""
        from .panels import gazette as GP
        run, _, run_dir = self.current(query.get("run"))
        if run is None:
            raise ApiError(409, "There is no run yet.")
        if not (run_dir / "yearly.parquet").exists():
            raise ApiError(409, "This run's yearly logs were deleted: the Gazette needs them.")
        k = query.get("issue")
        if k in (None, ""):
            return {"run": run["id"]} | GP.listing(run_dir, self.settings)
        try:
            k = int(k)
        except ValueError:
            raise ApiError(400, "An issue is a whole number (0 is the first).") from None
        try:
            return {"run": run["id"]} | GP.issue(run_dir, self.settings, k)
        except KeyError:
            raise ApiError(404, f"This run's Gazette has no issue {k}.") from None

    def dist(self, column: str, query: dict) -> dict:
        """B3 (M10): a logged column's distribution, every year (app/panels/years.py)."""
        from .panels import years
        run, _, run_dir = self.current(query.get("run"))
        if run is None or not scenes.has_digest(run_dir):
            raise ApiError(409, "This run has no digest yet: compute it from the world chip.")
        try:
            return years.dist(run_dir, column, query.get("group") or "all")
        except KeyError:
            raise ApiError(404, f"There is no logged column called '{column}'.") from None
        except ValueError:
            raise ApiError(400, "The group is all, sex_0 (women) or sex_1 (men).") from None
        except LookupError as e:
            raise ApiError(409, str(e)) from None

    def lens(self, parts: list[str], query: dict) -> dict:
        """The years through a lens (M7b): parts = [lens] or [lens, 'story', id]."""
        from .panels import lenses as LN
        run, _, run_dir = self.current(query.get("run"))
        if run is None or not scenes.has_digest(run_dir):
            raise ApiError(409, "This run has no digest yet: compute it from the world chip.")
        lens, gene = parts[0], query.get("gene") or "D"
        if lens not in dict(LN.CHIPS) or gene not in LN.TRAITS:
            raise ApiError(404, f"There is no lens called '{lens}'" + (f" with the gene '{gene}'." if lens == "genes" else "."))
        try:
            if len(parts) == 1:
                years = [int(y) for y in scenes.digest_years(run_dir)]
                return LN.block(run_dir, self.settings, lens, gene, years)
            if len(parts) == 3 and parts[1] == "story":
                return LN.story(run_dir, self.settings, int(parts[2]), lens, gene)
        except ValueError:
            raise ApiError(400, "A person's id is a whole number.") from None
        except KeyError:
            raise ApiError(404, f"Person {parts[-1]} is not in the followed households.") from None
        except LookupError as e:
            raise ApiError(409, str(e)) from None
        raise ApiError(404, "Unknown address.")

    def genes(self, parts: list[str], query: dict) -> dict:
        """The findings' panels (M5, M7): fate/<gene>, gradients, breed; ['winners'] (P3); ['hypotheses'] (P6)."""
        from .panels import findings
        run, _, run_dir = self.current(query.get("run"))
        if run is None or not scenes.has_digest(run_dir):
            raise ApiError(409, "This run has no digest yet: compute it from the world chip.")
        try:
            findings.need_v4(run_dir, run["id"])
            if parts == ["winners"]:
                return findings.winners(run_dir, self.settings)
            if parts == ["hypotheses"]:
                return findings.hypothesis_board(run_dir, self.settings)
            if parts[:2] == ["genes", "fate"] and len(parts) == 3:
                return findings.fate(run_dir, parts[2], self.settings, query.get("year"))
            if parts == ["genes", "gradients"]:
                return findings.gradients(run_dir)
            if parts == ["genes", "breed"]:
                return findings.breed(run_dir, self.settings, query.get("mother") or "random", query.get("father") or "random",
                                      query.get("year"), query.get("n"), int(query.get("draw") or 0))
        except KeyError:
            raise ApiError(404, f"There is no gene called '{parts[-1]}'.") from None
        except ValueError:
            raise ApiError(400, "A parent's id, the year or the number of children is not a whole number in range.") from None
        except LookupError as e:
            raise ApiError(409, str(e)) from None
        raise ApiError(404, "Unknown address.")

    def roots_route(self, run_id: str, part: str, pid: str, query: dict) -> dict:
        """The people (M8): roots/<pid> and thread/<pid>?gene=<k>."""
        from .panels import roots as RT
        run_dir = self.run_dir(run_id)
        try:
            if part == "roots":
                return RT.roots(run_dir, self.settings, pid)
            if part == "thread":
                return RT.thread(run_dir, self.settings, pid, query.get("gene"))
        except ValueError:
            raise ApiError(400, "A person's id is a whole number.") from None
        except KeyError as e:
            what = e.args[0] if e.args else pid
            if part == "thread" and str(what) == str(query.get("gene")):
                raise ApiError(404, f"There is no gene called '{what}'.") from None
            raise ApiError(404, f"There is no person {pid} in the run '{run_id}'.") from None
        except LookupError as e:
            raise ApiError(400, str(e)) from None
        raise ApiError(404, "Unknown address.")

    PEOPLE = ("person", "household", "family", "casting", "fates", "search")

    def people(self, run_id: str, parts: list[str], query: dict) -> dict:
        """The people (M8, APP.md 9.3): person/<pid>, family/<pid>, casting, fates?a=&b=, search?q=."""
        from .panels import people as PP
        run_dir = self.run_dir(run_id)
        what = parts[0]
        if what == "household":
            from .panels import household as HO
            try:
                if len(parts) == 2:
                    return HO.household(run_dir, self.settings, int(parts[1]))
            except ValueError:
                raise ApiError(400, "A household's id is a whole number.") from None
            except KeyError:
                raise ApiError(404, f"Household {parts[1]} never appears in this run's yearly snapshots.") from None
            except LookupError as e:
                raise ApiError(409, str(e)) from None
            except FileNotFoundError:
                raise ApiError(409, "This run's yearly logs were deleted: The people needs them.") from None
            raise ApiError(404, "Unknown address.")
        try:
            if what in ("person", "family") and len(parts) == 2:
                pid = int(parts[1])
                if what == "person":
                    return PP.person(run_dir, self.settings, pid)
                return PP.family(run_dir, self.settings, pid, int(query.get("depth") or 3),
                                 "wealth" if query.get("measure") == "wealth" else "money")
            if len(parts) == 1 and what == "casting":
                return PP.casting(run_dir, self.settings)
            if len(parts) == 1 and what == "fates":
                return PP.fates(run_dir, self.settings, query.get("a"), query.get("b"))
            if len(parts) == 1 and what == "search":
                return PP.search(run_dir, self.settings, query.get("q", ""))
        except ValueError:
            raise ApiError(400, "A person's id is a whole number.") from None
        except KeyError as e:
            raise ApiError(404, f"Person {str(e).strip(chr(39))} never appears in this run's yearly snapshots.") from None
        except LookupError as e:
            raise ApiError(409, str(e)) from None
        except FileNotFoundError:
            raise ApiError(409, "This run's yearly logs were deleted: The people needs them.") from None
        raise ApiError(404, "Unknown address.")

    def newborns(self, run_id: str, query: dict, body: bytes | None = None, reveal: bool = False) -> dict:
        """G2 (M13): eight newborns of a year (GET), or what became of them once one is adopted (POST)."""
        from .panels import newborns as NP
        run_dir = self.run_dir(run_id)
        if not (run_dir / "yearly.parquet").exists():
            raise ApiError(409, "This run's yearly logs were deleted: the nursery needs them.")
        try:
            if not reveal:
                return NP.deal(run_dir, self.settings, run_id, query.get("year"), query.get("draw"))
            return NP.reveal(run_dir, self.settings, json.loads(body.decode("utf-8")) if body else {})
        except (KeyError, ValueError, TypeError):
            raise ApiError(400, "That adoption is not one of this run's: the year, the draw, the question or the baby is wrong.") from None
        except LookupError as e:
            raise ApiError(409, str(e)) from None

    # ---- A new world (M9): the launch form, the queue, deleting and the trash (APP.md 6, 7)
    LAUNCH = ("params", "jobs", "trash")

    def launch_api(self, method: str, parts: list[str], body: dict):
        """-> a JSON-ready answer, or None when the address is not one of these routes."""
        from . import launch, trash
        if method == "GET" and parts == ["params"]:
            return launch.params(self.settings, self.catalog())
        if parts[:1] == ["jobs"]:
            q = self.jobs
            if method == "GET" and parts == ["jobs"]:
                return {"jobs": q.snapshot(), "paused": q.paused, "running": q.running_count(),
                        "max_workers": self.settings["jobs"]["max_workers"]}
            try:
                if method == "POST" and parts == ["jobs"]:
                    return {"queued": q.submit(body)}
                if method == "POST" and parts == ["jobs", "preview"]:
                    return q.preview(body, self.catalog())
            except launch.InvalidLaunch as e:
                raise ApiError(400, str(e)) from None
            if method == "POST" and parts == ["jobs", "resume"]:
                return {"jobs": q.resume(), "paused": q.paused}
            if method == "POST" and len(parts) == 3 and parts[2] == "cancel":
                try:
                    return q.cancel(parts[1])
                except KeyError:
                    raise ApiError(404, f"There is no job called '{parts[1]}'.") from None
                except ValueError as e:
                    raise ApiError(409, str(e)) from None
            return None
        if parts[:1] == ["trash"]:
            try:
                if method == "GET" and parts == ["trash"]:
                    return trash.listing(self.runs_dir)
                if method == "POST" and parts == ["trash", "empty"]:
                    return trash.empty(self.runs_dir)
                if method == "POST" and len(parts) == 3 and parts[2] == "restore":
                    return trash.restore(self.runs_dir, parts[1])
            except KeyError:
                raise ApiError(404, f"There is nothing called '{parts[1]}' in the trash.") from None
            except FileExistsError as e:
                raise ApiError(409, str(e)) from None
            finally:
                self.forget_catalog()
            return None
        if method == "POST" and parts == ["runs", "delete"]:
            return self.delete_many(body)
        if method == "POST" and len(parts) == 3 and parts[0] == "runs" and parts[2] == "delete":
            return self.delete_runs([parts[1]], body.get("mode", "logs"))
        return None

    def delete_runs(self, run_ids: list[str], mode: str) -> dict:
        from . import trash
        if mode not in ("logs", "all"):
            raise ApiError(400, "The mode is 'logs' or 'all'.")
        cat = self.catalog(fresh=True)
        unknown = [r for r in run_ids if not isinstance(r, str) or r not in cat["runs"]]
        if unknown:
            raise ApiError(404, f"There is no run called '{unknown[0]}'.")
        building = {j["run_id"] for j in self.jobs.snapshot() if j["state"] == "digesting"}
        if building & set(run_ids):
            raise ApiError(409, f"The run '{sorted(building & set(run_ids))[0]}' is still being digested.")
        out, skipped = [], []
        try:
            for rid in run_ids:
                try:
                    out.append(trash.delete(self.runs_dir, cat["runs"][rid]["id"], mode, self.settings))
                except LookupError as e:
                    skipped.append({"run_id": rid, "reason": str(e)})
        finally:
            self.forget_catalog()
        return {"trashed": out, "skipped": skipped, "bytes": sum(t["bytes"] for t in out)}

    def delete_many(self, body: dict) -> dict:
        """Bulk delete: {"runs": [ids]} or {"group": "scratch" | "older"}, with a mode."""
        mode = body.get("mode", "logs")
        if "runs" in body:
            ids = body["runs"]
            if not isinstance(ids, list):
                raise ApiError(400, "'runs' is a list of run ids.")
        elif body.get("group") in ("scratch", "older"):
            cat = self.catalog(fresh=True)
            if body["group"] == "older":
                ids = list(cat["older"]["runs"])
            else:
                ids = [r for wid in cat["scratch"] for r in cat["worlds"][wid]["runs"]]
        else:
            raise ApiError(400, "Give 'runs' (a list of ids) or 'group' ('scratch' or 'older').")
        return self.delete_runs(ids, mode)

    # ---- routing
    def handle(self, method: str, path: str, body: bytes | None = None):
        """-> (status, content type, bytes). path may carry a query (?run=...); body = a POST's JSON."""
        self._request.began = time.perf_counter()
        try:
            return self.route(method, path, body)
        finally:
            self._request.began = None

    def route(self, method: str, path: str, body: bytes | None = None):
        url = urlsplit(path)
        parts = [unquote(p) for p in url.path.split("/") if p]
        query = {k: v[-1] for k, v in parse_qs(url.query).items()}
        if parts[:1] == ["api"]:
            return self.api(method, parts[1:], query, body)
        if method != "GET":
            raise ApiError(405, "Only GET is allowed here.")
        return self.static(parts)

    def testtube(self, method: str, query: dict, body: bytes | None) -> dict:
        """T6 (M12): the builder's defaults (GET) or one household run by the real engine (POST)."""
        from . import tube
        run, _, run_dir = self.current(query.get("run"))
        if run is None:
            raise ApiError(409, "There is no run yet to take a world from.")
        cfg = rules.base_config(run_dir)
        try:
            if method == "GET":
                return tube.defaults(run_dir, query.get("year"), cfg, self.settings)
            try:
                data = json.loads(body.decode("utf-8")) if body else {}
            except (UnicodeDecodeError, ValueError):
                raise ApiError(400, "The request body is not JSON.") from None
            if not isinstance(data, dict):
                raise ApiError(400, "The request body is a JSON object.")
            return tube.run(run_dir, data, cfg, self.settings)
        except LookupError as e:
            raise ApiError(409, str(e)) from None
        except ValueError as e:
            raise ApiError(400, str(e)) from None

    def api(self, method, parts, query=None, body: bytes | None = None):
        query = query or {}
        if (parts == ["bets"] and method in ("GET", "POST")) or (parts == ["bets", "reveal"] and method == "POST"):
            return self.json(self.bets(method, parts[1:], query, body))
        if method == "GET" and parts[:1] == ["subjects"] and len(parts) <= 2:
            return self.json(self.subjects(parts[1:], query))
        if method == "GET" and parts[:1] == ["lessons"] and 2 <= len(parts) <= 4:
            return self.json(self.lesson(parts[1:], query))
        if parts == ["twins"] and method == "GET":
            return self.json(self.twins(query))
        if parts[:1] == ["experiments"] and (method, len(parts), parts[2:]) in (
                ("GET", 1, []), ("GET", 2, []), ("POST", 1, []), ("POST", 2, []), ("POST", 3, ["pairs"]), ("POST", 3, ["missing"])):
            if method == "POST" and len(parts) == 2 and parts[1] != "preview":
                raise ApiError(404, "Unknown address.")
            return self.json(self.experiments(method, parts[1:], query, body))
        if parts in (["patterns"], ["patterns", "board"]) and method == "GET":
            return self.json(self.patterns(parts[1:], query))
        if parts == ["screen"] and method == "GET":
            return self.json(self.screen())
        if parts == ["atlas"] and method == "GET":
            return self.json(self.atlas(query))
        if parts == ["testtube"] and method in ("GET", "POST"):
            return self.json(self.testtube(method, query, body))
        if parts[:1] in (["params"], ["jobs"], ["trash"]) or (parts[:1] == ["runs"] and parts[-1:] == ["delete"]):
            try:
                data = json.loads(body.decode("utf-8")) if body else {}
            except (UnicodeDecodeError, ValueError):
                raise ApiError(400, "The request body is not JSON.") from None
            if not isinstance(data, dict):
                raise ApiError(400, "The request body is a JSON object.")
            if any(p in ("", ".", "..") or "/" in p or "\\" in p for p in parts):
                raise ApiError(404, "Unknown address.")
            out = self.launch_api(method, parts, data)
            if out is not None:
                return self.json(out)
            raise ApiError(404, "Unknown address.")
        if method == "GET" and parts == ["catalog"]:
            return self.json(self.catalog(fresh=True))
        if method == "GET" and parts == ["chapters"]:
            return self.json(self.chapters(query.get("run")))
        if method == "GET" and len(parts) == 2 and parts[0] == "scene":
            return self.kept_scene(parts[1], query)
        if method == "GET" and parts[:1] == ["lens"] and len(parts) in (2, 4):
            return self.json(self.lens(parts[1:], query))
        if method == "GET" and len(parts) == 2 and parts[0] == "series":
            return self.json(self.series(parts[1], query))
        if method == "GET" and len(parts) == 2 and parts[0] == "dist":
            return self.json(self.dist(parts[1], query))
        if method == "GET" and parts == ["seeds"]:
            return self.json(self.seeds_table(query))
        if method == "GET" and parts == ["gazette"]:
            return self.json(self.gazette(query))
        if method == "GET" and parts[:1] == ["relation"] and parts[1:] in ([], ["columns"]):
            return self.json(self.relation(parts[1:], query))
        if method == "GET" and len(parts) == 1 and parts[0] in self.ROOMS:
            return self.json(self.room(parts[0], query))
        if method == "GET" and (parts in (["winners"], ["hypotheses"]) or (parts[:1] == ["genes"] and 2 <= len(parts) <= 3)):
            return self.json(self.genes(parts, query))
        if method == "GET" and 2 <= len(parts) <= 3 and parts[0] == "rules":
            return self.json(self.rule(parts[1], parts[2] if len(parts) == 3 else None, query))
        if method == "GET" and len(parts) == 4 and parts[0] == "runs" and parts[2] in ("roots", "thread"):
            return self.json(self.roots_route(parts[1], parts[2], parts[3], query))
        if method == "GET" and 3 <= len(parts) <= 4 and parts[0] == "runs" and parts[2] in self.PEOPLE:
            return self.json(self.people(parts[1], parts[2:], query))
        if method == "GET" and len(parts) == 3 and parts[0] == "runs" and parts[2] == "newborns":
            return self.json(self.newborns(parts[1], query))
        if method == "POST" and len(parts) == 4 and parts[0] == "runs" and parts[2:] == ["newborns", "reveal"]:
            return self.json(self.newborns(parts[1], query, body, reveal=True))
        if method == "POST" and len(parts) == 3 and parts[0] == "runs":
            run_dir = self.run_dir(parts[1])
            if parts[2] == "summarise":
                import summary
                return self.json(summary.write(run_dir, self.settings))
            if parts[2] == "digest":
                import digest
                out = digest.write(run_dir, self.settings)
                return self.json(json.loads((out / "meta.json").read_text(encoding="utf-8")))
        raise ApiError(404, "Unknown address.")

    def static(self, parts):
        rel = "/".join(parts) or "index.html"
        target = (self.static_dir / rel).resolve()
        if not target.is_relative_to(self.static_dir):
            raise ApiError(404, "Not found.")
        if target.is_dir():
            target = target / "index.html"
        if not target.is_file():
            raise ApiError(404, "Not found.")
        ctype = TYPES.get(target.suffix.lower()) or mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        return 200, ctype, target.read_bytes()

    @staticmethod
    def json(obj, status=200):
        try:
            body = json.dumps(obj, allow_nan=False)          # most answers are plain already: no copy of the whole answer
        except (TypeError, ValueError):                      # a NaN or a NumPy number somewhere
            body = json.dumps(catalog.json_safe(obj), allow_nan=False)
        body = body.encode("utf-8")
        return status, "application/json", body


def make_handler(app: App):
    class Handler(BaseHTTPRequestHandler):
        server_version = "LifeSimApp"

        def _go(self, method):
            path = self.path
            try:
                if method == "POST":
                    n = int(self.headers.get("Content-Length") or 0)
                    data = self.rfile.read(n) if n else None
                    status, ctype, body = app.handle(method, path, data)
                else:
                    status, ctype, body = app.handle(method, path)
            except ApiError as e:
                status, ctype, body = App.json({"error": str(e)}, e.status)
            except Exception as e:  # noqa: BLE001 — report, keep serving
                traceback.print_exc()
                status, ctype, body = App.json({"error": f"The server failed: {e}"}, 500)
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            self._go("GET")

        def do_POST(self):
            self._go("POST")

        def log_message(self, fmt, *args):
            if not getattr(app, "quiet", False):
                super().log_message(fmt, *args)

    return Handler


class Server(ThreadingHTTPServer):
    # The shell asks for about 30 files at once. On a busy machine (runs being computed) the standard queue of 5
    # refused some of them, a module failed to load and the page stayed blank.
    request_queue_size = 128


def serve(app: App, port: int) -> ThreadingHTTPServer:
    """A server bound to 127.0.0.1 only (port 0 = any free port). Call serve_forever() on it."""
    return Server(("127.0.0.1", port), make_handler(app))
