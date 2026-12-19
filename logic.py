"""Lógica de cooking-log: datos, escalado y comparación con la despensa."""

import json
import os
import re
import unicodedata
from pathlib import Path

DATOS = Path(__file__).parent / "data"
RECETAS = DATOS / "recetas.json"
DESPENSA = DATOS / "despensa.json"

# Siempre disponibles (las recetas pueden estar en español o en inglés).
BASICOS = [
    "agua", "sal", "sal gruesa", "pimienta", "pimienta negra",
    "water", "salt", "coarse salt", "pepper", "black pepper",
]

# Una receta "casi" se puede hacer si faltan como mucho estos ingredientes.
MAX_FALTAN = 2

SINGULARES = {
    "cucharadas": "cucharada",
    "cucharaditas": "cucharadita",
    "trozos": "trozo",
    "unidades": "unidad",
    "tablespoons": "tablespoon",
    "teaspoons": "teaspoon",
    "pieces": "piece",
    "units": "unit",
}
# Unidades que se pueden comparar entre sí: (unidad común, equivalencia).
# Las claves están normalizadas: "litr" es "litre" o "litres".
EQUIVALENCIAS = {
    "g": ("g", 1), "gr": ("g", 1), "gramo": ("g", 1), "gram": ("g", 1),
    "kg": ("g", 1000), "kilo": ("g", 1000), "kilogram": ("g", 1000),
    "ml": ("ml", 1), "cl": ("ml", 10),
    "l": ("ml", 1000), "litro": ("ml", 1000),
    "liter": ("ml", 1000), "litr": ("ml", 1000),
    "unidad": ("", 1), "unit": ("", 1),
}
PLURALES = {singular: plural for plural, singular in SINGULARES.items()}


# --- Archivos ---

def cargar(ruta):
    """Lee una lista de un JSON; si el archivo no existe, lo crea vacío."""
    if not ruta.exists():
        guardar(ruta, [])
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except ValueError as error:
        raise ValueError(f"{ruta.name} is not valid JSON: {error}") from error
    if not isinstance(datos, list):
        raise ValueError(f"{ruta.name} must contain a list.")
    return datos


