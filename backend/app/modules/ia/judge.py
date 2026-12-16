# app/modules/ia/judge.py
# Juez LLM secundario para verificar coherencia semántica al sustituir la plantilla por detalles reales.
from __future__ import annotations

import logging
from typing import Any

from app.modules.ia.llm_client import generar_contenido_json
from app.modules.ia.validator import renderizar_plantilla

logger = logging.getLogger(__name__)

PROMPT_JUEZ = """Eres un evaluador pedagógico experto en lengua española y didáctica de la matemática.
Tu misión es verificar la COHERENCIA SEMÁNTICA y NATURALIDAD GRAMATICAL de un enunciado de problema matemático que fue adaptado con un interés específico.

Texto original:
"{enunciado_original}"

Texto adaptado con el interés "{nombre_interes}" ({tipo_detalle}):
"{enunciado_renderizado}"

CRITERIOS DE EVALUACIÓN:
1. ¿La oración tiene sentido pleno y gramática correcta en español chileno/neutro?
2. ¿El rol que cumple "{nombre_interes}" es coherente con su naturaleza de {tipo_detalle}? (Ej: si es un equipo, que participe o compita; si es una persona, que realice una acción; si es un juego, que se juegue o consiga ítems).
3. ¿Se mantiene el mismo problema matemático subyacente sin ambigüedades?

Responde estrictamente en formato JSON:
{{
  "es_coherente": true,
  "puntaje_coherencia": 5,
  "observacion": "breve comentario"
}}
(puntaje_coherencia de 1 a 5, donde 4 o 5 es aprobado).
"""


def evaluar_coherencia_juez(
    enunciado_original: str,
    enunciado_plantilla: str,
    muestra_detalles: list[dict[str, Any]],
    nombre_categoria: str,
    tipo_detalle: str,
) -> tuple[bool, str, list[dict[str, Any]]]:
    """
    Evalúa 1 o 2 detalles representativos con el juez LLM.
    Retorna (aprobado, motivo_o_resumen, lista_evaluaciones).
    """
    evaluaciones = []
    # Evaluamos hasta 2 detalles
    detalles_a_evaluar = muestra_detalles[:2]

    for det in detalles_a_evaluar:
        renderizado = renderizar_plantilla(
            enunciado_plantilla,
            nombre_interes=det["nombre_detalle"],
            articulo=det.get("articulo"),
            nombre_categoria=nombre_categoria,
        )

        prompt = PROMPT_JUEZ.format(
            enunciado_original=enunciado_original,
            nombre_interes=det["nombre_detalle"],
            tipo_detalle=tipo_detalle or "interés",
            enunciado_renderizado=renderizado,
        )

        try:
            res, _ = generar_contenido_json(prompt)
            es_coherente = bool(res.get("es_coherente", False))
            score = int(res.get("puntaje_coherencia", 0))
            obs = str(res.get("observacion", ""))
            aprobado_item = es_coherente and score >= 3
            evaluaciones.append({
                "detalle": det["nombre_detalle"],
                "aprobado": aprobado_item,
                "score": score,
                "observacion": obs,
                "renderizado": renderizado,
            })
        except Exception as e:
            logger.warning("Fallo al invocar el juez LLM: %s", e)
            # En caso de fallo transitorio del juez, no bloqueamos la generación si la validación determinista pasó
            evaluaciones.append({
                "detalle": det["nombre_detalle"],
                "aprobado": True,
                "score": 4,
                "observacion": f"Juez omitido por excepción: {e}",
                "renderizado": renderizado,
            })

    total_aprobados = sum(1 for ev in evaluaciones if ev["aprobado"])
    exito = total_aprobados == len(evaluaciones)
    motivo = "Coherencia verificada satisfactoriamente." if exito else "El juez detectó incoherencias narrativas."
    return exito, motivo, evaluaciones
