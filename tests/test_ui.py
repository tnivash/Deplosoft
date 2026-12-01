from __future__ import annotations

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel

from app.core.catalogue_service import CatalogueError
from app.ui.main_window import MainWindow
from app.ui.selection_view import NOT_AVAILABLE_NOTICE, ReviewDialog


@pytest.fixture
def window(qt_app, catalogue):
    window = MainWindow(catalogue, lambda: catalogue)
    yield window
    window.close()


def category_item(window, name):
    return window.view.topLevelItem(window.catalogue.categories.index(name))


def test_initial_state(window):
    assert window.selection.count == 0
    assert window.count_label.text() == "Selected: 0"
    assert not window.review_button.isEnabled()
    assert not window.install_button.isEnabled()
    assert not window.cancel_button.isEnabled()


def test_ticking_a_row_updates_count_and_status(window):
    row = category_item(window, "Browsers").child(0)
    row.setCheckState(0, Qt.CheckState.Checked)
    assert window.selection.selected_ids == {"google-chrome"}
    assert window.count_label.text() == "Selected: 1"
    assert row.text(5) == "Ready"
    assert window.review_button.isEnabled()
    assert category_item(window, "Browsers").checkState(0) == Qt.CheckState.PartiallyChecked


def test_category_checkbox_selects_and_deselects_all(window):
    utilities = category_item(window, "Utilities")
    utilities.setCheckState(0, Qt.CheckState.Checked)
    assert window.selection.selected_ids == {"7-zip", "vlc", "notepad-plus-plus"}
    utilities.setCheckState(0, Qt.CheckState.Unchecked)
    assert window.selection.count == 0


def test_category_checkbox_ignores_rows_hidden_by_search(window):
    window.search.setText("vlc")
    assert window.view.visible_ids() == ["vlc"]
    category_item(window, "Utilities").setCheckState(0, Qt.CheckState.Checked)
    assert window.selection.selected_ids == {"vlc"}


def test_selection_survives_filtering(window):
    window.selection.set_selected(["google-chrome"], True)
    window.category_filter.setCurrentText("PDF")
    assert window.view.visible_ids() == ["adobe-acrobat-reader", "foxit-pdf-reader"]
    window.category_filter.setCurrentIndex(0)
    assert len(window.view.visible_ids()) == 13
    assert category_item(window, "Browsers").child(0).checkState(0) == Qt.CheckState.Checked


def test_clear_selection(window):
    window.selection.set_selected(["vlc"], True)
    window.clear_selection()
    assert window.selection.count == 0
    assert not window.clear_button.isEnabled()


@pytest.mark.parametrize("answer, expected_count", [(False, 0), (True, 5)])
def test_profile_needs_confirmation(window, answer, expected_count):
    seen = []
    window.confirm = lambda title, message: seen.append(message) or answer
    window.apply_profile(window.catalogue.profiles[0])
    assert "Microsoft 365 Apps" in seen[0]
    assert window.selection.count == expected_count


def test_failed_refresh_keeps_catalogue_and_selection(qt_app, catalogue):
    def broken():
        raise CatalogueError("bad file")

    window = MainWindow(catalogue, broken)
    warnings = []
    window.warn = lambda title, message: warnings.append(title)
    window.selection.set_selected(["vlc"], True)
    window.refresh_catalogue()
    assert window.catalogue is catalogue
    assert window.selection.count == 1
    assert warnings == ["Refresh failed"]


def test_review_dialog_lists_selection_and_states_nothing_installs(qt_app, catalogue):
    chosen = [catalogue.get("microsoft-365-apps"), catalogue.get("trend-micro-endpoint")]
    dialog = ReviewDialog(chosen, install_requested=True)
    assert dialog.table.rowCount() == 2
    assert dialog.findChild(QLabel, "notice").text() == NOT_AVAILABLE_NOTICE
