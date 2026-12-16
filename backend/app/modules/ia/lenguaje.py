# app/modules/ia/lenguaje.py
# Control del lenguaje que leen los estudiantes: sin jerga del currículo ni frases larguísimas.
from __future__ import annotations

import re

# Términos del sistema o del currículo que un estudiante de enseñanza media no identifica.
# Ojo: el vocabulario del propio contenido (función afín, potencias, pendiente…) sí se permite, pero explicado.
JERGA_ESTUDIANTE: list[tuple[re.Pattern, str]] = [
    (re.compile(r"\bOAs?\b(\s?\d+)?"), "código de objetivo («OA»)"),
    (re.compile(r"objetivos?\s+de\s+aprendizaje", re.I), "«objetivo de aprendizaje»"),
    (re.compile(r"\bejes?\s+(tem[aá]ticos?|de\s+contenidos?)", re.I), "«eje temático»"),
    (re.compile(r"\bindicador(es)?\b", re.I), "«indicador»"),
    (re.compile(r"\bcompetencias?\b", re.I), "«competencia»"),
    (re.compile(r"\bmetacogni\w*", re.I), "«metacognición»"),
    (re.compile(r"\bconsolid\w*", re.I), "«consolidar»"),
    (re.compile(r"\btransferi\w*", re.I), "«transferir»"),
    (re.compile(r"representaciones\s+pict\w*", re.I), "«representaciones pictóricas»"),
    (re.compile(r"\bhabilidades?\s+(cognitiv\w*|blandas)", re.I), "«habilidades cognitivas»"),
]

MAX_PALABRAS_POR_FRASE = 30


def encontrar_jerga(texto: str) -> list[str]:
    """Nombres legibles de la jerga que aparece en el texto (vacío si no hay)."""
    return [nombre for patron, nombre in JERGA_ESTUDIANTE if patron.search(texto or "")]


def frase_mas_larga(texto: str) -> int:
    """Cantidad de palabras de la frase más larga."""
    frases = [f for f in re.split(r"[.!?¡¿;:\n]+", texto or "") if f.strip()]
    return max((len(f.split()) for f in frases), default=0)


def problemas_de_lenguaje(texto: str) -> list[str]:
    """Motivos por los que un texto no sirve para un estudiante. Lista vacía = está bien."""
    problemas = []
    jerga = encontrar_jerga(texto)
    if jerga:
        problemas.append("usa lenguaje técnico que el estudiante no conoce: " + ", ".join(jerga))
    largo = frase_mas_larga(texto)
    if largo > MAX_PALABRAS_POR_FRASE:
        problemas.append(f"tiene una frase de {largo} palabras; usa frases de máximo {MAX_PALABRAS_POR_FRASE}")
    return problemas