def guardar(ruta, datos):
    """Escribe en un temporal y lo renombra, para no dejar archivos a medias."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_suffix(".tmp")
    texto = json.dumps(datos, ensure_ascii=False, indent=2)
    temporal.write_text(texto + "\n", encoding="utf-8")
    os.replace(temporal, ruta)


def cargar_recetas(ruta=RECETAS):
    recetas = cargar(ruta)
    for numero, receta in enumerate(recetas, 1):
        error = error_en_receta(receta)
        if error:
            raise ValueError(f"{ruta.name}, recipe {numero}: {error}")
    return recetas


def cargar_despensa(ruta=DESPENSA):
    """Admite también nombres sueltos, que pasan a ser ingredientes sin cantidad."""
    despensa = [
        {"nombre": i, "cantidad": None, "unidad": ""} if isinstance(i, str) else i
        for i in cargar(ruta)
    ]
    if not all(map(es_ingrediente, despensa)):
        raise ValueError(f"{ruta.name}: {FORMATO_INGREDIENTE}")
    return despensa


FORMATO_INGREDIENTE = (
    "each ingredient needs “nombre” and “unidad” (text) "
    "and “cantidad” (a number, or null)."
)


def es_ingrediente(dato):
    return (
        isinstance(dato, dict)
        and isinstance(dato.get("nombre"), str)
        and isinstance(dato.get("unidad"), str)
        and type(dato.get("cantidad", "")) in (int, float, type(None))
    )


def error_en_receta(receta):
    """Describe el primer error de una receta (editada a mano), o None."""
    if not isinstance(receta, dict):
        return "must be an object {...}."
    if not isinstance(receta.get("nombre"), str):
        return "“nombre” is missing."
    raciones = receta.get("raciones_base")
    if type(raciones) is not int or not 1 <= raciones <= 8:
        return "“raciones_base” must be a whole number from 1 to 8."
    if not isinstance(receta.get("notas"), str):
        return "“notas” must be text."
    pasos = receta.get("pasos")
    if not isinstance(pasos, list) or not all(isinstance(p, str) for p in pasos):
        return "“pasos” must be a list of texts."
    ingredientes = receta.get("ingredientes")
    if not isinstance(ingredientes, list):
        return "“ingredientes” must be a list."
    if not all(map(es_ingrediente, ingredientes)):
        return FORMATO_INGREDIENTE
    return None


# --- Cantidades ---

def leer_cantidad(texto):
    """Separa "150 g" en (150, "g"). Sin número no se escala: (None, "una pizca")."""
    texto = " ".join(texto.split())
    if not re.search(r"\d", texto):
        return None, texto
    # Vale la coma decimal (0,5), pero no "1,000": podría ser mil o uno.
    partes = re.fullmatch(r"(\d+(?:\.\d+|,\d{1,2})?) ?([^\W\d].*)?", texto)
    cantidad = float(partes[1].replace(",", ".")) if partes else 0
    if cantidad == 0:
        raise ValueError(f"Invalid quantity: {texto}")
    if cantidad.is_integer():
        cantidad = int(cantidad)
    return cantidad, partes[2] or ""


def escribir_cantidad(ingrediente):
    """Lo contrario de leer_cantidad, sin redondear: texto para editar."""
    if ingrediente["cantidad"] is None:
        return ingrediente["unidad"]
    return f"{ingrediente['cantidad']} {ingrediente['unidad']}".strip()


def formatear_cantidad(cantidad):
    """Máximo dos decimales, sin ceros sobrantes: 0.25 / 1.5 / 300."""
    return f"{cantidad:.2f}".rstrip("0").rstrip(".")


def escalar(receta, raciones):
    """Devuelve los ingredientes para esas raciones, sin tocar la receta."""
    factor = raciones / receta["raciones_base"]
    return [
        {**i, "cantidad": None if i["cantidad"] is None else i["cantidad"] * factor}
        for i in receta["ingredientes"]
    ]


def texto_cantidad(ingrediente):
    """Cantidad y unidad listas para mostrar: "1 cucharada", "una pizca"."""
    cantidad, unidad = ingrediente["cantidad"], ingrediente["unidad"]
    if cantidad is None:
        return unidad
    formas = SINGULARES if cantidad <= 1 else PLURALES
    return f"{formatear_cantidad(cantidad)} {formas.get(unidad, unidad)}".strip()


# --- Nombres de ingredientes ---

def limpiar(nombre):
    """Minúsculas, sin espacios sobrantes ni aclaraciones entre paréntesis."""
    return " ".join(re.sub(r"\([^)]*\)", " ", nombre.lower()).split())


def normalizar(nombre):
    """Clave para comparar: además, sin tildes y sin distinguir plurales."""
    nombre = unicodedata.normalize("NFD", limpiar(nombre))
    nombre = "".join(c for c in nombre if not unicodedata.combining(c))
    return " ".join(_sin_plural(palabra) for palabra in nombre.split())


def _sin_plural(palabra):
    # Quita "s" y luego "e", también en singular: tomate y tomates -> tomat.
    # El resultado no es una palabra real, solo tiene que coincidir.
    for final in "se":
        if len(palabra) > 3:
            palabra = palabra.removesuffix(final)
    return palabra


def catalogo(recetas, despensa):
    """Nombres de ingredientes ya usados, uno por ingrediente, ordenados."""
    nombres = {}
    usados = [i for r in recetas for i in r["ingredientes"]]
    for nombre in (i["nombre"] for i in usados + despensa):
        nombres.setdefault(normalizar(nombre), limpiar(nombre))
    return sorted(nombres.values(), key=normalizar)


def estandarizar(nombre, conocidos):
    """Devuelve el nombre ya usado para ese ingrediente o, si es nuevo, limpio."""
    clave = normalizar(nombre)
    for conocido in conocidos:
        if normalizar(conocido) == clave:
            return conocido
    return limpiar(nombre)


# --- Despensa ---

def medida(ingrediente):
    """Cantidad en unidad común, para comparar: 1 kg -> (1000, "g")."""
    unidad = normalizar(ingrediente["unidad"])
    comun, factor = EQUIVALENCIAS.get(unidad, (unidad, 1))
    return ingrediente["cantidad"] * factor, comun


def sobrante(tengo, necesito):
    """Lo que quedaría, en la unidad de la despensa; None si no se puede comparar."""
    if tengo["cantidad"] is None or necesito["cantidad"] is None:
        return None
    (hay, unidad), (hace_falta, otra) = medida(tengo), medida(necesito)
    if unidad != otra:
        return None
    # Redondeo para que 0,3 - 0,1 no deje 0,19999999999999998.
    queda = round((hay - hace_falta) * tengo["cantidad"] / hay, 4)
    return int(queda) if queda == int(queda) else queda


def faltantes(receta, despensa):
    """Lo que falta para la receta (con sus raciones base), como textos."""
    tengo = {normalizar(i["nombre"]): i for i in despensa}
    basicos = {normalizar(nombre) for nombre in BASICOS}
    faltan = {}
    for ingrediente in receta["ingredientes"]:
        clave = normalizar(ingrediente["nombre"])
        nombre = limpiar(ingrediente["nombre"])
        if clave in basicos:
            continue
        if clave not in tengo:
            faltan[clave] = nombre
        elif (sobrante(tengo[clave], ingrediente) or 0) < 0:
            hay, hace_falta = texto_cantidad(tengo[clave]), texto_cantidad(ingrediente)
            faltan[clave] = f"{nombre} (have {hay} of {hace_falta})"
    return list(faltan.values())


def que_cocino(recetas, despensa):
    """Devuelve (recetas posibles, [(receta casi posible, faltantes)])."""
    posibles, casi = [], []
    for receta in recetas:
        faltan = faltantes(receta, despensa)
        if not faltan:
            posibles.append(receta)
        elif len(faltan) <= MAX_FALTAN:
            casi.append((receta, faltan))
    casi.sort(key=lambda par: len(par[1]))
    return posibles, casi


def cocinar(receta, raciones, despensa):
    """Resta lo gastado. Devuelve (despensa nueva, cambios, sin descontar).

    Los cambios son pares (antes, después), con None si se acaba. No modifica
    la despensa original.
    """
    quedan = {normalizar(i["nombre"]): i for i in despensa}
    basicos = {normalizar(nombre) for nombre in BASICOS}
    cambios, sin_descontar = [], []
    for ingrediente in escalar(receta, raciones):
        clave = normalizar(ingrediente["nombre"])
        antes = quedan.get(clave)
        queda = sobrante(antes, ingrediente) if antes else None
        if queda is None:
            if clave not in basicos:
                sin_descontar.append(limpiar(ingrediente["nombre"]))
        elif queda > 0:
            quedan[clave] = {**antes, "cantidad": queda}
            cambios.append((antes, quedan[clave]))
        else:
            del quedan[clave]
            cambios.append((antes, None))
    return list(quedan.values()), cambios, sin_descontar
