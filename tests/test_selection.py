from __future__ import annotations

from dataclasses import replace

import pytest

from app.core.selection import SelectionModel


def test_count_and_catalogue_order(catalogue):
    selection = SelectionModel(catalogue)
    selection.set_selected(["vlc", "google-chrome", "vlc"], True)
    assert selection.count == 2
    assert [a.id for a in selection.applications()] == ["google-chrome", "vlc"]
    selection.set_selected(["vlc"], False)
    assert selection.count == 1
    selection.clear()
    assert selection.count == 0


def test_unknown_id_changes_nothing(catalogue):
    selection = SelectionModel(catalogue)
    with pytest.raises(KeyError):
        selection.set_selected(["vlc", "unknown"], True)
    assert selection.count == 0


def test_reload_drops_changed_and_removed_entries(catalogue):
    selection = SelectionModel(catalogue)
    selection.set_selected(["google-chrome", "vlc", "7-zip"], True)
    applications = tuple(
        replace(a, package_id="Other.Package") if a.id == "vlc" else a
        for a in catalogue.applications
        if a.id != "7-zip"
    )
    dropped = selection.replace_catalogue(replace(catalogue, applications=applications))
    assert sorted(dropped) == ["7-Zip", "VLC media player"]
    assert selection.selected_ids == {"google-chrome"}


@pytest.mark.parametrize("query, expected", [
    ("chrome", {"google-chrome"}),
    ("GOOGLE browser", {"google-chrome"}),
    ("pdf", {"adobe-acrobat-reader", "foxit-pdf-reader"}),
    ("no-such-app", set()),
])
def test_search(catalogue, query, expected):
    assert {a.id for a in catalogue.applications if a.matches(query)} == expected
