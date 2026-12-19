"""Graphical interface: main window and recipe form (PySide6)."""

from html import escape

from PySide6.QtCore import QStringListModel, Qt
from PySide6.QtWidgets import (
    QCompleter, QDialog, QFormLayout, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QListWidget, QMainWindow, QMessageBox, QPlainTextEdit,
    QPushButton, QSpinBox, QSplitter, QTableWidget, QTableWidgetItem,
    QStyledItemDelegate, QTabWidget, QTextBrowser, QVBoxLayout, QWidget,
)

import logic
import styles

GAP = "<p class='gap'>&nbsp;</p>"  # space between cards


def make_button(text, action, kind=""):
    """Kinds with their own look in styles.py: primary, danger and round."""
    b = QPushButton(text)
    b.setProperty("kind", kind)
    b.setAutoDefault(False)  # so Enter doesn't press buttons while editing a cell
    b.clicked.connect(lambda: action())
    return b


def row_layout(*widgets):
    layout = QHBoxLayout()
    for widget in widgets:
        layout.addWidget(widget)
    layout.addStretch()
    return layout


def servings_spin_box(value=2):
    spin_box = QSpinBox()
    spin_box.setRange(1, 8)
    spin_box.setValue(value)
    spin_box.setButtonSymbols(QSpinBox.NoButtons)
    spin_box.setAlignment(Qt.AlignCenter)
    spin_box.setFixedSize(48, 38)
    return spin_box


def with_buttons(spin_box):
    """Put − and + buttons around the servings box."""
    group = QWidget()
    layout = QHBoxLayout(group)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(6)
    minus = make_button("−", spin_box.stepDown, "round")
    plus = make_button("+", spin_box.stepUp, "round")
    minus.setAccessibleName("Fewer servings")
    plus.setAccessibleName("More servings")
    for widget in (minus, spin_box, plus):
        widget.setFixedHeight(38)
        layout.addWidget(widget)
    layout.addStretch()
    return group


def text_view():
    """Read-only text box with the recipe styles."""
    text = QTextBrowser()
    text.document().setDefaultStyleSheet(styles.DOCUMENT)
    text.document().setDocumentMargin(24)
    return text


def capitalize_first(name):
    return name[:1].upper() + name[1:]


def add_completer(field, names):
    """Suggest ingredients already in use while typing."""
    completer = QCompleter(field)
    completer.setModel(QStringListModel(names, completer))
    completer.setCaseSensitivity(Qt.CaseInsensitive)
    completer.setFilterMode(Qt.MatchContains)
    field.setCompleter(completer)


def warn_invalid_quantity(parent, ingredient):
    QMessageBox.warning(
        parent, "Invalid quantity",
        f"I can't read the quantity for “{ingredient}”. Enter a number and, "
        "if needed, a unit (“150 g”, “0.5 l”, “8”), or leave it empty.",
    )


class IngredientDelegate(QStyledItemDelegate):
    """Table cell with autocompletion."""

    def __init__(self, parent, names):
        super().__init__(parent)
        self.names = names

    def createEditor(self, parent, option, index):
        field = QLineEdit(parent)
        add_completer(field, self.names)
        return field


