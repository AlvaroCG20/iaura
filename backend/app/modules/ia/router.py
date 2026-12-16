# app/modules/ia/router.py
# Endpoints de consulta y gestión de IA y Contextualización para Docente y Alumno.
from __future__ import annotations

from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.modules.auth.models import Usuario
from app.modules.analytics.exploracion_schemas import SugerenciasNotasOut
from app.modules.auth.repository import ROL_DOCENTE, ROL_ALUMNO
from app.modules.ia import schemas as ia_schemas
from app.modules.ia import service as ia_service
from app.shared.dependencies import get_current_user, get_db
from app.shared.permisos import puede_usar_ia

router = APIRouter()


def _require_docente(current_user: Usuario = Depends(get_current_user)) -> Usuario:
    if not puede_usar_ia(current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Esta función de contextualización está habilitada solo para el docente autorizado.",
        )
    return current_user


def _require_docente_de_sala(id_sesion: int, db: Session = Depends(get_db), current_user: Usuario = Depends(_require_docente)) -> Usuario:
    """El docente autorizado a la IA, y que además puede ver esta sala (si el administrador la limitó a ciertos docentes)."""
    from app.modules.docente.acceso import exigir_visible
    from app.modules.evaluacion.models import Sesion
    sesion = db.get(Sesion, id_sesion)
    if sesion is not None:
        exigir_visible(db, current_user.id_usuario, sesion, id_sesion)
    return current_user


def _require_alumno(current_user: Usuario = Depends(get_current_user)) -> Usuario:
    if not current_user.rol or current_user.rol.nombre != ROL_ALUMNO:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Se requieren credenciales de estudiante.",
        )
    return current_user


# ============================================================================
# ALUMNO: Consulta de intereses (solo lectura)
# ============================================================================

@router.get("/alumno/intereses", response_model=ia_schemas.PerfilAlumnoOut, tags=["IA - Alumno"])
def get_mis_intereses(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(_require_alumno),
):
    """Retorna los intereses registrados para el alumno autenticado (máx 3 categorías con detalles)."""
    return ia_service.obtener_perfil_estudiante(db, current_user.id_usuario)


# ============================================================================
# DOCENTE: Generación, revisión y aprobación por lotes
# ============================================================================

@router.get(
    "/docente/sesiones/{id_sesion}/contextualizaciones",
    response_model=ia_schemas.ContextualizacionesSesionOut,
    tags=["IA - Docente"],
)
def get_contextualizaciones_sesion(
    id_sesion: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(_require_docente_de_sala),
):
    """Lista todas las plantillas generadas para una sesión, agrupadas con estado y ejemplos."""
    return ia_service.listar_contextualizaciones_sesion(db, id_sesion)


@router.get(
    "/docente/sesiones/{id_sesion}/alumnos/{id_usuario}/preguntas",
    response_model=ia_schemas.PreguntasEstudianteOut,
    tags=["IA - Docente"],
)
def get_preguntas_de_estudiante(
    id_sesion: int,
    id_usuario: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(_require_docente_de_sala),
):
    """Las preguntas de la actividad tal como las recibe un estudiante: contextualizadas para él o, si no, la versión base."""
    return ia_service.preguntas_de_estudiante_sesion(db, id_sesion, id_usuario)


@router.post(
    "/docente/sesiones/{id_sesion}/recomendaciones-ia/generar",
    response_model=ia_schemas.EstadoRecomendacionesOut,
    tags=["IA - Docente"],
)
def generar_recomendaciones_ia(
    id_sesion: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(_require_docente_de_sala),
):
    """Genera en segundo plano las recomendaciones con IA de una sesión ya cerrada (estudiantes y curso)."""
    from app.modules.analytics.service import es_sesion_cerrada
    from app.modules.evaluacion.models import Sesion
    from app.modules.ia import recomendaciones_ia
    sesion = db.get(Sesion, id_sesion)
    if not sesion:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Sesión no encontrada.")
    if not es_sesion_cerrada(sesion):
        raise HTTPException(status.HTTP_409_CONFLICT, "Las recomendaciones se generan cuando la actividad ya cerró.")
    return recomendaciones_ia.iniciar_trabajo(id_sesion, current_user.id_usuario)


