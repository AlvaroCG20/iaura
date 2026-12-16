# app/modules/evaluacion/repository.py
from datetime import datetime
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session, selectinload

from app.modules.evaluacion.models import (
    Actividad, ActividadPregunta, Alternativa, Participacion, Pregunta, PreguntaAlternativa, Sesion
)
from app.modules.evaluacion.schemas_admin import AlternativaCreate

_PREGUNTA_CON_ALTERNATIVAS = selectinload(Pregunta.alternativas_asociadas).selectinload(PreguntaAlternativa.alternativa)

def create_pregunta_con_alternativas(db: Session, enunciado: str, tipo: str, dificultad: str | None, creada_por: int | None, alternativas: list[AlternativaCreate]) -> Pregunta:
    pregunta = Pregunta(enunciado=enunciado, tipo=tipo, dificultad=dificultad, creada_por=creada_por)
    db.add(pregunta)
    db.flush()
    for indice, alt in enumerate(alternativas, start=1):
        alternativa = Alternativa(texto=alt.texto)
        db.add(alternativa)
        db.flush()
        db.add(PreguntaAlternativa(id_pregunta=pregunta.id_pregunta, id_alternativa=alternativa.id_alternativa, es_correcta=alt.es_correcta, orden=alt.orden if alt.orden is not None else indice))
    db.commit()
    db.refresh(pregunta)
    return get_pregunta(db, pregunta.id_pregunta)

def get_pregunta(db: Session, id_pregunta: int) -> Pregunta | None:
    return db.execute(select(Pregunta).options(_PREGUNTA_CON_ALTERNATIVAS).where(Pregunta.id_pregunta == id_pregunta)).scalar_one_or_none()

def list_preguntas(db: Session, activa: bool | None = None, dificultad: str | None = None) -> list[Pregunta]:
    statement = select(Pregunta).options(_PREGUNTA_CON_ALTERNATIVAS)
    if activa is not None: statement = statement.where(Pregunta.activa == activa)
    if dificultad is not None: statement = statement.where(Pregunta.dificultad == dificultad)
    return list(db.execute(statement.order_by(Pregunta.id_pregunta)).scalars().unique().all())

_ACTIVIDAD_CON_PREGUNTAS = selectinload(Actividad.preguntas_asociadas).options(selectinload(ActividadPregunta.pregunta).options(_PREGUNTA_CON_ALTERNATIVAS))

def create_actividad(db: Session, nombre: str, descripcion: str | None, tiempo_limite: int | None, max_intentos: int | None, creada_por: int | None) -> Actividad:
    actividad = Actividad(nombre=nombre, descripcion=descripcion, tiempo_limite=tiempo_limite, max_intentos=max_intentos, creada_por=creada_por)
    db.add(actividad)
    db.commit()
    db.refresh(actividad)
    return actividad

def list_actividades(db: Session) -> list[Actividad]:
    return list(db.execute(select(Actividad).order_by(Actividad.id_actividad)).scalars().all())

def get_actividad(db: Session, id_actividad: int) -> Actividad | None:
    return db.execute(select(Actividad).options(_ACTIVIDAD_CON_PREGUNTAS).where(Actividad.id_actividad == id_actividad)).scalar_one_or_none()

def get_actividad_simple(db: Session, id_actividad: int) -> Actividad | None:
    return db.execute(select(Actividad).where(Actividad.id_actividad == id_actividad)).scalar_one_or_none()

def ids_preguntas_existentes(db: Session, ids_pregunta: list[int]) -> set[int]:
    return set(db.execute(select(Pregunta.id_pregunta).where(Pregunta.id_pregunta.in_(ids_pregunta))).scalars().all())

def ids_preguntas_ya_asociadas(db: Session, id_actividad: int) -> set[int]:
    return set(db.execute(select(ActividadPregunta.id_pregunta).where(ActividadPregunta.id_actividad == id_actividad)).scalars().all())

def asociar_preguntas_a_actividad(db: Session, id_actividad: int, asociaciones: list[tuple[int, int]]):
    for id_pregunta, orden in asociaciones:
        db.add(ActividadPregunta(id_actividad=id_actividad, id_pregunta=id_pregunta, orden=orden))
    db.commit()

def codigo_sesion_existe(db: Session, codigo_sesion: str) -> bool:
    return db.execute(select(Sesion.id_sesion).where(Sesion.codigo_sesion == codigo_sesion)).scalar_one_or_none() is not None