class RecipeDialog(QDialog):
    """Form to add or edit a recipe; the result is left in self.recipe."""

    def __init__(self, parent, known_names, recipe=None):
        super().__init__(parent)
        self.setWindowTitle("Edit recipe" if recipe else "Add recipe")
        self.resize(680, 760)
        self.recipe = recipe
        self.known_names = known_names  # ingredient names already in use

        self.name = QLineEdit()
        self.servings = servings_spin_box()
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Ingredient", "Quantity (optional)"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.setColumnWidth(1, 180)
        self.table.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.table.horizontalHeader().setHighlightSections(False)
        self.table.setMinimumHeight(230)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(38)
        self.table.setItemDelegateForColumn(0, IngredientDelegate(self, known_names))
        self.steps = QPlainTextEdit()
        self.steps.setPlaceholderText("One step per line")
        self.notes = QPlainTextEdit()
        self.notes.setMaximumHeight(100)

        ingredients = QVBoxLayout()
        ingredients.addWidget(self.table)
        ingredients.addLayout(row_layout(
            make_button("Add ingredient", self.add_ingredient_row),
            make_button("Remove ingredient", self.remove_ingredient_row),
        ))
        form = QFormLayout(self)
        form.setContentsMargins(24, 24, 24, 24)
        form.setSpacing(14)
        form.addRow("Name", self.name)
        form.addRow("Servings", with_buttons(self.servings))
        form.addRow("Ingredients", ingredients)
        form.addRow("Steps", self.steps)
        form.addRow("Notes", self.notes)
        form.addRow(row_layout(
            make_button("Save", self.save, "primary"), make_button("Cancel", self.reject)
        ))

        if recipe:
            self.name.setText(recipe["name"])
            self.servings.setValue(recipe["base_servings"])
            for i in recipe["ingredients"]:
                self.append_row(i["name"], logic.editable_quantity(i))
            self.steps.setPlainText("\n".join(recipe["steps"]))
            self.notes.setPlainText(recipe["notes"])
        else:
            self.append_row()

    def append_row(self, *texts):
        number = self.table.rowCount()
        self.table.insertRow(number)
        for column, text in enumerate(texts or ("", "")):
            self.table.setItem(number, column, QTableWidgetItem(text))

    def add_ingredient_row(self):
        self.append_row()
        self.table.setCurrentCell(self.table.rowCount() - 1, 0)
        self.table.editItem(self.table.currentItem())

    def remove_ingredient_row(self):
        self.table.removeRow(self.table.currentRow())

    def save(self):
        name = self.name.text().strip()
        if not name:
            QMessageBox.warning(self, "Missing name", "Enter a name for the recipe.")
            return
        ingredients = []
        keys = set()
        for number in range(self.table.rowCount()):
            ingredient, quantity = (
                self.table.item(number, c).text().strip() for c in range(2)
            )
            if not (ingredient or quantity):
                continue
            ingredient = logic.standardize(ingredient, self.known_names)
            if not ingredient:
                QMessageBox.warning(
                    self, "Missing ingredient",
                    f"Row {number + 1} has no ingredient name.",
                )
                return
            key = logic.normalize(ingredient)
            if key in keys:
                QMessageBox.warning(
                    self, "Repeated ingredient",
                    f"“{ingredient}” appears more than once. Put it in a single row "
                    "and explain in the steps how it is divided.",
                )
                return
            keys.add(key)
            try:
                quantity, unit = logic.parse_quantity(quantity)
            except ValueError:
                warn_invalid_quantity(self, ingredient)
                return
            ingredients.append(
                {"name": ingredient, "quantity": quantity, "unit": unit}
            )
        self.recipe = {
            "name": name,
            "base_servings": self.servings.value(),
            "ingredients": ingredients,
            "steps": [p.strip() for p in self.steps.toPlainText().splitlines() if p.strip()],
            "notes": self.notes.toPlainText().strip(),
        }
        self.accept()


