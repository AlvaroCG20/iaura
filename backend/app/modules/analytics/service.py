# app/modules/analytics/service.py
# Orquestación y reglas de negocio para el cálculo e idempotencia de analítica.
from __future__ import annotations

from datetime import datetime, timedelta
from fastapi import HTTPException, status
from sqlalchemy import text, select, func
from sqlalchemy.orm import Session

from app.modules.analytics import calculo
from app.modules.analytics import models as an_models
from app.modules.analytics import repository as an_repo
from app.modules.analytics import schemas as an_schemas
from app.modules.evaluacion.models import Sesion, Participacion


def snapshot_desactualizado(db, snapshot):
    ultima = db.scalar(select(func.max(Participacion.fecha_fin)).where(Participacion.id_sesion == snapshot.id_sesion))
    if not isinstance(ultima, datetime):
        return False
    calculado = snapshot.calculado_en
    from datetime import timezone
    ultima = ultima.replace(tzinfo=timezone.utc) if ultima.tzinfo is None else ultima
    calculado = calculado.replace(tzinfo=timezone.utc) if calculado.tzinfo is None else calculado
    return ultima > calculado


def actualizar_snapshots_obsoletos(db, sesiones):
    """Una consulta detecta entregas posteriores al cálculo en listados/dashboard."""
    if not sesiones:
        return
    ultima = select(Participacion.id_sesion, func.max(Participacion.fecha_fin).label('fecha'))\
        .where(Participacion.id_sesion.in_(sesiones)).group_by(Participacion.id_sesion).subquery()
    ids = list(db.scalars(select(an_models.SnapshotSesion.id_sesion)
        .join(ultima, ultima.c.id_sesion == an_models.SnapshotSesion.id_sesion)
        .where(ultima.c.fecha > func.timezone('UTC', an_models.SnapshotSesion.calculado_en))))
    for sid in ids:
        recalcular_snapshot_sesion(db, sid)


def archivar_snapshot(db, snapshot):
    from fastapi.encoders import jsonable_encoder
    def fila(obj):
        return {c.name: getattr(obj, c.name) for c in obj.__table__.columns}
    contenido = fila(snapshot)
    contenido['estudiantes'] = [{**fila(e),
        'ejes': [fila(x) for x in e.desempenos_eje], 'oas': [fila(x) for x in e.desempenos_oa],
        'preguntas': [fila(x) for x in e.respuestas_pregunta]} for e in snapshot.resumenes_estudiantes]
    contenido['curso'] = [{**fila(c), 'ejes': [fila(x) for x in c.desempenos_eje],
        'oas': [fila(x) for x in c.desempenos_oa],
        'preguntas': [fila(x) for x in c.desempenos_pregunta]} for c in snapshot.resumenes_curso]
    db.add(an_models.HistorialSnapshot(id_sesion=snapshot.id_sesion,
        id_snapshot_original=snapshot.id_snapshot, contenido=jsonable_encoder(contenido)))

# Margen de gracia por latencia de red para admitir envíos de finalización
MARGEN_LATENCIA_SEGUNDOS = 120


def es_sesion_cerrada(sesion: Sesion, margen_segundos: int = 0) -> bool:
    """Verifica si la sesión ya cumplió su fecha_fin (opcionalmente con margen)."""
    if not sesion or not getattr(sesion, "fecha_fin", None):
        return False
    fecha_fin = sesion.fecha_fin
    if not isinstance(fecha_fin, datetime):
        return False
    limite = fecha_fin + timedelta(seconds=margen_segundos)
    ahora = datetime.now(fecha_fin.tzinfo) if fecha_fin.tzinfo else datetime.utcnow()
    return ahora >= limite


def es_sesion_activa(sesion: Sesion) -> bool:
    """Una sesión está activa únicamente dentro de su ventana de ejecución."""
    if not sesion:
        return False
    fecha_inicio = getattr(sesion, "fecha_inicio", None)
    fecha_fin = getattr(sesion, "fecha_fin", None)
    if not isinstance(fecha_inicio, datetime) or not isinstance(fecha_fin, datetime):
        return False

    referencia = fecha_inicio if fecha_inicio.tzinfo else fecha_fin
    ahora = datetime.now(referencia.tzinfo) if referencia.tzinfo else datetime.utcnow()
    return fecha_inicio <= ahora < fecha_fin


