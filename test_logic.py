import tempfile
import unittest
from pathlib import Path

import logic


def receta(*ingredientes, raciones=2):
    """Receta mínima a partir de tuplas (nombre, cantidad, unidad)."""
    return {
        "nombre": "Prueba",
        "raciones_base": raciones,
        "ingredientes": [
            {"nombre": n, "cantidad": c, "unidad": u} for n, c, u in ingredientes
        ],
        "pasos": [],
        "notas": "",
    }


def despensa(*articulos):
    """Despensa a partir de nombres sueltos o tuplas (nombre, cantidad, unidad)."""
    articulos = [(a, None, "") if isinstance(a, str) else a for a in articulos]
    return receta(*articulos)["ingredientes"]


class TestEscalado(unittest.TestCase):
    def escalado(self, cantidad, unidad, raciones):
        original = receta(("x", cantidad, unidad))
        return logic.texto_cantidad(logic.escalar(original, raciones)[0])

    def test_escala_y_formatea(self):
        self.assertEqual(self.escalado(150, "g", 4), "300 g")
        self.assertEqual(self.escalado(150, "g", 1), "75 g")
        self.assertEqual(self.escalado(0.25, "l", 3), "0.38 l")
        self.assertEqual(self.escalado(8, "", 3), "12")

    def test_singular_y_plural(self):
        self.assertEqual(self.escalado(2, "cucharadas", 1), "1 cucharada")
        self.assertEqual(self.escalado(1, "cucharada", 4), "2 cucharadas")
        self.assertEqual(self.escalado(2, "tablespoons", 1), "1 tablespoon")

    def test_sin_cantidad_no_escala(self):
        self.assertEqual(self.escalado(None, "una pizca", 8), "una pizca")

    def test_no_modifica_la_receta(self):
        original = receta(("arroz", 150, "g"))
        logic.escalar(original, 8)
        self.assertEqual(original["ingredientes"][0]["cantidad"], 150)

    def test_leer_cantidad(self):
        self.assertEqual(logic.leer_cantidad(" 150 g "), (150, "g"))
        self.assertEqual(logic.leer_cantidad("0,25l"), (0.25, "l"))
        self.assertEqual(logic.leer_cantidad("0.125 l"), (0.125, "l"))
        self.assertEqual(logic.leer_cantidad("8"), (8, ""))
        self.assertEqual(logic.leer_cantidad(""), (None, ""))
        self.assertEqual(logic.leer_cantidad("una pizca"), (None, "una pizca"))
        for malo in ("-1 g", "0 g", "1/2", "l50 g", "1,000 g"):
            with self.subTest(malo), self.assertRaises(ValueError):
                logic.leer_cantidad(malo)


class TestComparacion(unittest.TestCase):
    def test_normalizar(self):
        for a, b in (
            ("  Orégano   SECO ", "oregano seco"),
            ("Aceite de oliva (pasta)", "aceite de oliva (cachopo)"),
            ("tomates cherry", "Tomate cherry"),
            ("limón", "limones"),
            ("ajo", "ajos"),
        ):
            with self.subTest(a):
                self.assertEqual(logic.normalizar(a), logic.normalizar(b))
        self.assertNotEqual(logic.normalizar("arroz"), logic.normalizar("arroz integral"))

    def test_estandarizar(self):
        conocidos = logic.catalogo([receta(("tomates cherry", 8, ""))], despensa("Tomate Cherry"))
        self.assertEqual(conocidos, ["tomates cherry"])
        self.assertEqual(logic.estandarizar("Tomate  cherry", conocidos), "tomates cherry")
        self.assertEqual(logic.estandarizar("Atún (lata)", conocidos), "atún")

    def test_basicos_siempre_disponibles(self):
        r = receta(("Agua", 1, "l"), ("sal gruesa", 1, ""), ("Pimienta negra", None, ""), ("Salt", None, ""))
        self.assertEqual(logic.faltantes(r, []), [])

    def test_faltantes_sin_repetir(self):
        r = receta(
            ("aceite de oliva (pasta)", 3, ""),
            ("aceite de oliva (cachopo)", 1, ""),
            ("arroz", 150, "g"),
        )
        self.assertEqual(logic.faltantes(r, despensa("ARROZ")), ["aceite de oliva"])

    def test_compara_cantidades(self):
        r = receta(("arroz", 150, "g"))
        for hay, unidad, faltan in (
            (150, "g", []),
            (1, "kg", []),
            (1, "kilogram", []),
            (0.1, "kg", ["arroz (have 0.1 kg of 150 g)"]),
            (100, "gramos", ["arroz (have 100 gramos of 150 g)"]),
            (None, "", []),  # no sé cuánto hay: se da por bueno
            (1, "paquete", []),  # unidades que no se pueden comparar
        ):
            with self.subTest(hay=hay, unidad=unidad):
                self.assertEqual(
                    logic.faltantes(r, despensa(("arroz", hay, unidad))), faltan
                )
        sin_medir = receta(("arroz", None, ""))
        self.assertEqual(logic.faltantes(sin_medir, despensa(("arroz", 1, "g"))), [])

    def test_que_cocino(self):
        puedo = receta(("arroz", 1, ""))
        casi = receta(("arroz", 1, ""), ("pollo", 1, ""))
        lejos = receta(("a", 1, ""), ("b", 1, ""), ("c", 1, ""))
        self.assertEqual(
            logic.que_cocino([casi, lejos, puedo], despensa("arroz")),
            ([puedo], [(casi, ["pollo"])]),
        )


