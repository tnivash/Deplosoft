"""Typed catalogue records."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional, Tuple


class SourceType(str, Enum):
    WINGET = "winget"
    VENDOR_INSTALLER = "vendor_installer"
    MANUAL = "manual"

    @property
    def label(self) -> str:
        return {
            SourceType.WINGET: "winget",
            SourceType.VENDOR_INSTALLER: "Official vendor installer",
            SourceType.MANUAL: "Manual step",
        }[self]


class Requirement(str, Enum):
    LICENSE = "license"
    SIGN_IN = "sign_in"
    CONFIGURATION = "configuration"

    @property
    def label(self) -> str:
        return {
            Requirement.LICENSE: "Licence required",
            Requirement.SIGN_IN: "Sign-in required",
            Requirement.CONFIGURATION: "Configuration required",
        }[self]


@dataclass(frozen=True)
class Application:
    id: str
    display_name: str
    publisher: str
    category: str
    description: str
    source_type: SourceType
    package_id: Optional[str]
    architecture: Tuple[str, ...]
    requires_admin: Optional[bool]  # None means not yet verified
    license_summary: str
    license_notes: str
    requirements: Tuple[Requirement, ...]
    security_software: bool

    @property
    def action_summary(self) -> str:
        parts = [self.license_summary]
        # Skip flags the summary already states.
        parts += [r.label for r in self.requirements if r is not Requirement.LICENSE]
        return "; ".join(parts)

    def matches(self, query: str) -> bool:
        """True when every word of the query appears somewhere in the entry."""
        haystack = " ".join(
            (self.display_name, self.publisher, self.category, self.description)
        ).casefold()
        return all(word in haystack for word in query.casefold().split())


@dataclass(frozen=True)
class Profile:
    id: str
    name: str
    description: str
    app_ids: Tuple[str, ...]


@dataclass(frozen=True)
class Catalogue:
    version: str
    is_mock: bool
    applications: Tuple[Application, ...]
    profiles: Tuple[Profile, ...]
    problems: Tuple[str, ...] = ()  # rejected entries, shown to the technician

    @property
    def categories(self) -> Tuple[str, ...]:
        return tuple(dict.fromkeys(a.category for a in self.applications))

    def get(self, app_id: str) -> Application:
        for application in self.applications:
            if application.id == app_id:
                return application
        raise KeyError(app_id)
