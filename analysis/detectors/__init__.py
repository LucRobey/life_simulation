"""Detectors: each module reads the digest's tables and returns insight cards (docs/APP.md 8.5).

A detector module defines NAME, VERSION and detect(tables, settings) -> list of cards (format in
cards.py). run_all() runs every detector of DETECTORS, best card first; digest.write saves them to
digest/insights.json. A new detector = a new module listed here; the app needs no change.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import customs, gene_selection, hypotheses, winners
from .cards import clean

DETECTORS = (gene_selection, winners, hypotheses, customs)


def run_all(tables: dict, settings: dict) -> list[dict]:
    """Every detector's cards, best first."""
    cards = [c for d in DETECTORS for c in d.detect(tables, settings)]
    return sorted(cards, key=lambda c: -float(c["score"] or 0))


def write(path: Path, cards: list[dict]) -> None:
    doc = {"detectors": {d.NAME: d.VERSION for d in DETECTORS}, "cards": clean(cards)}
    Path(path).write_text(json.dumps(doc, indent=1, ensure_ascii=False, allow_nan=False), encoding="utf-8")


def read(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))
