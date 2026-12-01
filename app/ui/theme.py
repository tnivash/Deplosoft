"""One light theme for the whole application.

Fusion plus an explicit palette looks the same on Windows and macOS and does
not follow the system's dark mode. The style sheet is a Python string so the
packaged build has no extra data file. Colours follow the project blueprint.
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

NAVY = "#17324D"
BLUE = "#2563A8"
BLUE_HOVER = "#1E548F"
BLUE_PRESSED = "#184674"
PALE = "#E8F1F9"
BACKGROUND = "#F4F6F9"
SURFACE = "#FFFFFF"
STRIPE = "#F7F9FC"
BORDER = "#D3DCE6"
TEXT = "#1F2A37"
MUTED = "#556274"
DISABLED_TEXT = "#9AA5B3"
DISABLED_SURFACE = "#EBEEF2"
SUCCESS_TEXT = "#17603A"
SUCCESS_SURFACE = "#DFF3E7"
WARNING_TEXT = "#855000"
WARNING_SURFACE = "#FFF1D2"
WARNING_BORDER = "#EBCB87"

STYLE_SHEET = f"""
QMainWindow, QDialog {{ background: {BACKGROUND}; }}

QFrame#header {{ background: {NAVY}; }}
QLabel#title {{ color: white; font-size: 21px; font-weight: 700; }}
QLabel#version {{ color: #B9CCE0; font-size: 13px; }}
QLabel#pill, QLabel#warningPill {{
    border-radius: 10px; padding: 3px 10px; font-size: 12px;
}}
QLabel#pill {{ background: #29486A; color: #E6EEF7; }}
QLabel#warningPill {{ background: {WARNING_SURFACE}; color: {WARNING_TEXT}; font-weight: 600; }}

QFrame#footer {{ background: {SURFACE}; border-top: 1px solid {BORDER}; }}
QLabel#count {{
    background: {PALE}; color: {NAVY}; border-radius: 6px;
    padding: 7px 12px; font-weight: 700;
}}

QLineEdit {{
    background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 6px;
    padding: 7px 10px; min-height: 18px;
}}
QLineEdit:focus {{ border: 1px solid {BLUE}; }}

QPushButton {{
    background: {SURFACE}; color: {NAVY}; border: 1px solid #B9C6D5;
    border-radius: 6px; padding: 7px 16px; min-height: 18px; font-weight: 600;
}}
QPushButton:hover {{ background: {PALE}; border-color: {BLUE}; }}
QPushButton:pressed {{ background: #D5E5F4; }}
QPushButton:focus {{ border: 1px solid {BLUE}; }}
QPushButton:disabled {{
    background: {DISABLED_SURFACE}; color: {DISABLED_TEXT}; border-color: #E0E5EB;
}}
QPushButton#primary {{
    background: {BLUE}; color: white; border-color: {BLUE};
    font-size: 15px; padding: 9px 22px; min-width: 190px;
}}
QPushButton#primary:hover {{ background: {BLUE_HOVER}; border-color: {BLUE_HOVER}; }}
QPushButton#primary:pressed {{ background: {BLUE_PRESSED}; }}
QPushButton#primary:focus {{ border: 1px solid {NAVY}; }}
QPushButton#primary:disabled {{
    background: {DISABLED_SURFACE}; color: {DISABLED_TEXT}; border-color: #E0E5EB;
}}
QPushButton#menuButton {{ padding-right: 30px; }}
QPushButton#menuButton::menu-indicator {{
    subcontrol-origin: padding; subcontrol-position: center right; right: 10px;
}}

QTreeWidget, QTableWidget {{
    background: {SURFACE}; alternate-background-color: {STRIPE};
    border: 1px solid {BORDER};
}}
QTreeWidget::item:selected {{ background: #D3E5F7; color: {TEXT}; }}
QTableWidget {{ gridline-color: {BORDER}; }}
QHeaderView::section {{
    background: {NAVY}; color: white; border: none;
    border-right: 1px solid #36536F; padding: 8px; font-weight: 600;
}}

QScrollArea#appGrid, QWidget#gridCanvas {{ background: {BACKGROUND}; border: none; }}
QFrame#card {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 8px; }}
QFrame#divider {{ background: {BORDER}; border: none; min-height: 1px; max-height: 1px; }}
QCheckBox#categoryBox {{
    color: {NAVY}; font-size: 15px; font-weight: 700; padding: 3px 4px; spacing: 8px;
}}
QFrame#appRow {{ border-radius: 6px; }}
QFrame#appRow:hover {{ background: {STRIPE}; }}
QFrame#appRow[selected="true"] {{ background: {PALE}; }}
QCheckBox#appBox {{ padding: 6px 0; spacing: 8px; font-size: 13px; }}
QLabel#tag {{
    background: {WARNING_SURFACE}; color: {WARNING_TEXT}; border-radius: 8px;
    padding: 2px 8px; font-size: 11px; font-weight: 600;
}}

QPushButton#segmentLeft, QPushButton#segmentRight {{ border-radius: 0; padding: 7px 14px; }}
QPushButton#segmentLeft {{ border-top-left-radius: 6px; border-bottom-left-radius: 6px; }}
QPushButton#segmentRight {{
    border-top-right-radius: 6px; border-bottom-right-radius: 6px; border-left: none;
}}
QPushButton#segmentLeft:checked, QPushButton#segmentRight:checked {{
    background: {NAVY}; color: white; border-color: {NAVY};
}}

QLabel#heading {{ color: {NAVY}; font-size: 17px; font-weight: 700; }}
QLabel#notice {{
    background: {WARNING_SURFACE}; color: {WARNING_TEXT};
    border: 1px solid {WARNING_BORDER}; border-radius: 6px;
    padding: 10px 12px; font-weight: 600;
}}
QLabel#attention {{
    background: {SURFACE}; border: 1px solid {BORDER};
    border-left: 4px solid #D99A25; border-radius: 4px; padding: 10px 12px;
}}
QLabel#muted {{ color: {MUTED}; }}
"""


def apply_theme(app: QApplication) -> None:
    hints = app.styleHints()
    if hasattr(hints, "setColorScheme"):  # Qt 6.8+; affects this application only
        hints.setColorScheme(Qt.ColorScheme.Light)
    app.setStyle("Fusion")
    # Start from Fusion's own palette so unset roles do not come from the system theme.
    palette = app.style().standardPalette()
    roles = QPalette.ColorRole
    for role, colour in (
        (roles.Window, BACKGROUND), (roles.WindowText, TEXT), (roles.Base, SURFACE),
        (roles.AlternateBase, STRIPE), (roles.Text, TEXT), (roles.Button, SURFACE),
        (roles.ButtonText, TEXT), (roles.Highlight, BLUE), (roles.HighlightedText, "#FFFFFF"),
        (roles.ToolTipBase, SURFACE), (roles.ToolTipText, TEXT),
        (roles.PlaceholderText, MUTED), (roles.Light, "#FFFFFF"), (roles.Midlight, PALE),
        (roles.Mid, BORDER), (roles.Dark, "#9FADBD"), (roles.Shadow, "#6B7888"),
        (roles.Link, BLUE),
    ):
        palette.setColor(role, QColor(colour))
    if hasattr(roles, "Accent"):  # Qt 6.6+
        palette.setColor(roles.Accent, QColor(BLUE))
    for role in (roles.WindowText, roles.Text, roles.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor(DISABLED_TEXT))
    app.setPalette(palette)
    app.setStyleSheet(STYLE_SHEET)
