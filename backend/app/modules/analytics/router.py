# app/modules/analytics/router.py
# Endpoints de consulta de analítica para Estudiantes y Docentes.
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session


from datetime import datetime

from app.modules.academico.models import DocenteCurso
from app.modules.analytics import models as an_models
from app.modules.analytics import repository as an_repo
from app.modules.analytics import schemas as an_schemas
from app.modules.analytics import service as an_service
from app.modules.analytics.exploracion_schemas import (
    ExplicacionPreguntaIn, ExplicacionPreguntaOut, ExploracionCurricular, NotaErrorItem, NotasErrorIn, NotasErrorOut,
    PreguntaExplorable, ResumenInteraccionEstudiante,
)
from app.modules.analytics.recomendaciones import generar_recomendaciones

from app.modules.analytics.calculo import clasificar_nivel_logro
from app.modules.auth.models import Usuario
from app.modules.admin.servicio_respuestas_papel import es_papel
from app.modules.evaluacion.models import ActividadPregunta, Participacion, Sesion
from app.shared.dependencies import get_current_user, get_db

router = APIRouter()

ROL_DOCENTE = "Docente"
ROL_ALUMNO = "Alumno"


@router.get('/docente/sesiones/{id_sesion}/analitica/exploracion', response_model=ExploracionCurricular, tags=['Analítica'])
def exploracion_curricular(id_sesion: int, incluir_no_finalizados: bool = True,
    umbral: float = Query(50, ge=0, le=100), db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user)):
    from app.modules.analytics.exploracion import explorar_curriculo
    _require_docente(current_user)
    sesion = db.get(Sesion, id_sesion)
    if not sesion:
        raise HTTPException(404, 'Sesión no encontrada.')
    _validar_docente_de_sesion(db, current_user.id_usuario, sesion)
    if not an_service.es_sesion_cerrada(sesion):
        raise HTTPException(409, 'Los resultados estarán disponibles al cerrar la sesión.')
    snapshot = an_service.recalcular_snapshot_sesion(db, id_sesion)
    return explorar_curriculo(db, snapshot, incluir_no_finalizados, umbral)


@router.get('/docente/sesiones/{id_sesion}/analitica/preguntas/{id_pregunta}', response_model=PreguntaExplorable, tags=['Analítica'])
def exploracion_pregunta(id_sesion: int, id_pregunta: int, incluir_no_finalizados: bool = True,
    db: Session = Depends(get_db), current_user: Usuario = Depends(get_current_user)):
    from app.modules.analytics.exploracion import detalle_pregunta
    _require_docente(current_user)
    sesion = db.get(Sesion, id_sesion)
    if not sesion:
        raise HTTPException(404, 'Sesión no encontrada.')
    _validar_docente_de_sesion(db, current_user.id_usuario, sesion)
    if not an_service.es_sesion_cerrada(sesion):
        raise HTTPException(409, 'Los resultados estarán disponibles al cerrar la sesión.')
    snapshot = an_service.recalcular_snapshot_sesion(db, id_sesion)
    return detalle_pregunta(db, snapshot, incluir_no_finalizados, id_pregunta)


def _require_docente(current_user: Usuario = Depends(get_current_user)) -> Usuario:
    if not current_user.rol or current_user.rol.nombre != ROL_DOCENTE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acceso permitido solo para docentes.",
        )
    return current_user


def _require_alumno(current_user: Usuario = Depends(get_current_user)) -> Usuario:
    if not current_user.rol or current_user.rol.nombre != ROL_ALUMNO:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acceso permitido solo para alumnos.",
        )
    return current_user


def _validar_docente_de_sesion(db: Session, id_docente: int, sesion: Sesion) -> None:
    """Verifica que el docente esté asignado al curso_anio de la sesión."""
    asignado = (
        db.query(DocenteCurso)
        .filter(
            DocenteCurso.id_usuario == id_docente,
            DocenteCurso.id_curso_anio == sesion.id_curso_anio,
        )
        .first()
    )
    if not asignado and sesion.id_docente != id_docente:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para ver la analítica de esta sesión.",
        )
    from app.modules.docente.acceso import exigir_visible
    exigir_visible(db, id_docente, sesion)