def recalcular_snapshot_sesion(
    db: Session, id_sesion: int, forzar: bool = False
) -> an_models.SnapshotSesion:
    """
    Calcula o recalcula el snapshot de analítica para una sesión.
    Utiliza un PostgreSQL advisory lock para evitar condiciones de carrera si dos
    procesos intentan calcular la misma sesión en paralelo.
    """
    # Advisory lock a nivel de transacción por id_sesion
    lock_id = 900_000_000 + id_sesion
    db.execute(text("SELECT pg_advisory_xact_lock(:lock)"), {"lock": lock_id})

    # Verificar si ya existe snapshot y no se pidió forzar
    existente = an_repo.get_snapshot_por_sesion(db, id_sesion)
    if existente and not forzar and not snapshot_desactualizado(db, existente):
        return existente

    sesion = db.get(Sesion, id_sesion)
    if not sesion:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No existe la sesión con ID {id_sesion}.")
    if not sesion.id_actividad:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"La sesión {id_sesion} no tiene una actividad asociada.",
        )

    # Si ya existía y estamos forzando, eliminamos el anterior (cascade borra hijos)
    if existente:
        archivar_snapshot(db, existente)
        db.delete(existente)
        db.flush()

    # Cargar fuentes de datos
    catalogo = an_repo.cargar_catalogo_actividad(db, sesion.id_actividad)
    estudiantes_input = an_repo.cargar_estudiantes_sesion(db, id_sesion)
    n_matriculados = an_repo.contar_matriculados_curso(db, sesion.id_curso_anio)

    # 1. Calcular estudiantes individuales
    est_calculados = [
        calculo.calcular_estudiante(e, catalogo) for e in estudiantes_input
    ]

    # Quien no envió la actividad se cuenta como quien nunca ingresó: no deja información de desempeño.
    n_finalizaron = sum(1 for e in est_calculados if e.finalizo)
    n_ingresaron = n_finalizaron
    total_preguntas = len(catalogo.ids_preguntas)
    tasa_part = round((n_finalizaron / n_matriculados * 100.0), 2) if n_matriculados > 0 else 0.0

    # 2. Crear cabecera SnapshotSesion
    snapshot = an_models.SnapshotSesion(
        id_sesion=id_sesion,
        id_actividad=sesion.id_actividad,
        id_curso_anio=sesion.id_curso_anio,
        calculado_en=datetime.utcnow(),
        version_calculo=1,
        n_matriculados=n_matriculados,
        n_ingresaron=n_ingresaron,
        n_finalizaron=n_finalizaron,
        total_preguntas=total_preguntas,
        tasa_participacion=tasa_part,
        detalle={"margen_latencia_segundos": MARGEN_LATENCIA_SEGUNDOS},
    )
    db.add(snapshot)
    db.flush()  # Para obtener id_snapshot

    # 3. Guardar resumen individual de cada estudiante
    for ec in est_calculados:
        re = an_models.ResumenEstudiante(
            id_snapshot=snapshot.id_snapshot,
            id_participacion=ec.id_participacion,
            id_usuario=ec.id_usuario,
            puntaje=ec.puntaje,
            total_preguntas=ec.total_preguntas,
            porcentaje_logro=ec.porcentaje_logro,
            tiempo_total_seg=ec.tiempo_total_seg,
            total_correctas=ec.total_correctas,
            total_incorrectas=ec.total_incorrectas,
            total_descubiertas_sin_responder=ec.total_descubiertas_sin_responder,
            total_no_encontradas=ec.total_no_encontradas,
            finalizo=ec.finalizo,
            elegible_modo_no=ec.elegible_modo_no,
            cobertura_pct=ec.cobertura_pct,
            precision_pct=ec.precision_pct,
            detalle=ec.detalle,
        )
        db.add(re)
        db.flush()  # Para obtener id_resumen

        # Desempeño Ejes estudiante
        for id_eje, d in ec.desempeno_eje.items():
            db.add(
                an_models.DesempenoEstudianteEje(
                    id_resumen=re.id_resumen,
                    id_eje=id_eje,
                    n_preguntas=d["n_preguntas"],
                    n_correctas=d["n_correctas"],
                    porcentaje_logro=d["porcentaje_logro"],
                    nivel_logro=d["nivel_logro"],
                )
            )

        # Desempeño OAs estudiante
        for id_oa, d in ec.desempeno_oa.items():
            db.add(
                an_models.DesempenoEstudianteOA(
                    id_resumen=re.id_resumen,
                    id_oa=id_oa,
                    n_preguntas=d["n_preguntas"],
                    n_correctas=d["n_correctas"],
                    porcentaje_logro=d["porcentaje_logro"],
                    nivel_logro=d["nivel_logro"],
                )
            )

        # Respuestas por pregunta (revisión estudiante)
        for id_p, r in ec.respuestas_pregunta.items():
            db.add(
                an_models.RespuestaEstudiantePregunta(
                    id_resumen=re.id_resumen,
                    id_pregunta=id_p,
                    estado=r["estado"],
                    id_alternativa_marcada=r["id_alternativa_marcada"],
                    id_alternativa_correcta=r["id_alternativa_correcta"],
                    es_correcta=r["es_correcta"],
                    cantidad_aperturas=r["cantidad_aperturas"],
                    cantidad_intentos_respuesta=r["cantidad_intentos_respuesta"],
                )
            )

    # 4. Calcular y guardar Resumen Curso para ambos modos (SÍ / NO)
    for modo_si in (True, False):
        rc_calc = calculo.calcular_resumen_curso(
            est_calculados, catalogo, incluye_no_finalizados=modo_si
        )
        rc = an_models.ResumenCurso(
            id_snapshot=snapshot.id_snapshot,
            incluye_no_finalizados=rc_calc.incluye_no_finalizados,
            n_alumnos_considerados=rc_calc.n_alumnos_considerados,
            promedio_puntaje=rc_calc.promedio_puntaje,
            promedio_porcentaje_logro=rc_calc.promedio_porcentaje_logro,
            mediana_porcentaje_logro=rc_calc.mediana_porcentaje_logro,
            desviacion_estandar_logro=rc_calc.desviacion_estandar_logro,
            min_porcentaje_logro=rc_calc.min_porcentaje_logro,
            max_porcentaje_logro=rc_calc.max_porcentaje_logro,
            promedio_tiempo_seg=rc_calc.promedio_tiempo_seg,
            n_alumnos_bajo_50=rc_calc.n_alumnos_bajo_50,
            n_alumnos_50_a_74=rc_calc.n_alumnos_50_a_74,
            n_alumnos_75_mas=rc_calc.n_alumnos_75_mas,
            detalle=rc_calc.detalle,
        )
        db.add(rc)
        db.flush()

        for id_eje, d in rc_calc.desempeno_eje.items():
            db.add(
                an_models.DesempenoCursoEje(
                    id_resumen_curso=rc.id_resumen_curso,
                    id_eje=id_eje,
                    promedio_logro=d["promedio_logro"],
                    desviacion_logro=d["desviacion_logro"],
                    n_alumnos=d["n_alumnos"],
                )
            )

        for id_oa, d in rc_calc.desempeno_oa.items():
            db.add(
                an_models.DesempenoCursoOA(
                    id_resumen_curso=rc.id_resumen_curso,
                    id_oa=id_oa,
                    promedio_logro=d["promedio_logro"],
                    desviacion_logro=d["desviacion_logro"],
                    n_alumnos=d["n_alumnos"],
                )
            )

        for id_p, d in rc_calc.desempeno_pregunta.items():
            db.add(
                an_models.DesempenoCursoPregunta(
                    id_resumen_curso=rc.id_resumen_curso,
                    id_pregunta=id_p,
                    tasa_acierto_pct=d["tasa_acierto_pct"],
                    n_correctas=d["n_correctas"],
                    n_incorrectas=d["n_incorrectas"],
                    n_no_respondidas=d["n_no_respondidas"],
                    id_distractor_mas_frecuente=d["id_distractor_mas_frecuente"],
                    promedio_aperturas=d["promedio_aperturas"],
                    promedio_intentos_respuesta=d["promedio_intentos_respuesta"],
                )
            )

    db.commit()
    db.refresh(snapshot)
    return snapshot