@router.get(
    "/docente/sesiones/{id_sesion}/recomendaciones-ia/estado",
    response_model=ia_schemas.EstadoRecomendacionesOut | None,
    tags=["IA - Docente"],
)
def estado_recomendaciones_ia(
    id_sesion: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(_require_docente_de_sala),
):
    """Último trabajo de generación de la sesión, para consultar el avance (polling). Null si nunca se generó."""
    from app.modules.ia import recomendaciones_ia
    return recomendaciones_ia.obtener_trabajo_actual(db, id_sesion)


@router.post(
    "/docente/sesiones/{id_sesion}/contextualizar",
    response_model=ia_schemas.EstadoTrabajoOut,
    tags=["IA - Docente"],
)
def iniciar_contextualizacion_sesion(
    id_sesion: int,
    payload: ia_schemas.ContextualizarSesionRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(_require_docente_de_sala),
):
    """
    Inicia la generación en segundo plano mediante Claude Haiku 5.5 con reporte de progreso granular.
    Devuelve inmediatamente el estado del trabajo para que el frontend monitoree la barra de avance.
    """
    ia_service.exigir_sesion_activa(db, id_sesion)
    from app.modules.ia import background_tasks
    trabajo = background_tasks.iniciar_trabajo_contextualizacion(id_sesion, forzar=payload.forzar, id_usuario=current_user.id_usuario)
    return background_tasks.obtener_estado_trabajo(trabajo.id_trabajo)


@router.get(
    "/docente/sesiones/{id_sesion}/contextualizar/progreso",
    response_model=ia_schemas.EstadoTrabajoOut | None,
    tags=["IA - Docente"],
)
def consultar_progreso_sesion(
    id_sesion: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(_require_docente_de_sala),
):
    """Permite al frontend consultar periódicamente (polling) el avance en vivo (ej: 40/195)."""
    from app.modules.ia import background_tasks
    estado = background_tasks.obtener_ultimo_trabajo_sesion(id_sesion)
    return estado


@router.post(
    "/docente/trabajos-contextualizacion/{id_trabajo}/cancelar",
    tags=["IA - Docente"],
)
def cancelar_trabajo(
    id_trabajo: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(_require_docente),
):
    """Cancela cooperativamente un trabajo de contextualización en ejecución."""
    from app.modules.ia import background_tasks
    from app.modules.ia.models import TrabajoContextualizacion

    trabajo = db.get(TrabajoContextualizacion, id_trabajo)
    if not trabajo:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Trabajo no encontrado.")
    ia_service.exigir_sesion_activa(db, trabajo.id_sesion)
    ok = background_tasks.cancelar_trabajo_contextualizacion(id_trabajo)
    return {"message": "Solicitud de cancelación enviada.", "cancelado": ok}


@router.get(
    "/docente/sesiones/{id_sesion}/plantillas/exportar",
    tags=["IA - Docente"],
)
def exportar_plantillas_json(
    id_sesion: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(_require_docente_de_sala),
):
    """Exporta las plantillas de la actividad en un formato JSON listo para respaldar o mover a otro servidor."""
    from app.modules.evaluacion.models import Sesion
    from app.modules.ia.models import Contextualizacion

    sesion = db.get(Sesion, id_sesion)
    if not sesion or not sesion.id_actividad:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Sesión no encontrada.")

    ctxs = list(db.query(Contextualizacion).filter(
        Contextualizacion.id_actividad == sesion.id_actividad, Contextualizacion.id_sesion == id_sesion
    ).all())
    export_list = []
    for c in ctxs:
        alts = [{"id_alternativa": ca.id_alternativa, "texto_ctx": ca.texto_ctx} for ca in c.alternativas_ctx]
        export_list.append({
            "id_pregunta": c.id_pregunta,
            "id_categoria": c.id_categoria,
            "nombre_categoria": c.categoria.nombre if c.categoria else "",
            "tipo_detalle": c.tipo_detalle,
            "pregunta_ctx": c.pregunta_ctx,
            "estado": c.estado,
            "es_contextualizable": c.es_contextualizable,
            "alternativas": alts,
        })

    return {
        "id_actividad": sesion.id_actividad,
        "nombre_actividad": sesion.actividad.nombre,
        "total_plantillas": len(export_list),
        "plantillas": export_list,
    }


