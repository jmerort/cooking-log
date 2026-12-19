"""Entry point of cooking-log: loads the data and opens the window."""

import sys

from PySide6.QtWidgets import QApplication, QMessageBox

import storage
import styles
from gui import MainWindow


def main():
    app = QApplication(sys.argv)
    styles.apply(app)
    try:
        recipes = storage.load_recipes()
        groceries = storage.load_groceries()
    except ValueError as error:
        # Quit without touching the file, so it can be fixed by hand.
        QMessageBox.critical(None, "Data error", str(error))
        return 1
    window = MainWindow(
        recipes, groceries, storage.save_recipes, storage.save_groceries
    )
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
