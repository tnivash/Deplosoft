from __future__ import annotations

import pytest

from app.core.catalogue_service import CATALOGUE_FILE, CatalogueError, load_catalogue


def test_shipped_catalogue_loads_without_problems(catalogue):
    assert catalogue.is_mock
    assert catalogue.problems == ()
    assert len(catalogue.applications) == 13
    assert [p.name for p in catalogue.profiles] == [
        "Standard Office PC", "Shared PC", "Remote Support PC",
    ]


@pytest.mark.parametrize("content", [None, b"{not json", b"[]", b"\xff\xfe", b'{"schema_version": 99}'])
def test_unusable_file_raises_catalogue_error(tmp_path, content):
    if content is not None:
        (tmp_path / CATALOGUE_FILE).write_bytes(content)
    with pytest.raises(CatalogueError):
        load_catalogue(tmp_path)


@pytest.mark.parametrize("field, value", [
    ("display_name", ""),
    ("publisher", None),
    ("source_type", "download-portal"),
    ("package_id", "--override"),
    ("package_id", "a b; calc"),
    ("package_id", None),  # winget entry without an identifier
    ("architecture", []),
    ("requires_admin", "yes"),
    ("requirements", ["none"]),
    ("requirements", [{}]),
    ("security_software", None),
    ("id", "Bad Id"),
])
def test_malformed_entry_is_rejected_and_reported(documents, load_documents, field, value):
    apps, profiles = documents
    apps["applications"][0][field] = value
    result = load_documents(apps, profiles)
    assert "google-chrome" not in [a.id for a in result.applications]
    assert len(result.applications) == 12
    assert any(p.startswith("Application") for p in result.problems)


@pytest.mark.parametrize("entry", [None, 5, "x", [], {}, {"id": []}])
def test_non_object_or_empty_entry_does_not_crash(documents, load_documents, entry):
    apps, profiles = documents
    apps["applications"].append(entry)
    result = load_documents(apps, profiles)
    assert len(result.applications) == 13
    assert len(result.problems) == 1


def test_every_copy_of_a_duplicate_id_is_rejected(documents, load_documents):
    apps, profiles = documents
    apps["applications"].append(dict(apps["applications"][0]))
    result = load_documents(apps, profiles)
    assert "google-chrome" not in [a.id for a in result.applications]


def test_no_valid_applications_is_an_error(documents, load_documents):
    apps, profiles = documents
    apps["applications"] = []
    with pytest.raises(CatalogueError):
        load_documents(apps, profiles)


def test_profile_with_unknown_id_is_rejected(documents, load_documents):
    apps, profiles = documents
    profiles["profiles"][0]["app_ids"].append("not-in-catalogue")
    result = load_documents(apps, profiles)
    assert "standard-office" not in [p.id for p in result.profiles]
    assert len(result.profiles) == 2
    assert any("not-in-catalogue" in p for p in result.problems)


def test_profile_cannot_select_security_software(documents, load_documents):
    apps, profiles = documents
    profiles["profiles"][0]["app_ids"].append("trend-micro-endpoint")
    result = load_documents(apps, profiles)
    assert "standard-office" not in [p.id for p in result.profiles]


def test_catalogue_still_loads_when_profiles_are_broken(documents, load_documents):
    apps, _ = documents
    result = load_documents(apps, {"schema_version": 1, "profiles": "oops"})
    assert result.profiles == ()
    assert len(result.applications) == 13
    assert result.problems
