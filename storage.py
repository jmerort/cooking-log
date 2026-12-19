"""Lectura y escritura de la despensa y las recetas (archivos JSON de data/)."""

import json
import os
from pathlib import Path

DATOS = Path(__file__).parent / "data"
RECETAS = DATOS / "recipies.json"
DESPENSA = DATOS / "groceries.json"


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


def guardar_recetas(recetas, ruta=RECETAS):
    guardar(ruta, recetas)


def cargar_despensa(ruta=DESPENSA):
    """Admite también nombres sueltos, que pasan a ser ingredientes sin cantidad."""
    despensa = [
        {"nombre": i, "cantidad": None, "unidad": ""} if isinstance(i, str) else i
        for i in cargar(ruta)
    ]
    if not all(map(es_ingrediente, despensa)):
        raise ValueError(f"{ruta.name}: {FORMATO_INGREDIENTE}")
    return despensa


def guardar_despensa(despensa, ruta=DESPENSA):
    guardar(ruta, despensa)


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