class TestCocinar(unittest.TestCase):
    def cocinar(self, necesito, tengo, raciones=2):
        return logic.cocinar(receta(*necesito), raciones, despensa(*tengo))

    def test_descuenta_segun_raciones_y_unidad(self):
        original = despensa(("Arroz", 1, "kg"), ("huevos", 6, ""))
        nueva, cambios, sin = logic.cocinar(
            receta(("arroz", 150, "g"), ("huevo", 1, "")), 4, original
        )
        self.assertEqual(nueva, despensa(("Arroz", 0.7, "kg"), ("huevos", 4, "")))
        self.assertEqual(len(cambios), 2)
        self.assertEqual(sin, [])
        self.assertEqual(original[0]["cantidad"], 1)

    def test_lo_que_se_acaba_desaparece(self):
        for hay in (150, 100):
            with self.subTest(hay):
                nueva, cambios, _ = self.cocinar([("arroz", 150, "g")], [("arroz", hay, "g")])
                self.assertEqual(nueva, [])
                self.assertIsNone(cambios[0][1])

    def test_no_toca_lo_que_no_puede_comparar(self):
        tengo = ["aceite", "arroz", ("pasta", 1, "paquete")]
        nueva, cambios, sin = self.cocinar(
            [("aceite", None, ""), ("arroz", 150, "g"), ("pasta", 200, "g"),
             ("pollo", 1, ""), ("agua", 1, "l")],
            tengo,
        )
        self.assertEqual(nueva, despensa(*tengo))
        self.assertEqual(cambios, [])
        self.assertEqual(sin, ["aceite", "arroz", "pasta", "pollo"])

    def test_sin_restos_de_coma_flotante(self):
        nueva, _, _ = self.cocinar([("leche", 0.1, "l")], [("leche", 0.3, "l")])
        self.assertEqual(nueva[0]["cantidad"], 0.2)


class TestArchivos(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.ruta = Path(carpeta.name) / "data" / "datos.json"

    def test_crea_si_no_existe(self):
        self.assertEqual(logic.cargar(self.ruta), [])
        self.assertTrue(self.ruta.exists())

    def test_guardar_y_cargar(self):
        datos = [receta(("orégano", 0.5, "cucharadita"))]
        logic.guardar(self.ruta, datos)
        self.assertEqual(logic.cargar_recetas(self.ruta), datos)
        self.assertIn("orégano", self.ruta.read_text(encoding="utf-8"))

    def test_despensa_con_nombres_sueltos(self):
        logic.guardar(self.ruta, ["arroz", {"nombre": "leche", "cantidad": 1, "unidad": "l"}])
        self.assertEqual(
            logic.cargar_despensa(self.ruta), despensa("arroz", ("leche", 1, "l"))
        )

    def test_avisa_de_errores_sin_tocar_el_archivo(self):
        logic.cargar(self.ruta)
        for texto in ("[mal", "{}", '[{"nombre": "X"}]'):
            with self.subTest(texto):
                self.ruta.write_text(texto, encoding="utf-8")
                with self.assertRaises(ValueError):
                    logic.cargar_recetas(self.ruta)
                self.assertEqual(self.ruta.read_text(encoding="utf-8"), texto)


if __name__ == "__main__":
    unittest.main()