class MainWindow(QMainWindow):
    """Receives the data and the functions used to save it."""

    def __init__(self, recipes, groceries, save_recipes, save_groceries):
        super().__init__()
        self.save_recipes = save_recipes
        self.save_groceries = save_groceries
        self.recipes = recipes
        self.groceries = groceries
        self.setWindowTitle("cooking-log")
        self.resize(1040, 720)

        tabs = QTabWidget()
        tabs.addTab(self.create_recipes_tab(), "Recipes")
        tabs.addTab(self.create_groceries_tab(), "Groceries")
        self.suggestions = text_view()
        page = QWidget()
        column = QVBoxLayout(page)
        column.setContentsMargins(20, 20, 20, 20)
        column.addWidget(self.suggestions)
        tabs.addTab(page, "What can I cook?")
        self.setCentralWidget(tabs)

        self.refresh_recipes()
        self.refresh_groceries()

    # --- Recipes tab ---

    def create_recipes_tab(self):
        self.recipe_list = QListWidget()
        self.recipe_list.setWordWrap(True)
        self.recipe_list.currentRowChanged.connect(self.recipe_selected)
        self.servings = servings_spin_box()
        self.servings.valueChanged.connect(self.show_recipe)
        self.details = text_view()
        self.servings_control = with_buttons(self.servings)
        self.cooked_button = make_button("Cooked", self.cook, "primary")
        self.cooked_button.setToolTip("Subtract the ingredients used from your groceries")
        self.edit_button = make_button("Edit", self.edit_recipe)
        self.delete_button = make_button("Delete", self.delete_recipe, "danger")

        left = QWidget()
        column = QVBoxLayout(left)
        column.setContentsMargins(20, 20, 8, 20)
        column.setSpacing(12)
        column.addWidget(self.recipe_list)
        column.addWidget(make_button("Add recipe", self.add_recipe, "primary"))

        toolbar = row_layout(QLabel("Servings"), self.servings_control)
        toolbar.addWidget(self.cooked_button)
        toolbar.addWidget(self.edit_button)
        toolbar.addWidget(self.delete_button)
        right = QWidget()
        column = QVBoxLayout(right)
        column.setContentsMargins(8, 20, 20, 20)
        column.setSpacing(12)
        column.addLayout(toolbar)
        column.addWidget(self.details)

        splitter = QSplitter(Qt.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setSizes([340, 700])
        splitter.setStretchFactor(1, 1)
        return splitter

    def refresh_recipes(self, selection=0):
        self.recipe_list.clear()
        self.recipe_list.addItems([r["name"] for r in self.recipes])
        self.recipe_list.setCurrentRow(min(selection, len(self.recipes) - 1))
        self.recipe_selected()
        self.refresh_suggestions()

    def current_recipe(self):
        number = self.recipe_list.currentRow()
        return self.recipes[number] if number >= 0 else None

    def recipe_selected(self):
        """Selecting a recipe goes back to its base servings."""
        recipe = self.current_recipe()
        for widget in (
            self.servings_control, self.cooked_button, self.edit_button, self.delete_button
        ):
            widget.setEnabled(recipe is not None)
        if recipe:
            self.servings.setValue(recipe["base_servings"])
        self.show_recipe()

    def show_recipe(self):
        recipe = self.current_recipe()
        if not recipe:
            self.details.setHtml(
                "<p class='muted'>No recipes yet. Click “Add recipe” to create one.</p>"
            )
            return
        html = f"<p class='title'>{escape(recipe['name'])}</p>"
        html += "<p class='section'>Ingredients</p><table>"
        for i in logic.scale(recipe, self.servings.value()):
            html += (
                f"<tr><td class='name'>{escape(capitalize_first(i['name']))}</td>"
                f"<td class='quantity'>{escape(logic.format_quantity(i))}</td></tr>"
            )
        html += "</table><p class='section'>Steps</p><table>"
        for number, step in enumerate(recipe["steps"], 1):
            html += f"<tr><td class='number'>{number}</td><td>{escape(step)}</td></tr>"
        html += "</table>"
        if recipe["notes"]:
            notes = escape(recipe["notes"]).replace("\n", "<br>")
            html += "<p class='section'>Notes</p>" + self.card(notes)
        self.details.setHtml(html)

    @staticmethod
    def card(content):
        """Box with a colored background."""
        return f"<table class='card' width='100%'><tr><td>{content}</td></tr></table>"

    def known_names(self, edited=None):
        """Names already in use, except in the edited recipe, so it can be corrected."""
        other_recipes = [r for r in self.recipes if r is not edited]
        return logic.ingredient_names(other_recipes, self.groceries)

    def recipes_changed(self, selection):
        self.save_recipes(self.recipes)
        self.refresh_recipes(selection)

    def add_recipe(self):
        dialog = RecipeDialog(self, self.known_names())
        if dialog.exec():
            self.recipes.append(dialog.recipe)
            self.recipes_changed(len(self.recipes) - 1)

    def edit_recipe(self):
        number = self.recipe_list.currentRow()
        recipe = self.recipes[number]
        dialog = RecipeDialog(self, self.known_names(recipe), recipe)
        if dialog.exec():
            self.recipes[number] = dialog.recipe
            self.recipes_changed(number)

    def delete_recipe(self):
        number = self.recipe_list.currentRow()
        name = self.recipes[number]["name"]
        answer = QMessageBox.question(self, "Delete recipe", f"Delete “{name}”?")
        if answer == QMessageBox.StandardButton.Yes:
            del self.recipes[number]
            self.recipes_changed(number)

    def cook(self):
        """Show what will be subtracted from the groceries and, if accepted, do it."""
        recipe, servings = self.current_recipe(), self.servings.value()
        groceries, changes, not_subtracted = logic.cook(recipe, servings, self.groceries)
        details = ""
        if changes:
            details += "<p>To be subtracted from your groceries:</p><ul>"
            for before, after in changes:
                remaining = logic.format_quantity(after) if after else "used up"
                name = capitalize_first(before["name"])
                line = f"{name}: {logic.format_quantity(before)} → {remaining}"
                details += f"<li>{escape(line)}</li>"
            details += "</ul>"
        else:
            details += "<p>There is nothing to subtract from your groceries.</p>"
        if not_subtracted:
            details += (
                "<p>Not subtracted (not in your groceries, no quantity, or a "
                f"different unit): {escape(', '.join(not_subtracted))}.</p>"
            )
        serving_word = "serving" if servings == 1 else "servings"
        message = QMessageBox(self)
        message.setWindowTitle("Cooked")
        message.setTextFormat(Qt.RichText)
        message.setText(f"<b>{escape(recipe['name'])}</b>, {servings} {serving_word}{details}")
        if not changes:
            message.exec()
            return
        subtract_button = message.addButton("Subtract", QMessageBox.AcceptRole)
        subtract_button.setProperty("kind", "primary")
        subtract_button.style().polish(subtract_button)  # apply the style to an existing button
        message.addButton("Cancel", QMessageBox.RejectRole)
        message.exec()
        if message.clickedButton() is subtract_button:
            self.groceries = groceries
            self.save_groceries(self.groceries)
            self.refresh_groceries()

    # --- Groceries tab ---

    def create_groceries_tab(self):
        self.table = QTableWidget(0, 2)
        self.table.setObjectName("groceries")
        self.table.setHorizontalHeaderLabels(["Ingredient", "Quantity"])
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        header.setHighlightSections(False)
        self.table.setColumnWidth(1, 220)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(42)
        self.table.setShowGrid(False)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.itemChanged.connect(self.quantity_edited)

        self.new_name = QLineEdit()
        self.new_name.setPlaceholderText("Enter an ingredient")
        add_completer(self.new_name, [])
        self.new_quantity = QLineEdit()
        self.new_quantity.setPlaceholderText("Quantity (optional)")
        self.new_quantity.setFixedWidth(200)
        # Enter goes from the name to the quantity, and from there it adds.
        self.new_name.returnPressed.connect(self.new_quantity.setFocus)
        self.new_quantity.returnPressed.connect(self.add_ingredient)

        input_row = QHBoxLayout()
        input_row.addWidget(self.new_name)
        input_row.addWidget(self.new_quantity)
        input_row.addWidget(make_button("Add", self.add_ingredient, "primary"))
        page = QWidget()
        column = QVBoxLayout(page)
        column.setContentsMargins(20, 20, 20, 20)
        column.setSpacing(12)
        column.addLayout(input_row)
        column.addWidget(self.table)
        footer = QHBoxLayout()
        hint = QLabel(
            "Double-click a quantity to change it. "
            "Water, salt and pepper are assumed to be available."
        )
        hint.setProperty("kind", "muted")
        footer.addWidget(hint)
        footer.addStretch()
        footer.addWidget(make_button("Remove selected", self.remove_ingredient))
        column.addLayout(footer)
        return page

    def refresh_groceries(self):
        self.groceries.sort(key=lambda i: logic.normalize(i["name"]))
        self.table.blockSignals(True)  # filling the table is not editing it
        self.table.setRowCount(len(self.groceries))
        for number, ingredient in enumerate(self.groceries):
            name = QTableWidgetItem(capitalize_first(ingredient["name"]))
            name.setFlags(name.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(number, 0, name)
            quantity = QTableWidgetItem(logic.editable_quantity(ingredient))
            self.table.setItem(number, 1, quantity)
        self.table.blockSignals(False)
        self.refresh_suggestions()

    def add_ingredient(self):
        """Add the ingredient or, if already there, update its quantity."""
        name = logic.standardize(self.new_name.text(), self.known_names())
        if not name:
            self.new_name.setFocus()
            return
        try:
            quantity, unit = logic.parse_quantity(self.new_quantity.text())
        except ValueError:
            warn_invalid_quantity(self, name)
            return
        new_ingredient = {"name": name, "quantity": quantity, "unit": unit}
        key = logic.normalize(name)
        for number, ingredient in enumerate(self.groceries):
            if logic.normalize(ingredient["name"]) == key:
                if self.new_quantity.text().strip():
                    self.groceries[number] = new_ingredient
                else:
                    new_ingredient = ingredient  # no new quantity: keep the old one
                break
        else:
            self.groceries.append(new_ingredient)
        self.save_groceries(self.groceries)
        self.refresh_groceries()
        self.table.selectRow(self.groceries.index(new_ingredient))
        self.new_name.clear()
        self.new_quantity.clear()
        self.new_name.setFocus()

    def quantity_edited(self, cell):
        """A quantity was edited in the table."""
        ingredient = self.groceries[cell.row()]
        try:
            quantity, unit = logic.parse_quantity(cell.text())
        except ValueError:
            warn_invalid_quantity(self, ingredient["name"])
        else:
            ingredient.update(quantity=quantity, unit=unit)
            self.save_groceries(self.groceries)
            self.refresh_suggestions()
        self.table.blockSignals(True)
        cell.setText(logic.editable_quantity(ingredient))
        self.table.blockSignals(False)

    def remove_ingredient(self):
        number = self.table.currentRow()
        if number >= 0:
            del self.groceries[number]
            self.save_groceries(self.groceries)
            self.refresh_groceries()

    # --- What can I cook? tab ---

    @staticmethod
    def card_title(recipe):
        servings = recipe["base_servings"]
        return (
            f"<p class='recipe'>{escape(recipe['name'])}</p>"
            f"<p class='muted'>For {servings} {'serving' if servings == 1 else 'servings'}</p>"
        )

    def refresh_suggestions(self):
        ready, almost = logic.what_can_i_cook(self.recipes, self.groceries)
        html = "<p class='title'>Ready to cook</p>" + GAP
        for recipe in ready:
            html += self.card(self.card_title(recipe)) + GAP
        if not ready:
            html += "<p class='muted'>No recipes match your groceries.</p>"
        html += GAP + "<p class='title'>Almost ready</p>" + GAP
        for recipe, missing in almost:
            html += self.card(
                self.card_title(recipe)
                + f"<p class='missing'>Missing: {escape(', '.join(missing))}</p>"
            ) + GAP
        if not almost:
            html += (
                f"<p class='muted'>No recipes are missing {logic.MAX_MISSING} "
                "ingredients or fewer.</p>"
            )
        self.suggestions.setHtml(html)
        # Recipes or groceries have changed: update the autocompletion too.
        self.new_name.completer().model().setStringList(self.known_names())
