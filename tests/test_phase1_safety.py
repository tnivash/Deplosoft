"""Phase 1 exit criterion: the UI runs without performing installations."""
from __future__ import annotations

import ast
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent / "app"
FORBIDDEN = {
    "subprocess", "socket", "http", "urllib", "httpx", "requests", "ctypes", "winreg",
    "multiprocessing", "QProcess", "QtNetwork", "QDesktopServices",
}


def test_no_process_or_network_imports():
    found = []
    for path in APP_DIR.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                names = [part for alias in node.names for part in alias.name.split(".")]
            elif isinstance(node, ast.ImportFrom):
                names = (node.module or "").split(".") + [alias.name for alias in node.names]
            else:
                continue
            found += [f"{path.name}: {name}" for name in names if name in FORBIDDEN]
    assert found == []
