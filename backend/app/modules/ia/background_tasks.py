# app/modules/ia/background_tasks.py
# Gestión de trabajos de contextualización en segundo plano con estados y progreso en vivo.
from __future__ import annotations

import logging
import threading
from datetime import datetime
from typing import Any
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.db.session import SessionLocal
from app.modules.evaluacion.models import Sesion
from app.modules.ia.models import (
    CategoriaInteres,
    PromptContextualizacion,
    TrabajoContextualizacion,
)
from app.modules.ia.service import (
    exigir_sesion_activa,
    obtener_intereses_de_alumnos_sesion,
    regenerar_asignaciones_sesion,
)
from app.modules.ia.generator_batch import procesar_pregunta_en_lote
from app.modules.analytics.service import es_sesion_activa
from app.modules.ia.llm_provider import ConsumoLLM, medir_consumo

logger = logging.getLogger(__name__)

# Control en memoria de hilos activos y flags de cancelación
_trabajos_activos: dict[int, bool] = {}  # id_trabajo -> cancelado (bool)


def iniciar_trabajo_contextualizacion(id_sesion: int, forzar: bool = False, id_usuario: int | None = None) -> TrabajoContextualizacion:
    """Crea el registro de trabajo en BD y despacha el thread worker de inmediato. `id_usuario`: quién lo pidió."""
    db = SessionLocal()
    try:
        sesion = exigir_sesion_activa(db, id_sesion)
        if not sesion.id_actividad:
            raise ValueError(f"Sesión #{id_sesion} no válida o sin actividad.")

        actividad = sesion.actividad
        total_pregs = len(actividad.preguntas_asociadas)

        # Buscar si ya hay un trabajo en progreso para esta sesión
        trabajo_previo = db.execute(
            select(TrabajoContextualizacion).where(
                TrabajoContextualizacion.id_sesion == id_sesion,
                TrabajoContextualizacion.estado == "en_progreso",
            )
        ).scalar_one_or_none()

        if trabajo_previo:
            return trabajo_previo

        trabajo = TrabajoContextualizacion(
            id_sesion=id_sesion,
            id_actividad=actividad.id_actividad,
            estado="en_progreso",
            etapa="analizando_intereses",
            mensaje="Analizando los intereses de los alumnos matriculados...",
            id_usuario=id_usuario,
            total_preguntas=total_pregs,
            preguntas_procesadas=0,
            plantillas_listas=0,
            plantillas_fallidas=0,
            asignaciones_creadas=0,
        )
        db.add(trabajo)
        db.commit()
        db.refresh(trabajo)

        _trabajos_activos[trabajo.id_trabajo] = False

        # Lanzar worker en thread separado
        t = threading.Thread(
            target=_worker_ejecutar_contextualizacion,
            args=(trabajo.id_trabajo, id_sesion, forzar),
            daemon=True,
        )
        t.start()

        return trabajo
    finally:
        db.close()


def cancelar_trabajo_contextualizacion(id_trabajo: int) -> bool:
    """Solicita la cancelación cooperativa del trabajo en segundo plano."""
    if id_trabajo in _trabajos_activos:
        _trabajos_activos[id_trabajo] = True
        return True
    return False


def obtener_estado_trabajo(id_trabajo: int) -> dict[str, Any] | None:
    db = SessionLocal()
    try:
        t = db.get(TrabajoContextualizacion, id_trabajo)
        if not t:
            return None

        # Calcular tiempo transcurrido y estimado
        seg_transcurridos = 0
        seg_estimados_restantes = None
        if t.tiempo_inicio:
            fin = t.tiempo_fin or datetime.now(t.tiempo_inicio.tzinfo)
            seg_transcurridos = max(0, int((fin - t.tiempo_inicio).total_seconds()))

        if t.estado == "en_progreso" and t.preguntas_procesadas > 0 and t.total_preguntas > 0:
            ritmo = seg_transcurridos / t.preguntas_procesadas
            restantes = t.total_preguntas - t.preguntas_procesadas
            seg_estimados_restantes = max(0, int(ritmo * restantes))

        pct_avance = 0.0
        if t.total_preguntas > 0:
            pct_avance = round((t.preguntas_procesadas / t.total_preguntas) * 100.0, 1)

        return {
            "id_trabajo": t.id_trabajo,
            "id_sesion": t.id_sesion,
            "id_actividad": t.id_actividad,
            "estado": t.estado,
            "etapa": t.etapa,
            "mensaje": t.mensaje,
            "total_preguntas": t.total_preguntas,
            "preguntas_procesadas": t.preguntas_procesadas,
            "pregunta_actual_num": t.pregunta_actual_num,
            "total_plantillas_esperadas": t.total_plantillas_esperadas,
            "plantillas_listas": t.plantillas_listas,
            "plantillas_fallidas": t.plantillas_fallidas,
            "asignaciones_creadas": t.asignaciones_creadas,
            "porcentaje_avance": pct_avance,
            "segundos_transcurridos": seg_transcurridos,
            "segundos_estimados_restantes": seg_estimados_restantes,
            "tiempo_inicio": t.tiempo_inicio,
            "tiempo_fin": t.tiempo_fin,
            "error_detalle": t.error_detalle,
        }
    finally:
        db.close()


