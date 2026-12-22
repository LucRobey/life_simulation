"""The nine subjects (M18, docs/APP.md 9.12, D-022): a way across the chapters.

config/subjects.yaml names them and says which rules each holds; everything else is found here from
what already exists: the rules' registry, the series of The years, the run's findings, the lessons.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

from . import ROOT, lessons
from . import notions as N

SUBJECTS_FILE = ROOT / "config" / "subjects.yaml"


@lru_cache(maxsize=1)
def load() -> tuple[dict, ...]:
    return tuple(yaml.safe_load(SUBJECTS_FILE.read_text(encoding="utf-8"))["subjects"])


def find(subject_id: str) -> dict:
    return next(s for s in load() if s["id"] == subject_id)       # StopIteration: unknown (the server's 404)


def entry(s: dict) -> dict:
    return {k: s[k] for k in ("id", "title", "question", "topic", "rules")} | {"lesson": s["id"] in lessons.LESSONS}


def listing() -> dict:
    return {"subjects": [entry(s) for s in load()]}


def series_of(s: dict, meta_columns: list[str]) -> list[dict]:
    """The subject's series in this run: those named in the config, then its rules' logged columns."""
    from .panels import years
    have = set(years.series_ids(meta_columns))
    ids = list(s["series"]) + [f"col:{c}" for r in s["rules"] for c in N.columns(N.BY_ID[r])]
    out = []
    for sid in dict.fromkeys(ids):
        if sid in have:
            title, _, unit = years.title_of(sid)
            out.append({"id": sid, "title": title, "unit": unit})
    return out


def findings_of(s: dict, run_dir) -> list[dict]:
    """The run's findings that name one of the subject's rules, in the notice board's order."""
    import digest
    from .panels import findings
    return [{"id": c["id"], "title": c["title"], "verdict": c["verdict"], "word": findings.word_of(c)}
            for c in digest.read_insights(run_dir) if set(c.get("notions") or []) & set(s["rules"])]


def subject(subject_id: str, run_dir: Path | None = None) -> dict:
    """What the app holds about a subject, chapter by chapter."""
    from .panels import years
    from .scenes import has_digest
    s = find(subject_id)
    ready = run_dir is not None and has_digest(run_dir)
    try:
        found = findings_of(s, run_dir) if ready else []
    except (LookupError, FileNotFoundError):                       # a digest older than the findings
        found = []
    return entry(s) | {
        "rules": [{"id": r, "title": N.BY_ID[r].title, "line": N.BY_ID[r].line} for r in s["rules"]],
        "series": series_of(s, years.meta_columns(run_dir)) if ready else [],
        "findings": found}