def cerrar_sesion_manual(db: Session, id_sesion: int) -> an_models.SnapshotSesion:
    """
    Cierra manualmente una sesión inmediatamente poniendo fecha_fin = ahora
    y calcula el snapshot en el momento.
    """
    sesion = db.get(Sesion, id_sesion)
    if not sesion:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No existe la sesión {id_sesion}.")

    # Si la fecha_fin era futura o no tenía, la cortamos a ahora mismo
    ahora = datetime.utcnow()
    sesion.fecha_fin = ahora
    db.commit()

    return recalcular_snapshot_sesion(db, id_sesion, forzar=True)


def _ordenar_eventos_interaccion(eventos: list) -> tuple[list, bool, str | None]:
    if len(eventos) <= 1:
        return list(eventos), True, "evento_unico" if eventos else "sin_eventos"

    criterios = (
        ("segundo_reportado", lambda e: e.ocurrio_al_segundo),
    )
    for nombre, obtener in criterios:
        valores = [obtener(evento) for evento in eventos]
        if all(valor is not None for valor in valores) and len(set(valores)) == len(valores):
            return sorted(eventos, key=obtener), True, nombre

    # El id solo estabiliza la presentación; no se interpreta como evidencia cronológica.
    return sorted(eventos, key=lambda e: e.id_intento), False, None


