"""Data processing: quantities, names and comparison with the groceries."""

import re
import unicodedata

# Always available (recipes can be in Spanish or English).
BASICS = [
    "agua", "sal", "sal gruesa", "pimienta", "pimienta negra",
    "water", "salt", "coarse salt", "pepper", "black pepper",
]

# A recipe is "almost ready" if at most this many ingredients are missing.
MAX_MISSING = 2

SINGULARS = {
    "cucharadas": "cucharada",
    "cucharaditas": "cucharadita",
    "trozos": "trozo",
    "unidades": "unidad",
    "tablespoons": "tablespoon",
    "teaspoons": "teaspoon",
    "pieces": "piece",
    "units": "unit",
}
# Units that can be compared with each other: (common unit, factor).
# Keys are normalized: "litr" is "litre" or "litres".
CONVERSIONS = {
    "g": ("g", 1), "gr": ("g", 1), "gramo": ("g", 1), "gram": ("g", 1),
    "kg": ("g", 1000), "kilo": ("g", 1000), "kilogram": ("g", 1000),
    "ml": ("ml", 1), "cl": ("ml", 10),
    "l": ("ml", 1000), "litro": ("ml", 1000),
    "liter": ("ml", 1000), "litr": ("ml", 1000),
    "unidad": ("", 1), "unit": ("", 1),
}
PLURALS = {singular: plural for plural, singular in SINGULARS.items()}


# --- Quantities ---

def parse_quantity(text):
    """Split "150 g" into (150, "g"). Without a number: (None, "a pinch")."""
    text = " ".join(text.split())
    if not re.search(r"\d", text):
        return None, text
    # A decimal comma is fine (0,5), but not "1,000": a thousand or one?
    match = re.fullmatch(r"(\d+(?:\.\d+|,\d{1,2})?) ?([^\W\d].*)?", text)
    quantity = float(match[1].replace(",", ".")) if match else 0
    if quantity == 0:
        raise ValueError(f"Invalid quantity: {text}")
    if quantity.is_integer():
        quantity = int(quantity)
    return quantity, match[2] or ""


def editable_quantity(ingredient):
    """The opposite of parse_quantity, without rounding: text to edit."""
    if ingredient["quantity"] is None:
        return ingredient["unit"]
    return f"{ingredient['quantity']} {ingredient['unit']}".strip()


def format_number(quantity):
    """At most two decimals, without trailing zeros: 0.25 / 1.5 / 300."""
    return f"{quantity:.2f}".rstrip("0").rstrip(".")


def scale(recipe, servings):
    """Return the ingredients for those servings, without changing the recipe."""
    factor = servings / recipe["base_servings"]
    return [
        {**i, "quantity": None if i["quantity"] is None else i["quantity"] * factor}
        for i in recipe["ingredients"]
    ]


def format_quantity(ingredient):
    """Quantity and unit ready to display: "1 tablespoon", "a pinch"."""
    quantity, unit = ingredient["quantity"], ingredient["unit"]
    if quantity is None:
        return unit
    forms = SINGULARS if quantity <= 1 else PLURALS
    return f"{format_number(quantity)} {forms.get(unit, unit)}".strip()


# --- Ingredient names ---

def clean(name):
    """Lowercase, without extra spaces or notes in parentheses."""
    return " ".join(re.sub(r"\([^)]*\)", " ", name.lower()).split())


def normalize(name):
    """Key for comparing: also ignores accents and plurals."""
    name = unicodedata.normalize("NFD", clean(name))
    name = "".join(c for c in name if not unicodedata.combining(c))
    return " ".join(_strip_plural(word) for word in name.split())


def _strip_plural(word):
    # Remove "s" and then "e", in singulars too: tomate and tomates -> tomat.
    # The result is not a real word, it only has to match.
    for suffix in "se":
        if len(word) > 3:
            word = word.removesuffix(suffix)
    return word


def ingredient_names(recipes, groceries):
    """Ingredient names already in use, one per ingredient, sorted."""
    names = {}
    used = [i for r in recipes for i in r["ingredients"]]
    for name in (i["name"] for i in used + groceries):
        names.setdefault(normalize(name), clean(name))
    return sorted(names.values(), key=normalize)


def standardize(name, known_names):
    """Return the name already used for that ingredient or, if new, a clean one."""
    key = normalize(name)
    for known in known_names:
        if normalize(known) == key:
            return known
    return clean(name)


# --- Groceries ---

def to_common_unit(ingredient):
    """Quantity in a common unit, for comparing: 1 kg -> (1000, "g")."""
    unit = normalize(ingredient["unit"])
    common_unit, factor = CONVERSIONS.get(unit, (unit, 1))
    return ingredient["quantity"] * factor, common_unit


def leftover(available, required):
    """What would be left, in the available unit; None if not comparable."""
    if available["quantity"] is None or required["quantity"] is None:
        return None
    have, unit = to_common_unit(available)
    needed, other_unit = to_common_unit(required)
    if unit != other_unit:
        return None
    # Rounded so that 0.3 - 0.1 doesn't leave 0.19999999999999998.
    remaining = round((have - needed) * available["quantity"] / have, 4)
    return int(remaining) if remaining == int(remaining) else remaining


def missing_ingredients(recipe, groceries):
    """What is missing for the recipe (at its base servings), as texts."""
    available = {normalize(i["name"]): i for i in groceries}
    basics = {normalize(name) for name in BASICS}
    missing = {}
    for ingredient in recipe["ingredients"]:
        key = normalize(ingredient["name"])
        name = clean(ingredient["name"])
        if key in basics:
            continue
        if key not in available:
            missing[key] = name
        elif (leftover(available[key], ingredient) or 0) < 0:
            have, needed = format_quantity(available[key]), format_quantity(ingredient)
            missing[key] = f"{name} (have {have} of {needed})"
    return list(missing.values())


def what_can_i_cook(recipes, groceries):
    """Return (ready recipes, [(almost ready recipe, missing ingredients)])."""
    ready, almost = [], []
    for recipe in recipes:
        missing = missing_ingredients(recipe, groceries)
        if not missing:
            ready.append(recipe)
        elif len(missing) <= MAX_MISSING:
            almost.append((recipe, missing))
    almost.sort(key=lambda pair: len(pair[1]))
    return ready, almost


def cook(recipe, servings, groceries):
    """Subtract what was used. Return (updated groceries, changes, not subtracted).

    Changes are (before, after) pairs, with None if used up. The original
    groceries are not modified.
    """
    stock = {normalize(i["name"]): i for i in groceries}
    basics = {normalize(name) for name in BASICS}
    changes, not_subtracted = [], []
    for ingredient in scale(recipe, servings):
        key = normalize(ingredient["name"])
        before = stock.get(key)
        remaining = leftover(before, ingredient) if before else None
        if remaining is None:
            if key not in basics:
                not_subtracted.append(clean(ingredient["name"]))
        elif remaining > 0:
            stock[key] = {**before, "quantity": remaining}
            changes.append((before, stock[key]))
        else:
            del stock[key]
            changes.append((before, None))
    return list(stock.values()), changes, not_subtracted
