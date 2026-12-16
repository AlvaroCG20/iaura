# app/modules/evaluacion/service_preparacion.py
# Lógica de negocio para la preparación de una actividad (uso docente):
# crear preguntas, actividades, asociar preguntas a actividades y crear
# sesiones (salas de juego).
#
# Nota: no existe un paso de "asignar estudiantes" previo. La pertenencia
# de un estudiante a la actividad se valida en vivo, en el login del
# juego, contra su matrícula en el curso-año de la sesión (ver
# service_juego.py). Este módulo solo permite consultar quiénes ya
# ingresaron (participaciones creadas por el propio login).
import random
import string

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.modules.academico import repository as academico_repository
from app.modules.auth import repository as auth_repository
from app.modules.auth.repository import ROL_DOCENTE
from app.modules.evaluacion import repository as evaluacion_repository
from app.modules.evaluacion.models import Pregunta, Actividad, Sesion
from app.modules.evaluacion.schemas_admin import (
    ActividadAsociarPreguntasRequest,
    ActividadCreate,
    ParticipanteSesionOut,
    PreguntaCreate,
    SesionCreate,
)

_ALFABETO_CODIGO = "".join(c for c in string.ascii_uppercase + string.digits if c not in "0O1I")
_LARGO_CODIGO = 6
_INTENTOS_MAX_CODIGO = 10


def _validar_docente(db: Session, id_docente: int) -> None:
    usuario = auth_repository.get_by_id(db, id_docente)
    if not usuario:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No existe el usuario docente con id {id_docente}.")
    if not usuario.rol or usuario.rol.nombre != ROL_DOCENTE:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"El usuario {id_docente} no tiene rol Docente.")


# ---------------------------------------------------------------------------
# Preguntas
# ---------------------------------------------------------------------------
def crear_pregunta(db: Session, datos: PreguntaCreate) -> Pregunta:
    if datos.creada_por is not None:
        _validar_docente(db, datos.creada_por)

    return evaluacion_repository.create_pregunta_con_alternativas(
        db,
        enunciado=datos.enunciado,
        tipo=datos.tipo,
        dificultad=datos.dificultad,
        creada_por=datos.creada_por,
        alternativas=datos.alternativas,
    )


def obtener_pregunta(db: Session, id_pregunta: int) -> Pregunta:
    pregunta = evaluacion_repository.get_pregunta(db, id_pregunta)
    if not pregunta:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No existe la pregunta con id {id_pregunta}.")
    return pregunta


def listar_preguntas_de_actividad(db: Session, id_actividad: int) -> list[Pregunta]:
    actividad = evaluacion_repository.get_actividad(db, id_actividad)
    if not actividad:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No existe la actividad con id {id_actividad}.")

    return [ap.pregunta for ap in sorted(actividad.preguntas_asociadas, key=lambda ap: ap.orden)]


# ---------------------------------------------------------------------------
# Actividades
# ---------------------------------------------------------------------------
def crear_actividad(db: Session, datos: ActividadCreate) -> Actividad:
    if datos.creada_por is not None:
        _validar_docente(db, datos.creada_por)

    return evaluacion_repository.create_actividad(
        db,
        nombre=datos.nombre,
        descripcion=datos.descripcion,
        tiempo_limite=datos.tiempo_limite,
        max_intentos=datos.max_intentos,
        creada_por=datos.creada_por,
    )


def listar_actividades(db: Session) -> list[Actividad]:
    return evaluacion_repository.list_actividades(db)


def obtener_actividad(db: Session, id_actividad: int) -> Actividad:
    actividad = evaluacion_repository.get_actividad(db, id_actividad)
    if not actividad:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No existe la actividad con id {id_actividad}.")
    return actividad


