"""Ventana de cooking-log (PySide6)."""

import sys
from html import escape

from PySide6.QtCore import QStringListModel, Qt
from PySide6.QtWidgets import (
    QApplication, QCompleter, QDialog, QFormLayout, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QListWidget, QMainWindow, QMessageBox, QPlainTextEdit,
    QPushButton, QSpinBox, QSplitter, QTableWidget, QTableWidgetItem,
    QStyledItemDelegate, QTabWidget, QTextBrowser, QVBoxLayout, QWidget,
)

import estilo
import logic

HUECO = "<p class='hueco'>&nbsp;</p>"  # separación entre fichas


def boton(texto, accion, tipo=""):
    """Tipos con aspecto propio en estilo.py: principal, peligro y redondo."""
    b = QPushButton(texto)
    b.setProperty("tipo", tipo)
    b.setAutoDefault(False)  # que Intro no pulse botones al editar una celda
    b.clicked.connect(lambda: accion())
    return b


def fila(*widgets):
    layout = QHBoxLayout()
    for widget in widgets:
        layout.addWidget(widget)
    layout.addStretch()
    return layout


def selector_raciones(valor=2):
    selector = QSpinBox()
    selector.setRange(1, 8)
    selector.setValue(valor)
    selector.setButtonSymbols(QSpinBox.NoButtons)
    selector.setAlignment(Qt.AlignCenter)
    selector.setFixedSize(48, 38)
    return selector


def con_botones(selector):
    """Rodea el selector de raciones con botones − y +."""
    grupo = QWidget()
    layout = QHBoxLayout(grupo)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(6)
    menos = boton("−", selector.stepDown, "redondo")
    mas = boton("+", selector.stepUp, "redondo")
    menos.setAccessibleName("Fewer servings")
    mas.setAccessibleName("More servings")
    for widget in (menos, selector, mas):
        widget.setFixedHeight(38)
        layout.addWidget(widget)
    layout.addStretch()
    return grupo


def visor():
    """Cuadro de texto con el estilo de las recetas."""
    texto = QTextBrowser()
    texto.document().setDefaultStyleSheet(estilo.DOCUMENTO)
    texto.document().setDocumentMargin(24)
    return texto


def mayuscula(nombre):
    return nombre[:1].upper() + nombre[1:]


def autocompletar(campo, nombres):
    """Sugiere ingredientes ya usados mientras se escribe."""
    completador = QCompleter(campo)
    completador.setModel(QStringListModel(nombres, completador))
    completador.setCaseSensitivity(Qt.CaseInsensitive)
    completador.setFilterMode(Qt.MatchContains)
    campo.setCompleter(completador)


def avisar_cantidad(padre, ingrediente):
    QMessageBox.warning(
        padre, "Invalid quantity",
        f"I can't read the quantity for “{ingrediente}”. Enter a number and, "
        "if needed, a unit (“150 g”, “0.5 l”, “8”), or leave it empty.",
    )


class EditorIngrediente(QStyledItemDelegate):
    """Celda de la tabla con autocompletado."""

    def __init__(self, padre, nombres):
        super().__init__(padre)
        self.nombres = nombres

    def createEditor(self, padre, opciones, indice):
        campo = QLineEdit(padre)
        autocompletar(campo, self.nombres)
        return campo


