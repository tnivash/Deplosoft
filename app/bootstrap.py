"""Locate bundled resources, both from source and from a PyInstaller build."""
from __future__ import annotations

import sys
from pathlib import Path


def resource_root() -> Path:
    # PyInstaller unpacks bundled data under sys._MEIPASS.
    bundle_dir = getattr(sys, "_MEIPASS", None)
    if bundle_dir:
        return Path(bundle_dir)
    return Path(__file__).resolve().parent.parent


def config_dir() -> Path:
    return resource_root() / "config"
