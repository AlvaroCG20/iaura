# app/modules/ia/generator_batch.py
# Generador optimizado por pregunta (1 llamada al LLM por ítem que resuelve todas las categorías de la sesión).
from __future__ import annotations

import json
import logging
from typing import Any, Callable
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.modules.evaluacion.models import Pregunta
from app.modules.ia.models import (
    Contextualizacion,
    ContextualizacionAlternativa,
    PromptContextualizacion,
)
from app.modules.ia.llm_provider import get_llm_provider
from app.modules.ia.cuestionario import POR_NOMBRE
from app.modules.ia.validator import validar_plantilla_deterministica
from app.core.config import settings

logger = logging.getLogger(__name__)


PROMPT_BATCH_PREGUNTA = """Eres un experto en didáctica de la matemática para enseñanza media (currículum MINEDUC de Chile) y en diseño de problemas contextualizados.

Tu misión es REESCRIBIR COMPLETAMENTE el escenario de UNA pregunta de matemática para que la situación nazca de forma NATURAL de los intereses de los estudiantes, conservando EXACTA la estructura matemática.

=== REGLA DE ORO DE INMERSIÓN ===
NO te limites a mencionar el interés ni a agregar una frase decorativa tipo "Como parte de una promoción inspirada en {INTERES}...". Eso está PROHIBIDO.
Debes CONSTRUIR UN ESCENARIO NUEVO Y COMPLETO que pertenezca al mundo del interés, donde los mismos números y la misma operación tengan sentido.

Ejemplo de reescritura total:
- Pregunta original: "Una empresa de limpieza de autos cobra $20000 base más $5000 por cada servicio extra, con 15% de descuento si se contratan más de 3. ¿Cuánto paga alguien con 5 extras?"
- BIEN (videojuego): "En el servidor de {INTERES}, el paquete base de construcción cuesta $20000 y cada mod adicional vale $5000. Si instalas más de 3 mods, recibes un 15% de descuento sobre el total. ¿Cuánto paga un jugador que instala el paquete base y 5 mods?"
- BIEN (artista/música): "Para el concierto de {INTERES}, la entrada general cuesta $20000 y cada pase VIP adicional vale $5000. Al comprar más de 3 pases VIP, se aplica un 15% de descuento al total. ¿Cuánto paga una persona que compra la entrada y 5 pases VIP?"
- BIEN (deportes/equipo): "En el estadio de {INTERES}, la entrada general cuesta $20000 y cada producto oficial adicional vale $5000. Si compras más de 3 productos adicionales, obtienes un 15% de descuento en el total. ¿Cuánto paga un hincha que compra la entrada y 5 productos oficiales?"

=== REGLAS MATEMÁTICAS INQUEBRANTABLES ===
1. NO MODIFIQUES NINGÚN NÚMERO, VALOR, COEFICIENTE, FÓRMULA NI PORCENTAJE. Deben aparecer EXACTAMENTE los mismos que en el original.
2. La incógnita, la pregunta final y la operación necesaria para resolverla deben ser IDÉNTICAS al original. La respuesta correcta no puede cambiar.
3. Las alternativas deben conservar los mismos valores numéricos y el mismo orden. Si una alternativa tiene una unidad textual (ej: "minutos", "dulces", "pesos"), adáptala al nuevo escenario sin cambiar su valor.
4. La dificultad cognitiva debe ser la misma.

=== CRITERIO DE COHERENCIA HONESTA ===
Para cada par (categoría, tipo_detalle) que te entrego, evalúa si el ESCENARIO puede reescribirse de forma natural.
- Si logras un escenario natural e inmersivo, inclúyelo en "variantes" con coherencia >= 4.
- Si una categoría o tipo no encaja de forma natural con el concepto matemático de la pregunta, simplemente NO la incluyas en "variantes". (Es mejor que un alumno reciba la pregunta original a que reciba una adaptación absurda).

=== PLACEHOLDERS ===
1. Usa {INTERES} donde vaya el nombre propio del interés (ej: Minecraft, Taylor Swift, Colo-Colo).
2. Usa {ART_INTERES} inmediatamente antes de {INTERES} SOLO cuando la frase requiera artículo definido o preposición articulada (ej: "la tienda de {ART_INTERES} {INTERES}").
3. La plantilla debe quedar coherente al reemplazar {INTERES} por CUALQUIERA de los ejemplos reales que te entrego para ese tipo.
4. OPCIONALES: {FAVORITO} es el personaje, equipo o elemento favorito que el estudiante tiene dentro de ese interés (ej: Steve en Minecraft, un jugador de un equipo, un personaje de una película). {PREFERENCIA} es lo que más le gusta hacer dentro de ese interés (ej: construir). Úsalos solo si el escenario queda natural, como máximo una vez cada uno, y nunca dentro de fórmulas ni en las alternativas. No todos los estudiantes contestaron estos datos: cuando falta, se reemplazan por la frase de los campos si_falta_favorito y si_falta_preferencia de cada par, así que cada oración debe ser gramatical con el dato real y con esa frase (ej: "junto a {FAVORITO}", "dedica la tarde a {PREFERENCIA}"). Qué significa cada uno en cada categoría está en los campos favorito_significa y preferencia_significa de PARES_JSON: úsalos solo donde ese significado encaje con la frase (por ejemplo, la canción favorita no encaja con «dedica la tarde a»). GÉNERO Y NÚMERO: no sabemos si el dato es masculino, femenino, singular o plural (puede ser «Steve» o «los Minions y Gru»). Por eso {FAVORITO} y {PREFERENCIA} solo pueden ir como complemento después de una preposición o conector («con», «junto a», «de», «para», «como», «a»), NUNCA como sujeto de un verbo, y NUNCA con artículo, posesivo, demostrativo o adjetivo pegado (ni antes ni después): no escribas «el {FAVORITO}», «tu {FAVORITO} querido» ni «{FAVORITO} reúne». Tampoco uses adjetivos o participios que deban concordar con el dato. Habla siempre al estudiante en segunda persona («tú») sin marcar su género.
{INTERES} sigue siendo obligatorio y el escenario debe funcionar completo aunque falten estos datos.

PREGUNTA BASE:
Enunciado:
"__ENUNCIADO_ORIGINAL__"

Alternativas base:
__ALTERNATIVAS_JSON__

CATEGORÍAS Y TIPOS PRESENTES EN LOS ALUMNOS DE ESTA ACTIVIDAD:
__PARES_JSON__

Responde ÚNICAMENTE con un JSON válido con esta estructura EXACTA:
{
  "es_contextualizable": true,
  "variantes": [
    {
      "id_categoria": 1,
      "tipo_detalle": "equipo",
      "coherencia": 5,
      "enunciado_plantilla": "escenario reescrito completo con {INTERES} y {ART_INTERES}",
      "alternativas_plantilla": [
        {"id_alternativa": 10, "texto_plantilla": "..."}
      ],
      "explicacion_adaptacion": "qué escenario del mundo del interés usé y por qué es natural"
    }
  ]
}

Si la pregunta es puramente abstracta o simbólica (definiciones matemáticas teóricas, propiedades puras, álgebra sin contexto) y NINGÚN interés le da un escenario natural, responde: {"es_contextualizable": false, "variantes": []}
"""


