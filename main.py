"""Punto de entrada de cooking-log: carga los datos y abre la ventana."""

import sys

from PySide6.QtWidgets import QApplication, QMessageBox

import storage
import styles
from gui import Ventana


def main():
    app = QApplication(sys.argv)
    styles.aplicar(app)
    try:
        recetas = storage.cargar_recetas()
        despensa = storage.cargar_despensa()
    except ValueError as error:
        # Salir sin tocar el archivo, para poder corregirlo a mano.
        QMessageBox.critical(None, "Data error", str(error))
        return 1
    ventana = Ventana(
        recetas, despensa, storage.guardar_recetas, storage.guardar_despensa
    )
    ventana.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
