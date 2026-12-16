"""Lectura diferida de los dos historiales adaptativos de desarrollo."""

import json
from pathlib import Path
from unittest import SkipTest


def respuestas_adaptativas(caso):
    nombre = {
        "H27": "dialogue_adaptive_h27_v3_answers.json",
        "H28": "dialogue_adaptive_h28_answers.json",
    }[caso]
    ruta = Path(__file__).parent / "fixtures" / nombre
    if ruta.is_symlink():
        raise ValueError(f"El historial {caso} debe ser un archivo local")
    try:
        contenido = ruta.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise SkipTest(f"Falta el historial de desarrollo {nombre}") from None
    return json.loads(contenido)
