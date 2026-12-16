# app/modules/evaluacion/service_juego.py
from datetime import datetime
from collections import defaultdict

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.modules.academico import repository as academico_repository
from app.modules.auth import repository as auth_repository
from app.modules.auth.repository import ROL_ALUMNO
from app.modules.evaluacion import mappers
from app.modules.evaluacion import repository as evaluacion_repository
from app.modules.evaluacion.models import IntentosPregunta, ResultadosPregunta
from app.modules.evaluacion.schemas_game import (
    ActividadPreguntasOut,
    FinalizarJuegoRequest,
    GameLoginData,
    GameLoginRequest,
)
from app.shared.utils import validate_numero_estudiante

def login(db: Session, datos: GameLoginRequest) -> GameLoginData:
    if not validate_numero_estudiante(datos.numero_estudiante):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "El número de estudiante no es válido: son solo dígitos.")

    usuario = auth_repository.get_by_numero(db, datos.numero_estudiante)
    if not usuario or not usuario.rol or usuario.rol.nombre != ROL_ALUMNO:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Credenciales inválidas o sin rol de estudiante.")

    sesion = evaluacion_repository.get_sesion_by_codigo(db, datos.codigo_sesion)
    if not sesion:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "El código de sala no existe.")

    ahora = datetime.utcnow()
    if not sesion.fecha_inicio or not sesion.fecha_fin or ahora < sesion.fecha_inicio or ahora > sesion.fecha_fin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "La actividad para esta sala no está activa.")

    if not academico_repository.esta_matriculado_activo(db, usuario.id_usuario, sesion.id_curso_anio):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "El estudiante no pertenece al curso de esta actividad.")

    if not sesion.actividad:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "La sala no tiene una actividad asociada.")

    if (sesion.grupo_exp or "").strip().upper() == "PAPEL":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Esta actividad es en papel: no se juega en el juego.")

    participacion = evaluacion_repository.get_participacion(db, sesion.id_sesion, usuario.id_usuario)
    if not participacion:
        participacion = evaluacion_repository.crear_participacion(db, sesion.id_sesion, usuario.id_usuario)

    actividad = evaluacion_repository.get_actividad(db, sesion.actividad.id_actividad)
    if not actividad:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No se pudo cargar la actividad asociada.")
    
    # Contextualización dinámica para Grupo 3 (G3)
    es_g3 = (sesion.grupo_exp or "").strip().upper() == "G3"
    asignaciones_map = {}
    if es_g3:
        from app.modules.ia.models import AsignacionContextualizacion
        asigs = list(
            db.query(AsignacionContextualizacion).filter(
                AsignacionContextualizacion.id_sesion == sesion.id_sesion,
                AsignacionContextualizacion.id_usuario == usuario.id_usuario,
            ).all()
        )
        for asig in asigs:
            asignaciones_map[asig.id_pregunta] = asig

    preguntas_finales = []
    for ap in sorted(actividad.preguntas_asociadas, key=lambda ap: ap.orden):
        p_out = mappers._pregunta_juego_out(ap)
        asig = asignaciones_map.get(ap.id_pregunta)

        # Si hay asignación contextualizada para el alumno en esta sesión
        if asig and asig.fue_contextualizada and asig.enunciado_renderizado:
            from app.modules.evaluacion.question_text import latex_to_plain_text
            from app.modules.evaluacion.question_image import get_or_create_question_image_url
            from app.modules.evaluacion.schemas_game import AlternativaJuegoOut

            enun_personalizado = latex_to_plain_text(asig.enunciado_renderizado)
            alts_personalizadas = []
            alts_latex = [pa.alternativa.texto for pa in sorted(ap.pregunta.alternativas_asociadas, key=lambda pa: (pa.orden is None, pa.orden))]
            if asig.alternativas_renderizadas:
                alts_latex = []
                for ar in sorted(asig.alternativas_renderizadas, key=lambda x: (x.get("orden") is None, x.get("orden"))):
                    alts_latex.append(ar["texto"])
                    alts_personalizadas.append(
                        AlternativaJuegoOut(
                            id_alternativa=ar["id_alternativa"],
                            texto=latex_to_plain_text(ar["texto"]),
                            orden=ar.get("orden"),
                        )
                    )
            else:
                alts_personalizadas = p_out.alternativas

            img_url = get_or_create_question_image_url(
                p_out.id_pregunta,
                asig.enunciado_renderizado,
                alts_latex,
            )

            p_out.enunciado = enun_personalizado
            p_out.imagen_url = img_url
            p_out.alternativas = alts_personalizadas

        preguntas_finales.append(p_out)

    return GameLoginData(
        id_participacion=participacion.id_participacion,
        id_usuario=usuario.id_usuario,
        numero_estudiante=usuario.numero_estudiante,
        rut=usuario.numero_estudiante,
        nombre_estudiante=usuario.nombre_usuario,
        id_sesion=sesion.id_sesion,
        codigo_sesion=sesion.codigo_sesion,
        id_actividad=sesion.actividad.id_actividad,
        nombre_actividad=sesion.actividad.nombre,
        tiempo_limite=sesion.actividad.tiempo_limite,
        max_intentos=sesion.actividad.max_intentos,
        preguntas=preguntas_finales,
    )


