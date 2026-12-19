"""Look of the app: colors and styles, like a CSS sheet."""

from PySide6.QtCore import Qt

TEXT = "#22291f"
MUTED = "#66705f"
BACKGROUND = "#eff2ea"
BORDER = "#d5dbcd"
OLIVE = "#4d6b2c"
OLIVE_DARK = "#3c5521"
OLIVE_LIGHT = "#e0e9d2"
TOMATO = "#b5371f"

WIDGETS = f"""
QWidget {{ color: {TEXT}; font-size: 11pt; }}
QMainWindow, QDialog, QTabWidget > QWidget {{ background: {BACKGROUND}; }}

QTabWidget::pane {{ border: none; border-top: 1px solid {BORDER}; }}
QTabBar::tab {{
    padding: 12px 20px; color: {MUTED};
    border: none; border-bottom: 3px solid transparent;
}}
QTabBar::tab:hover {{ color: {TEXT}; }}
QTabBar::tab:selected {{ color: {OLIVE}; border-bottom-color: {OLIVE}; }}

QListWidget, QTextBrowser, QLineEdit, QPlainTextEdit, QTableWidget, QSpinBox {{
    background: white; border: 1px solid {BORDER}; border-radius: 8px;
    selection-background-color: {OLIVE_LIGHT}; selection-color: {TEXT};
}}
QLineEdit, QPlainTextEdit, QSpinBox {{ padding: 7px; }}
QLineEdit:focus, QPlainTextEdit:focus, QSpinBox:focus,
QListWidget:focus, QTableWidget:focus {{ border-color: {OLIVE}; }}

QListWidget {{ padding: 6px; outline: none; }}
QListWidget::item {{ padding: 10px; border-radius: 6px; color: {TEXT}; }}
QListWidget::item:hover {{ background: {BACKGROUND}; }}
QListWidget::item:selected {{ background: {OLIVE_LIGHT}; }}

QTableWidget {{ gridline-color: {BORDER}; padding: 4px; }}
QTableWidget QLineEdit {{ border-radius: 0; padding: 2px; }}
QTableWidget#groceries::item {{ padding-left: 8px; }}
QTableWidget#groceries QHeaderView::section {{ padding-left: 11px; }}
QHeaderView::section {{
    background: white; color: {MUTED}; padding: 7px 3px;
    border: none; border-bottom: 1px solid {BORDER};
}}

QPushButton {{
    background: white; border: 1px solid {BORDER}; border-radius: 8px;
    padding: 8px 16px;
}}
QPushButton:hover {{ background: {OLIVE_LIGHT}; }}
QPushButton:focus {{ border-color: {OLIVE}; }}
QPushButton:disabled {{ color: #a3ab9c; }}
QPushButton[kind="primary"] {{ background: {OLIVE}; border-color: {OLIVE}; color: white; }}
QPushButton[kind="primary"]:hover, QPushButton[kind="primary"]:focus {{
    background: {OLIVE_DARK};
}}
QPushButton[kind="danger"]:enabled {{ color: {TOMATO}; }}
QPushButton[kind="round"] {{ padding: 7px 0; min-width: 34px; max-width: 34px; }}

QLabel[kind="muted"] {{ color: {MUTED}; }}
QScrollBar:vertical {{ background: transparent; width: 12px; margin: 6px 3px; }}
QScrollBar::handle:vertical {{ background: {BORDER}; border-radius: 3px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {MUTED}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QSplitter::handle {{ background: transparent; }}
"""

# Qt only supports part of CSS inside texts.
DOCUMENT = f"""
p {{ margin: 0; }}
.title {{ font-size: 18pt; font-weight: 600; margin-bottom: 10px; }}
.section {{ font-size: 12pt; font-weight: 600; color: {OLIVE}; margin: 20px 0 6px 0; }}
.recipe {{ font-size: 12pt; font-weight: 600; }}
.gap {{ font-size: 6pt; }}
td {{ padding: 5px 0; }}
.name {{ padding-right: 40px; }}
.quantity {{ font-weight: 600; }}
.number {{ font-weight: 600; color: {OLIVE}; padding-right: 14px; }}
.muted {{ color: {MUTED}; }}
.missing {{ color: {TOMATO}; }}
.card {{ background-color: {BACKGROUND}; }}
.card td {{ padding: 12px 16px; }}
"""


def apply(app):
    app.setStyle("Fusion")  # same look on every desktop
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    app.setStyleSheet(WIDGETS)
