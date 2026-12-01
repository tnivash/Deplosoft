"""Category-grouped, searchable application list with checkboxes."""
from __future__ import annotations

from typing import List, Optional

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QTreeWidget, QTreeWidgetItem

from app.core.package_models import Application, Catalogue, SourceType
from app.core.selection import SelectionModel
from app.ui import theme

COLUMNS = ("Application", "Publisher", "Description", "Install method", "Licence / action", "Status")
DESCRIPTION_COLUMN = COLUMNS.index("Description")
ACTION_COLUMN = COLUMNS.index("Licence / action")
STATUS_COLUMN = COLUMNS.index("Status")
_APP_ID = Qt.ItemDataRole.UserRole
_ROW_HEIGHT = 27


class CatalogueView(QTreeWidget):
    selection_changed = Signal()

    def __init__(self, catalogue: Catalogue, selection: SelectionModel) -> None:
        super().__init__()
        self._selection = selection
        self._query = ""
        self._category: Optional[str] = None
        self.setColumnCount(len(COLUMNS))
        self.setHeaderLabels(COLUMNS)
        self.setAlternatingRowColors(True)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        header = self.header()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setStretchLastSection(False)
        header.setMinimumSectionSize(90)
        for column, width in enumerate((250, 160, 150, 160, 400, 105)):
            self.setColumnWidth(column, width)
        # The licence column takes whatever width is left over.
        header.setSectionResizeMode(ACTION_COLUMN, QHeaderView.ResizeMode.Stretch)
        self.itemChanged.connect(self._on_item_changed)
        self.populate(catalogue)

    def populate(self, catalogue: Catalogue) -> None:
        self._catalogue = catalogue
        self.blockSignals(True)
        self.clear()
        for category in catalogue.categories:
            parent = QTreeWidgetItem(self, [category])
            parent.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
            parent.setToolTip(0, "Tick to select every application shown in this category")
            parent.setSizeHint(0, QSize(0, _ROW_HEIGHT))
            parent.setBackground(0, QBrush(QColor(theme.PALE)))
            parent.setForeground(0, QBrush(QColor(theme.NAVY)))
            font = parent.font(0)
            font.setBold(True)
            parent.setFont(0, font)
            for application in (a for a in catalogue.applications if a.category == category):
                child = QTreeWidgetItem(parent, [
                    application.display_name,
                    application.publisher,
                    application.description,
                    application.source_type.label,
                    application.action_summary,
                ])
                child.setFlags(
                    Qt.ItemFlag.ItemIsEnabled
                    | Qt.ItemFlag.ItemIsSelectable
                    | Qt.ItemFlag.ItemIsUserCheckable
                )
                child.setData(0, _APP_ID, application.id)
                child.setSizeHint(0, QSize(0, _ROW_HEIGHT))
                for column in range(STATUS_COLUMN):
                    child.setToolTip(column, application.license_notes)
                child.setToolTip(DESCRIPTION_COLUMN, application.description)
                child.setToolTip(
                    ACTION_COLUMN, f"{application.action_summary}. {application.license_notes}"
                )
                child.setForeground(
                    ACTION_COLUMN,
                    QBrush(QColor(theme.WARNING_TEXT if _needs_action(application) else theme.TEXT)),
                )
                child.setTextAlignment(STATUS_COLUMN, Qt.AlignmentFlag.AlignCenter)
            parent.setExpanded(True)
        self.blockSignals(False)
        self.apply_filter(self._query, self._category)

    def apply_filter(self, query: str, category: Optional[str]) -> None:
        self._query, self._category = query, category
        for index in range(self.topLevelItemCount()):
            parent = self.topLevelItem(index)
            in_category = category is None or self._catalogue.categories[index] == category
            visible = 0
            for row in range(parent.childCount()):
                child = parent.child(row)
                application = self._catalogue.get(child.data(0, _APP_ID))
                show = in_category and application.matches(query)
                child.setHidden(not show)
                visible += show
            parent.setHidden(visible == 0)
        self.refresh()

    def drawBranches(self, painter, rect, index) -> None:
        # Carry the category row's colour under the expand arrow.
        if not index.parent().isValid():
            painter.fillRect(rect, QColor(theme.PALE))
        super().drawBranches(painter, rect, index)

    def visible_ids(self) -> List[str]:
        ids = []
        for index in range(self.topLevelItemCount()):
            parent = self.topLevelItem(index)
            if not parent.isHidden():
                ids += self._visible_child_ids(parent)
        return ids

    def refresh(self) -> None:
        """Redraw checkboxes, statuses and category counts from the model."""
        self.blockSignals(True)
        for index, category in enumerate(self._catalogue.categories):
            parent = self.topLevelItem(index)
            shown: List[bool] = []
            total_selected = 0
            for row in range(parent.childCount()):
                child = parent.child(row)
                selected = self._selection.is_selected(child.data(0, _APP_ID))
                total_selected += selected
                if not child.isHidden():
                    shown.append(selected)
                child.setCheckState(0, _check_state(selected))
                child.setText(STATUS_COLUMN, "Ready" if selected else "Not selected")
                child.setForeground(
                    STATUS_COLUMN,
                    QBrush(QColor(theme.SUCCESS_TEXT if selected else theme.MUTED)),
                )
                child.setBackground(
                    STATUS_COLUMN,
                    QBrush(QColor(theme.SUCCESS_SURFACE)) if selected else QBrush(),
                )
            if shown and all(shown):
                state = Qt.CheckState.Checked
            elif any(shown):
                state = Qt.CheckState.PartiallyChecked
            else:
                state = Qt.CheckState.Unchecked
            parent.setCheckState(0, state)
            parent.setText(0, f"{category}  ({total_selected}/{parent.childCount()} selected)")
            parent.setFirstColumnSpanned(True)
        self.blockSignals(False)

    def _visible_child_ids(self, parent: QTreeWidgetItem) -> List[str]:
        return [
            parent.child(row).data(0, _APP_ID)
            for row in range(parent.childCount())
            if not parent.child(row).isHidden()
        ]

    def _on_item_changed(self, item: QTreeWidgetItem, column: int) -> None:
        if column != 0:
            return
        app_id = item.data(0, _APP_ID)
        # A category checkbox affects only the rows currently shown, never hidden ones.
        ids = [app_id] if app_id else self._visible_child_ids(item)
        self._selection.set_selected(ids, item.checkState(0) == Qt.CheckState.Checked)
        self.refresh()
        self.selection_changed.emit()


def _needs_action(application: Application) -> bool:
    return bool(application.requirements) or application.source_type is SourceType.MANUAL


def _check_state(selected: bool) -> Qt.CheckState:
    return Qt.CheckState.Checked if selected else Qt.CheckState.Unchecked
