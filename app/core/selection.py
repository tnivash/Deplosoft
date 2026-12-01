"""Which applications the technician has ticked."""
from __future__ import annotations

from typing import FrozenSet, Iterable, List, Set

from app.core.package_models import Application, Catalogue


class SelectionModel:
    def __init__(self, catalogue: Catalogue) -> None:
        self._catalogue = catalogue
        self._selected: Set[str] = set()

    @property
    def count(self) -> int:
        return len(self._selected)

    @property
    def selected_ids(self) -> FrozenSet[str]:
        return frozenset(self._selected)

    def is_selected(self, app_id: str) -> bool:
        return app_id in self._selected

    def set_selected(self, app_ids: Iterable[str], selected: bool) -> None:
        ids = list(app_ids)
        for app_id in ids:
            self._catalogue.get(app_id)  # KeyError for anything not in the catalogue
        if selected:
            self._selected.update(ids)
        else:
            self._selected.difference_update(ids)

    def clear(self) -> None:
        self._selected.clear()

    def applications(self) -> List[Application]:
        """Selected applications in catalogue order."""
        return [a for a in self._catalogue.applications if a.id in self._selected]

    def replace_catalogue(self, catalogue: Catalogue) -> List[str]:
        """Adopt a reloaded catalogue.

        An application stays selected only if its definition is unchanged, so a
        technician never deploys something different from what was ticked.
        Returns the names of applications that were deselected.
        """
        new = {a.id: a for a in catalogue.applications}
        dropped = [a for a in self.applications() if new.get(a.id) != a]
        self._selected.difference_update(a.id for a in dropped)
        self._catalogue = catalogue
        return [a.display_name for a in dropped]
