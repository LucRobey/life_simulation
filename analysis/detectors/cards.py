"""The insight card (docs/APP.md 8.5), shared by every detector.

  {id, detector, detector_version, title, text, why, score, notions, lens, shape, data, links, verdict}
- title: the claim in one sentence; text: its numbers and caveat; why: how it was selected;
- score in [0, 1] orders the feed; notions: registry ids (app/notions.py); lens: the panel id that
  shows it (P1, P3...); shape: the shapes.js function that draws it; data: what that shape needs;
  links: [{panel, args}] the views that open it; verdict: one of VERDICTS, or "custom" (KINDS).
"""
from __future__ import annotations

import math

CARD_KEYS = ("id", "detector", "detector_version", "title", "text", "why", "score", "notions", "lens",
             "shape", "data", "links", "verdict")
VERDICTS = ("supported", "refuted", "undecided", "not testable yet")   # undecided: |z| < z_flag (MODEL C5.6)
KINDS = VERDICTS + ("custom",)     # "custom": a custom that changed over generations (P7), verdict-free, never a flag


def card(detector: str, version: int, id_: str, **fields) -> dict:
    """A card with every key of CARD_KEYS, stamped with its detector's name and version."""
    c = {k: None for k in CARD_KEYS} | {"notions": [], "links": [], "data": {}}
    c.update(fields)
    c.update(id=f"{detector}:{id_}", detector=detector, detector_version=version)
    assert set(c) == set(CARD_KEYS) and c["verdict"] in KINDS, c
    return c


def clean(v):
    """numpy values -> plain Python, NaN and infinities -> None (JSON has no NaN)."""
    if isinstance(v, dict):
        return {str(k): clean(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [clean(x) for x in v]
    if hasattr(v, "tolist"):
        return clean(v.tolist())
    if isinstance(v, float) and not math.isfinite(v):
        return None
    return v


def signed(v: float, digits: int = 1) -> str:
    """+5.2 / −6.2 (a real minus sign)."""
    return f"{v:+.{digits}f}".replace("-", "−")