@router.delete(
    "/docente/sesiones/{id_sesion}/plantillas",
    tags=["IA - Docente"],
)
def eliminar_plantillas(
    id_sesion: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(_require_docente_de_sala),
):
    """Elimina todas las plantillas de la actividad (y las asignaciones de la sesión) para empezar de cero."""
    resultado = ia_service.eliminar_plantillas_sesion(db, id_sesion)
    return {
        "message": f"Se eliminaron {resultado['plantillas']} plantillas y {resultado['asignaciones']} asignaciones.",
        **resultado,
    }


@router.post(
    "/docente/sesiones/{id_sesion}/plantillas/importar",
    tags=["IA - Docente"],
)
def importar_plantillas_json(
    id_sesion: int,
    payload: ia_schemas.ImportarPlantillasJsonIn,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(_require_docente_de_sala),
):
    """Importa plantillas desde un JSON para evitar llamadas al LLM en el servidor alquilado."""
    from app.modules.evaluacion.models import Sesion
    from app.modules.ia.models import Contextualizacion, ContextualizacionAlternativa

    sesion = ia_service.exigir_sesion_activa(db, id_sesion)
    if not sesion.id_actividad:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Actividad no encontrada.")

    id_act = sesion.id_actividad
    importadas = 0

    for item in payload.plantillas:
        id_p = item["id_pregunta"]
        id_c = item["id_categoria"]
        tipo = item.get("tipo_detalle")

        ctx = db.query(Contextualizacion).filter(
            Contextualizacion.id_actividad == id_act,
            Contextualizacion.id_sesion == id_sesion,
            Contextualizacion.id_pregunta == id_p,
            Contextualizacion.id_categoria == id_c,
            Contextualizacion.tipo_detalle == tipo,
        ).first()

        if not ctx:
            ctx = Contextualizacion(
                id_actividad=id_act,
                id_sesion=id_sesion,
                id_pregunta=id_p,
                id_categoria=id_c,
                tipo_detalle=tipo,
            )
        ctx.pregunta_ctx = item["pregunta_ctx"]
        ctx.estado = item.get("estado", "aprobada")
        ctx.es_contextualizable = bool(item.get("es_contextualizable", True))
        db.add(ctx)
        db.flush()

        db.query(ContextualizacionAlternativa).filter(ContextualizacionAlternativa.id_contextualizacion == ctx.id_contextualizacion).delete()
        for a in item.get("alternativas", []):
            db.add(ContextualizacionAlternativa(
                id_contextualizacion=ctx.id_contextualizacion,
                id_alternativa=a["id_alternativa"],
                texto_ctx=a["texto_ctx"],
            ))
        importadas += 1

    ia_service.regenerar_asignaciones_sesion(db, id_sesion)
    return {"message": f"Se importaron {importadas} plantillas exitosamente.", "total": importadas}



@router.post(
    "/docente/sesiones/{id_sesion}/aprobar-categoria",
    tags=["IA - Docente"],
)
def aprobar_categoria_en_sesion(
    id_sesion: int,
    payload: ia_schemas.AprobarPorCategoriaRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(_require_docente_de_sala),
):
    """Aprueba por lote todas las plantillas de una categoría para la actividad de la sesión."""
    ia_service.exigir_sesion_activa(db, id_sesion)
    aprobadas = ia_service.aprobar_categoria_lote(db, id_sesion, payload.id_categoria)
    return {"message": f"Se aprobaron {aprobadas} plantillas para la categoría.", "aprobadas": aprobadas}


