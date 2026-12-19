# cooking-log

A desktop app for keeping recipes and the ingredients you have at home.

## Install

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Run

```bash
.venv/bin/python main.py
```

## Tests

```bash
.venv/bin/python -m unittest
```

## Structure

- `main.py`: what you run; loads the data and opens the window.
- `gui.py`: the window, its tabs and the recipe form.
- `styles.py`: colors and styles, like a CSS sheet.
- `logic.py`: data processing (scaling, comparing recipes with the groceries...).
- `storage.py`: reads, checks and saves the groceries and the recipes.
- `data/`: `groceries.json` and `recipies.json`.

## Data

Stored in `data/recipies.json` (recipes) and `data/groceries.json` (groceries). You can
edit them by hand while the app is closed. If either is missing, it is created
empty on startup.

The keys are in Spanish: `nombre` (name), `raciones_base` (base servings),
`ingredientes` (ingredients), `cantidad` (quantity), `unidad` (unit),
`pasos` (steps) and `notas` (notes).

- A recipe is a list of steps (text) and a list of ingredients.
- Each ingredient appears only once, with an optional quantity. In the JSON,
  `cantidad` is a number (`0.25`), or `null` if it is not measured:
  `{"nombre": "aceite de oliva", "cantidad": null, "unidad": ""}`.
- Names are standardized when saved from the app: lowercase, without parentheses,
  and spelled as already used in other recipes or in the groceries. Accents and
  plurals are ignored when comparing ("tomate cherry" is "tomates cherry").
  Names are not translated: "arroz" and "rice" are different ingredients.
- The groceries are a list of ingredients in the same format. A plain name (`"arroz"`)
  also works if the quantity doesn't matter.
- "What can I cook?" compares quantities for the recipe's original servings and
  converts between g/kg and ml/cl/l. If a quantity is missing or the units can't
  be compared ("1 packet" and "150 g"), having the ingredient is enough.
- "Cooked" subtracts what was used for the selected servings from the groceries,
  after showing a summary. Anything used up is removed from the list; anything
  without a quantity or that can't be compared is left as it is.
- The basics that are always available (`BASICOS`) and how many ingredients can be
  missing under "Almost ready" (`MAX_FALTAN`) can be changed in `logic.py`.
