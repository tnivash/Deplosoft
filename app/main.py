"""Application entry point: python -m app.main"""
from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication, QMessageBox

from app import APP_NAME, __version__
from app.bootstrap import config_dir
from app.core.catalogue_service import CatalogueError, load_catalogue
from app.ui.main_window import MainWindow
from app.ui.theme import apply_theme


def main() -> int:
    qt_app = QApplication(sys.argv)
    qt_app.setApplicationName(APP_NAME)
    qt_app.setApplicationVersion(__version__)
    apply_theme(qt_app)

    directory = config_dir()
    try:
        catalogue = load_catalogue(directory)
    except CatalogueError as error:
        QMessageBox.critical(None, APP_NAME, f"The software catalogue could not be loaded.\n\n{error}")
        return 1

    window = MainWindow(catalogue, lambda: load_catalogue(directory))
    window.show()
    window.show_load_problems()
    return qt_app.exec()


if __name__ == "__main__":
    sys.exit(main())
