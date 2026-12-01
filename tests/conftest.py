from __future__ import annotations

import json
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from app.bootstrap import config_dir
from app.core.catalogue_service import CATALOGUE_FILE, PROFILES_FILE, load_catalogue


@pytest.fixture
def catalogue():
    return load_catalogue(config_dir())


@pytest.fixture
def documents():
    """Fresh, editable copies of the shipped JSON files."""
    return tuple(
        json.loads((config_dir() / name).read_text(encoding="utf-8"))
        for name in (CATALOGUE_FILE, PROFILES_FILE)
    )


@pytest.fixture
def load_documents(tmp_path):
    def load(catalogue_document, profile_document):
        (tmp_path / CATALOGUE_FILE).write_text(json.dumps(catalogue_document), encoding="utf-8")
        (tmp_path / PROFILES_FILE).write_text(json.dumps(profile_document), encoding="utf-8")
        return load_catalogue(tmp_path)

    return load


@pytest.fixture(scope="session")
def qt_app():
    from PySide6.QtWidgets import QApplication

    from app.ui.theme import apply_theme

    app = QApplication.instance() or QApplication([])
    apply_theme(app)
    return app
