"""Estética de la app: colores y estilos, como una hoja CSS."""

from PySide6.QtCore import Qt

TEXTO = "#22291f"
SUAVE = "#66705f"
FONDO = "#eff2ea"
BORDE = "#d5dbcd"
OLIVA = "#4d6b2c"
OLIVA_OSCURO = "#3c5521"
OLIVA_CLARO = "#e0e9d2"
TOMATE = "#b5371f"

WIDGETS = f"""
QWidget {{ color: {TEXTO}; font-size: 11pt; }}
QMainWindow, QDialog, QTabWidget > QWidget {{ background: {FONDO}; }}

QTabWidget::pane {{ border: none; border-top: 1px solid {BORDE}; }}
QTabBar::tab {{
    padding: 12px 20px; color: {SUAVE};
    border: none; border-bottom: 3px solid transparent;
}}
QTabBar::tab:hover {{ color: {TEXTO}; }}
QTabBar::tab:selected {{ color: {OLIVA}; border-bottom-color: {OLIVA}; }}

QListWidget, QTextBrowser, QLineEdit, QPlainTextEdit, QTableWidget, QSpinBox {{
    background: white; border: 1px solid {BORDE}; border-radius: 8px;
    selection-background-color: {OLIVA_CLARO}; selection-color: {TEXTO};
}}
QLineEdit, QPlainTextEdit, QSpinBox {{ padding: 7px; }}
QLineEdit:focus, QPlainTextEdit:focus, QSpinBox:focus,
QListWidget:focus, QTableWidget:focus {{ border-color: {OLIVA}; }}

QListWidget {{ padding: 6px; outline: none; }}
QListWidget::item {{ padding: 10px; border-radius: 6px; color: {TEXTO}; }}
QListWidget::item:hover {{ background: {FONDO}; }}
QListWidget::item:selected {{ background: {OLIVA_CLARO}; }}

QTableWidget {{ gridline-color: {BORDE}; padding: 4px; }}
QTableWidget QLineEdit {{ border-radius: 0; padding: 2px; }}
QTableWidget#despensa::item {{ padding-left: 8px; }}
QTableWidget#despensa QHeaderView::section {{ padding-left: 11px; }}
QHeaderView::section {{
    background: white; color: {SUAVE}; padding: 7px 3px;
    border: none; border-bottom: 1px solid {BORDE};
}}

QPushButton {{
    background: white; border: 1px solid {BORDE}; border-radius: 8px;
    padding: 8px 16px;
}}
QPushButton:hover {{ background: {OLIVA_CLARO}; }}
QPushButton:focus {{ border-color: {OLIVA}; }}
QPushButton:disabled {{ color: #a3ab9c; }}
QPushButton[tipo="principal"] {{ background: {OLIVA}; border-color: {OLIVA}; color: white; }}
QPushButton[tipo="principal"]:hover, QPushButton[tipo="principal"]:focus {{
    background: {OLIVA_OSCURO};
}}
QPushButton[tipo="peligro"]:enabled {{ color: {TOMATE}; }}
QPushButton[tipo="redondo"] {{ padding: 7px 0; min-width: 34px; max-width: 34px; }}

QLabel[tipo="suave"] {{ color: {SUAVE}; }}
QScrollBar:vertical {{ background: transparent; width: 12px; margin: 6px 3px; }}
QScrollBar::handle:vertical {{ background: {BORDE}; border-radius: 3px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {SUAVE}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QSplitter::handle {{ background: transparent; }}
"""

# Qt solo admite una parte de CSS dentro de los textos.
DOCUMENTO = f"""
p {{ margin: 0; }}
.titulo {{ font-size: 18pt; font-weight: 600; margin-bottom: 10px; }}
.seccion {{ font-size: 12pt; font-weight: 600; color: {OLIVA}; margin: 20px 0 6px 0; }}
.receta {{ font-size: 12pt; font-weight: 600; }}
.hueco {{ font-size: 6pt; }}
td {{ padding: 5px 0; }}
.nombre {{ padding-right: 40px; }}
.cantidad {{ font-weight: 600; }}
.numero {{ font-weight: 600; color: {OLIVA}; padding-right: 14px; }}
.suave {{ color: {SUAVE}; }}
.falta {{ color: {TOMATE}; }}
.ficha {{ background-color: {FONDO}; }}
.ficha td {{ padding: 12px 16px; }}
"""


def aplicar(app):
    app.setStyle("Fusion")  # mismo aspecto en cualquier escritorio
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    app.setStyleSheet(WIDGETS)