PROMPT_LOTE_RESCATE = """Eres un experto en didáctica de la matemática para enseñanza media (currículum MINEDUC de Chile).

Para esta pregunta de matemática, los siguientes intereses ESPECÍFICOS de algunos estudiantes no pudieron ser cubiertos con plantillas genéricas. Debes generar una versión a medida para CADA UNO de ellos en una sola respuesta JSON.

REGLAS:
1. Reescritura total del escenario al mundo del interés específico indicado.
2. NO alteres ningún número, fórmula ni porcentaje.
3. La incógnita y las operaciones son idénticas al original.
4. Mantén las alternativas y su orden numérico intacto.
5. Usa el placeholder {INTERES} donde deba ir el nombre del interés.

PREGUNTA BASE:
Enunciado:
"__ENUNCIADO_ORIGINAL__"

Alternativas base:
__ALTERNATIVAS_JSON__

INTERESES ESPECÍFICOS A ADAPTAR:
__INTERESES_JSON__

Responde ÚNICAMENTE con un JSON válido:
{
  "variantes_especificas": [
    {
      "id_detalle": 6,
      "id_categoria": 1,
      "enunciado_plantilla": "escenario reescrito completo para este interés con {INTERES}",
      "alternativas_plantilla": [
        {"id_alternativa": 10, "texto_plantilla": "..."}
      ],
      "coherencia": 5,
      "explicacion": "por qué encaja"
    }
  ]
}
"""


