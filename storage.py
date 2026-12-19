"""Reading and writing of the groceries and recipes (JSON files in data/)."""

import json
import os
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
RECIPES = DATA_DIR / "recipes.json"
GROCERIES = DATA_DIR / "groceries.json"


def load(path):
    """Read a list from a JSON file; if it doesn't exist, create it empty."""
    if not path.exists():
        save(path, [])
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise ValueError(f"{path.name} is not valid JSON: {error}") from error
    if not isinstance(data, list):
        raise ValueError(f"{path.name} must contain a list.")
    return data


def save(path, data):
    """Write to a temporary file and rename it, to avoid half-written files."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_suffix(".tmp")
    text = json.dumps(data, ensure_ascii=False, indent=2)
    temp_path.write_text(text + "\n", encoding="utf-8")
    os.replace(temp_path, path)


def load_recipes(path=RECIPES):
    recipes = load(path)
    for number, recipe in enumerate(recipes, 1):
        error = recipe_error(recipe)
        if error:
            raise ValueError(f"{path.name}, recipe {number}: {error}")
    return recipes


def save_recipes(recipes, path=RECIPES):
    save(path, recipes)


def load_groceries(path=GROCERIES):
    """Also accepts plain names, which become ingredients without a quantity."""
    groceries = [
        {"name": i, "quantity": None, "unit": ""} if isinstance(i, str) else i
        for i in load(path)
    ]
    if not all(map(is_ingredient, groceries)):
        raise ValueError(f"{path.name}: {INGREDIENT_FORMAT}")
    return groceries


def save_groceries(groceries, path=GROCERIES):
    save(path, groceries)


INGREDIENT_FORMAT = (
    "each ingredient needs “name” and “unit” (text) "
    "and “quantity” (a number, or null)."
)


def is_ingredient(item):
    return (
        isinstance(item, dict)
        and isinstance(item.get("name"), str)
        and isinstance(item.get("unit"), str)
        and type(item.get("quantity", "")) in (int, float, type(None))
    )


def recipe_error(recipe):
    """Describe the first error in a (hand-edited) recipe, or None."""
    if not isinstance(recipe, dict):
        return "must be an object {...}."
    if not isinstance(recipe.get("name"), str):
        return "“name” is missing."
    servings = recipe.get("base_servings")
    if type(servings) is not int or not 1 <= servings <= 8:
        return "“base_servings” must be a whole number from 1 to 8."
    if not isinstance(recipe.get("notes"), str):
        return "“notes” must be text."
    steps = recipe.get("steps")
    if not isinstance(steps, list) or not all(isinstance(p, str) for p in steps):
        return "“steps” must be a list of texts."
    ingredients = recipe.get("ingredients")
    if not isinstance(ingredients, list):
        return "“ingredients” must be a list."
    if not all(map(is_ingredient, ingredients)):
        return INGREDIENT_FORMAT
    return None
