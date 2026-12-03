"""App settings (config/app.yaml), shared by the app and the analysis scripts it runs."""
from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
APP_YAML = ROOT / "config" / "app.yaml"


def app_settings(path: str | Path | None = None) -> dict:
    with open(path or APP_YAML, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}
