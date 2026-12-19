import tempfile
import unittest
from pathlib import Path

import storage


class TestFiles(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "data" / "data.json"

    def test_creates_missing_file(self):
        self.assertEqual(storage.load(self.path), [])
        self.assertTrue(self.path.exists())

    def test_save_and_load(self):
        oregano = {"name": "orégano", "quantity": 0.5, "unit": "cucharadita"}
        data = [{
            "name": "Test", "base_servings": 2, "ingredients": [oregano],
            "steps": ["Mix"], "notes": "",
        }]
        storage.save_recipes(data, self.path)
        self.assertEqual(storage.load_recipes(self.path), data)
        self.assertIn("orégano", self.path.read_text(encoding="utf-8"))

    def test_groceries_with_plain_names(self):
        milk = {"name": "milk", "quantity": 1, "unit": "l"}
        storage.save_groceries(["rice", milk], self.path)
        self.assertEqual(
            storage.load_groceries(self.path),
            [{"name": "rice", "quantity": None, "unit": ""}, milk],
        )

    def test_reports_errors_without_touching_the_file(self):
        storage.load(self.path)
        for text in ("[mal", "{}", '[{"name": "X"}]'):
            with self.subTest(text):
                self.path.write_text(text, encoding="utf-8")
                with self.assertRaises(ValueError):
                    storage.load_recipes(self.path)
                self.assertEqual(self.path.read_text(encoding="utf-8"), text)


if __name__ == "__main__":
    unittest.main()
