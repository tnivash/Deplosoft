from __future__ import annotations

from dataclasses import replace

import pytest
from PySide6.QtCore import Qt

from app.ui.main_window import MainWindow


@pytest.fixture
def window(qt_app, catalogue):
    window = MainWindow(catalogue, lambda: catalogue)
    yield window
    window.close()


def test_grid_is_default_and_shows_every_app(window):
    assert window.stack.currentWidget() is window.grid
    assert len(window.grid.visible_ids()) == 13


def test_ticking_an_app_updates_both_views_and_install_button(window):
    window.grid.app_boxes["google-chrome"].click()
    assert window.selection.selected_ids == {"google-chrome"}
    assert window.count_label.text() == "Selected: 1"
    assert window.install_button.text() == "Install Selected (1)"
    assert window.view.topLevelItem(0).child(0).checkState(0) == Qt.CheckState.Checked
    window.grid.app_boxes["google-chrome"].click()
    assert window.selection.count == 0
    assert window.install_button.text() == "Install Selected"


def test_category_box_cycles_all_then_none(window):
    box = window.grid.category_boxes["Utilities"]
    window.grid.app_boxes["vlc"].click()
    assert box.checkState() == Qt.CheckState.PartiallyChecked
    box.click()
    assert window.selection.selected_ids == {"7-zip", "vlc", "notepad-plus-plus"}
    assert box.checkState() == Qt.CheckState.Checked
    box.click()
    assert window.selection.count == 0
    assert box.checkState() == Qt.CheckState.Unchecked


def test_category_box_ignores_apps_hidden_by_search(window):
    window.search.setText("vlc")
    window.grid.category_boxes["Utilities"].click()
    assert window.selection.selected_ids == {"vlc"}


def test_search_hides_empty_cards(window):
    window.search.setText("pdf")
    shown = [name for name, card in window.grid.cards.items() if not card.isHidden()]
    assert shown == ["PDF"]
    window.search.clear()
    assert not any(card.isHidden() for card in window.grid.cards.values())


def test_profile_and_clear_show_in_grid(window):
    window.confirm = lambda title, message: True
    window.apply_profile(window.catalogue.profiles[0])
    assert window.grid.app_boxes["microsoft-teams"].isChecked()
    window.clear_selection()
    assert not any(box.isChecked() for box in window.grid.app_boxes.values())


def test_switching_views_keeps_selection_and_filter(window):
    window.search.setText("pdf")
    window.grid.app_boxes["foxit-pdf-reader"].click()
    window.details_button.click()
    assert window.stack.currentWidget() is window.view
    assert window.view.visible_ids() == window.grid.visible_ids()
    window.grid_button.click()
    assert window.selection.selected_ids == {"foxit-pdf-reader"}
    assert window.grid.app_boxes["foxit-pdf-reader"].isChecked()


def test_columns_follow_width(window):
    window.show()
    for width, columns in ((1366, 4), (700, 2)):
        window.resize(width, 700)
        window.grid.resize(width - 32, 400)
        assert window.grid.column_count == columns


def test_refresh_rebuilds_grid(window, catalogue):
    smaller = replace(
        catalogue,
        applications=tuple(a for a in catalogue.applications if a.id != "vlc"),
        profiles=(),
    )
    window._reload_catalogue = lambda: smaller
    window.refresh_catalogue()
    assert "vlc" not in window.grid.app_boxes
    assert len(window.grid.visible_ids()) == 12


@pytest.mark.parametrize("width", [1280, 1024, 936])
def test_grid_never_needs_horizontal_scrolling(qt_app, window, width):
    window.show()
    window.resize(width, 700)
    qt_app.processEvents()
    assert window.grid.horizontalScrollBar().maximum() == 0


def test_long_names_reduce_columns_instead_of_overflowing(qt_app, catalogue):
    long_names = replace(
        catalogue,
        applications=tuple(
            replace(a, display_name=f"{a.display_name} Enterprise Edition Long Name")
            for a in catalogue.applications
        ),
    )
    window = MainWindow(long_names, lambda: long_names)
    window.show()
    window.resize(1280, 700)
    qt_app.processEvents()
    assert window.grid.column_count < 4
    assert window.grid.horizontalScrollBar().maximum() == 0
    window.close()
