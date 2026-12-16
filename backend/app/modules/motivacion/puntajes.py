"""Puntaje por factor: media de sus ítems (1–5). Se calcula si respondió al menos 2/3 de los ítems del factor."""
import math

from app.modules.motivacion.instrumentos import factores

FRACCION_MINIMA = 2 / 3


def puntajes(instrumento: str, items: dict[str, int | None]) -> dict[str, float | None]:
    """{clave del factor: media o None}. `items` usa los códigos «A1», «B3»…; None/ausente = sin responder."""
    salida: dict[str, float | None] = {}
    for f in factores(instrumento):
        valores = [items.get(c) for c in f.codigos()]
        validos = [v for v in valores if v is not None]
        if len(validos) < math.ceil(len(valores) * FRACCION_MINIMA - 1e-9):
            salida[f.clave] = None
        else:
            salida[f.clave] = round(sum(validos) / len(validos), 4)
    return salida