def asociar_preguntas_a_actividad(
    db: Session, id_actividad: int, datos: ActividadAsociarPreguntasRequest
) -> Actividad:
    actividad = evaluacion_repository.get_actividad_simple(db, id_actividad)
    if not actividad:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No existe la actividad con id {id_actividad}.")

    ids_solicitados = [item.id_pregunta for item in datos.preguntas]
    if len(ids_solicitados) != len(set(ids_solicitados)):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No se puede asociar la misma pregunta dos veces en la misma solicitud.")

    ordenes_solicitados = [item.orden for item in datos.preguntas]
    if len(ordenes_solicitados) != len(set(ordenes_solicitados)):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Los valores de 'orden' no pueden repetirse en la misma solicitud.")

    ids_existentes = evaluacion_repository.ids_preguntas_existentes(db, ids_solicitados)
    ids_inexistentes = set(ids_solicitados) - ids_existentes
    if ids_inexistentes:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            f"Las siguientes preguntas no existen: {sorted(ids_inexistentes)}.",
        )

    ids_ya_asociadas = evaluacion_repository.ids_preguntas_ya_asociadas(db, id_actividad)
    ids_duplicados = set(ids_solicitados) & ids_ya_asociadas
    if ids_duplicados:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Las siguientes preguntas ya están asociadas a la actividad: {sorted(ids_duplicados)}.",
        )

    asociaciones = [(item.id_pregunta, item.orden) for item in datos.preguntas]
    evaluacion_repository.asociar_preguntas_a_actividad(db, id_actividad, asociaciones)

    return evaluacion_repository.get_actividad(db, id_actividad)


# ---------------------------------------------------------------------------
# Sesiones (salas de juego)
# ---------------------------------------------------------------------------
def _generar_codigo_sesion(db: Session) -> str:
    for _ in range(_INTENTOS_MAX_CODIGO):
        codigo = "".join(random.choices(_ALFABETO_CODIGO, k=_LARGO_CODIGO))
        if not evaluacion_repository.codigo_sesion_existe(db, codigo):
            return codigo
    raise HTTPException(
        status.HTTP_500_INTERNAL_SERVER_ERROR,
        "No fue posible generar un código de sesión único. Intente nuevamente.",
    )


def crear_sesion(db: Session, datos: SesionCreate) -> Sesion:
    actividad = evaluacion_repository.get_actividad(db, datos.id_actividad)
    if not actividad:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No existe la actividad con id {datos.id_actividad}.")
    if not actividad.preguntas_asociadas:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "La actividad no tiene preguntas asociadas; agréguelas antes de crear una sesión.",
        )

    curso_anio = academico_repository.get_curso_anio(db, datos.id_curso_anio)
    if not curso_anio:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No existe el curso-año con id {datos.id_curso_anio}.")

    if datos.id_docente is not None:
        _validar_docente(db, datos.id_docente)

    codigo_sesion = _generar_codigo_sesion(db)

    return evaluacion_repository.create_sesion(
        db,
        codigo_sesion=codigo_sesion,
        id_actividad=datos.id_actividad,
        id_curso_anio=datos.id_curso_anio,
        id_docente=datos.id_docente,
        fecha_inicio=datos.fecha_inicio,
        fecha_fin=datos.fecha_fin,
        grupo_exp=datos.grupo_exp,
    )


def obtener_sesion(db: Session, id_sesion: int) -> Sesion:
    sesion = evaluacion_repository.get_sesion(db, id_sesion)
    if not sesion:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No existe la sesión con id {id_sesion}.")
    return sesion


def listar_estudiantes_de_sesion(db: Session, id_sesion: int) -> list[ParticipanteSesionOut]:
    """Lista los estudiantes que ya iniciaron sesión en el juego para esta sala."""
    obtener_sesion(db, id_sesion)  # valida existencia
    participaciones = evaluacion_repository.list_participaciones_de_sesion(db, id_sesion)
    return [
        ParticipanteSesionOut(
            id_participacion=p.id_participacion,
            id_usuario=p.usuario.id_usuario,
            numero_estudiante=p.usuario.numero_estudiante,
            nombre_usuario=p.usuario.nombre_usuario,
            fecha_inicio=p.fecha_inicio,
        )
        for p in participaciones
    ]