def obtener_ultimo_trabajo_sesion(id_sesion: int) -> dict[str, Any] | None:
    db = SessionLocal()
    try:
        t = db.execute(
            select(TrabajoContextualizacion)
            .where(TrabajoContextualizacion.id_sesion == id_sesion)
            .order_by(TrabajoContextualizacion.id_trabajo.desc())
        ).scalars().first()
        if not t:
            return None
        return obtener_estado_trabajo(t.id_trabajo)
    finally:
        db.close()


def _worker_ejecutar_contextualizacion(id_trabajo: int, id_sesion: int, forzar: bool) -> None:
    """Worker ejecutado en un hilo de fondo; mide el consumo real de todas las llamadas a la IA que hace."""
    with medir_consumo() as consumo:
        _ejecutar_contextualizacion(id_trabajo, id_sesion, forzar, consumo)


def _ejecutar_contextualizacion(id_trabajo: int, id_sesion: int, forzar: bool, consumo: ConsumoLLM) -> None:
    """Cuerpo del worker, con conexión a base de datos aislada."""
    db = SessionLocal()
    try:
        trabajo = db.get(TrabajoContextualizacion, id_trabajo)
        sesion = db.get(Sesion, id_sesion)
        if not trabajo or not sesion or not sesion.actividad:
            return

        def detener_si_no_activa() -> bool:
            db.refresh(sesion)
            if es_sesion_activa(sesion):
                return False
            # Descarta cualquier plantilla del lote que terminó después del cierre.
            db.rollback()
            trabajo_actual = db.get(TrabajoContextualizacion, id_trabajo)
            if not trabajo_actual:
                return True
            trabajo_actual.estado = "cancelado"
            trabajo_actual.etapa = "finalizado"
            trabajo_actual.mensaje = "Trabajo detenido porque la sesión dejó de estar activa."
            trabajo_actual.tiempo_fin = datetime.now(trabajo_actual.tiempo_inicio.tzinfo) if trabajo_actual.tiempo_inicio else datetime.now()
            db.commit()
            return True

        if detener_si_no_activa():
            return

        actividad = sesion.actividad
        prompt_obj = db.execute(
            select(PromptContextualizacion)
            .where(PromptContextualizacion.activo.is_(True))
            .order_by(PromptContextualizacion.id_prompt.desc())
        ).scalars().first()

        # 1. Analizar perfiles
        trabajo.etapa = "analizando_intereses"
        trabajo.mensaje = "Agrupando categorías y tipos de detalle de los alumnos..."
        db.commit()

        perfiles = obtener_intereses_de_alumnos_sesion(db, id_sesion)
        if not perfiles:
            trabajo.estado = "completado"
            trabajo.etapa = "finalizado"
            trabajo.mensaje = "No hay alumnos con intereses cargados en la sesión."
            trabajo.tiempo_fin = datetime.now()
            db.commit()
            return

        # Pares únicos necesarios recolectando TODOS los detalles reales de los alumnos de esta sesión
        pares_map: dict[tuple[int, str], dict[str, Any]] = {}

        for p in perfiles:
            for c in p["categorias"]:
                id_cat = c["id_categoria"]
                for d in c["detalles"]:
                    tipo = d.get("tipo_detalle") or "general"
                    clave = (id_cat, tipo)
                    if clave not in pares_map:
                        cat_obj = db.get(CategoriaInteres, id_cat)
                        pares_map[clave] = {
                            "id_categoria": id_cat,
                            "nombre_categoria": cat_obj.nombre if cat_obj else "",
                            "tipo_detalle": tipo,
                            "muestra_detalles": [],
                        }
                    # Acumular el detalle si no está ya
                    if not any(x["id_detalle"] == d["id_detalle"] for x in pares_map[clave]["muestra_detalles"]):
                        pares_map[clave]["muestra_detalles"].append(d)

        pares_necesarios = list(pares_map.values())


        # PASO 1: DRY-RUN del allocator para saber EXACTAMENTE qué plantillas se necesitan
        trabajo.etapa = "planificando"
        trabajo.mensaje = "Calculando plan óptimo de plantillas necesarias..."
        db.commit()
        
        from app.modules.ia.allocator import dry_run_allocator
        
        plantillas_necesarias: set[tuple[int, int, str]] = set()
        for perf in perfiles:
            uid = perf["id_usuario"]
            plantillas_necesarias.update(
                dry_run_allocator(
                    id_usuario=uid,
                    id_sesion=id_sesion,
                    preguntas_ordenadas=[ap.pregunta.id_pregunta for ap in sorted(actividad.preguntas_asociadas, key=lambda x: x.orden)],
                    perfil_categorias=perf["categorias"],
                    plantillas_disponibles={},  # en dry-run no hay plantillas aún, asumimos que todas faltan
                    preguntas_no_contextualizables=set(),
                    plantillas_especificas={},
                )
            )
        
        # Convertir a lista de (id_pregunta, id_categoria, tipo_detalle) para pasar al generador
        pares_exactos = set(plantillas_necesarias)
        
        # Actualizar contadores esperados basados en lo que REALMENTE se va a generar
        trabajo.total_plantillas_esperadas = len(plantillas_necesarias)
        trabajo.total_preguntas = len(actividad.preguntas_asociadas)
        trabajo.etapa = "generando_plantillas"
        db.commit()
        
        # 2. Generar lote pregunta por pregunta con lista EXACTA
        preguntas_ordenadas = sorted(actividad.preguntas_asociadas, key=lambda x: x.orden)
        total_listas = 0
        total_fallidas = 0
        total_tokens_acumulados = 0
        total_llamadas_exitosas = 0
        detalles_llamadas = []

        for idx, ap in enumerate(preguntas_ordenadas, start=1):
            if _trabajos_activos.get(id_trabajo) or detener_si_no_activa():
                if trabajo.estado != "cancelado":
                    trabajo.estado = "cancelado"
                    trabajo.etapa = "finalizado"
                    trabajo.mensaje = "Trabajo cancelado por el docente."
                    trabajo.tiempo_fin = datetime.now(trabajo.tiempo_inicio.tzinfo) if trabajo.tiempo_inicio else datetime.now()
                    db.commit()
                return
            # Filtrar pares_exactos para esta pregunta específica
            pares_exactos_pregunta = {
                (id_categoria, tipo_detalle)
                for id_pregunta, id_categoria, tipo_detalle in plantillas_necesarias
                if id_pregunta == ap.pregunta.id_pregunta
            }
            try:
                res_lote = procesar_pregunta_en_lote(
                    db=db,
                    id_actividad=actividad.id_actividad,
                    id_sesion=id_sesion,
                    pregunta=ap.pregunta,
                    pares_necesarios=pares_necesarios,
                    prompt_obj=prompt_obj,
                    forzar=forzar,
                    pares_exactos=pares_exactos_pregunta,
                )
                if detener_si_no_activa():
                    return
                tok_llamada = res_lote.get("tokens_usados", 0)
                total_listas += res_lote.get("generadas", 0)
                total_fallidas += res_lote.get("fallidas", 0)
                total_tokens_acumulados += tok_llamada
                total_llamadas_exitosas += 1
                detalles_llamadas.append({
                    "id_pregunta": ap.pregunta.id_pregunta,
                    "orden": ap.orden or idx,
                    "tokens": tok_llamada,
                    "generadas": res_lote.get("generadas", 0),
                    "fallidas": res_lote.get("fallidas", 0),
                })
            except Exception as e:
                logger.exception("Error en lote de pregunta #%d: %s", ap.pregunta.id_pregunta, e)
                total_fallidas += len(pares_exactos_pregunta)

            trabajo.preguntas_procesadas = idx
            trabajo.plantillas_listas = total_listas
            trabajo.plantillas_fallidas = total_fallidas
            db.commit()

        # 3. Asignar a estudiantes
        if detener_si_no_activa():
            return
        trabajo.etapa = "asignando_alumnos"
        trabajo.mensaje = "Calculando reparto determinista y equilibrado de intereses para los estudiantes..."
        db.commit()

        total_asig = regenerar_asignaciones_sesion(db, id_sesion)

        # 4. Registrar el consumo real (tokens por tipo y créditos que informa la CLI) en ia.registro_costos_actividad
        try:
            from app.core.config import settings
            from app.modules.ia.costos import registrar_costo

            duracion = None
            if trabajo.tiempo_inicio:
                duracion = (datetime.now(trabajo.tiempo_inicio.tzinfo) - trabajo.tiempo_inicio).total_seconds()

            registrar_costo(
                db, tipo="contextualizacion", id_sesion=id_sesion, id_actividad=actividad.id_actividad,
                id_trabajo=trabajo.id_trabajo, id_usuario=trabajo.id_usuario, consumo=consumo, modelo=settings.COPILOT_MODEL or "claude-haiku-5.5",
                duracion=duracion, metadata={"llamadas_por_pregunta": detalles_llamadas},
            )
        except Exception as ce:
            logger.error("Error al registrar costos de la actividad: %s", ce)

        trabajo.asignaciones_creadas = total_asig
        trabajo.estado = "completado"
        trabajo.etapa = "finalizado"
        trabajo.mensaje = f"Completado: {total_listas} plantillas válidas y {total_asig} asignaciones creadas."
        trabajo.tiempo_fin = datetime.now()
        db.commit()


    except Exception as e:
        logger.exception("Error fatal en worker de contextualización: %s", e)
        db.rollback()
        trabajo = db.get(TrabajoContextualizacion, id_trabajo)
        if trabajo:
            trabajo.estado = "error"
            trabajo.mensaje = f"Ocurrió un error inesperado durante la generación: {e}"
            trabajo.error_detalle = str(e)
            trabajo.tiempo_fin = datetime.now()
            db.commit()
    finally:
        _trabajos_activos.pop(id_trabajo, None)
        db.close()
