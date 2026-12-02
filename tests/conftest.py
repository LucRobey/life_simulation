"""Shared helpers for the test suite."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from lifesim import config as config_mod  # noqa: E402
from lifesim.sim import SYSTEMS, World  # noqa: E402

DEFAULT = ROOT / "config" / "default.yaml"
ALL_SYSTEMS = {name for name, _ in SYSTEMS}


def make_cfg(**overrides):
    """Load config/default.yaml and apply overrides written as section__key=value
    (e.g. make_cfg(sim__n0=100, economy__m0=1e6))."""
    cfg = config_mod.load(DEFAULT)
    # unit tests are built around the simple v1 start (single adults 18-40); tests of the stable
    # founding population (D-014) ask for founders__mode="stable" explicitly
    cfg["founders"]["mode"] = "young"
    for key, value in overrides.items():
        section, _, leaf = key.partition("__")
        if leaf not in cfg[section]:
            raise KeyError(f"unknown parameter {section}.{leaf}")
        cfg[section][leaf] = value
    return cfg


def make_world(cfg=None, seed=None, only=None, disabled=()):
    """A World; `only` = the set of systems to keep enabled, `disabled` = systems to switch off."""
    w = World(cfg if cfg is not None else make_cfg(), seed=seed)
    if only is not None:
        w.disabled = ALL_SYSTEMS - set(only)
    w.disabled |= set(disabled)
    return w


@pytest.fixture
def cfg():
    return make_cfg()