def _mapear_estudiante_out(resumen, db: Session | None = None) -> an_schemas.AnaliticaEstudianteOut:
    """Convierte un modelo ResumenEstudiante al schema de salida AnaliticaEstudianteOut."""
    ejes = [
        an_schemas.DesempenoEjeItem(
            id_eje=de.id_eje,
            nombre_eje=de.eje.nombre if de.eje else f"Eje {de.id_eje}",
            n_preguntas=de.n_preguntas,
            n_correctas=de.n_correctas,
            porcentaje_logro=de.porcentaje_logro,
            nivel_logro=de.nivel_logro,
        )
        for de in resumen.desempenos_eje
    ]

    oas = [
        an_schemas.DesempenoOAItem(
            id_oa=doa.id_oa,
            codigo_oa=doa.oa.codigo if doa.oa else None,
            descripcion_oa=doa.oa.descripcion if doa.oa else "",
            nivel_escolar=doa.oa.nivel if doa.oa else None,
            n_preguntas=doa.n_preguntas,
            n_correctas=doa.n_correctas,
            porcentaje_logro=doa.porcentaje_logro,
            nivel_logro=doa.nivel_logro,
            nombre_sencillo=doa.oa.nombre_sencillo if doa.oa else None,
            explicacion_sencilla=doa.oa.explicacion_sencilla if doa.oa else None,
        )
        for doa in resumen.desempenos_oa
    ]

    snap = resumen.snapshot
    # Mapa id_pregunta -> orden en la actividad
    mapa_orden: dict[int, int] = {}
    if db and snap and snap.id_actividad:
        stmt_ord = select(ActividadPregunta.id_pregunta, ActividadPregunta.orden).where(
            ActividadPregunta.id_actividad == snap.id_actividad
        )
        mapa_orden = dict(db.execute(stmt_ord).all())

    from app.modules.analytics.exploracion import cargar_revision_catalogo
    from app.modules.analytics.explicaciones import explicaciones_validadas
    from app.modules.analytics.notas_error import cargar_autores, cargar_notas
    from app.modules.analytics.visuales import visual_de_pregunta
    catalogo_revision = cargar_revision_catalogo(db, snap.id_actividad) if db else {}
    explicaciones = explicaciones_validadas(db, catalogo_revision) if db else {}
    notas_error = cargar_notas(db, list(catalogo_revision)) if db else {}
    autores_nota = cargar_autores(db, list(catalogo_revision)) if db else {}
    versiones = {}
    if db:
        from app.modules.ia.models import AsignacionContextualizacion
        for asignacion in db.scalars(select(AsignacionContextualizacion).where(
            AsignacionContextualizacion.id_sesion == snap.id_sesion,
            AsignacionContextualizacion.id_usuario == resumen.id_usuario,
            AsignacionContextualizacion.fue_contextualizada.is_(True))):
            versiones[asignacion.id_pregunta] = dict(enunciado=asignacion.enunciado_renderizado,
                alternativas=asignacion.alternativas_renderizadas or [],
                nota='Versión asignada actualmente. No acredita por sí sola el contenido entregado durante la partida.')
    revision = [
        an_schemas.RevisionPreguntaItem(
            id_pregunta=rp.id_pregunta,
            numero_pregunta=mapa_orden.get(rp.id_pregunta, rp.id_pregunta),
            enunciado=rp.pregunta.enunciado if rp.pregunta else "",
            estado=rp.estado,
            id_alternativa_marcada=rp.id_alternativa_marcada,
            texto_alternativa_marcada=rp.alternativa_marcada.texto if rp.alternativa_marcada else None,
            id_alternativa_correcta=rp.id_alternativa_correcta,
            texto_alternativa_correcta=rp.alternativa_correcta.texto if rp.alternativa_correcta else None,
            es_correcta=rp.es_correcta,
            cantidad_aperturas=rp.cantidad_aperturas,
            cantidad_intentos_respuesta=rp.cantidad_intentos_respuesta,
            # Cada alternativa incorrecta lleva la nota del docente (si la hay): el estudiante pudo dudar de cualquiera.
            alternativas=[dict(a, nota=notas_error.get((rp.id_pregunta, a['id_alternativa'])),
                               nota_autor=autores_nota.get((rp.id_pregunta, a['id_alternativa'])))
                          for a in catalogo_revision.get(rp.id_pregunta, {}).get('alternativas', [])],
            objetivos=catalogo_revision.get(rp.id_pregunta, {}).get('oas', []),
            explicacion=explicaciones.get(rp.id_pregunta),
            version_asignada=versiones.get(rp.id_pregunta),
            nota_error_elegida=None if rp.es_correcta else notas_error.get((rp.id_pregunta, rp.id_alternativa_marcada)),
            nota_error_autor_elegida=None if rp.es_correcta else autores_nota.get((rp.id_pregunta, rp.id_alternativa_marcada)),
            visual=visual_de_pregunta(
                catalogo_revision.get(rp.id_pregunta, {}).get('enunciado', ''),
                [o['codigo'] for o in catalogo_revision.get(rp.id_pregunta, {}).get('oas', [])],
                rp.alternativa_correcta.texto if rp.alternativa_correcta else None,
                versiones.get(rp.id_pregunta, {}).get('enunciado'),
                niveles_oa=[o.get('nivel') for o in catalogo_revision.get(rp.id_pregunta, {}).get('oas', [])]),
        )
        for rp in sorted(
            resumen.respuestas_pregunta,
            key=lambda x: (mapa_orden.get(x.id_pregunta, 999), x.id_pregunta),
        )
    ]


    # Generar textos de fortalezas y aspectos a repasar
    fortalezas = []
    repasar = []
    for e in ejes:
        if e.nivel_logro == "Logrado":
            fortalezas.append(f"En {e.nombre_eje} acertaste {e.n_correctas} de {e.n_preguntas} preguntas ({e.porcentaje_logro}%). Es una fortaleza observada en esta actividad.")
        elif e.nivel_logro == "Por_Reforzar":
            repasar.append(f"Reforzar los contenidos del eje {e.nombre_eje} ({e.porcentaje_logro}% de logro).")

    for o in oas:
        if o.nivel_logro == "Por_Reforzar":
            tema = o.nombre_sencillo or o.descripcion_oa
            repasar.append(f"Practica {tema}. Acertaste {o.n_correctas} de {o.n_preguntas} preguntas de este tema en esta actividad.")

    if not fortalezas:
        fortalezas.append("Continúa practicando para consolidar tus aprendizajes en la actividad.")
    if not repasar:
        repasar.append("No se detectaron objetivos bajo el umbral de refuerzo. Revisa las preguntas y la cantidad de evidencia disponible para orientar tu práctica.")

    # Comparación con promedio del curso si existe resumen_curso
    comp_curso = {}
    if db:
        rc = (
            db.query(an_models.ResumenCurso)
            .filter(an_models.ResumenCurso.id_snapshot == snap.id_snapshot, an_models.ResumenCurso.incluye_no_finalizados == True)
            .first()
        )
        if rc:
            dif = round(resumen.porcentaje_logro - rc.promedio_porcentaje_logro, 2)
            comp_curso = {
                "promedio_curso_logro": rc.promedio_porcentaje_logro,
                "diferencia": dif,
                "posicion_relativa": "Sobre el promedio" if dif >= 0 else "Bajo el promedio",
            }

    recomendaciones_ia, buenas_practicas = None, []
    if db and snap and resumen.finalizo:
        from app.modules.analytics.exploracion import cargar_filas_interaccion
        from app.modules.analytics.indicadores_practica import indicadores_estudiante
        from app.modules.ia.recomendaciones_ia import obtener_recomendaciones_ia
        if not es_papel(db.get(Sesion, snap.id_sesion)):  # en papel no hay interacción que leer
            filas = cargar_filas_interaccion(db, snap.id_sesion, snap.id_actividad, [(resumen.id_participacion, resumen.id_usuario)])
            from app.modules.analytics.exploracion import cargar_cohorte
            from app.modules.analytics.indicadores_practica import proporcion_que_encontro
            cohorte = cargar_cohorte(db, snap, False)
            filas_curso = cargar_filas_interaccion(db, snap.id_sesion, snap.id_actividad,
                                                   [(e.id_participacion, e.id_usuario) for e in cohorte])
            buenas_practicas = indicadores_estudiante(filas[resumen.id_participacion],
                                                      proporcion_que_encontro(list(filas_curso.values())))
            from app.modules.analytics.exploracion import buenas_practicas_anteriores
            from app.modules.analytics.indicadores_practica import marcar_continuidad
            previas, nombre_previa = buenas_practicas_anteriores(db, snap, resumen.id_usuario)
            marcar_continuidad(buenas_practicas, previas, nombre_previa)
        recomendaciones_ia = obtener_recomendaciones_ia(db, snap.id_sesion, resumen.id_usuario)

    nombre_act = snap.actividad.nombre if snap and snap.actividad else ""
    nombre_est = resumen.usuario.nombre_usuario if resumen.usuario else ""
    rut_est = resumen.usuario.numero_estudiante if resumen.usuario else ""
    cod_ses = snap.sesion.codigo_sesion if snap and snap.sesion else ""

    return an_schemas.AnaliticaEstudianteOut(
        id_resumen=resumen.id_resumen,
        id_participacion=resumen.id_participacion,
        id_usuario=resumen.id_usuario,
        id_sesion=snap.id_sesion,
        id_actividad=snap.id_actividad,
        nombre_actividad=nombre_act,
        nombre_estudiante=nombre_est,
        numero_estudiante=rut_est,
        codigo_sesion=cod_ses,
        finalizo=resumen.finalizo,
        puntaje=resumen.puntaje,
        total_preguntas=resumen.total_preguntas,
        porcentaje_logro=resumen.porcentaje_logro,
        nivel_logro_general=clasificar_nivel_logro(resumen.porcentaje_logro),
        tiempo_total_segundos=resumen.tiempo_total_seg,
        total_correctas=resumen.total_correctas,
        total_incorrectas=resumen.total_incorrectas,
        total_descubiertas_sin_responder=resumen.total_descubiertas_sin_responder,
        total_no_encontradas=resumen.total_no_encontradas,
        cobertura_pct=resumen.cobertura_pct,
        precision_pct=resumen.precision_pct,
        desempeno_por_eje=ejes,
        desempeno_por_oa=oas,
        revision_preguntas=revision,
        fortalezas_principales=fortalezas[:4],
        aspectos_a_reforzar=repasar[:5],
        recomendaciones=generar_recomendaciones(oas, resumen.finalizo),
        comparacion_curso=comp_curso,
        recomendaciones_ia=recomendaciones_ia,
        buenas_practicas=buenas_practicas,
        es_papel=es_papel(db.get(Sesion, snap.id_sesion)) if db else False,
        calculado_en=snap.calculado_en,
        detalle=resumen.detalle or {},
    )