@router.post(
    "/docente/sesiones/{id_sesion}/aprobar-plantillas",
    tags=["IA - Docente"],
)
def aprobar_plantillas_en_sesion(
    id_sesion: int,
    payload: ia_schemas.AprobarPlantillasRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(_require_docente_de_sala),
):
    aprobadas = ia_service.aprobar_plantillas_lote(
        db,
        id_sesion,
        payload.ids_contextualizacion,
    )
    return {
        "message": f"Se aprobaron {aprobadas} plantillas y se actualizaron las asignaciones.",
        "aprobadas": aprobadas,
    }


@router.patch(
    "/docente/sesiones/{id_sesion}/contextualizaciones/{id_contextualizacion}",
    response_model=ia_schemas.ContextualizacionItemOut,
    tags=["IA - Docente"],
)
def actualizar_plantilla(
    id_sesion: int,
    id_contextualizacion: int,
    payload: ia_schemas.ActualizarPlantillaRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(_require_docente_de_sala),
):
    """Permite al docente editar el texto de una plantilla, aprobarla o rechazarla individualmente."""
    ia_service.exigir_sesion_activa(db, id_sesion)
    ctx = ia_service.actualizar_plantilla_individual(
        db,
        id_sesion=id_sesion,
        id_contextualizacion=id_contextualizacion,
        estado=payload.estado,
        pregunta_ctx=payload.pregunta_ctx,
        motivo=payload.motivo_rechazo,
    )

    # Retornar el item actualizado mapeado directamente
    return ia_service.mapear_contextualizacion_item(db, ctx)


@router.post(
    "/docente/sesiones/{id_sesion}/preguntas/{id_pregunta}/notas-error/sugerir",
    response_model=SugerenciasNotasOut,
    tags=["IA - Docente"],
)
def sugerir_notas_error(
    id_sesion: int,
    id_pregunta: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(_require_docente_de_sala),
):
    """Borrador de la IA para las notas por distractor de una pregunta. Solo por botón; **no se guarda**: llena el editor del docente."""
    from app.modules.analytics.exploracion import cargar_revision_catalogo
    from app.modules.analytics.notas_error import cargar_notas, sugerir_notas
    from app.modules.analytics.router import _pregunta_de_la_sesion
    from app.modules.evaluacion.models import Sesion
    from app.modules.ia.costos import registrar_costo
    from app.modules.ia.llm_provider import get_llm_provider
    catalogo, _ = _pregunta_de_la_sesion(db, current_user, id_sesion, id_pregunta)
    notas = cargar_notas(db, [id_pregunta])
    pregunta = dict(catalogo[id_pregunta])
    pregunta["alternativas"] = [dict(a, nota=notas.get((id_pregunta, a["id_alternativa"]))) for a in pregunta["alternativas"]]
    provider = get_llm_provider()
    try:
        sugeridas, consumo = sugerir_notas(provider, pregunta)
    except Exception:  # noqa: BLE001 - el docente puede escribirlas a mano
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "No pudimos generar sugerencias ahora. Puedes escribir las notas tú.")
    if consumo.llamadas:
        sesion = db.get(Sesion, id_sesion)
        registrar_costo(db, tipo="notas_error", id_sesion=id_sesion, id_actividad=sesion.id_actividad, consumo=consumo,
                        modelo=getattr(provider, "model_name", type(provider).__name__), duracion=None,
                        id_usuario=current_user.id_usuario, metadata={"id_pregunta": id_pregunta, "sugeridas": len(sugeridas)})
    return SugerenciasNotasOut(sugerencias=sugeridas)
