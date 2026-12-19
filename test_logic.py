import unittest

import logic


def recipe(*ingredients, servings=2):
    """Minimal recipe from (name, quantity, unit) tuples."""
    return {
        "name": "Test",
        "base_servings": servings,
        "ingredients": [
            {"name": n, "quantity": c, "unit": u} for n, c, u in ingredients
        ],
        "steps": [],
        "notes": "",
    }


def groceries(*items):
    """Groceries from plain names or (name, quantity, unit) tuples."""
    items = [(a, None, "") if isinstance(a, str) else a for a in items]
    return recipe(*items)["ingredients"]


class TestScaling(unittest.TestCase):
    def scaled(self, quantity, unit, servings):
        original = recipe(("x", quantity, unit))
        return logic.format_quantity(logic.scale(original, servings)[0])

    def test_scales_and_formats(self):
        self.assertEqual(self.scaled(150, "g", 4), "300 g")
        self.assertEqual(self.scaled(150, "g", 1), "75 g")
        self.assertEqual(self.scaled(0.25, "l", 3), "0.38 l")
        self.assertEqual(self.scaled(8, "", 3), "12")

    def test_singular_and_plural(self):
        self.assertEqual(self.scaled(2, "cucharadas", 1), "1 cucharada")
        self.assertEqual(self.scaled(1, "cucharada", 4), "2 cucharadas")
        self.assertEqual(self.scaled(2, "tablespoons", 1), "1 tablespoon")
        self.assertEqual(self.scaled(2, "unidades", 1), "1 unidad")

    def test_no_quantity_does_not_scale(self):
        self.assertEqual(self.scaled(None, "a pinch", 8), "a pinch")

    def test_does_not_modify_the_recipe(self):
        original = recipe(("rice", 150, "g"))
        logic.scale(original, 8)
        self.assertEqual(original["ingredients"][0]["quantity"], 150)

    def test_parse_quantity(self):
        self.assertEqual(logic.parse_quantity(" 150 g "), (150, "g"))
        self.assertEqual(logic.parse_quantity("0,25l"), (0.25, "l"))
        self.assertEqual(logic.parse_quantity("0.125 l"), (0.125, "l"))
        self.assertEqual(logic.parse_quantity("8"), (8, ""))
        self.assertEqual(logic.parse_quantity(""), (None, ""))
        self.assertEqual(logic.parse_quantity("a pinch"), (None, "a pinch"))
        for bad in ("-1 g", "0 g", "1/2", "l50 g", "1,000 g"):
            with self.subTest(bad), self.assertRaises(ValueError):
                logic.parse_quantity(bad)


class TestComparison(unittest.TestCase):
    def test_normalize(self):
        for a, b in (
            ("  Orégano   SECO ", "oregano seco"),
            ("Aceite de oliva (pasta)", "aceite de oliva (cachopo)"),
            ("tomates cherry", "Tomate cherry"),
            ("limón", "limones"),
            ("ajo", "ajos"),
            ("egg", "eggs"),
            ("tomato", "tomatoes"),
        ):
            with self.subTest(a):
                self.assertEqual(logic.normalize(a), logic.normalize(b))
        self.assertNotEqual(logic.normalize("arroz"), logic.normalize("arroz integral"))

    def test_standardize(self):
        known_names = logic.ingredient_names(
            [recipe(("tomates cherry", 8, ""))], groceries("Tomate Cherry")
        )
        self.assertEqual(known_names, ["tomates cherry"])
        self.assertEqual(logic.standardize("Tomate  cherry", known_names), "tomates cherry")
        self.assertEqual(logic.standardize("Atún (lata)", known_names), "atún")

    def test_basics_always_available(self):
        r = recipe(
            ("Agua", 1, "l"), ("sal gruesa", 1, ""),
            ("Pimienta negra", None, ""), ("Salt", None, ""),
        )
        self.assertEqual(logic.missing_ingredients(r, []), [])

    def test_missing_without_repeats(self):
        r = recipe(
            ("olive oil (pasta)", 3, ""),
            ("olive oil (steak)", 1, ""),
            ("rice", 150, "g"),
        )
        self.assertEqual(logic.missing_ingredients(r, groceries("RICE")), ["olive oil"])

    def test_compares_quantities(self):
        r = recipe(("rice", 150, "g"))
        for have, unit, missing in (
            (150, "g", []),
            (1, "kg", []),
            (1, "kilogram", []),
            (0.1, "kg", ["rice (have 0.1 kg of 150 g)"]),
            (100, "grams", ["rice (have 100 grams of 150 g)"]),
            (None, "", []),  # unknown amount: assumed to be enough
            (1, "packet", []),  # units that can't be compared
        ):
            with self.subTest(have=have, unit=unit):
                self.assertEqual(
                    logic.missing_ingredients(r, groceries(("rice", have, unit))), missing
                )
        unmeasured = recipe(("rice", None, ""))
        self.assertEqual(logic.missing_ingredients(unmeasured, groceries(("rice", 1, "g"))), [])

    def test_units_count_as_plain_numbers(self):
        for unit in ("", "unidad", "unidades", "unit", "units"):
            with self.subTest(unit):
                self.assertEqual(
                    logic.to_common_unit({"name": "egg", "quantity": 2, "unit": unit}),
                    (2, ""),
                )

    def test_what_can_i_cook(self):
        ready = recipe(("rice", 1, ""))
        almost = recipe(("rice", 1, ""), ("chicken", 1, ""))
        far = recipe(("a", 1, ""), ("b", 1, ""), ("c", 1, ""))
        self.assertEqual(
            logic.what_can_i_cook([almost, far, ready], groceries("rice")),
            ([ready], [(almost, ["chicken"])]),
        )


class TestCooking(unittest.TestCase):
    def cook(self, required, available, servings=2):
        return logic.cook(recipe(*required), servings, groceries(*available))

    def test_subtracts_by_servings_and_unit(self):
        original = groceries(("Rice", 1, "kg"), ("eggs", 6, ""))
        updated, changes, not_subtracted = logic.cook(
            recipe(("rice", 150, "g"), ("egg", 1, "")), 4, original
        )
        self.assertEqual(updated, groceries(("Rice", 0.7, "kg"), ("eggs", 4, "")))
        self.assertEqual(len(changes), 2)
        self.assertEqual(not_subtracted, [])
        self.assertEqual(original[0]["quantity"], 1)

    def test_used_up_items_disappear(self):
        for have in (150, 100):
            with self.subTest(have):
                updated, changes, _ = self.cook([("rice", 150, "g")], [("rice", have, "g")])
                self.assertEqual(updated, [])
                self.assertIsNone(changes[0][1])

    def test_leaves_what_it_cannot_compare(self):
        available = ["oil", "rice", ("pasta", 1, "packet")]
        updated, changes, not_subtracted = self.cook(
            [("oil", None, ""), ("rice", 150, "g"), ("pasta", 200, "g"),
             ("chicken", 1, ""), ("water", 1, "l")],
            available,
        )
        self.assertEqual(updated, groceries(*available))
        self.assertEqual(changes, [])
        self.assertEqual(not_subtracted, ["oil", "rice", "pasta", "chicken"])

    def test_no_floating_point_leftovers(self):
        updated, _, _ = self.cook([("milk", 0.1, "l")], [("milk", 0.3, "l")])
        self.assertEqual(updated[0]["quantity"], 0.2)


if __name__ == "__main__":
    unittest.main()