# ============================================================================
# ENDPOINTS ALUMNO
# ============================================================================

@router.get(
    "/alumno/participaciones/{id_participacion}/analitica",
    response_model=an_schemas.AnaliticaEstudianteOut,
    tags=["Analítica"],
)
def analitica_alumno(
    id_participacion: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(_require_alumno),
):
    """
    Retorna la analítica y feedback individual para la participación del estudiante autenticado.
    Si la sesión ya concluyó pero aún no se calculaba el snapshot, lo calcula bajo demanda.
    Si la sesión aún está en curso, devuelve 409 Conflict.
    """
    part = db.get(Participacion, id_participacion)
    if not part:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe la participación con ID {id_participacion}.",
        )
    if part.id_usuario != current_user.id_usuario:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permiso para ver la analítica de esta participación.",
        )

    sesion = part.sesion
    if not an_service.es_sesion_cerrada(sesion):
        raise HTTPException(409, 'La sesión sigue en curso.')
    snapshot = an_service.recalcular_snapshot_sesion(db, sesion.id_sesion)
    resumen = an_repo.get_resumen_estudiante_por_participacion(db, id_participacion)

    if not snapshot:
        # Si la sesión aún está abierta, no se expone el feedback hasta que cierre
        if not an_service.es_sesion_cerrada(sesion, margen_segundos=0):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="La sesión de evaluación sigue en curso. La retroalimentación estará disponible cuando la sesión finalice.",
            )
        # La sesión ya cerró: calculamos el snapshot bajo demanda
        snapshot = an_service.recalcular_snapshot_sesion(db, sesion.id_sesion, forzar=False)
        resumen = an_repo.get_resumen_estudiante_por_participacion(db, id_participacion)
    elif not resumen:
        # El snapshot existe pero se creó antes de que esta participación finalizara: forzamos recálculo
        snapshot = an_service.recalcular_snapshot_sesion(db, sesion.id_sesion, forzar=True)
        resumen = an_repo.get_resumen_estudiante_por_participacion(db, id_participacion)

    if not resumen:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontró el resumen analítico para esta participación.",
        )


    return _mapear_estudiante_out(resumen, db=db)



