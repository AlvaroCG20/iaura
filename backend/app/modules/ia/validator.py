# app/modules/ia/validator.py
# Validador determinista multinivel para plantillas de preguntas y alternativas generadas por IA.
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from app.modules.ia.cuestionario import frases_sin_dato


@dataclass
class ResultadoValidacion:
    valido: bool
    motivos_rechazo: list[str] = field(default_factory=list)
    advertencias: list[str] = field(default_factory=list)


_NUM_REGEX = re.compile(r"(?<![a-zA-Z\\])\b\d+(?:[.,]\d+)?\b")


def extraer_numeros_normalizados(texto: str) -> list[str]:
    """Extrae todos los números normalizando coma a punto (ej: '28,8' -> '28.8', '31.000' -> '31000')."""
    if not texto:
        return []
    # Eliminar separadores de miles de LaTeX como \, o puntos entre miles
    limpio = texto.replace(r"\,", "").replace(r"\$", "").replace("$", "")
    limpio = re.sub(r"(\d+)\.(\d{3})\b", r"\1\2", limpio)
    coincidencias = _NUM_REGEX.findall(limpio)
    # Normalizar coma decimal a punto y quitar ceros trailing
    normalizados = []
    for c in coincidencias:
        n = c.replace(",", ".")
        try:
            val = float(n)
            normalizados.append(f"{val:g}")
        except ValueError:
            normalizados.append(n)
    return normalizados


def validar_plantilla_deterministica(
    enunciado_original: str,
    enunciado_plantilla: str,
    alternativas_originales: list[dict[str, Any]],
    alternativas_plantilla: list[dict[str, Any]],
    tipo_detalle: str | None = None,
) -> ResultadoValidacion:
    """
    Verifica las invariantes matemáticas y estructurales:
    1. Presencia obligatoria de {INTERES}.
    2. Conservación de las magnitudes numéricas clave del enunciado original.
    3. Mismo número de alternativas y correspondencia de IDs.
    4. Balance de delimitadores LaTeX ($...$, $$...$$).
    """
    motivos: list[str] = []
    advs: list[str] = []

    # 1. Placeholders
    if "{INTERES}" not in enunciado_plantilla:
        motivos.append("El enunciado plantilla no contiene el placeholder obligatorio {INTERES}.")

    # 1b. {FAVORITO} / {PREFERENCIA}: no se conoce su género ni su número, así que no admiten artículo ni posesivo delante.
    if re.search(r"\b(el|la|los|las|un|una|unos|unas|este|esta|ese|esa|su|sus|mi|mis|tu|tus)\s+\{(FAVORITO|PREFERENCIA)\}", enunciado_plantilla, re.IGNORECASE):
        motivos.append("{FAVORITO} y {PREFERENCIA} no pueden llevar artículo ni posesivo delante (no se conoce su género ni número).")

    # 2. Balance LaTeX
    if enunciado_plantilla.count("$$") % 2 != 0:
        motivos.append("Delimitadores de bloque LaTeX '$$' desbalanceados en el enunciado.")
    else:
        # Contar $ simples quitando los $$
        sin_dobles = enunciado_plantilla.replace("$$", "")
        # Omitir escapes \$
        sin_escapes = sin_dobles.replace(r"\$", "")
        if sin_escapes.count("$") % 2 != 0:
            motivos.append("Delimitadores inline LaTeX '$' desbalanceados en el enunciado.")

    # 3. Invariante numérica en el enunciado
    nums_orig = set(extraer_numeros_normalizados(enunciado_original))
    nums_plantilla = set(extraer_numeros_normalizados(enunciado_plantilla))

    # Los números del original deben estar presentes en la plantilla
    faltantes = nums_orig - nums_plantilla
    if faltantes:
        motivos.append(f"Se perdieron números esenciales del problema original: {sorted(faltantes)}.")

    # Números nuevos inventados por el LLM (excepto variaciones menores)
    sobrantes = nums_plantilla - nums_orig
    if len(sobrantes) > 2:
        advs.append(f"El LLM introdujo números adicionales en el enunciado: {sorted(sobrantes)}.")

    # 4. Alternativas múltiples
    if len(alternativas_originales) != len(alternativas_plantilla):
        motivos.append(
            f"Cantidad de alternativas no coincide: original tiene {len(alternativas_originales)}, plantilla tiene {len(alternativas_plantilla)}."
        )
    else:
        # Mismo orden e IDs
        for orig, plant in zip(alternativas_originales, alternativas_plantilla):
            if orig["id_alternativa"] != plant.get("id_alternativa"):
                motivos.append(
                    f"Descalce de alternativa: se esperaba id {orig['id_alternativa']} pero llegó {plant.get('id_alternativa')}."
                )
                break

            if re.search(r"\{(FAVORITO|PREFERENCIA)\}", str(plant.get("texto_plantilla", ""))):
                motivos.append(f"La alternativa id {orig['id_alternativa']} usa {{FAVORITO}} o {{PREFERENCIA}}: solo se permiten en el enunciado.")
                break

            # Números de la alternativa deben mantenerse
            nums_alt_orig = set(extraer_numeros_normalizados(orig["texto"]))
            nums_alt_plant = set(extraer_numeros_normalizados(plant.get("texto_plantilla", "")))
            if nums_alt_orig and not (nums_alt_orig & nums_alt_plant):
                motivos.append(
                    f"La alternativa id {orig['id_alternativa']} alteró el valor numérico (original: {orig['texto']}, plantilla: {plant.get('texto_plantilla')})."
                )

    return ResultadoValidacion(
        valido=len(motivos) == 0,
        motivos_rechazo=motivos,
        advertencias=advs,
    )


# Si el estudiante no contestó ese dato, el marcador se reemplaza por una frase genérica que la plantilla debe admitir.
# (las frases dependen de la categoría: ver `cuestionario.frases_sin_dato`)


def renderizar_plantilla(
    plantilla: str,
    nombre_interes: str,
    articulo: str | None = None,
    nombre_categoria: str | None = None,
    favorito: str | None = None,
    preferencia: str | None = None,
) -> str:
    """Aplica la sustitución de placeholders cuidando espacios redundantes.

    `{FAVORITO}` y `{PREFERENCIA}` son opcionales: vienen del cuestionario del estudiante (su personaje/equipo/elemento
    favorito dentro del gusto y lo que más le gusta hacer). Sin dato, se usa una frase genérica."""
    art = (articulo or "").strip()
    texto = plantilla.replace("{ART_INTERES}", art)
    sin_fav, sin_pref = frases_sin_dato(nombre_categoria)
    texto = texto.replace("{FAVORITO}", (favorito or "").strip() or sin_fav)
    texto = texto.replace("{PREFERENCIA}", (preferencia or "").strip() or sin_pref)
    texto = texto.replace("{INTERES}", nombre_interes.strip())
    if nombre_categoria:
        texto = texto.replace("{CATEGORIA}", nombre_categoria.strip())

    # Limpiar espacios dobles generados cuando el artículo es vacío
    texto = re.sub(r" {2,}", " ", texto)
    # Limpiar combinaciones como "de el" -> "del", "a el" -> "al" si ocurrieron
    texto = re.sub(r"\bde el\b", "del", texto, flags=re.IGNORECASE)
    texto = re.sub(r"\ba el\b", "al", texto, flags=re.IGNORECASE)
    return texto.strip()
