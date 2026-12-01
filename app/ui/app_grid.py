"""Pick-and-install view: category cards in columns with one checkbox per app."""
from __future__ import annotations

import html
from typing import Dict, List, Optional

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app.core.package_models import Application, Catalogue, Requirement, SourceType
from app.core.selection import SelectionModel

MAX_COLUMNS = 4
MIN_COLUMN_WIDTH = 260
_SPACING = 12
_ICON_SIZE = 22
_ICON_COLOURS = ("#2563A8", "#7A4FB5", "#B5473A", "#0F7C80", "#A8601A", "#4A5A9E", "#8A3F6B")


class AppGrid(QScrollArea):
    selection_changed = Signal()

    def __init__(self, catalogue: Catalogue, selection: SelectionModel) -> None:
        super().__init__()
        self.setObjectName("appGrid")
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        # The column count adapts to the width, so a horizontal bar is never wanted.
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._selection = selection
        self._query = ""
        self._category: Optional[str] = None
        self.column_count = 1
        self.populate(catalogue)

    def populate(self, catalogue: Catalogue) -> None:
        self._catalogue = catalogue
        self.cards: Dict[str, QFrame] = {}
        self.category_boxes: Dict[str, QCheckBox] = {}
        self.rows: Dict[str, QFrame] = {}
        self.app_boxes: Dict[str, QCheckBox] = {}

        canvas = QWidget()
        canvas.setObjectName("gridCanvas")
        row = QHBoxLayout(canvas)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(_SPACING)
        self._columns = []
        for _ in range(MAX_COLUMNS):
            column = QVBoxLayout()
            column.setSpacing(_SPACING)
            row.addLayout(column)
            self._columns.append(column)
        self._column_row = row

        for category in catalogue.categories:
            self.cards[category] = self._build_card(category, canvas)
        self.setWidget(canvas)  # deletes the previous canvas and its cards
        self.apply_filter(self._query, self._category)

    def apply_filter(self, query: str, category: Optional[str]) -> None:
        self._query, self._category = query, category
        for name, card in self.cards.items():
            visible = 0
            for application in self._in_category(name):
                show = (category is None or name == category) and application.matches(query)
                self.rows[application.id].setHidden(not show)
                visible += show
            card.setHidden(visible == 0)
        self._reflow()
        self.refresh()

    def visible_ids(self) -> List[str]:
        return [i for category in self.cards for i in self._visible_ids_in(category)]

    def refresh(self) -> None:
        """Redraw checkboxes and category counts from the model."""
        for app_id, box in self.app_boxes.items():
            selected = self._selection.is_selected(app_id)
            box.blockSignals(True)
            box.setChecked(selected)
            box.blockSignals(False)
            row = self.rows[app_id]
            if row.property("selected") != selected:
                row.setProperty("selected", selected)
                row.style().unpolish(row)
                row.style().polish(row)
        for category, box in self.category_boxes.items():
            shown = [self._selection.is_selected(i) for i in self._visible_ids_in(category)]
            if shown and all(shown):
                state = Qt.CheckState.Checked
            elif any(shown):
                state = Qt.CheckState.PartiallyChecked
            else:
                state = Qt.CheckState.Unchecked
            applications = self._in_category(category)
            total = sum(self._selection.is_selected(a.id) for a in applications)
            box.setCheckState(state)
            box.setText(f"{category.replace('&', '&&')}  ({total}/{len(applications)})")

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self._columns_that_fit() != self.column_count:
            self._reflow()

    def _columns_that_fit(self) -> int:
        """As many columns as the widest visible card allows, so nothing is cut off."""
        widths = [c.minimumSizeHint().width() for c in self.cards.values() if not c.isHidden()]
        needed = max([MIN_COLUMN_WIDTH, *widths])
        fit = (self.viewport().width() + _SPACING) // (needed + _SPACING)
        return max(1, min(MAX_COLUMNS, fit))

    # --- construction ----------------------------------------------------

    def _build_card(self, category: str, parent: QWidget) -> QFrame:
        card = QFrame(parent)
        card.setObjectName("card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(10, 8, 10, 10)
        layout.setSpacing(2)

        heading = QCheckBox()
        heading.setObjectName("categoryBox")
        heading.setTristate(True)
        heading.setToolTip("Select or clear every application shown in this category")
        heading.clicked.connect(lambda _=False, c=category: self._toggle_category(c))
        self.category_boxes[category] = heading
        layout.addWidget(heading)
        divider = QFrame()
        divider.setObjectName("divider")
        layout.addWidget(divider)

        for application in self._in_category(category):
            layout.addWidget(self._build_row(application))
        return card

    def _build_row(self, application: Application) -> QFrame:
        row = QFrame()
        row.setObjectName("appRow")
        row.setToolTip(_tooltip(application))
        layout = QHBoxLayout(row)
        layout.setContentsMargins(4, 0, 6, 0)

        box = QCheckBox(application.display_name.replace("&", "&&"))
        box.setObjectName("appBox")
        box.setIcon(monogram(application))
        box.setIconSize(QSize(_ICON_SIZE, _ICON_SIZE))
        box.toggled.connect(lambda checked, i=application.id: self._toggle_app(i, checked))
        layout.addWidget(box, 1)

        tag = _tag_text(application)
        if tag:
            label = QLabel(tag)
            label.setObjectName("tag")
            layout.addWidget(label, 0, Qt.AlignmentFlag.AlignVCenter)

        self.rows[application.id] = row
        self.app_boxes[application.id] = box
        return row

    # --- behaviour -------------------------------------------------------

    def _in_category(self, category: str) -> List[Application]:
        return [a for a in self._catalogue.applications if a.category == category]

    def _visible_ids_in(self, category: str) -> List[str]:
        return [a.id for a in self._in_category(category) if not self.rows[a.id].isHidden()]

    def _toggle_app(self, app_id: str, checked: bool) -> None:
        self._selection.set_selected([app_id], checked)
        self.refresh()
        self.selection_changed.emit()

    def _toggle_category(self, category: str) -> None:
        # Decided from the model, so Qt's three-state click cycle does not matter.
        # Only rows currently shown are affected, never hidden ones.
        ids = self._visible_ids_in(category)
        select = not all(self._selection.is_selected(i) for i in ids)
        self._selection.set_selected(ids, select)
        self.refresh()
        self.selection_changed.emit()

    def _reflow(self) -> None:
        """Place each visible card in the currently shortest column."""
        self.column_count = self._columns_that_fit()
        for column in self._columns:
            while column.count():
                column.takeAt(0)
        heights = [0] * self.column_count
        for category, card in self.cards.items():
            if card.isHidden():
                continue
            target = heights.index(min(heights))
            self._columns[target].addWidget(card)
            heights[target] += 2 + len(self._visible_ids_in(category))
        for index, column in enumerate(self._columns):
            column.addStretch(1)
            self._column_row.setStretch(index, 1 if index < self.column_count else 0)


def monogram(application: Application) -> QIcon:
    """A coloured initial, drawn locally so no vendor artwork is needed."""
    scale = 3
    pixmap = QPixmap(_ICON_SIZE * scale, _ICON_SIZE * scale)
    pixmap.setDevicePixelRatio(scale)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(_ICON_COLOURS[sum(map(ord, application.id)) % len(_ICON_COLOURS)]))
    area = QRectF(0, 0, _ICON_SIZE, _ICON_SIZE)
    painter.drawRoundedRect(area, 5, 5)
    font = QFont()
    font.setPixelSize(13)
    font.setBold(True)
    painter.setFont(font)
    painter.setPen(QColor("white"))
    painter.drawText(area, Qt.AlignmentFlag.AlignCenter, application.display_name[0].upper())
    painter.end()
    return QIcon(pixmap)


def _tag_text(application: Application) -> str:
    """The most important thing the technician must do, or nothing."""
    if application.source_type is SourceType.MANUAL:
        return "Manual"
    for requirement, text in (
        (Requirement.LICENSE, "Licence"),
        (Requirement.SIGN_IN, "Sign-in"),
        (Requirement.CONFIGURATION, "Setup"),
    ):
        if requirement in application.requirements:
            return text
    return ""


def _tooltip(application: Application) -> str:
    lines = (
        f"{application.display_name} — {application.publisher}",
        application.description,
        f"Install method: {application.source_type.label}",
        f"{application.action_summary}. {application.license_notes}",
    )
    # Escaped so catalogue text is never interpreted as markup.
    return "<qt>" + "<br>".join(html.escape(line) for line in lines) + "</qt>"