# ============================================================================
# ENDPOINTS DOCENTE
# ============================================================================

@router.get(
    "/docente/sesiones/{id_sesion}/alumnos/{id_usuario}/preguntas/{id_pregunta}/interacciones",
    response_model=an_schemas.EvidenciaInteraccionPreguntaOut,
    tags=["Analítica"],
)
def evidencia_interaccion_pregunta(
    id_sesion: int,
    id_usuario: int,
    id_pregunta: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(_require_docente),
):
    """Retorna evidencia registrada de interacción, sin inferir tiempo activo."""
    sesion = db.get(Sesion, id_sesion)
    if not sesion:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sesión no encontrada.",
        )
    _validar_docente_de_sesion(db, current_user.id_usuario, sesion)
    if not an_service.es_sesion_cerrada(sesion):
        raise HTTPException(status.HTTP_409_CONFLICT, "Los resultados estarán disponibles al cerrar la sesión.")
    return an_service.obtener_evidencia_interaccion(
        db, sesion, id_usuario, id_pregunta
    )

@router.get(
    "/docente/sesiones/{id_sesion}/alumnos/{id_usuario}/interacciones",
    response_model=ResumenInteraccionEstudiante,
    tags=["Analítica"],
)
def resumen_interacciones_estudiante(
    id_sesion: int,
    id_usuario: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(_require_docente),
):
    """Resumen de interacción de un estudiante con todas las preguntas, en una sola llamada."""
    from app.modules.analytics.exploracion import resumen_interaccion_estudiante
    sesion = db.get(Sesion, id_sesion)
    if not sesion:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Sesión no encontrada.")
    _validar_docente_de_sesion(db, current_user.id_usuario, sesion)
    if not an_service.es_sesion_cerrada(sesion):
        raise HTTPException(status.HTTP_409_CONFLICT, "Los resultados estarán disponibles al cerrar la sesión.")
    participacion = an_repo.get_participacion_sesion_estudiante(db, id_sesion, id_usuario)
    if not participacion:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "El estudiante no tiene participación registrada en esta sesión.")
    return resumen_interaccion_estudiante(db, sesion, participacion, id_usuario)


