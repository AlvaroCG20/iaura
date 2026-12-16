# app/modules/ia/generator.py
# Orquestador del flujo de generación masiva con Vertex AI, validación y persistencia.
from __future__ import annotations

import logging
from typing import Any
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.modules.evaluacion.models import ActividadPregunta, Pregunta, PreguntaAlternativa
from app.modules.ia.models import (
    CategoriaInteres,
    Contextualizacion,
    ContextualizacionAlternativa,
    DetalleInteres,
    PromptContextualizacion,
)
from app.modules.ia.llm_client import generar_contenido_json
from app.modules.ia.validator import validar_plantilla_deterministica
from app.modules.ia.judge import evaluar_coherencia_juez
from app.core.config import settings

logger = logging.getLogger(__name__)


def generar_plantilla_par(
    db: Session,
    id_actividad: int,
    id_sesion: int,
    pregunta: Pregunta,
    categoria: CategoriaInteres,
    tipo_detalle: str,
    muestra_detalles: list[dict[str, Any]],
    prompt_obj: PromptContextualizacion,
    forzar: bool = False,
) -> Contextualizacion:
    """
    Genera, valida y almacena una plantilla para (actividad, pregunta, categoria, tipo_detalle).
    Si ya existe y está aprobada, se respeta salvo que forzar=True.
    """
    existente = db.execute(
        select(Contextualizacion).where(
            Contextualizacion.id_actividad == id_actividad,
            Contextualizacion.id_sesion == id_sesion,
            Contextualizacion.id_pregunta == pregunta.id_pregunta,
            Contextualizacion.id_categoria == categoria.id_categoria,
            Contextualizacion.tipo_detalle == tipo_detalle,
        )
    ).scalar_one_or_none()

    resultado_global = db.execute(
        select(Contextualizacion).where(
            Contextualizacion.id_actividad == id_actividad,
            Contextualizacion.id_sesion == id_sesion,
            Contextualizacion.id_pregunta == pregunta.id_pregunta,
            Contextualizacion.id_categoria.is_(None),
        )
    ).scalar_one_or_none()
    if resultado_global and not forzar and not resultado_global.es_contextualizable:
        return resultado_global

    if existente and not forzar and existente.estado in ("aprobada", "generada"):
        return existente

    # Alternativas originales
    alts_orig = [
        {
            "id_alternativa": pa.alternativa.id_alternativa,
            "texto": pa.alternativa.texto,
            "orden": pa.orden,
        }
        for pa in sorted(pregunta.alternativas_asociadas, key=lambda pa: (pa.orden is None, pa.orden))
    ]

    # Lista de nombres de ejemplo para orientar al LLM
    ejemplos_nombres = ", ".join(d["nombre_detalle"] for d in muestra_detalles[:4])

    # Preparar prompt
    prompt_usuario = f"""{prompt_obj.plantilla}

DATOS DE ENTRADA:
- Categoría: {categoria.nombre}
- Tipo de detalle: {tipo_detalle}
- Ejemplos de detalles específicos que el estudiante puede tener en este tipo: [{ejemplos_nombres}]

PREGUNTA BASE A ADAPTAR:
Enunciado original:
"{pregunta.enunciado}"

Alternativas originales:
{[{ "id_alternativa": a["id_alternativa"], "texto": a["texto"] } for a in alts_orig]}
"""

    # Intentos con reintento ante fallos de validación
    max_intentos = 2
    resultado_ctx = None
    ultimo_error = ""

    for intento in range(max_intentos):
        try:
            data, tokens = generar_contenido_json(prompt_usuario)
            if not data.get("es_contextualizable", True):
                db.query(Contextualizacion).filter(
                    Contextualizacion.id_actividad == id_actividad,
                    Contextualizacion.id_sesion == id_sesion,
                    Contextualizacion.id_pregunta == pregunta.id_pregunta,
                    Contextualizacion.id_categoria.is_not(None),
                ).delete(synchronize_session=False)
                ctx = resultado_global or Contextualizacion(
                    id_actividad=id_actividad,
                    id_sesion=id_sesion,
                    id_pregunta=pregunta.id_pregunta,
                    id_categoria=None,
                    tipo_detalle=None,
                )
                ctx.pregunta_ctx = pregunta.enunciado
                ctx.es_contextualizable = False
                ctx.estado = "fallida"
                ctx.modelo_usado = settings.GEMINI_MODEL
                ctx.tokens_usados = tokens
                ctx.motivo_rechazo = "Pregunta abstracta o simbólica: la IA recomienda conservar el enunciado original."
                ctx.meta_evaluacion = {"tipo_plantilla": "resultado_global_no_contextualizable"}
                ctx.id_prompt_usado = prompt_obj.id_prompt
                db.add(ctx)
                db.commit()
                db.refresh(ctx)
                return ctx

            enun_plantilla = str(data.get("enunciado_plantilla", "")).strip()
            alts_plantilla = list(data.get("alternativas_plantilla", []))

            # 1. Validación determinista
            val_det = validar_plantilla_deterministica(
                enunciado_original=pregunta.enunciado,
                enunciado_plantilla=enun_plantilla,
                alternativas_originales=alts_orig,
                alternativas_plantilla=alts_plantilla,
                tipo_detalle=tipo_detalle,
            )

            if not val_det.valido:
                ultimo_error = "; ".join(val_det.motivos_rechazo)
                logger.warning("Intento %d falló validación determinista: %s", intento + 1, ultimo_error)
                continue

            # 2. Juez LLM
            juez_ok, juez_motivo, juez_evals = evaluar_coherencia_juez(
                enunciado_original=pregunta.enunciado,
                enunciado_plantilla=enun_plantilla,
                muestra_detalles=muestra_detalles,
                nombre_categoria=categoria.nombre,
                tipo_detalle=tipo_detalle,
            )

            # Persistir o actualizar
            ctx = existente or Contextualizacion(
                id_actividad=id_actividad,
                id_sesion=id_sesion,
                id_pregunta=pregunta.id_pregunta,
                id_categoria=categoria.id_categoria,
                tipo_detalle=tipo_detalle,
            )
            ctx.pregunta_ctx = enun_plantilla
            ctx.es_contextualizable = True
            ctx.estado = "generada" if (val_det.valido and juez_ok) else "fallida"
            ctx.motivo_rechazo = None if (val_det.valido and juez_ok) else f"Juez: {juez_motivo}"
            ctx.modelo_usado = settings.GEMINI_MODEL
            ctx.tokens_usados = tokens
            ctx.meta_evaluacion = {
                "advertencias": val_det.advertencias,
                "juez_motivo": juez_motivo,
                "juez_evaluaciones": juez_evals,
                "explicacion": data.get("explicacion_adaptacion", ""),
            }
            ctx.id_prompt_usado = prompt_obj.id_prompt
            db.add(ctx)
            db.flush()

            # Guardar alternativas plantilla
            # Limpiar anteriores si existían
            if existente:
                db.query(ContextualizacionAlternativa).filter(
                    ContextualizacionAlternativa.id_contextualizacion == ctx.id_contextualizacion
                ).delete()

            for ap in alts_plantilla:
                db.add(
                    ContextualizacionAlternativa(
                        id_contextualizacion=ctx.id_contextualizacion,
                        id_alternativa=ap["id_alternativa"],
                        texto_ctx=ap.get("texto_plantilla", ""),
                    )
                )

            db.commit()
            db.refresh(ctx)
            return ctx

        except Exception as e:
            logger.error("Error al generar plantilla con Vertex AI: %s", e)
            ultimo_error = str(e)

    # Si agotó intentos
    ctx = existente or Contextualizacion(
        id_actividad=id_actividad,
        id_sesion=id_sesion,
        id_pregunta=pregunta.id_pregunta,
        id_categoria=categoria.id_categoria,
        tipo_detalle=tipo_detalle,
    )
    ctx.pregunta_ctx = pregunta.enunciado
    ctx.es_contextualizable = True
    ctx.estado = "fallida"
    ctx.motivo_rechazo = f"Falló tras {max_intentos} intentos. Último error: {ultimo_error}"
    ctx.modelo_usado = settings.GEMINI_MODEL
    ctx.id_prompt_usado = prompt_obj.id_prompt
    db.add(ctx)
    db.commit()
    db.refresh(ctx)
    return ctx