def create_sesion(db: Session, codigo_sesion: str, id_actividad: int, id_curso_anio: int, id_docente: int | None, fecha_inicio, fecha_fin, grupo_exp: str | None) -> Sesion:
    sesion = Sesion(codigo_sesion=codigo_sesion, id_actividad=id_actividad, id_curso_anio=id_curso_anio, id_docente=id_docente, fecha_inicio=fecha_inicio, fecha_fin=fecha_fin, grupo_exp=grupo_exp)
    db.add(sesion)
    db.commit()
    db.refresh(sesion)
    return sesion

def get_sesion(db: Session, id_sesion: int) -> Sesion | None:
    return db.execute(select(Sesion).where(Sesion.id_sesion == id_sesion)).scalar_one_or_none()

def get_sesion_by_codigo(db: Session, codigo_sesion: str) -> Sesion | None:
    """Busca la sala sin distinguir mayúsculas de minúsculas ni espacios alrededor (el juego puede enviar «katr7x »)."""
    codigo = (codigo_sesion or "").strip().upper()
    return db.execute(select(Sesion).options(selectinload(Sesion.actividad)).where(func.upper(Sesion.codigo_sesion) == codigo)).scalar_one_or_none()

def crear_participacion(db: Session, id_sesion: int, id_usuario: int) -> Participacion:
    participacion = Participacion(id_sesion=id_sesion, id_usuario=id_usuario, fecha_inicio=datetime.utcnow())
    db.add(participacion)
    db.commit()
    db.refresh(participacion)
    return participacion

def list_participaciones_de_sesion(db: Session, id_sesion: int) -> list[Participacion]:
    return list(db.execute(select(Participacion).options(selectinload(Participacion.usuario)).where(Participacion.id_sesion == id_sesion).order_by(Participacion.id_participacion)).scalars().all())

def get_participacion(db: Session, id_sesion: int, id_usuario: int) -> Participacion | None:
    return db.execute(select(Participacion).where(Participacion.id_sesion == id_sesion, Participacion.id_usuario == id_usuario)).scalar_one_or_none()

def get_participacion_con_sesion_actividad(db: Session, id_participacion: int) -> Participacion | None:
    return db.execute(select(Participacion).options(selectinload(Participacion.sesion).selectinload(Sesion.actividad).selectinload(Actividad.preguntas_asociadas)).where(Participacion.id_participacion == id_participacion)).scalar_one_or_none()

def get_alternativas_correctas_por_pregunta(db: Session, id_actividad: int) -> dict[int, int]:
    result = db.execute(select(PreguntaAlternativa.id_pregunta, PreguntaAlternativa.id_alternativa).join(ActividadPregunta, ActividadPregunta.id_pregunta == PreguntaAlternativa.id_pregunta).where(ActividadPregunta.id_actividad == id_actividad).where(PreguntaAlternativa.es_correcta == True)).all()
    return {id_pregunta: id_alternativa for id_pregunta, id_alternativa in result}


def get_alternativas_validas_por_pregunta(db: Session, id_actividad: int) -> dict[int, set[int]]:
    result = db.execute(select(PreguntaAlternativa.id_pregunta, PreguntaAlternativa.id_alternativa).join(ActividadPregunta, ActividadPregunta.id_pregunta == PreguntaAlternativa.id_pregunta).where(ActividadPregunta.id_actividad == id_actividad)).all()
    validas: dict[int, set[int]] = {}
    for id_pregunta, id_alternativa in result:
        validas.setdefault(id_pregunta, set()).add(id_alternativa)
    return validas


def eliminar_participaciones_estudiante_actividad(db: Session, id_usuario: int, id_actividad: int) -> tuple[int, list[int]]:
    """
    Elimina todas las participaciones (y en cascada sus intentos, resultados
    y resumen individual en analitica) de un estudiante para una actividad específica.
    Retorna una tupla: (total_participaciones_eliminadas, lista_ids_sesiones_afectadas).
    """
    stmt = (
        select(Participacion)
        .join(Sesion, Participacion.id_sesion == Sesion.id_sesion)
        .where(
            Participacion.id_usuario == id_usuario,
            Sesion.id_actividad == id_actividad,
        )
    )
    participaciones = db.execute(stmt).scalars().all()
    if not participaciones:
        return 0, []

    total_eliminadas = len(participaciones)
    sesiones_afectadas = sorted(list({p.id_sesion for p in participaciones}))

    for p in participaciones:
        db.delete(p)
    db.commit()
    return total_eliminadas, sesiones_afectadas


