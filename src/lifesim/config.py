"""Load the YAML config into a nested object with attribute access (cfg.needs.r_h)."""
from __future__ import annotations

import copy
from pathlib import Path

import yaml


class Cfg(dict):
    """A dict whose keys are also attributes. Nested dicts become Cfg too."""

    def __init__(self, data=None):
        super().__init__()
        for k, v in (data or {}).items():
            self[k] = Cfg(v) if isinstance(v, dict) else v

    def __getattr__(self, name):
        try:
            return self[name]
        except KeyError as exc:
            raise AttributeError(f"config has no key '{name}'") from exc

    def to_dict(self):
        return {k: (v.to_dict() if isinstance(v, Cfg) else v) for k, v in self.items()}

    def copy(self):
        return Cfg(copy.deepcopy(self.to_dict()))


def load(path: str | Path, overrides: list[str] | None = None) -> Cfg:
    """Load a YAML file; overrides look like 'economy.Phi=2.0'."""
    with open(path, "r", encoding="utf-8") as f:
        cfg = Cfg(yaml.safe_load(f))
    for item in overrides or []:
        set_value(cfg, item)
    return cfg


def set_value(cfg: Cfg, item: str) -> None:
    key, _, raw = item.partition("=")
    *parents, leaf = key.strip().split(".")
    node = cfg
    for p in parents:
        node = node[p]
    if leaf not in node:
        raise KeyError(f"unknown parameter '{key}'")
    node[leaf] = yaml.safe_load(raw)