def _seleccion(
    id_alternativa: int | None,
    textos: dict[int, str],
    correctas: set[int],
) -> an_schemas.SeleccionInteraccion | None:
    if id_alternativa is None:
        return None
    return an_schemas.SeleccionInteraccion(
        id_alternativa=id_alternativa,
        texto_alternativa=textos.get(id_alternativa),
        es_correcta=id_alternativa in correctas if correctas else None,
    )


def construir_evidencia_interaccion(
    *,
    id_sesion: int,
    id_usuario: int,
    id_participacion: int,
    id_pregunta: int,
    eventos: list,
    resultado,
    textos_alternativas: dict[int, str],
    alternativas_correctas: set[int],
) -> an_schemas.EvidenciaInteraccionPreguntaOut:
    ordenados, orden_determinado, evidencia_orden = _ordenar_eventos_interaccion(eventos)
    selecciones_registradas = [
        e for e in eventos if e.id_alternativa_seleccionada is not None
    ]
    selecciones_evento, orden_selecciones_determinado, _ = _ordenar_eventos_interaccion(
        selecciones_registradas
    )
    primera_determinable = bool(selecciones_evento) and (
        len(selecciones_evento) == 1 or orden_selecciones_determinado
    )
    primera = (
        _seleccion(
            selecciones_evento[0].id_alternativa_seleccionada,
            textos_alternativas,
            alternativas_correctas,
        )
        if primera_determinable
        else None
    )

    final = _seleccion(
        getattr(resultado, "id_alternativa_final", None),
        textos_alternativas,
        alternativas_correctas,
    )
    cambios_determinables = bool(selecciones_evento) and (
        len(selecciones_evento) == 1 or orden_selecciones_determinado
    )
    cambios: list[an_schemas.CambioAlternativaItem] = []
    if cambios_determinables:
        ids_sin_repeticiones: list[int] = []
        for evento in selecciones_evento:
            id_alt = evento.id_alternativa_seleccionada
            if not ids_sin_repeticiones or ids_sin_repeticiones[-1] != id_alt:
                ids_sin_repeticiones.append(id_alt)
        cambios = [
            an_schemas.CambioAlternativaItem(
                orden_cambio=indice,
                desde=_seleccion(desde, textos_alternativas, alternativas_correctas),
                hacia=_seleccion(hacia, textos_alternativas, alternativas_correctas),
            )
            for indice, (desde, hacia) in enumerate(
                zip(ids_sin_repeticiones, ids_sin_repeticiones[1:]), start=1
            )
        ]

    clasificacion = "indeterminada"
    if primera and final:
        if primera.id_alternativa == final.id_alternativa:
            clasificacion = "sin_cambio"
        elif primera.es_correcta is False and final.es_correcta is True:
            clasificacion = "incorrecta_a_correcta"
        elif primera.es_correcta is True and final.es_correcta is False:
            clasificacion = "correcta_a_incorrecta"
        elif primera.es_correcta is False and final.es_correcta is False:
            clasificacion = "incorrecta_a_incorrecta"

    eventos_out = [
        an_schemas.EventoInteraccionItem(
            id_evento=evento.id_intento,
            orden_presentacion=indice,
            tipo_evento=(
                "seleccion_alternativa"
                if evento.id_alternativa_seleccionada is not None
                else "pregunta_abierta"
            ),
            fecha_registro=evento.fecha_registro,
            segundo_reportado=evento.ocurrio_al_segundo,
            duracion_segundos=getattr(evento, 'duracion_segundos', None),
            intento_nro_por_pregunta=evento.intento_nro_por_pregunta,
            intento_nro_global=evento.intento_nro_global,
            seleccion=_seleccion(
                evento.id_alternativa_seleccionada,
                textos_alternativas,
                alternativas_correctas,
            ),
        )
        for indice, evento in enumerate(ordenados, start=1)
    ]

    limitaciones = [
        "El juego envía estos registros cuando el estudiante termina; es posible que alguna acción suya no haya quedado guardada.",
        "Los minutos indican en qué momento de la partida ocurrió cada acción; no miden cuánto tiempo trabajó el estudiante.",
    ]
    if not orden_determinado and len(eventos) > 1:
        limitaciones.append(
            "Algunas acciones quedaron registradas en el mismo segundo, así que no se puede asegurar en qué orden ocurrieron."
        )
    if resultado is None:
        limitaciones.append("No hay una respuesta final guardada para esta pregunta.")
    if not primera_determinable and selecciones_evento:
        limitaciones.append("No se puede saber cuál fue la primera alternativa que marcó.")

    return an_schemas.EvidenciaInteraccionPreguntaOut(
        id_sesion=id_sesion,
        id_usuario=id_usuario,
        id_participacion=id_participacion,
        id_pregunta=id_pregunta,
        eventos=eventos_out,
        primera_seleccion_registrada=primera,
        seleccion_final_consolidada=final,
        cambios_reales=cambios,
        clasificacion_transicion=clasificacion,
        cobertura=an_schemas.CoberturaInteraccion(
            total_eventos_registrados=len(eventos),
            total_selecciones_registradas=len(selecciones_evento),
            orden_determinado=orden_determinado,
            evidencia_orden=evidencia_orden,
            primera_seleccion_determinable=primera_determinable,
            resultado_consolidado_disponible=resultado is not None,
            cambios_determinables=cambios_determinables,
        ),
        limitaciones=limitaciones,
    )


def obtener_evidencia_interaccion(
    db: Session,
    sesion: Sesion,
    id_usuario: int,
    id_pregunta: int,
) -> an_schemas.EvidenciaInteraccionPreguntaOut:
    participacion = an_repo.get_participacion_sesion_estudiante(
        db, sesion.id_sesion, id_usuario
    )
    if not participacion:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            "No hay una participación registrada para el estudiante en esta sesión.",
        )
    if not an_repo.pregunta_pertenece_a_actividad(
        db, sesion.id_actividad, id_pregunta
    ):
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            "La pregunta no pertenece a la actividad de esta sesión.",
        )

    eventos = an_repo.listar_eventos_interaccion(
        db, participacion.id_participacion, id_pregunta
    )
    resultado = an_repo.get_resultado_pregunta(
        db, participacion.id_participacion, id_pregunta
    )
    textos, correctas = an_repo.cargar_alternativas_pregunta(db, id_pregunta)
    return construir_evidencia_interaccion(
        id_sesion=sesion.id_sesion,
        id_usuario=id_usuario,
        id_participacion=participacion.id_participacion,
        id_pregunta=id_pregunta,
        eventos=eventos,
        resultado=resultado,
        textos_alternativas=textos,
        alternativas_correctas=correctas,
    )
