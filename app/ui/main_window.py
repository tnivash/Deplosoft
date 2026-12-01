"""Main dashboard."""
from __future__ import annotations

import html
from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app import APP_NAME, __version__
from app.core.catalogue_service import CatalogueError
from app.core.package_models import Catalogue, Profile
from app.core.selection import SelectionModel
from app.services.windows_service import describe_system
from app.ui.app_grid import AppGrid
from app.ui.catalogue_view import CatalogueView
from app.ui.selection_view import ReviewDialog

ALL_CATEGORIES = "All categories"
LATER_PHASE = "Available when deployment is added in a later phase"


class MainWindow(QMainWindow):
    def __init__(self, catalogue: Catalogue, reload_catalogue: Callable[[], Catalogue]) -> None:
        super().__init__()
        self.catalogue = catalogue
        self._reload_catalogue = reload_catalogue
        self.selection = SelectionModel(catalogue)
        self.setWindowTitle(f"{APP_NAME} {__version__}")
        # Fit small laptop screens; leave room for the title bar.
        available = self.screen().availableGeometry()
        self.resize(min(1280, available.width()), min(760, available.height() - 40))

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.setCentralWidget(central)

        layout.addWidget(self._build_header())

        content = QVBoxLayout()
        content.setContentsMargins(16, 14, 16, 14)
        content.setSpacing(12)
        layout.addLayout(content, 1)

        filters = QHBoxLayout()
        filters.setSpacing(8)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search by name, publisher, category or description")
        self.search.setClearButtonEnabled(True)
        self.category_filter = QComboBox()
        self.category_filter.setMinimumSize(190, 34)
        filters.addWidget(self.search, 1)
        filters.addWidget(self.category_filter)
        self.grid_button = QPushButton("Grid")
        self.grid_button.setObjectName("segmentLeft")
        self.details_button = QPushButton("Details")
        self.details_button.setObjectName("segmentRight")
        segments = QHBoxLayout()
        segments.setSpacing(0)
        self._view_buttons = QButtonGroup(self)
        for button in (self.grid_button, self.details_button):
            button.setCheckable(True)
            self._view_buttons.addButton(button)
            segments.addWidget(button)
        self.grid_button.setChecked(True)
        filters.addLayout(segments)
        self.profile_button = QPushButton("Select Profile")
        self.profile_button.setObjectName("menuButton")
        self.refresh_button = QPushButton("Refresh Catalogue")
        filters.addWidget(self.profile_button)
        filters.addWidget(self.refresh_button)
        content.addLayout(filters)

        self.grid = AppGrid(catalogue, self.selection)
        self.view = CatalogueView(catalogue, self.selection)  # details table
        self.stack = QStackedWidget()
        self.stack.addWidget(self.grid)
        self.stack.addWidget(self.view)
        content.addWidget(self.stack, 1)

        footer = QFrame()
        footer.setObjectName("footer")
        actions = QHBoxLayout(footer)
        actions.setContentsMargins(16, 12, 16, 12)
        actions.setSpacing(8)
        self.count_label = _named_label("count")
        actions.addWidget(self.count_label)
        self.clear_button = QPushButton("Clear Selection")
        actions.addWidget(self.clear_button)
        actions.addStretch(1)
        self.logs_button = QPushButton("View Logs")
        about_button = QPushButton("About")
        self.cancel_button = QPushButton("Cancel")
        self.review_button = QPushButton("Review Selection")
        self.install_button = QPushButton("Install Selected")
        self.install_button.setObjectName("primary")
        for button in (self.logs_button, self.cancel_button):
            button.setEnabled(False)
            button.setToolTip(LATER_PHASE)
        for button in (self.logs_button, about_button, self.cancel_button,
                       self.review_button, self.install_button):
            actions.addWidget(button)
        layout.addWidget(footer)

        self.search.textChanged.connect(self._apply_filter)
        self.category_filter.currentIndexChanged.connect(self._apply_filter)
        self.grid.selection_changed.connect(self._selection_updated)
        self.view.selection_changed.connect(self._selection_updated)
        self.grid_button.clicked.connect(lambda: self.stack.setCurrentWidget(self.grid))
        self.details_button.clicked.connect(lambda: self.stack.setCurrentWidget(self.view))
        self.refresh_button.clicked.connect(self.refresh_catalogue)
        self.clear_button.clicked.connect(self.clear_selection)
        self.review_button.clicked.connect(lambda: self.review(install_requested=False))
        self.install_button.clicked.connect(lambda: self.review(install_requested=True))
        about_button.clicked.connect(self.show_about)

        self._show_catalogue()

    def _build_header(self) -> QFrame:
        header = QFrame()
        header.setObjectName("header")
        layout = QVBoxLayout(header)
        layout.setContentsMargins(18, 12, 18, 12)
        layout.setSpacing(6)

        title_row = QHBoxLayout()
        title_row.setSpacing(10)
        title_row.addWidget(_named_label("title", APP_NAME))
        title_row.addWidget(_named_label("version", f"v{__version__}"), 0,
                            Qt.AlignmentFlag.AlignBottom)
        title_row.addStretch(1)
        layout.addLayout(title_row)

        self.catalogue_label = _named_label("pill")
        self.mock_label = _named_label(
            "warningPill", "Mock data: nothing will be downloaded or installed"
        )
        self.problems_label = _named_label("warningPill")
        rows = (
            (_named_label("pill", f"System: {describe_system()}"),
             _named_label("pill", "Network status: not checked in this preview")),
            (self.catalogue_label, self.mock_label, self.problems_label),
        )
        for labels in rows:
            row = QHBoxLayout()
            row.setSpacing(8)
            for label in labels:
                row.addWidget(label)
            row.addStretch(1)
            layout.addLayout(row)
        return header

    # --- actions ---------------------------------------------------------

    def clear_selection(self) -> None:
        self.selection.clear()
        self._selection_updated()

    def apply_profile(self, profile: Profile) -> None:
        """Add a profile's applications, only after the technician has seen them."""
        names = [self.catalogue.get(i).display_name for i in profile.app_ids]
        message = (
            f"{profile.description}\n\nAdd these applications to the selection?\n\n"
            + "\n".join(f"• {name}" for name in names)
        )
        if self.confirm(profile.name, message):
            self.selection.set_selected(profile.app_ids, True)
            self._selection_updated()

    def confirm(self, title: str, message: str) -> bool:
        box = QMessageBox(QMessageBox.Icon.Question, title, message, parent=self)
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        box.setDefaultButton(QMessageBox.StandardButton.No)
        return box.exec() == QMessageBox.StandardButton.Yes

    def review(self, install_requested: bool) -> None:
        if self.selection.count:
            ReviewDialog(self.selection.applications(), self, install_requested).exec()

    def refresh_catalogue(self) -> None:
        try:
            catalogue = self._reload_catalogue()
        except CatalogueError as error:
            self.warn("Refresh failed", f"The previous catalogue is still in use.\n\n{error}")
            return
        dropped = self.selection.replace_catalogue(catalogue)
        self.catalogue = catalogue
        self.grid.populate(catalogue)
        self.view.populate(catalogue)
        self._show_catalogue()
        if dropped:
            self.warn(
                "Selection changed",
                "These applications changed or were removed and are no longer selected:\n\n"
                + "\n".join(dropped),
            )
        self.show_load_problems()

    def show_load_problems(self) -> None:
        if self.catalogue.problems:
            self.warn("Some catalogue entries were rejected", "\n".join(self.catalogue.problems))

    def warn(self, title: str, message: str) -> None:
        box = QMessageBox(QMessageBox.Icon.Warning, title, message, parent=self)
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.exec()

    def show_about(self) -> None:
        QMessageBox.about(
            self,
            "About",
            f"<b>{html.escape(APP_NAME)}</b><br>Version {__version__}<br>"
            f"Catalogue {html.escape(self.catalogue.version)}<br><br>"
            "Phase 1 preview: selection and review only. "
            "This build does not download or install software.",
        )

    # --- view state ------------------------------------------------------

    def _show_catalogue(self) -> None:
        catalogue = self.catalogue
        self.catalogue_label.setText(
            f"Catalogue {catalogue.version}: {len(catalogue.applications)} applications"
        )
        self.mock_label.setVisible(catalogue.is_mock)
        count = len(catalogue.problems)
        self.problems_label.setText(
            f"{count} problem{'s' if count != 1 else ''} found while loading"
        )
        self.problems_label.setToolTip("\n".join(catalogue.problems))
        self.problems_label.setVisible(count > 0)

        previous = self.category_filter.currentText()
        self.category_filter.blockSignals(True)
        self.category_filter.clear()
        self.category_filter.addItems((ALL_CATEGORIES, *catalogue.categories))
        self.category_filter.setCurrentIndex(max(0, self.category_filter.findText(previous)))
        self.category_filter.blockSignals(False)

        menu = QMenu(self)
        for profile in catalogue.profiles:
            action = menu.addAction(profile.name.replace("&", "&&"))
            action.triggered.connect(lambda _=False, p=profile: self.apply_profile(p))
        self.profile_button.setMenu(menu)
        self.profile_button.setEnabled(bool(catalogue.profiles))

        self._apply_filter()
        self._update_actions()

    def _apply_filter(self, *_args) -> None:
        # Index 0 is "All categories".
        category = (
            self.category_filter.currentText() if self.category_filter.currentIndex() > 0 else None
        )
        self.grid.apply_filter(self.search.text(), category)
        self.view.apply_filter(self.search.text(), category)

    def _selection_updated(self) -> None:
        self.grid.refresh()
        self.view.refresh()
        self._update_actions()

    def _update_actions(self) -> None:
        count = self.selection.count
        self.count_label.setText(f"Selected: {count}")
        self.install_button.setText(
            f"Install Selected ({count})" if count else "Install Selected"
        )
        for button in (self.clear_button, self.review_button, self.install_button):
            button.setEnabled(count > 0)


def _named_label(style_name: str, text: str = "") -> QLabel:
    label = QLabel(text)
    label.setObjectName(style_name)
    label.setTextFormat(Qt.TextFormat.PlainText)
    return label