def _significados(nombre_categoria: str) -> dict[str, str]:
    """Qué significan {FAVORITO} y {PREFERENCIA} en esa categoría (lo que pregunta el cuestionario) y qué frase los reemplaza si falta el dato."""
    c = POR_NOMBRE.get(nombre_categoria)
    if not c:
        return {}
    return {"favorito_significa": c.favorito_significa, "preferencia_significa": c.preferencia_significa,
            "si_falta_favorito": c.sin_favorito, "si_falta_preferencia": c.sin_preferencia}


def procesar_pregunta_en_lote(
    db: Session,
    id_actividad: int,
    id_sesion: int,
    pregunta: Pregunta,
    pares_necesarios: list[dict[str, Any]],  # Solo los pares de la sesión actual
    prompt_obj: PromptContextualizacion,
    forzar: bool = False,
    callback_progreso: Callable[[str, int, int], None] | None = None,
    pares_exactos: set[tuple[int, str]] | None = None,  # {(id_categoria, tipo_detalle)} exactos a generar para esta pregunta
) -> dict[str, int]:
    """
    Procesa una pregunta en exactamente 1 llamada principal (y a lo sumo 1 de rescate agrupado si faltan intereses).
    CERO llamadas individuales una por una.
    
    Si se proporciona `pares_exactos`, SOLO se generan esos pares exactos para esta pregunta.
    """
    alts_orig = [
        {"id_alternativa": pa.alternativa.id_alternativa, "texto": pa.alternativa.texto, "orden": pa.orden}
        for pa in sorted(pregunta.alternativas_asociadas, key=lambda pa: (pa.orden is None, pa.orden))
    ]

    # Filtrar solo los pares que debemos generar (exactos si se especifica, o filtrados por existencia/forzar)
    pares_a_generar = []
    for par in pares_necesarios:
        id_c = par["id_categoria"]
        tipo = par["tipo_detalle"]
        if pares_exactos is not None:
            if (id_c, tipo) not in pares_exactos:
                continue  # Saltar: no está en la lista exacta de lo que debemos generar
        existente = db.execute(
            select(Contextualizacion).where(
                Contextualizacion.id_actividad == id_actividad,
                Contextualizacion.id_sesion == id_sesion,
                Contextualizacion.id_pregunta == pregunta.id_pregunta,
                Contextualizacion.id_categoria == id_c,
                Contextualizacion.tipo_detalle == tipo,
            )
        ).scalar_one_or_none()

        if not existente or forzar or existente.estado not in ("aprobada", "generada"):
            pares_a_generar.append(par)

    if not pares_a_generar:
        return {"generadas": 0, "fallidas": 0, "omitidas": len(pares_necesarios), "tokens_usados": 0}

    pares_resumen = [
        {
            "id_categoria": p["id_categoria"],
            "categoria": p["nombre_categoria"],
            "tipo_detalle": p["tipo_detalle"],
            "ejemplos_detalles": [d["nombre_detalle"] for d in p.get("muestra_detalles", [])[:3]],
            **_significados(p["nombre_categoria"]),
        }
        for p in pares_a_generar
    ]

    prompt_texto = (
        PROMPT_BATCH_PREGUNTA
        .replace("__ENUNCIADO_ORIGINAL__", pregunta.enunciado)
        .replace("__ALTERNATIVAS_JSON__", json.dumps([{"id_alternativa": a["id_alternativa"], "texto": a["texto"]} for a in alts_orig], ensure_ascii=False))
        .replace("__PARES_JSON__", json.dumps(pares_resumen, ensure_ascii=False))
    )

    provider = get_llm_provider()
    model_name = getattr(provider, "model_name", settings.COPILOT_MODEL)

    data, tokens = provider.generar_json(prompt_texto)

    generadas = 0
    fallidas = 0

    es_ctx = data.get("es_contextualizable", True)
    if not es_ctx:
        # Una clasificación global no depende de los intereses y se revisa una sola vez.
        db.query(Contextualizacion).filter(
            Contextualizacion.id_actividad == id_actividad,
            Contextualizacion.id_sesion == id_sesion,
            Contextualizacion.id_pregunta == pregunta.id_pregunta,
            Contextualizacion.id_categoria.is_not(None),
        ).delete(synchronize_session=False)
        ctx = _obtener_o_crear_ctx(db, id_actividad, id_sesion, pregunta.id_pregunta, None, None)
        ctx.pregunta_ctx = pregunta.enunciado
        ctx.es_contextualizable = False
        ctx.estado = "fallida"
        ctx.modelo_usado = model_name
        ctx.tokens_usados = tokens
        ctx.motivo_rechazo = "Pregunta abstracta o simbólica: la IA recomienda conservar el enunciado original."
        ctx.meta_evaluacion = {"tipo_plantilla": "resultado_global_no_contextualizable"}
        ctx.id_prompt_usado = prompt_obj.id_prompt
        db.add(ctx)
        db.flush()
        if ctx.id_contextualizacion:
            db.query(ContextualizacionAlternativa).filter(
                ContextualizacionAlternativa.id_contextualizacion == ctx.id_contextualizacion
            ).delete(synchronize_session=False)
        db.flush()
        return {"generadas": 0, "fallidas": 1, "omitidas": 0, "tokens_usados": tokens}

    # Una nueva generación contextualizable reemplaza cualquier diagnóstico global anterior.
    resultado_global = _obtener_ctx_global(db, id_actividad, id_sesion, pregunta.id_pregunta)
    if resultado_global:
        db.delete(resultado_global)
        db.flush()

    variantes = data.get("variantes", [])
    mapa_variantes = {(v["id_categoria"], v.get("tipo_detalle")): v for v in variantes}

    pares_no_cubiertos: list[dict[str, Any]] = []

    for par in pares_a_generar:
        clave = (par["id_categoria"], par["tipo_detalle"])
        var = mapa_variantes.get(clave)

        if not var or int(var.get("coherencia", 5)) < 4:
            # Este tipo no encajó de forma genérica; recolectar sus intereses reales para lote de rescate
            pares_no_cubiertos.append(par)
            continue

        coherencia = int(var.get("coherencia", 5))
        enun_plantilla = str(var.get("enunciado_plantilla", "")).strip()
        alts_plantilla = list(var.get("alternativas_plantilla", []))

        val_det = validar_plantilla_deterministica(
            enunciado_original=pregunta.enunciado,
            enunciado_plantilla=enun_plantilla,
            alternativas_originales=alts_orig,
            alternativas_plantilla=alts_plantilla,
            tipo_detalle=par["tipo_detalle"],
        )

        ctx = _obtener_o_crear_ctx(db, id_actividad, id_sesion, pregunta.id_pregunta, par["id_categoria"], par["tipo_detalle"])
        ctx.modelo_usado = model_name
        ctx.id_prompt_usado = prompt_obj.id_prompt
        ctx.tokens_usados = tokens // max(1, len(pares_a_generar))

        if val_det.valido:
            ctx.pregunta_ctx = enun_plantilla
            ctx.es_contextualizable = True
            ctx.estado = "generada"
            ctx.motivo_rechazo = None
            ctx.meta_evaluacion = {
                "coherencia": coherencia,
                "advertencias": val_det.advertencias,
                "explicacion": var.get("explicacion_adaptacion", ""),
                "tipo_plantilla": "generica_por_tipo",
            }
            db.add(ctx)
            db.flush()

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
            generadas += 1
        else:
            ctx.pregunta_ctx = enun_plantilla or pregunta.enunciado
            ctx.estado = "fallida"
            ctx.motivo_rechazo = "; ".join(val_det.motivos_rechazo)
            ctx.meta_evaluacion = {"coherencia": coherencia, "tipo_plantilla": "generica_por_tipo"}
            fallidas += 1
            db.add(ctx)

    db.flush()

    # Si hubo pares no cubiertos, hacer a lo sumo 1 ÚNICA llamada agrupada de rescate con los intereses reales
    if pares_no_cubiertos:
        res_rescate = _ejecutar_rescate_agrupado_sesion(
            db=db,
            id_actividad=id_actividad,
            id_sesion=id_sesion,
            pregunta=pregunta,
            pares_no_cubiertos=pares_no_cubiertos,
            alts_orig=alts_orig,
            prompt_obj=prompt_obj,
            model_name=model_name,
        )
        generadas += res_rescate["generadas"]
        fallidas += res_rescate["fallidas"]
        tokens += res_rescate["tokens_usados"]

    return {
        "generadas": generadas,
        "fallidas": fallidas,
        "omitidas": 0,
        "tokens_usados": tokens,
    }