@router.get(
    "/docente/sesiones/{id_sesion}/analitica",
    response_model=an_schemas.AnaliticaCursoOut,
    tags=["Analítica"],
)
def analitica_curso(
    id_sesion: int,
    incluir_no_finalizados: bool = Query(
        True,
        description="True (SÍ): incluye a todos los que ingresaron. False (NO): solo alumnos que descubrieron todas las preguntas.",
    ),
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(_require_docente),
):
    """
    Retorna la analítica grupal a nivel de curso para una sesión cerrada.
    Soporta la casilla 'incluir_no_finalizados' (SÍ / NO).
    """
    sesion = db.get(Sesion, id_sesion)
    if not sesion:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe la sesión {id_sesion}.",
        )
    _validar_docente_de_sesion(db, current_user.id_usuario, sesion)

    # Si la sesión aún no ha concluido en tiempo real, NUNCA mostrar la analítica:
    # debe responder 409 Conflict para que el frontend muestre la pantalla de sesión en curso con el botón de cierre manual.
    if sesion.fecha_inicio and datetime.utcnow() < sesion.fecha_inicio:
        raise HTTPException(status.HTTP_409_CONFLICT, "La actividad está programada y todavía no empieza.")
    if not an_service.es_sesion_cerrada(sesion, margen_segundos=0):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La sesión aún está en curso. Puedes cerrarla manualmente con POST /docente/sesiones/{id}/cerrar.",
        )

    snapshot = an_service.recalcular_snapshot_sesion(db, id_sesion)
    if not snapshot:
        snapshot = an_service.recalcular_snapshot_sesion(db, id_sesion, forzar=False)


    res_curso = an_repo.get_resumen_curso_por_snapshot(db, snapshot.id_snapshot, incluir_no_finalizados)
    if not res_curso:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontró el resumen grupal para el modo solicitado.",
        )

    ejes = [
        an_schemas.DesempenoCursoEjeItem(
            id_eje=de.id_eje,
            nombre_eje=de.eje.nombre if de.eje else f"Eje {de.id_eje}",
            promedio_logro=de.promedio_logro,
            desviacion_logro=de.desviacion_logro,
            n_alumnos=de.n_alumnos,
        )
        for de in res_curso.desempenos_eje
    ]

    oas = [
        an_schemas.DesempenoCursoOAItem(
            id_oa=doa.id_oa,
            codigo_oa=doa.oa.codigo if doa.oa else None,
            descripcion_oa=doa.oa.descripcion if doa.oa else "",
            nivel_escolar=doa.oa.nivel if doa.oa else None,
            promedio_logro=doa.promedio_logro,
            desviacion_logro=doa.desviacion_logro,
            n_alumnos=doa.n_alumnos,
        )
        for doa in res_curso.desempenos_oa
    ]

    # Mapa id_pregunta -> orden en la actividad
    mapa_orden: dict[int, int] = {}
    if snapshot and snapshot.id_actividad:
        stmt_ord = select(ActividadPregunta.id_pregunta, ActividadPregunta.orden).where(
            ActividadPregunta.id_actividad == snapshot.id_actividad
        )
        mapa_orden = dict(db.execute(stmt_ord).all())

    preguntas = [
        an_schemas.DesempenoCursoPreguntaItem(
            id_pregunta=dp.id_pregunta,
            numero_pregunta=mapa_orden.get(dp.id_pregunta, dp.id_pregunta),
            enunciado=dp.pregunta.enunciado if dp.pregunta else "",
            tasa_acierto_pct=dp.tasa_acierto_pct,
            n_correctas=dp.n_correctas,
            n_incorrectas=dp.n_incorrectas,
            n_no_respondidas=dp.n_no_respondidas,
            id_distractor_mas_frecuente=dp.id_distractor_mas_frecuente,
            texto_distractor_mas_frecuente=dp.distractor_mas_frecuente.texto if dp.distractor_mas_frecuente else None,
            promedio_aperturas=dp.promedio_aperturas,
            promedio_intentos_respuesta=dp.promedio_intentos_respuesta,
        )
        for dp in sorted(
            res_curso.desempenos_pregunta,
            key=lambda x: (mapa_orden.get(x.id_pregunta, 999), x.id_pregunta),
        )
    ]


    # Generar recomendaciones pedagógicas a nivel curso basadas en reglas
    recoms = []
    # 1. Ejes con bajo logro
    for e in ejes:
        if e.promedio_logro < 50.0:
            recoms.append({
                "titulo": f"Refuerzo en {e.nombre_eje}",
                "descripcion": f"El curso obtuvo un promedio de {e.promedio_logro}% en este eje. Se recomienda programar una sesión de retroalimentación conceptual.",
                "tipo": "eje_critico",
            })

    # 2. Preguntas con alta tasa de fallo o distractor predominante
    for p in preguntas:
        if p.tasa_acierto_pct < 40.0 and p.texto_distractor_mas_frecuente:
            recoms.append({
                "titulo": f"Error frecuente en la pregunta {p.numero_pregunta}",
                "descripcion": f"Solo un {p.tasa_acierto_pct}% acertó. Conviene analizar en clase la alternativa incorrecta más seleccionada.",
                "evidencia_matematica": p.texto_distractor_mas_frecuente[:80],
                "tipo": "distractor_comun",
            })

    if not recoms:
        recoms.append({
            "titulo": "Revisa los objetivos de aprendizaje",
            "descripcion": "Consulta los OA y sus denominadores antes de decidir los siguientes contenidos. Estas reglas no detectaron un foco específico.",
            "tipo": "general",
        })

    # Alumnos con desempeño crítico (< 50%)
    stmt_criticos = (
        select(
            Usuario.id_usuario,
            Usuario.nombre_usuario,
            Usuario.numero_estudiante,
            an_models.ResumenEstudiante.porcentaje_logro,
            an_models.ResumenEstudiante.puntaje,
            an_models.ResumenEstudiante.total_preguntas,
        )
        .join(an_models.ResumenEstudiante, Usuario.id_usuario == an_models.ResumenEstudiante.id_usuario)
        .where(
            an_models.ResumenEstudiante.id_snapshot == snapshot.id_snapshot,
            an_models.ResumenEstudiante.porcentaje_logro < 50.0,
            an_models.ResumenEstudiante.finalizo.is_(True),
        )
        .order_by(an_models.ResumenEstudiante.porcentaje_logro.asc())
    )
    if not incluir_no_finalizados:
        stmt_criticos = stmt_criticos.where(an_models.ResumenEstudiante.elegible_modo_no.is_(True))
    criticos_rows = db.execute(stmt_criticos).mappings().all()
    alumnos_criticos = [
        {
            "id_usuario": cr["id_usuario"],
            "nombre_usuario": cr["nombre_usuario"],
            "numero_estudiante": cr["numero_estudiante"],
            "porcentaje_logro": cr["porcentaje_logro"],
            "puntaje": cr["puntaje"],
            "total_preguntas": cr["total_preguntas"],
        }
        for cr in criticos_rows
    ]

    from app.modules.analytics.exploracion import cargar_cohorte, cargar_filas_interaccion
    from app.modules.analytics.indicadores_practica import indicadores_curso
    from app.modules.ia.recomendaciones_ia import obtener_recomendaciones_ia
    cohorte = cargar_cohorte(db, snapshot, incluir_no_finalizados)
    filas = cargar_filas_interaccion(db, id_sesion, snapshot.id_actividad,
                                     [(e.id_participacion, e.id_usuario) for e in cohorte])
    buenas_practicas_curso = [] if es_papel(db.get(Sesion, id_sesion)) else indicadores_curso(list(filas.values()))

    # Cuántos eligieron la alternativa incorrecta más frecuente de cada pregunta, y la nota del docente sobre ella.
    from app.modules.analytics.notas_error import cargar_notas
    notas_curso = cargar_notas(db, [p.id_pregunta for p in preguntas])
    elegidas = {}
    for est in cohorte:
        for rp in est.respuestas_pregunta:
            if rp.id_alternativa_marcada is not None:
                elegidas[(rp.id_pregunta, rp.id_alternativa_marcada)] = elegidas.get((rp.id_pregunta, rp.id_alternativa_marcada), 0) + 1
    for p in preguntas:
        if p.id_distractor_mas_frecuente is not None:
            p.n_distractor = elegidas.get((p.id_pregunta, p.id_distractor_mas_frecuente), 0)
            p.nota_distractor = notas_curso.get((p.id_pregunta, p.id_distractor_mas_frecuente))

    return an_schemas.AnaliticaCursoOut(
        id_snapshot=snapshot.id_snapshot,
        id_sesion=snapshot.id_sesion,
        id_actividad=snapshot.id_actividad,
        nombre_actividad=sesion.actividad.nombre if sesion.actividad else f"Actividad {snapshot.id_actividad}",
        id_curso_anio=snapshot.id_curso_anio,
        incluye_no_finalizados=res_curso.incluye_no_finalizados,
        n_matriculados=snapshot.n_matriculados,
        n_ingresaron=snapshot.n_ingresaron,
        n_finalizaron=snapshot.n_finalizaron,
        n_alumnos_considerados=res_curso.n_alumnos_considerados,
        tasa_participacion=snapshot.tasa_participacion,
        total_preguntas=snapshot.total_preguntas,
        promedio_puntaje=res_curso.promedio_puntaje,
        promedio_porcentaje_logro=res_curso.promedio_porcentaje_logro,
        mediana_porcentaje_logro=res_curso.mediana_porcentaje_logro,
        desviacion_estandar_logro=res_curso.desviacion_estandar_logro,
        min_porcentaje_logro=res_curso.min_porcentaje_logro,
        max_porcentaje_logro=res_curso.max_porcentaje_logro,
        promedio_tiempo_segundos=res_curso.promedio_tiempo_seg,
        distribucion_logro={
            "bajo_50": res_curso.n_alumnos_bajo_50,
            "de_50_a_74": res_curso.n_alumnos_50_a_74,
            "75_o_mas": res_curso.n_alumnos_75_mas,
        },
        desempeno_por_eje=ejes,
        desempeno_por_oa=oas,
        analisis_preguntas=preguntas,
        recomendaciones_pedagogicas=recoms[:5],
        alumnos_criticos=alumnos_criticos,
        recomendaciones_ia=obtener_recomendaciones_ia(db, id_sesion, None),
        buenas_practicas=buenas_practicas_curso,
        es_papel=es_papel(db.get(Sesion, id_sesion)),
        calculado_en=snapshot.calculado_en,
        detalle=res_curso.detalle or {},
    )



