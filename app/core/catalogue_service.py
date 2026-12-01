"""Load the catalogue and profiles, rejecting anything malformed.

File-level faults raise CatalogueError. A bad individual entry or profile is
left out and reported in Catalogue.problems, so nothing questionable can be
selected. Strict schema validation (unknown fields, source rules, signature
policy) belongs to Phase 2.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

from app.core.package_models import Application, Catalogue, Profile, Requirement, SourceType

CATALOGUE_FILE = "software_catalogue.json"
PROFILES_FILE = "deployment_profiles.json"
SCHEMA_VERSION = 1

_ID_PATTERN = re.compile(r"[a-z0-9][a-z0-9-]*")
# Letters, digits and . + - _ only; must not start with "-" (it could read as an option).
_PACKAGE_ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9.+_-]*")
_ARCHITECTURES = ("x64", "x86", "arm64")


class CatalogueError(Exception):
    """The catalogue as a whole cannot be used."""


def load_catalogue(directory: Path) -> Catalogue:
    document = _read_document(directory / CATALOGUE_FILE)
    entries = _require_list(document, "applications", CATALOGUE_FILE)
    version = document.get("catalogue_version")
    if not isinstance(version, str) or not version.strip():
        raise CatalogueError(f"{CATALOGUE_FILE}: 'catalogue_version' must be a non-empty string")
    is_mock = document.get("mock")
    if not isinstance(is_mock, bool):
        raise CatalogueError(f"{CATALOGUE_FILE}: 'mock' must be true or false")

    problems: List[str] = []
    applications = _parse_entries(entries, _parse_application, "Application", problems)
    if not applications:
        raise CatalogueError("No valid applications.\n" + "\n".join(problems))

    profiles: Sequence[Profile] = ()
    try:
        profile_document = _read_document(directory / PROFILES_FILE)
        profile_entries = _require_list(profile_document, "profiles", PROFILES_FILE)
    except CatalogueError as error:
        # Profiles are optional: the catalogue stays usable without them.
        problems.append(f"Profiles unavailable: {error}")
    else:
        by_id = {a.id: a for a in applications}
        profiles = _parse_entries(
            profile_entries, lambda raw: _parse_profile(raw, by_id), "Profile", problems
        )

    return Catalogue(version, is_mock, tuple(applications), tuple(profiles), tuple(problems))


def _read_document(path: Path) -> Dict[str, Any]:
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise CatalogueError(f"{path.name}: cannot read file ({error.strerror})") from error
    except (ValueError, RecursionError) as error:  # bad JSON or bad UTF-8
        raise CatalogueError(f"{path.name}: not valid JSON ({error})") from error
    if not isinstance(document, dict):
        raise CatalogueError(f"{path.name}: top level must be an object")
    found = document.get("schema_version")
    if type(found) is not int or found != SCHEMA_VERSION:
        raise CatalogueError(f"{path.name}: unsupported schema_version {found!r}")
    return document


def _require_list(document: Dict[str, Any], key: str, filename: str) -> List[Any]:
    value = document.get(key)
    if not isinstance(value, list):
        raise CatalogueError(f"{filename}: '{key}' must be a list")
    return value


def _parse_entries(entries: List[Any], parse, kind: str, problems: List[str]) -> List[Any]:
    """Parse each entry; reject bad ones, and every copy of a duplicated id."""
    id_counts = Counter(
        e["id"] for e in entries if isinstance(e, dict) and isinstance(e.get("id"), str)
    )
    accepted = []
    for number, raw in enumerate(entries, start=1):
        name = raw.get("id") if isinstance(raw, dict) else None
        label = f"{kind} '{name}'" if isinstance(name, str) else f"{kind} #{number}"
        try:
            if not isinstance(raw, dict):
                raise ValueError("entry must be an object")
            parsed = parse(raw)
            if id_counts[parsed.id] > 1:
                raise ValueError("duplicate id")
        except ValueError as error:
            problems.append(f"{label} rejected: {error}")
        else:
            accepted.append(parsed)
    return accepted


def _text(raw: Dict[str, Any], key: str) -> str:
    value = raw.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"'{key}' must be a non-empty string")
    return value.strip()


def _identifier(raw: Dict[str, Any]) -> str:
    value = _text(raw, "id")
    if not _ID_PATTERN.fullmatch(value):
        raise ValueError("'id' may contain only lower-case letters, digits and hyphens")
    return value


def _string_tuple(raw: Dict[str, Any], key: str) -> Tuple[str, ...]:
    value = raw.get(key)
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise ValueError(f"'{key}' must be a list of strings")
    if len(set(value)) != len(value):
        raise ValueError(f"'{key}' contains duplicates")
    return tuple(value)


def _parse_application(raw: Dict[str, Any]) -> Application:
    source_type = SourceType(_text(raw, "source_type"))  # unknown values raise ValueError
    requirements = tuple(Requirement(v) for v in _string_tuple(raw, "requirements"))

    # Required keys that may be null must still be present.
    for key in ("package_id", "requires_admin"):
        if key not in raw:
            raise ValueError(f"'{key}' is missing")

    package_id = raw["package_id"]
    if package_id is not None and not (
        isinstance(package_id, str) and _PACKAGE_ID_PATTERN.fullmatch(package_id)
    ):
        raise ValueError("'package_id' is not a valid package identifier")
    if source_type is SourceType.WINGET and package_id is None:
        raise ValueError("winget entries need a 'package_id'")

    architecture = _string_tuple(raw, "architecture")
    if not architecture or not set(architecture) <= set(_ARCHITECTURES):
        raise ValueError(f"'architecture' must list one or more of {', '.join(_ARCHITECTURES)}")

    requires_admin = raw["requires_admin"]
    if requires_admin is not None and not isinstance(requires_admin, bool):
        raise ValueError("'requires_admin' must be true, false or null")

    security_software = raw.get("security_software")
    if not isinstance(security_software, bool):
        raise ValueError("'security_software' must be true or false")

    return Application(
        id=_identifier(raw),
        display_name=_text(raw, "display_name"),
        publisher=_text(raw, "publisher"),
        category=_text(raw, "category"),
        description=_text(raw, "description"),
        source_type=source_type,
        package_id=package_id,
        architecture=architecture,
        requires_admin=requires_admin,
        license_summary=_text(raw, "license_summary"),
        license_notes=_text(raw, "license_notes"),
        requirements=requirements,
        security_software=security_software,
    )


def _parse_profile(raw: Dict[str, Any], applications: Dict[str, Application]) -> Profile:
    app_ids = _string_tuple(raw, "app_ids")
    if not app_ids:
        raise ValueError("'app_ids' is empty")
    unknown = [i for i in app_ids if i not in applications]
    if unknown:
        raise ValueError(f"unknown or rejected application id(s): {', '.join(unknown)}")
    security = [i for i in app_ids if applications[i].security_software]
    if security:
        raise ValueError(
            f"security software must be selected individually: {', '.join(security)}"
        )
    return Profile(_identifier(raw), _text(raw, "name"), _text(raw, "description"), app_ids)
