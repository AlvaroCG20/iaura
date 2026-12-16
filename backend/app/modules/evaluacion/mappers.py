# app/modules/evaluacion/mappers.py
# Funciones de mapeo entre modelos SQLAlchemy y esquemas Pydantic de salida.
# Se centralizan aquí porque los nombres de los atributos ORM (tablas
# puente con datos extra) no calzan 1:1 con los esquemas de salida.
from app.modules.evaluacion.models import Actividad, ActividadPregunta, Pregunta
from app.modules.evaluacion.schemas_admin import (
    ActividadDetalleOut,
    ActividadOut,
    ActividadPreguntaOut,
    AlternativaOut,
    PreguntaOut,
)
from app.modules.evaluacion.schemas_game import (
    ActividadPreguntasOut,
    AlternativaJuegoOut,
    PreguntaJuegoOut,
)
from app.modules.evaluacion.question_image import get_or_create_question_image_url
from app.modules.evaluacion.question_text import latex_to_plain_text


def pregunta_to_admin_out(pregunta: Pregunta) -> PreguntaOut:
    alternativas = [
        AlternativaOut(
            id_alternativa=pa.alternativa.id_alternativa,
            texto=pa.alternativa.texto,
            es_correcta=pa.es_correcta,
            orden=pa.orden,
        )
        for pa in pregunta.alternativas_asociadas
    ]
    return PreguntaOut(
        id_pregunta=pregunta.id_pregunta,
        enunciado=pregunta.enunciado,
        tipo=pregunta.tipo,
        dificultad=pregunta.dificultad,
        activa=pregunta.activa,
        alternativas=alternativas,
    )


def actividad_to_out(actividad: Actividad) -> ActividadOut:
    return ActividadOut.model_validate(actividad)


def actividad_to_detalle_out(actividad: Actividad) -> ActividadDetalleOut:
    preguntas = [
        ActividadPreguntaOut(orden=ap.orden, pregunta=pregunta_to_admin_out(ap.pregunta))
        for ap in sorted(actividad.preguntas_asociadas, key=lambda ap: ap.orden)
    ]
    return ActividadDetalleOut(
        id_actividad=actividad.id_actividad,
        nombre=actividad.nombre,
        descripcion=actividad.descripcion,
        tiempo_limite=actividad.tiempo_limite,
        max_intentos=actividad.max_intentos,
        preguntas=preguntas,
    )


def _pregunta_juego_out(ap: ActividadPregunta) -> PreguntaJuegoOut:
    pregunta = ap.pregunta
    alternativas_out = [
        AlternativaJuegoOut(
            id_alternativa=pa.alternativa.id_alternativa,
            texto=latex_to_plain_text(pa.alternativa.texto),
            orden=pa.orden,
        )
        for pa in sorted(pregunta.alternativas_asociadas, key=lambda pa: (pa.orden is None, pa.orden))
    ]
    enunciado_plano = latex_to_plain_text(pregunta.enunciado)
    alternativas_latex = [pa.alternativa.texto for pa in sorted(pregunta.alternativas_asociadas, key=lambda pa: (pa.orden is None, pa.orden))]

    return PreguntaJuegoOut(
        id_pregunta=pregunta.id_pregunta,
        enunciado=enunciado_plano,
        imagen_url=get_or_create_question_image_url(
            pregunta.id_pregunta,
            pregunta.enunciado,           # la imagen se dibuja desde el LaTeX original, no desde el texto plano
            alternativas_latex,
        ),
        tipo=pregunta.tipo,
        dificultad=pregunta.dificultad,
        orden=ap.orden,
        alternativas=alternativas_out,
    )


def actividad_to_juego_out(actividad: Actividad) -> ActividadPreguntasOut:
    preguntas = [
        _pregunta_juego_out(ap) for ap in sorted(actividad.preguntas_asociadas, key=lambda ap: ap.orden)
    ]
    return ActividadPreguntasOut(
        id_actividad=actividad.id_actividad,
        nombre=actividad.nombre,
        tiempo_limite=actividad.tiempo_limite,
        max_intentos=actividad.max_intentos,
        preguntas=preguntas,
    )