def _ejecutar_rescate_agrupado_sesion(
    db: Session,
    id_actividad: int,
    id_sesion: int,
    pregunta: Pregunta,
    pares_no_cubiertos: list[dict[str, Any]],
    alts_orig: list[dict[str, Any]],
    prompt_obj: PromptContextualizacion,
    model_name: str,
) -> dict[str, int]:
    """
    Ejecuta UNA SOLA llamada con el paquete de todos los intereses puntuales de los alumnos
    que no tuvieron plantilla genérica, evitando bucles repetitivos.
    """
    # Extraer solo los intereses de los alumnos reales presentes en esos pares
    intereses_a_rescatar = []
    vistos_det = set()
    for par in pares_no_cubiertos:
        for d in par.get("muestra_detalles", []):
            if d["id_detalle"] not in vistos_det:
                vistos_det.add(d["id_detalle"])
                intereses_a_rescatar.append({
                    "id_detalle": d["id_detalle"],
                    "nombre_detalle": d["nombre_detalle"],
                    "id_categoria": par["id_categoria"],
                    "categoria": par["nombre_categoria"],
                    "tipo_detalle": par["tipo_detalle"],
                })

    if not intereses_a_rescatar:
        return {"generadas": 0, "fallidas": 0, "tokens_usados": 0}

    # Máximo 6 intereses por lote de rescate para asegurar precisión
    intereses_a_rescatar = intereses_a_rescatar[:6]

    prompt_rescate = (
        PROMPT_LOTE_RESCATE
        .replace("__ENUNCIADO_ORIGINAL__", pregunta.enunciado)
        .replace("__ALTERNATIVAS_JSON__", json.dumps([{"id_alternativa": a["id_alternativa"], "texto": a["texto"]} for a in alts_orig], ensure_ascii=False))
        .replace("__INTERESES_JSON__", json.dumps(intereses_a_rescatar, ensure_ascii=False))
    )

    provider = get_llm_provider()
    try:
        data_res, tokens_res = provider.generar_json(prompt_rescate)
    except Exception as e:
        logger.warning("Fallo en lote de rescate agrupado para pregunta #%d: %s", pregunta.id_pregunta, e)
        return {"generadas": 0, "fallidas": len(intereses_a_rescatar), "tokens_usados": 0}

    generadas = 0
    fallidas = 0
    variantes_esp = data_res.get("variantes_especificas", [])
    mapa_esp = {v["id_detalle"]: v for v in variantes_esp if "id_detalle" in v}

    for item_det in intereses_a_rescatar:
        id_det = item_det["id_detalle"]
        id_cat = item_det["id_categoria"]
        tipo_esp = f"esp:{id_det}"

        v_esp = mapa_esp.get(id_det)
        ctx = _obtener_o_crear_ctx(db, id_actividad, id_sesion, pregunta.id_pregunta, id_cat, tipo_esp)
        ctx.modelo_usado = model_name
        ctx.id_prompt_usado = prompt_obj.id_prompt
        ctx.tokens_usados = tokens_res // max(1, len(intereses_a_rescatar))

        if not v_esp:
            ctx.pregunta_ctx = pregunta.enunciado
            ctx.estado = "fallida"
            ctx.motivo_rechazo = "El LLM no generó variante en el lote de rescate."
            fallidas += 1
            db.add(ctx)
            continue

        enun = str(v_esp.get("enunciado_plantilla", "")).strip()
        alts = list(v_esp.get("alternativas_plantilla", []))
        coherencia = int(v_esp.get("coherencia", 5))

        val_det = validar_plantilla_deterministica(
            enunciado_original=pregunta.enunciado,
            enunciado_plantilla=enun,
            alternativas_originales=alts_orig,
            alternativas_plantilla=alts,
            tipo_detalle=item_det["tipo_detalle"],
        )

        if val_det.valido:
            ctx.pregunta_ctx = enun
            ctx.es_contextualizable = True
            ctx.estado = "generada"
            ctx.motivo_rechazo = None
            ctx.meta_evaluacion = {
                "coherencia": coherencia,
                "explicacion": v_esp.get("explicacion", ""),
                "tipo_plantilla": "especifica_por_interes",
                "id_detalle_exclusivo": id_det,
                "nombre_detalle_exclusivo": item_det["nombre_detalle"],
            }
            db.add(ctx)
            db.flush()

            db.query(ContextualizacionAlternativa).filter(
                ContextualizacionAlternativa.id_contextualizacion == ctx.id_contextualizacion
            ).delete()

            for ap in alts:
                db.add(
                    ContextualizacionAlternativa(
                        id_contextualizacion=ctx.id_contextualizacion,
                        id_alternativa=ap["id_alternativa"],
                        texto_ctx=ap.get("texto_plantilla", ""),
                    )
                )
            generadas += 1
        else:
            ctx.pregunta_ctx = enun or pregunta.enunciado
            ctx.estado = "fallida"
            ctx.motivo_rechazo = "; ".join(val_det.motivos_rechazo)
            ctx.meta_evaluacion = {
                "tipo_plantilla": "especifica_por_interes",
                "id_detalle_exclusivo": id_det,
                "nombre_detalle_exclusivo": item_det["nombre_detalle"],
            }
            fallidas += 1
            db.add(ctx)

    db.flush()
    return {"generadas": generadas, "fallidas": fallidas, "tokens_usados": tokens_res}


def _obtener_o_crear_ctx(db: Session, id_act, id_ses, id_preg, id_cat, tipo) -> Contextualizacion:
    ctx = db.execute(
        select(Contextualizacion).where(
            Contextualizacion.id_actividad == id_act,
            Contextualizacion.id_sesion == id_ses,
            Contextualizacion.id_pregunta == id_preg,
            Contextualizacion.id_categoria == id_cat,
            Contextualizacion.tipo_detalle == tipo,
        )
    ).scalar_one_or_none()
    if not ctx:
        ctx = Contextualizacion(
            id_actividad=id_act,
            id_sesion=id_ses,
            id_pregunta=id_preg,
            id_categoria=id_cat,
            tipo_detalle=tipo,
        )
    return ctx


def _obtener_ctx_global(db: Session, id_actividad: int, id_sesion: int, id_pregunta: int) -> Contextualizacion | None:
    return db.execute(
        select(Contextualizacion).where(
            Contextualizacion.id_actividad == id_actividad,
            Contextualizacion.id_sesion == id_sesion,
            Contextualizacion.id_pregunta == id_pregunta,
            Contextualizacion.id_categoria.is_(None),
        )
    ).scalar_one_or_none()