@router.get(
    "/docente/sesiones/{id_sesion}/alumnos/{id_usuario}/analitica",
    response_model=an_schemas.AnaliticaEstudianteOut,
    tags=["Analítica"],
)
def analitica_estudiante_para_docente(
    id_sesion: int,
    id_usuario: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(_require_docente),
):
    """
    Permite al docente ver la analítica y feedback detallado de un alumno específico de la sesión.
    """
    sesion = db.get(Sesion, id_sesion)
    if not sesion:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sesión no encontrada.")
    _validar_docente_de_sesion(db, current_user.id_usuario, sesion)

    part = (
        db.query(Participacion)
        .filter(Participacion.id_sesion == id_sesion, Participacion.id_usuario == id_usuario)
        .first()
    )
    if not part:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"El estudiante {id_usuario} no tiene participación registrada en la sesión {id_sesion}.",
        )

    # Si la sesión aún no ha concluido en tiempo real, NUNCA mostrar la analítica:
    if not an_service.es_sesion_cerrada(sesion, margen_segundos=0):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La sesión sigue en curso. Puedes cerrarla con POST /docente/sesiones/{id}/cerrar.",
        )

    snapshot = an_service.recalcular_snapshot_sesion(db, id_sesion)
    resumen = an_repo.get_resumen_estudiante_por_participacion(db, part.id_participacion)

    if not snapshot:
        snapshot = an_service.recalcular_snapshot_sesion(db, id_sesion, forzar=False)
        resumen = an_repo.get_resumen_estudiante_por_participacion(db, part.id_participacion)
    elif not resumen:
        # El snapshot existía pero no incluía este alumno: forzar recálculo
        snapshot = an_service.recalcular_snapshot_sesion(db, id_sesion, forzar=True)
        resumen = an_repo.get_resumen_estudiante_por_participacion(db, part.id_participacion)


    if not resumen:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontró el resumen individual para el estudiante.",
        )
    return _mapear_estudiante_out(resumen, db=db)