class DialogoReceta(QDialog):
    """Formulario para añadir o editar; el resultado queda en self.receta."""

    def __init__(self, padre, conocidos, receta=None):
        super().__init__(padre)
        self.setWindowTitle("Edit recipe" if receta else "Add recipe")
        self.resize(680, 760)
        self.receta = receta
        self.conocidos = conocidos  # nombres de ingredientes ya usados

        self.nombre = QLineEdit()
        self.raciones = selector_raciones()
        self.tabla = QTableWidget(0, 2)
        self.tabla.setHorizontalHeaderLabels(["Ingredient", "Quantity (optional)"])
        self.tabla.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tabla.setColumnWidth(1, 180)
        self.tabla.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.tabla.horizontalHeader().setHighlightSections(False)
        self.tabla.setMinimumHeight(230)
        self.tabla.verticalHeader().hide()
        self.tabla.verticalHeader().setDefaultSectionSize(38)
        self.tabla.setItemDelegateForColumn(0, EditorIngrediente(self, conocidos))
        self.pasos = QPlainTextEdit()
        self.pasos.setPlaceholderText("One step per line")
        self.notas = QPlainTextEdit()
        self.notas.setMaximumHeight(100)

        ingredientes = QVBoxLayout()
        ingredientes.addWidget(self.tabla)
        ingredientes.addLayout(fila(
            boton("Add ingredient", self.nueva_fila),
            boton("Remove ingredient", self.quitar_fila),
        ))
        formulario = QFormLayout(self)
        formulario.setContentsMargins(24, 24, 24, 24)
        formulario.setSpacing(14)
        formulario.addRow("Name", self.nombre)
        formulario.addRow("Servings", con_botones(self.raciones))
        formulario.addRow("Ingredients", ingredientes)
        formulario.addRow("Steps", self.pasos)
        formulario.addRow("Notes", self.notas)
        formulario.addRow(fila(
            boton("Save", self.guardar, "principal"), boton("Cancel", self.reject)
        ))

        if receta:
            self.nombre.setText(receta["nombre"])
            self.raciones.setValue(receta["raciones_base"])
            for i in receta["ingredientes"]:
                self.agregar_fila(i["nombre"], logic.escribir_cantidad(i))
            self.pasos.setPlainText("\n".join(receta["pasos"]))
            self.notas.setPlainText(receta["notas"])
        else:
            self.agregar_fila()

    def agregar_fila(self, *textos):
        numero = self.tabla.rowCount()
        self.tabla.insertRow(numero)
        for columna, texto in enumerate(textos or ("", "")):
            self.tabla.setItem(numero, columna, QTableWidgetItem(texto))

    def nueva_fila(self):
        self.agregar_fila()
        self.tabla.setCurrentCell(self.tabla.rowCount() - 1, 0)
        self.tabla.editItem(self.tabla.currentItem())

    def quitar_fila(self):
        self.tabla.removeRow(self.tabla.currentRow())

    def guardar(self):
        nombre = self.nombre.text().strip()
        if not nombre:
            QMessageBox.warning(self, "Missing name", "Enter a name for the recipe.")
            return
        ingredientes = []
        claves = set()
        for numero in range(self.tabla.rowCount()):
            ingrediente, cantidad = (
                self.tabla.item(numero, c).text().strip() for c in range(2)
            )
            if not (ingrediente or cantidad):
                continue
            ingrediente = logic.estandarizar(ingrediente, self.conocidos)
            if not ingrediente:
                QMessageBox.warning(
                    self, "Missing ingredient",
                    f"Row {numero + 1} has no ingredient name.",
                )
                return
            clave = logic.normalizar(ingrediente)
            if clave in claves:
                QMessageBox.warning(
                    self, "Repeated ingredient",
                    f"“{ingrediente}” appears more than once. Put it in a single row "
                    "and explain in the steps how it is divided.",
                )
                return
            claves.add(clave)
            try:
                cantidad, unidad = logic.leer_cantidad(cantidad)
            except ValueError:
                avisar_cantidad(self, ingrediente)
                return
            ingredientes.append(
                {"nombre": ingrediente, "cantidad": cantidad, "unidad": unidad}
            )
        self.receta = {
            "nombre": nombre,
            "raciones_base": self.raciones.value(),
            "ingredientes": ingredientes,
            "pasos": [p.strip() for p in self.pasos.toPlainText().splitlines() if p.strip()],
            "notas": self.notas.toPlainText().strip(),
        }
        self.accept()