def _procesar_telemetria(db: Session, id_participacion: int, eventos: list, alternativas_correctas: dict) -> dict:
    intentos_por_pregunta = defaultdict(int)
    for evento in sorted(eventos, key=lambda e: e.ocurrio_al_segundo):
        id_pregunta = evento.id_pregunta
        intentos_por_pregunta[id_pregunta] += 1
        
        if evento.tipo_evento == "Intento_Respuesta":
            es_correcta = (
                id_pregunta in alternativas_correctas and
                evento.id_alternativa_seleccionada == alternativas_correctas[id_pregunta]
            )
            id_alt = evento.id_alternativa_seleccionada
        else:
            # Pregunta_Abierta: abrió la pregunta para leerla pero no seleccionó alternativa
            es_correcta = None
            id_alt = None

        nuevo_intento = IntentosPregunta(
            id_participacion=id_participacion,
            id_pregunta=id_pregunta,
            id_alternativa_seleccionada=id_alt,
            es_correcta=es_correcta,
            ocurrio_al_segundo=evento.ocurrio_al_segundo,
            duracion_segundos=evento.duracion_segundos,
            intento_nro_por_pregunta=intentos_por_pregunta[id_pregunta]
        )
        db.add(nuevo_intento)
    return intentos_por_pregunta

def _tiempo_por_pregunta(eventos: list) -> dict:
    """Tiempo total que cada pregunta estuvo abierta: suma de la duración de todas sus visitas.

    El juego emite un evento por visita: 'Pregunta_Abierta' si se cerró sin responder e 'Intento_Respuesta' si la
    visita terminó respondiendo. Son visitas distintas, así que no se solapan y se suman todas. Una pregunta
    sin eventos queda sin dato (no se inventa un 0).
    """
    tiempos: dict = {}
    for evento in eventos:
        tiempos[evento.id_pregunta] = tiempos.get(evento.id_pregunta, 0.0) + evento.duracion_segundos
    return tiempos


def _calcular_y_guardar_resultados(db: Session, id_participacion: int, resumen_preguntas: list, alternativas_correctas: dict, intentos_por_pregunta: dict, tiempos_vista: dict | None = None):
    tiempos_vista = tiempos_vista or {}
    stats = {
        "total_respondidas_correctas": 0,
        "total_respondidas_incorrectas": 0,
        "total_descubiertas": 0,
    }
    for resumen in resumen_preguntas:
        estado_final = "No_Encontrada"
        if resumen.estado == "Respondida":
            es_correcta_final = resumen.id_pregunta in alternativas_correctas and resumen.id_alternativa_final == alternativas_correctas[resumen.id_pregunta]
            if es_correcta_final:
                stats["total_respondidas_correctas"] += 1
                estado_final = "Respondida_Correcta"
            else:
                stats["total_respondidas_incorrectas"] += 1
                estado_final = "Respondida_Incorrecta"
        elif resumen.estado == "Descubierta":
            stats["total_descubiertas"] += 1
            estado_final = "Descubierta"

        db.add(ResultadosPregunta(
            id_participacion=id_participacion,
            id_pregunta=resumen.id_pregunta,
            estado=estado_final,
            id_alternativa_final=resumen.id_alternativa_final,
            cantidad_intentos=intentos_por_pregunta.get(resumen.id_pregunta, 0),
            tiempo_total_vista_segundos=tiempos_vista.get(resumen.id_pregunta),
        ))
    return stats