@router.post(
    "/docente/sesiones/{id_sesion}/cerrar",
    response_model=an_schemas.CierreSesionResponse,
    tags=["Analítica"],
)
def cerrar_sesion(
    id_sesion: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(_require_docente),
):
    """
    Cierra manualmente una sesión de forma inmediata (fecha_fin = ahora)
    y calcula el snapshot de analítica.
    """
    sesion = db.get(Sesion, id_sesion)
    if not sesion:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sesión no encontrada.")
    _validar_docente_de_sesion(db, current_user.id_usuario, sesion)

    snapshot = an_service.cerrar_sesion_manual(db, id_sesion)
    # Al cerrarse la actividad se completan, en segundo plano, los nombres sencillos de sus temas.
    from app.modules.ia.glosario import lanzar_nombres_de_sesion
    lanzar_nombres_de_sesion(id_sesion, origen='cierre_manual', id_usuario=current_user.id_usuario)

    return an_schemas.CierreSesionResponse(
        message="Sesión cerrada correctamente y estadísticas calculadas.",
        id_sesion=id_sesion,
        id_snapshot=snapshot.id_snapshot,
        fecha_fin=sesion.fecha_fin,
        calculado_en=snapshot.calculado_en,
    )


@router.post(
    "/docente/sesiones/{id_sesion}/analitica/recalcular",
    response_model=an_schemas.CierreSesionResponse,
    tags=["Analítica"],
)
def recalcular_analitica(
    id_sesion: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(_require_docente),
):
    """
    Fuerza el recálculo completo de la analítica de una sesión ya cerrada.
    """
    sesion = db.get(Sesion, id_sesion)
    if not sesion:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sesión no encontrada.")
    _validar_docente_de_sesion(db, current_user.id_usuario, sesion)

    snapshot = an_service.recalcular_snapshot_sesion(db, id_sesion, forzar=True)

    return an_schemas.CierreSesionResponse(
        message="Analítica recalculada exitosamente.",
        id_sesion=id_sesion,
        id_snapshot=snapshot.id_snapshot,
        fecha_fin=sesion.fecha_fin or snapshot.calculado_en,
        calculado_en=snapshot.calculado_en,
    )


# ---------------------------------------------------------------------------
# Paso a paso de cada pregunta (modelo que usa el refuerzo con IA)
# ---------------------------------------------------------------------------

def _pregunta_de_la_sesion(db: Session, current_user: Usuario, id_sesion: int, id_pregunta: int):
    from app.modules.analytics.exploracion import cargar_revision_catalogo
    _require_docente(current_user)
    sesion = db.get(Sesion, id_sesion)
    if not sesion:
        raise HTTPException(404, 'Sesión no encontrada.')
    _validar_docente_de_sesion(db, current_user.id_usuario, sesion)
    catalogo = cargar_revision_catalogo(db, sesion.id_actividad)
    if id_pregunta not in catalogo:
        raise HTTPException(404, 'La pregunta no pertenece a la actividad de esta sesión.')
    return catalogo, id_pregunta