class Ventana(QMainWindow):
    def __init__(self, recetas, despensa):
        super().__init__()
        self.recetas = recetas
        self.despensa = despensa
        self.setWindowTitle("cooking-log")
        self.resize(1040, 720)

        pestanas = QTabWidget()
        pestanas.addTab(self.crear_recetas(), "Recipes")
        pestanas.addTab(self.crear_despensa(), "Pantry")
        self.sugerencias = visor()
        pagina = QWidget()
        columna = QVBoxLayout(pagina)
        columna.setContentsMargins(20, 20, 20, 20)
        columna.addWidget(self.sugerencias)
        pestanas.addTab(pagina, "What can I cook?")
        self.setCentralWidget(pestanas)

        self.refrescar_recetas()
        self.refrescar_despensa()

    # --- Pestaña Recetas ---

    def crear_recetas(self):
        self.lista = QListWidget()
        self.lista.setWordWrap(True)
        self.lista.currentRowChanged.connect(self.cambiar_receta)
        self.raciones = selector_raciones()
        self.raciones.valueChanged.connect(self.mostrar_receta)
        self.detalle = visor()
        self.control_raciones = con_botones(self.raciones)
        self.boton_cocinado = boton("Cooked", self.cocinar, "principal")
        self.boton_cocinado.setToolTip("Subtract the ingredients used from the pantry")
        self.boton_editar = boton("Edit", self.editar_receta)
        self.boton_borrar = boton("Delete", self.borrar_receta, "peligro")

        izquierda = QWidget()
        columna = QVBoxLayout(izquierda)
        columna.setContentsMargins(20, 20, 8, 20)
        columna.setSpacing(12)
        columna.addWidget(self.lista)
        columna.addWidget(boton("Add recipe", self.anadir_receta, "principal"))

        barra = fila(QLabel("Servings"), self.control_raciones)
        barra.addWidget(self.boton_cocinado)
        barra.addWidget(self.boton_editar)
        barra.addWidget(self.boton_borrar)
        derecha = QWidget()
        columna = QVBoxLayout(derecha)
        columna.setContentsMargins(8, 20, 20, 20)
        columna.setSpacing(12)
        columna.addLayout(barra)
        columna.addWidget(self.detalle)

        divisor = QSplitter(Qt.Horizontal)
        divisor.setChildrenCollapsible(False)
        divisor.addWidget(izquierda)
        divisor.addWidget(derecha)
        divisor.setSizes([340, 700])
        divisor.setStretchFactor(1, 1)
        return divisor

    def refrescar_recetas(self, seleccion=0):
        self.lista.clear()
        self.lista.addItems([r["nombre"] for r in self.recetas])
        self.lista.setCurrentRow(min(seleccion, len(self.recetas) - 1))
        self.cambiar_receta()
        self.refrescar_sugerencias()

    def receta_actual(self):
        numero = self.lista.currentRow()
        return self.recetas[numero] if numero >= 0 else None

    def cambiar_receta(self):
        """Al cambiar de receta se vuelve a sus raciones originales."""
        receta = self.receta_actual()
        for widget in (
            self.control_raciones, self.boton_cocinado, self.boton_editar, self.boton_borrar
        ):
            widget.setEnabled(receta is not None)
        if receta:
            self.raciones.setValue(receta["raciones_base"])
        self.mostrar_receta()

    def mostrar_receta(self):
        receta = self.receta_actual()
        if not receta:
            self.detalle.setHtml(
                "<p class='suave'>No recipes yet. Click “Add recipe” to create one.</p>"
            )
            return
        html = f"<p class='titulo'>{escape(receta['nombre'])}</p>"
        html += "<p class='seccion'>Ingredients</p><table>"
        for i in logic.escalar(receta, self.raciones.value()):
            html += (
                f"<tr><td class='nombre'>{escape(mayuscula(i['nombre']))}</td>"
                f"<td class='cantidad'>{escape(logic.texto_cantidad(i))}</td></tr>"
            )
        html += "</table><p class='seccion'>Steps</p><table>"
        for numero, paso in enumerate(receta["pasos"], 1):
            html += f"<tr><td class='numero'>{numero}</td><td>{escape(paso)}</td></tr>"
        html += "</table>"
        if receta["notas"]:
            notas = escape(receta["notas"]).replace("\n", "<br>")
            html += "<p class='seccion'>Notes</p>" + self.ficha(notas)
        self.detalle.setHtml(html)

    @staticmethod
    def ficha(contenido):
        """Recuadro con fondo de color."""
        return f"<table class='ficha' width='100%'><tr><td>{contenido}</td></tr></table>"

    def conocidos(self, editada=None):
        """Nombres ya usados; sin contar la receta editada, para poder corregirla."""
        otras = [r for r in self.recetas if r is not editada]
        return logic.catalogo(otras, self.despensa)

    def guardar_recetas(self, seleccion):
        logic.guardar(logic.RECETAS, self.recetas)
        self.refrescar_recetas(seleccion)

    def anadir_receta(self):
        dialogo = DialogoReceta(self, self.conocidos())
        if dialogo.exec():
            self.recetas.append(dialogo.receta)
            self.guardar_recetas(len(self.recetas) - 1)

    def editar_receta(self):
        numero = self.lista.currentRow()
        receta = self.recetas[numero]
        dialogo = DialogoReceta(self, self.conocidos(receta), receta)
        if dialogo.exec():
            self.recetas[numero] = dialogo.receta
            self.guardar_recetas(numero)

    def borrar_receta(self):
        numero = self.lista.currentRow()
        nombre = self.recetas[numero]["nombre"]
        respuesta = QMessageBox.question(self, "Delete recipe", f"Delete “{nombre}”?")
        if respuesta == QMessageBox.StandardButton.Yes:
            del self.recetas[numero]
            self.guardar_recetas(numero)

    def cocinar(self):
        """Enseña lo que se va a restar de la despensa y, si se acepta, lo resta."""
        receta, raciones = self.receta_actual(), self.raciones.value()
        despensa, cambios, sin_descontar = logic.cocinar(receta, raciones, self.despensa)
        detalle = ""
        if cambios:
            detalle += "<p>To be subtracted from the pantry:</p><ul>"
            for antes, despues in cambios:
                queda = logic.texto_cantidad(despues) if despues else "used up"
                linea = f"{mayuscula(antes['nombre'])}: {logic.texto_cantidad(antes)} → {queda}"
                detalle += f"<li>{escape(linea)}</li>"
            detalle += "</ul>"
        else:
            detalle += "<p>There is nothing to subtract from the pantry.</p>"
        if sin_descontar:
            detalle += (
                "<p>Not subtracted (not in the pantry, no quantity, or a "
                f"different unit): {escape(', '.join(sin_descontar))}.</p>"
            )
        racion = "serving" if raciones == 1 else "servings"
        mensaje = QMessageBox(self)
        mensaje.setWindowTitle("Cooked")
        mensaje.setTextFormat(Qt.RichText)
        mensaje.setText(f"<b>{escape(receta['nombre'])}</b>, {raciones} {racion}{detalle}")
        if not cambios:
            mensaje.exec()
            return
        descontar = mensaje.addButton("Subtract", QMessageBox.AcceptRole)
        descontar.setProperty("tipo", "principal")
        descontar.style().polish(descontar)  # aplicar el estilo a un botón ya creado
        mensaje.addButton("Cancel", QMessageBox.RejectRole)
        mensaje.exec()
        if mensaje.clickedButton() is descontar:
            self.despensa = despensa
            logic.guardar(logic.DESPENSA, self.despensa)
            self.refrescar_despensa()

    # --- Pestaña Despensa ---

    def crear_despensa(self):
        self.tabla = QTableWidget(0, 2)
        self.tabla.setObjectName("despensa")
        self.tabla.setHorizontalHeaderLabels(["Ingredient", "Quantity"])
        cabecera = self.tabla.horizontalHeader()
        cabecera.setSectionResizeMode(0, QHeaderView.Stretch)
        cabecera.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        cabecera.setHighlightSections(False)
        self.tabla.setColumnWidth(1, 220)
        self.tabla.verticalHeader().hide()
        self.tabla.verticalHeader().setDefaultSectionSize(42)
        self.tabla.setShowGrid(False)
        self.tabla.setSelectionBehavior(QTableWidget.SelectRows)
        self.tabla.setSelectionMode(QTableWidget.SingleSelection)
        self.tabla.itemChanged.connect(self.cambiar_cantidad)

        self.nuevo = QLineEdit()
        self.nuevo.setPlaceholderText("Enter an ingredient")
        autocompletar(self.nuevo, [])
        self.nueva_cantidad = QLineEdit()
        self.nueva_cantidad.setPlaceholderText("Quantity (optional)")
        self.nueva_cantidad.setFixedWidth(200)
        # Intro pasa del nombre a la cantidad, y de ahí añade.
        self.nuevo.returnPressed.connect(self.nueva_cantidad.setFocus)
        self.nueva_cantidad.returnPressed.connect(self.anadir_ingrediente)

        entrada = QHBoxLayout()
        entrada.addWidget(self.nuevo)
        entrada.addWidget(self.nueva_cantidad)
        entrada.addWidget(boton("Add", self.anadir_ingrediente, "principal"))
        pagina = QWidget()
        columna = QVBoxLayout(pagina)
        columna.setContentsMargins(20, 20, 20, 20)
        columna.setSpacing(12)
        columna.addLayout(entrada)
        columna.addWidget(self.tabla)
        pie = QHBoxLayout()
        aviso = QLabel(
            "Double-click a quantity to change it. "
            "Water, salt and pepper are assumed to be available."
        )
        aviso.setProperty("tipo", "suave")
        pie.addWidget(aviso)
        pie.addStretch()
        pie.addWidget(boton("Remove selected", self.quitar_ingrediente))
        columna.addLayout(pie)
        return pagina

    def refrescar_despensa(self):
        self.despensa.sort(key=lambda i: logic.normalizar(i["nombre"]))
        self.tabla.blockSignals(True)  # rellenar la tabla no es editarla
        self.tabla.setRowCount(len(self.despensa))
        for numero, ingrediente in enumerate(self.despensa):
            nombre = QTableWidgetItem(mayuscula(ingrediente["nombre"]))
            nombre.setFlags(nombre.flags() & ~Qt.ItemIsEditable)
            self.tabla.setItem(numero, 0, nombre)
            cantidad = QTableWidgetItem(logic.escribir_cantidad(ingrediente))
            self.tabla.setItem(numero, 1, cantidad)
        self.tabla.blockSignals(False)
        self.refrescar_sugerencias()

    def anadir_ingrediente(self):
        """Añade el ingrediente o, si ya está, actualiza su cantidad."""
        nombre = logic.estandarizar(self.nuevo.text(), self.conocidos())
        if not nombre:
            self.nuevo.setFocus()
            return
        try:
            cantidad, unidad = logic.leer_cantidad(self.nueva_cantidad.text())
        except ValueError:
            avisar_cantidad(self, nombre)
            return
        nuevo = {"nombre": nombre, "cantidad": cantidad, "unidad": unidad}
        clave = logic.normalizar(nombre)
        for numero, ingrediente in enumerate(self.despensa):
            if logic.normalizar(ingrediente["nombre"]) == clave:
                if self.nueva_cantidad.text().strip():
                    self.despensa[numero] = nuevo
                else:
                    nuevo = ingrediente  # sin cantidad nueva, se conserva la que había
                break
        else:
            self.despensa.append(nuevo)
        logic.guardar(logic.DESPENSA, self.despensa)
        self.refrescar_despensa()
        self.tabla.selectRow(self.despensa.index(nuevo))
        self.nuevo.clear()
        self.nueva_cantidad.clear()
        self.nuevo.setFocus()

    def cambiar_cantidad(self, celda):
        """Se ha editado una cantidad en la tabla."""
        ingrediente = self.despensa[celda.row()]
        try:
            cantidad, unidad = logic.leer_cantidad(celda.text())
        except ValueError:
            avisar_cantidad(self, ingrediente["nombre"])
        else:
            ingrediente.update(cantidad=cantidad, unidad=unidad)
            logic.guardar(logic.DESPENSA, self.despensa)
            self.refrescar_sugerencias()
        self.tabla.blockSignals(True)
        celda.setText(logic.escribir_cantidad(ingrediente))
        self.tabla.blockSignals(False)

    def quitar_ingrediente(self):
        numero = self.tabla.currentRow()
        if numero >= 0:
            del self.despensa[numero]
            logic.guardar(logic.DESPENSA, self.despensa)
            self.refrescar_despensa()

    # --- Pestaña ¿Qué cocino? ---

    @staticmethod
    def titulo_ficha(receta):
        raciones = receta["raciones_base"]
        return (
            f"<p class='receta'>{escape(receta['nombre'])}</p>"
            f"<p class='suave'>For {raciones} {'serving' if raciones == 1 else 'servings'}</p>"
        )

    def refrescar_sugerencias(self):
        posibles, casi = logic.que_cocino(self.recetas, self.despensa)
        html = "<p class='titulo'>Ready to cook</p>" + HUECO
        for receta in posibles:
            html += self.ficha(self.titulo_ficha(receta)) + HUECO
        if not posibles:
            html += "<p class='suave'>No recipes match what is in the pantry.</p>"
        html += HUECO + "<p class='titulo'>Almost ready</p>" + HUECO
        for receta, faltan in casi:
            html += self.ficha(
                self.titulo_ficha(receta)
                + f"<p class='falta'>Missing: {escape(', '.join(faltan))}</p>"
            ) + HUECO
        if not casi:
            html += (
                f"<p class='suave'>No recipes are missing {logic.MAX_FALTAN} "
                "ingredients or fewer.</p>"
            )
        self.sugerencias.setHtml(html)
        # Recetas o despensa han cambiado: actualizar también el autocompletado.
        self.nuevo.completer().model().setStringList(self.conocidos())


def aplicar_estilo(app):
    app.setStyle("Fusion")  # mismo aspecto en cualquier escritorio
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    app.setStyleSheet(estilo.WIDGETS)


def main():
    app = QApplication(sys.argv)
    aplicar_estilo(app)
    try:
        ventana = Ventana(logic.cargar_recetas(), logic.cargar_despensa())
    except ValueError as error:
        # Salir sin tocar el archivo, para poder corregirlo a mano.
        QMessageBox.critical(None, "Data error", str(error))
        return 1
    ventana.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