def _actualizar_participacion(participacion, payload: FinalizarJuegoRequest, stats: dict, total_preguntas: int):
    puntaje = (stats["total_respondidas_correctas"] / total_preguntas * 100) if total_preguntas > 0 else 0
    
    participacion.fecha_fin = datetime.utcnow()
    participacion.tiempo_demorado_total_segundos = payload.tiempo_demorado_total_segundos
    participacion.puntaje_final = round(puntaje, 2)
    participacion.total_preguntas_actividad = total_preguntas
    participacion.total_descubiertas = stats["total_descubiertas"]
    participacion.total_respondidas_correctas = stats["total_respondidas_correctas"]
    participacion.total_respondidas_incorrectas = stats["total_respondidas_incorrectas"]

def finalizar_partida(db: Session, id_participacion_url: int, payload: FinalizarJuegoRequest):
    if id_participacion_url != payload.id_participacion:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "El ID de participación en la URL y el payload no coinciden.")

    participacion = evaluacion_repository.get_participacion_con_sesion_actividad(db, payload.id_participacion)
    
    if not participacion:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No se encontró la participación con ID {payload.id_participacion}.")
    if participacion.fecha_fin:
        raise HTTPException(status.HTTP_409_CONFLICT, "Esta participación ya ha sido finalizada anteriormente.")
    if not participacion.sesion or not participacion.sesion.actividad:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "La participación no está asociada a una sesión o actividad válida.")

    # Regla de cierre de sesión: no se aceptan envíos si la sesión ya cumplió su fecha_fin
    # más un margen de tolerancia por latencia de red (120 segundos).
    from app.modules.analytics.service import es_sesion_cerrada, MARGEN_LATENCIA_SEGUNDOS
    if es_sesion_cerrada(participacion.sesion, margen_segundos=MARGEN_LATENCIA_SEGUNDOS):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "La sesión de evaluación ya ha concluido y no acepta más entregas.",
        )

    
    ids_resumen = [r.id_pregunta for r in payload.resumen_preguntas]
    if len(ids_resumen) != len(set(ids_resumen)):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "resumen_preguntas contiene preguntas duplicadas.")
    ids_actividad = {ap.id_pregunta for ap in participacion.sesion.actividad.preguntas_asociadas}
    ids_invalidas = (set(ids_resumen) | {e.id_pregunta for e in payload.telemetria_eventos}) - ids_actividad
    if ids_actividad and ids_invalidas:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"Preguntas que no pertenecen a la actividad: {sorted(ids_invalidas)}.",
        )

    try:
        validas = evaluacion_repository.get_alternativas_validas_por_pregunta(db, participacion.sesion.actividad.id_actividad)
        pares = [(e.id_pregunta, e.id_alternativa_seleccionada) for e in payload.telemetria_eventos if e.id_alternativa_seleccionada is not None]
        pares += [(r.id_pregunta, r.id_alternativa_final) for r in payload.resumen_preguntas if r.id_alternativa_final is not None]
        invalidas = sorted({(p, a) for p, a in pares if a not in validas.get(p, set())})
    except Exception as e:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, f"No se pudieron validar las alternativas: {e}")
    if invalidas:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"Alternativas que no pertenecen a su pregunta (pregunta, alternativa): {invalidas}.",
        )

    try:
        alternativas_correctas = evaluacion_repository.get_alternativas_correctas_por_pregunta(db, participacion.sesion.actividad.id_actividad)
        
        intentos_por_pregunta = _procesar_telemetria(db, payload.id_participacion, payload.telemetria_eventos, alternativas_correctas)
        
        stats = _calcular_y_guardar_resultados(db, payload.id_participacion, payload.resumen_preguntas, alternativas_correctas, intentos_por_pregunta, _tiempo_por_pregunta(payload.telemetria_eventos))
        
        total_preguntas = len(participacion.sesion.actividad.preguntas_asociadas)
        
        _actualizar_participacion(participacion, payload, stats, total_preguntas)

        db.commit()
    except Exception as e:
        db.rollback()
        # En un entorno de producción real, esto debería ser loggeado con más detalle
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, f"Ocurrió un error inesperado al finalizar la partida: {e}")

def obtener_preguntas_de_actividad(db: Session, id_actividad: int) -> ActividadPreguntasOut:
    actividad = evaluacion_repository.get_actividad(db, id_actividad)
    if not actividad:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No existe la actividad con id {id_actividad}.")
    return mappers.actividad_to_juego_out(actividad)
