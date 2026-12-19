"""Ventana de cooking-log (PySide6)."""

import sys
from html import escape

from PySide6.QtCore import QLibraryInfo, QStringListModel, Qt, QTranslator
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
    menos.setAccessibleName("Menos raciones")
    mas.setAccessibleName("Más raciones")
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
        padre, "Cantidad no válida",
        f"No entiendo la cantidad de «{ingrediente}». Escribe un número y, "
        "si hace falta, la unidad («150 g», «0,5 l», «8»), o déjala vacía.",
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
        self.setWindowTitle("Editar receta" if receta else "Añadir receta")
        self.resize(680, 760)
        self.receta = receta
        self.conocidos = conocidos  # nombres de ingredientes ya usados

        self.nombre = QLineEdit()
        self.raciones = selector_raciones()
        self.tabla = QTableWidget(0, 2)
        self.tabla.setHorizontalHeaderLabels(["Ingrediente", "Cantidad (opcional)"])
        self.tabla.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tabla.setColumnWidth(1, 180)
        self.tabla.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.tabla.horizontalHeader().setHighlightSections(False)
        self.tabla.setMinimumHeight(230)
        self.tabla.verticalHeader().hide()
        self.tabla.verticalHeader().setDefaultSectionSize(38)
        self.tabla.setItemDelegateForColumn(0, EditorIngrediente(self, conocidos))
        self.pasos = QPlainTextEdit()
        self.pasos.setPlaceholderText("Un paso por línea")
        self.notas = QPlainTextEdit()
        self.notas.setMaximumHeight(100)

        ingredientes = QVBoxLayout()
        ingredientes.addWidget(self.tabla)
        ingredientes.addLayout(fila(
            boton("Añadir ingrediente", self.nueva_fila),
            boton("Quitar ingrediente", self.quitar_fila),
        ))
        formulario = QFormLayout(self)
        formulario.setContentsMargins(24, 24, 24, 24)
        formulario.setSpacing(14)
        formulario.addRow("Nombre", self.nombre)
        formulario.addRow("Raciones", con_botones(self.raciones))
        formulario.addRow("Ingredientes", ingredientes)
        formulario.addRow("Pasos", self.pasos)
        formulario.addRow("Notas", self.notas)
        formulario.addRow(fila(
            boton("Guardar", self.guardar, "principal"), boton("Cancelar", self.reject)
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
            QMessageBox.warning(self, "Falta el nombre", "Escribe un nombre para la receta.")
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
                    self, "Falta un ingrediente",
                    f"La fila {numero + 1} no tiene nombre de ingrediente.",
                )
                return
            clave = logic.normalizar(ingrediente)
            if clave in claves:
                QMessageBox.warning(
                    self, "Ingrediente repetido",
                    f"«{ingrediente}» está más de una vez. Ponlo en una sola fila "
                    "y explica en los pasos cómo se reparte.",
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
        pestanas.addTab(self.crear_recetas(), "Recetas")
        pestanas.addTab(self.crear_despensa(), "Despensa")
        self.sugerencias = visor()
        pagina = QWidget()
        columna = QVBoxLayout(pagina)
        columna.setContentsMargins(20, 20, 20, 20)
        columna.addWidget(self.sugerencias)
        pestanas.addTab(pagina, "¿Qué cocino?")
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
        self.boton_cocinado = boton("Cocinado", self.cocinar, "principal")
        self.boton_cocinado.setToolTip("Resta de la despensa los ingredientes usados")
        self.boton_editar = boton("Editar", self.editar_receta)
        self.boton_borrar = boton("Borrar", self.borrar_receta, "peligro")

        izquierda = QWidget()
        columna = QVBoxLayout(izquierda)
        columna.setContentsMargins(20, 20, 8, 20)
        columna.setSpacing(12)
        columna.addWidget(self.lista)
        columna.addWidget(boton("Añadir receta", self.anadir_receta, "principal"))

        barra = fila(QLabel("Raciones"), self.control_raciones)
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
            self.detalle.setHtml("<p class='suave'>No hay recetas. Pulsa «Añadir receta» para crear una.</p>")
            return
        html = f"<p class='titulo'>{escape(receta['nombre'])}</p>"
        html += "<p class='seccion'>Ingredientes</p><table>"
        for i in logic.escalar(receta, self.raciones.value()):
            html += (
                f"<tr><td class='nombre'>{escape(mayuscula(i['nombre']))}</td>"
                f"<td class='cantidad'>{escape(logic.texto_cantidad(i))}</td></tr>"
            )
        html += "</table><p class='seccion'>Pasos</p><table>"
        for numero, paso in enumerate(receta["pasos"], 1):
            html += f"<tr><td class='numero'>{numero}</td><td>{escape(paso)}</td></tr>"
        html += "</table>"
        if receta["notas"]:
            notas = escape(receta["notas"]).replace("\n", "<br>")
            html += "<p class='seccion'>Notas</p>" + self.ficha(notas)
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
        respuesta = QMessageBox.question(self, "Borrar receta", f"¿Borrar «{nombre}»?")
        if respuesta == QMessageBox.StandardButton.Yes:
            del self.recetas[numero]
            self.guardar_recetas(numero)

    def cocinar(self):
        """Enseña lo que se va a restar de la despensa y, si se acepta, lo resta."""
        receta, raciones = self.receta_actual(), self.raciones.value()
        despensa, cambios, sin_descontar = logic.cocinar(receta, raciones, self.despensa)
        detalle = ""
        if cambios:
            detalle += "<p>Se descontará de la despensa:</p><ul>"
            for antes, despues in cambios:
                queda = logic.texto_cantidad(despues) if despues else "se acaba"
                linea = f"{mayuscula(antes['nombre'])}: {logic.texto_cantidad(antes)} → {queda}"
                detalle += f"<li>{escape(linea)}</li>"
            detalle += "</ul>"
        else:
            detalle += "<p>No hay nada que descontar de la despensa.</p>"
        if sin_descontar:
            detalle += (
                "<p>No se descuenta (no está en la despensa, no tiene cantidad o usa "
                f"otra unidad): {escape(', '.join(sin_descontar))}.</p>"
            )
        racion = "ración" if raciones == 1 else "raciones"
        mensaje = QMessageBox(self)
        mensaje.setWindowTitle("Cocinado")
        mensaje.setTextFormat(Qt.RichText)
        mensaje.setText(f"<b>{escape(receta['nombre'])}</b>, {raciones} {racion}{detalle}")
        if not cambios:
            mensaje.exec()
            return
        descontar = mensaje.addButton("Descontar", QMessageBox.AcceptRole)
        descontar.setProperty("tipo", "principal")
        descontar.style().polish(descontar)  # aplicar el estilo a un botón ya creado
        mensaje.addButton("Cancelar", QMessageBox.RejectRole)
        mensaje.exec()
        if mensaje.clickedButton() is descontar:
            self.despensa = despensa
            logic.guardar(logic.DESPENSA, self.despensa)
            self.refrescar_despensa()

    # --- Pestaña Despensa ---

    def crear_despensa(self):
        self.tabla = QTableWidget(0, 2)
        self.tabla.setObjectName("despensa")
        self.tabla.setHorizontalHeaderLabels(["Ingrediente", "Cantidad"])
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
        self.nuevo.setPlaceholderText("Escribe un ingrediente")
        autocompletar(self.nuevo, [])
        self.nueva_cantidad = QLineEdit()
        self.nueva_cantidad.setPlaceholderText("Cantidad (opcional)")
        self.nueva_cantidad.setFixedWidth(200)
        # Intro pasa del nombre a la cantidad, y de ahí añade.
        self.nuevo.returnPressed.connect(self.nueva_cantidad.setFocus)
        self.nueva_cantidad.returnPressed.connect(self.anadir_ingrediente)

        entrada = QHBoxLayout()
        entrada.addWidget(self.nuevo)
        entrada.addWidget(self.nueva_cantidad)
        entrada.addWidget(boton("Añadir", self.anadir_ingrediente, "principal"))
        pagina = QWidget()
        columna = QVBoxLayout(pagina)
        columna.setContentsMargins(20, 20, 20, 20)
        columna.setSpacing(12)
        columna.addLayout(entrada)
        columna.addWidget(self.tabla)
        pie = QHBoxLayout()
        aviso = QLabel(
            "Doble clic en una cantidad para cambiarla. "
            "El agua, la sal y la pimienta se dan por disponibles."
        )
        aviso.setProperty("tipo", "suave")
        pie.addWidget(aviso)
        pie.addStretch()
        pie.addWidget(boton("Quitar seleccionado", self.quitar_ingrediente))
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
            f"<p class='suave'>Para {raciones} {'ración' if raciones == 1 else 'raciones'}</p>"
        )

    def refrescar_sugerencias(self):
        posibles, casi = logic.que_cocino(self.recetas, self.despensa)
        html = "<p class='titulo'>Puedo hacer ahora</p>" + HUECO
        for receta in posibles:
            html += self.ficha(self.titulo_ficha(receta)) + HUECO
        if not posibles:
            html += "<p class='suave'>Ninguna receta con lo que hay en la despensa.</p>"
        html += HUECO + "<p class='titulo'>Casi puedo hacer</p>" + HUECO
        for receta, faltan in casi:
            html += self.ficha(
                self.titulo_ficha(receta)
                + f"<p class='falta'>Falta: {escape(', '.join(faltan))}</p>"
            ) + HUECO
        if not casi:
            html += (
                f"<p class='suave'>Ninguna receta a la que le falten {logic.MAX_FALTAN} "
                "ingredientes o menos.</p>"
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
    # Botones estándar de Qt (Sí/No) en español.
    traductor = QTranslator(app)
    if traductor.load("qtbase_es", QLibraryInfo.path(QLibraryInfo.TranslationsPath)):
        app.installTranslator(traductor)
    try:
        ventana = Ventana(logic.cargar_recetas(), logic.cargar_despensa())
    except ValueError as error:
        # Salir sin tocar el archivo, para poder corregirlo a mano.
        QMessageBox.critical(None, "Error en los datos", str(error))
        return 1
    ventana.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