def _explicacion_out(db: Session, catalogo: dict, id_pregunta: int) -> ExplicacionPreguntaOut:
    from app.modules.analytics.explicaciones import explicaciones_vigentes
    vigente = explicaciones_vigentes(db, {id_pregunta: catalogo[id_pregunta]}).get(id_pregunta)
    if not vigente:
        return ExplicacionPreguntaOut(id_pregunta=id_pregunta)
    return ExplicacionPreguntaOut(id_pregunta=id_pregunta, pasos=vigente['pasos'], origen=vigente['origen'], version=vigente['version'],
                                  fuente=vigente['fuente'], validada_en=vigente['validada_en'])


@router.get('/docente/sesiones/{id_sesion}/preguntas/{id_pregunta}/explicacion', response_model=ExplicacionPreguntaOut, tags=['Analítica'])
def obtener_explicacion(id_sesion: int, id_pregunta: int, db: Session = Depends(get_db), current_user: Usuario = Depends(get_current_user)):
    """Paso a paso vigente de la pregunta: el del docente o, si falta, el borrador que la IA redactó para el refuerzo."""
    catalogo, _ = _pregunta_de_la_sesion(db, current_user, id_sesion, id_pregunta)
    return _explicacion_out(db, catalogo, id_pregunta)


@router.put('/docente/sesiones/{id_sesion}/preguntas/{id_pregunta}/explicacion', response_model=ExplicacionPreguntaOut, tags=['Analítica'])
def guardar_explicacion_docente(id_sesion: int, id_pregunta: int, cuerpo: ExplicacionPreguntaIn, db: Session = Depends(get_db),
                                current_user: Usuario = Depends(get_current_user)):
    """El docente escribe el paso a paso de la pregunta. Queda validado por él y es el modelo que usa el refuerzo con IA."""
    from app.modules.analytics.explicaciones import FUENTE_DOCENTE, guardar_explicacion, hash_contenido
    from app.modules.refuerzo.resolucion_modelo import PasosInvalidos, validar_pasos
    catalogo, _ = _pregunta_de_la_sesion(db, current_user, id_sesion, id_pregunta)
    correcta = next((a['texto'] for a in catalogo[id_pregunta]['alternativas'] if a['es_correcta']), None)
    try:
        pasos = validar_pasos(cuerpo.pasos, correcta)
    except PasosInvalidos as exc:
        raise HTTPException(422, str(exc))
    guardar_explicacion(db, id_pregunta, hash_contenido(catalogo[id_pregunta]), pasos, fuente=FUENTE_DOCENTE, validada_por=current_user.id_usuario)
    db.commit()
    return _explicacion_out(db, catalogo, id_pregunta)


# ---------------------------------------------------------------------------
# Nota por distractor: qué suele confundir quien elige cada alternativa incorrecta
# ---------------------------------------------------------------------------

def _notas_out(db: Session, catalogo: dict, id_pregunta: int) -> NotasErrorOut:
    from app.modules.analytics.notas_error import cargar_autores, cargar_notas
    notas = cargar_notas(db, [id_pregunta])
    autores = cargar_autores(db, [id_pregunta])
    return NotasErrorOut(id_pregunta=id_pregunta, alternativas=[
        NotaErrorItem(id_alternativa=a['id_alternativa'], texto=a['texto'], es_correcta=a['es_correcta'],
                      nota=notas.get((id_pregunta, a['id_alternativa'])), autor=autores.get((id_pregunta, a['id_alternativa'])))
        for a in catalogo[id_pregunta]['alternativas']])


@router.get('/docente/sesiones/{id_sesion}/preguntas/{id_pregunta}/notas-error', response_model=NotasErrorOut, tags=['Analítica'])
def obtener_notas_error(id_sesion: int, id_pregunta: int, db: Session = Depends(get_db), current_user: Usuario = Depends(get_current_user)):
    catalogo, _ = _pregunta_de_la_sesion(db, current_user, id_sesion, id_pregunta)
    return _notas_out(db, catalogo, id_pregunta)


@router.put('/docente/sesiones/{id_sesion}/preguntas/{id_pregunta}/notas-error', response_model=NotasErrorOut, tags=['Analítica'])
def guardar_notas_error(id_sesion: int, id_pregunta: int, cuerpo: NotasErrorIn, db: Session = Depends(get_db),
                        current_user: Usuario = Depends(get_current_user)):
    """El docente escribe qué suele confundir quien elige cada alternativa incorrecta. Es lo único que respalda decir por qué alguien se equivocó."""
    from app.modules.analytics.notas_error import NotaInvalida, guardar_notas
    catalogo, _ = _pregunta_de_la_sesion(db, current_user, id_sesion, id_pregunta)
    try:
        guardar_notas(db, id_pregunta, cuerpo.notas, current_user.id_usuario)
    except NotaInvalida as exc:
        db.rollback()
        raise HTTPException(422, str(exc))
    db.commit()
    return _notas_out(db, catalogo, id_pregunta)
