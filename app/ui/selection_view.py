"""Review screen shown before any deployment."""
from __future__ import annotations

from typing import List, Optional, Sequence

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QHeaderView,
    QLabel,
    QStyledItemDelegate,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.core.package_models import Application, Requirement

COLUMNS = ("Application", "Publisher", "Install method", "Package ID", "Licence and action notes")
NOT_AVAILABLE_NOTICE = (
    "Deployment is not available in this preview (it arrives in a later phase). "
    "Nothing will be downloaded or installed."
)


def attention_lines(applications: Sequence[Application]) -> List[str]:
    """Plain-language list of everything the technician must act on."""
    lines = []
    for requirement in Requirement:
        names = [a.display_name for a in applications if requirement in a.requirements]
        if names:
            lines.append(f"{requirement.label}: {', '.join(names)}")
    security = [a.display_name for a in applications if a.security_software]
    if security:
        lines.append(f"Security software, needs explicit confirmation: {', '.join(security)}")
    manual = [a.display_name for a in applications if a.source_type.value == "manual"]
    if manual:
        lines.append(f"Manual installation step: {', '.join(manual)}")
    return lines


class _RoomyDelegate(QStyledItemDelegate):
    """Add vertical space around wrapped cell text."""

    def sizeHint(self, option, index):
        size = super().sizeHint(option, index)
        size.setHeight(size.height() + 14)
        return size


class ReviewDialog(QDialog):
    def __init__(
        self,
        applications: Sequence[Application],
        parent: Optional[QWidget] = None,
        install_requested: bool = False,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Review selection")
        available = self.screen().availableGeometry()
        self.resize(min(1060, available.width()), min(600, available.height() - 40))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        if install_requested:
            layout.addWidget(_label(NOT_AVAILABLE_NOTICE, "notice"))

        count = len(applications)
        heading = f"{count} application{'s' if count != 1 else ''} selected"
        layout.addWidget(_label(heading, "heading"))

        self.table = QTableWidget(count, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setWordWrap(True)
        self.table.setItemDelegate(_RoomyDelegate(self.table))
        for row, application in enumerate(applications):
            values = (
                application.display_name,
                application.publisher,
                application.source_type.label,
                application.package_id or "—",
                f"{application.action_summary}. {application.license_notes}",
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setToolTip(value)
                item.setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(row, column, item)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(len(COLUMNS) - 1, QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self.table, 1)

        attention = attention_lines(applications)
        if attention:
            text = "Needs attention\n" + "\n".join(f"• {t}" for t in attention)
            layout.addWidget(_label(text, "attention"))
        layout.addWidget(_label(
            "Confirm the customer has the right to deploy each application. "
            "Versions and download sizes are not known in this preview.",
            "muted",
        ))

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


def _label(text: str, style_name: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName(style_name)
    label.setTextFormat(Qt.TextFormat.PlainText)  # catalogue text is never rendered as HTML
    label.setWordWrap(True)
    return label
