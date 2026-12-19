import tempfile
import unittest
from pathlib import Path

import storage


class TestArchivos(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.ruta = Path(carpeta.name) / "data" / "datos.json"

    def test_crea_si_no_existe(self):
        self.assertEqual(storage.cargar(self.ruta), [])
        self.assertTrue(self.ruta.exists())

    def test_guardar_y_cargar(self):
        oregano = {"nombre": "orégano", "cantidad": 0.5, "unidad": "cucharadita"}
        datos = [{
            "nombre": "Prueba", "raciones_base": 2, "ingredientes": [oregano],
            "pasos": ["Mezclar"], "notas": "",
        }]
        storage.guardar_recetas(datos, self.ruta)
        self.assertEqual(storage.cargar_recetas(self.ruta), datos)
        self.assertIn("orégano", self.ruta.read_text(encoding="utf-8"))

    def test_despensa_con_nombres_sueltos(self):
        leche = {"nombre": "leche", "cantidad": 1, "unidad": "l"}
        storage.guardar_despensa(["arroz", leche], self.ruta)
        self.assertEqual(
            storage.cargar_despensa(self.ruta),
            [{"nombre": "arroz", "cantidad": None, "unidad": ""}, leche],
        )

    def test_avisa_de_errores_sin_tocar_el_archivo(self):
        storage.cargar(self.ruta)
        for texto in ("[mal", "{}", '[{"nombre": "X"}]'):
            with self.subTest(texto):
                self.ruta.write_text(texto, encoding="utf-8")
                with self.assertRaises(ValueError):
                    storage.cargar_recetas(self.ruta)
                self.assertEqual(self.ruta.read_text(encoding="utf-8"), texto)


if __name__ == "__main__":
    unittest.main()
