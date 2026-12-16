# app/modules/academico/repository.py
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.modules.academico.models import CursoAnio, Matricula


def get_curso_anio(db: Session, id_curso_anio: int) -> CursoAnio | None:
    """Busca un curso-año por id, incluyendo el curso asociado."""
    statement = (
        select(CursoAnio)
        .options(joinedload(CursoAnio.curso))
        .where(CursoAnio.id_curso_anio == id_curso_anio)
    )
    return db.execute(statement).scalar_one_or_none()


def esta_matriculado_activo(db: Session, id_usuario: int, id_curso_anio: int) -> bool:
    """
    Indica si el usuario tiene una matrícula activa en ese curso-año
    específico. Es la fuente de verdad, en vivo, para determinar si un
    estudiante "pertenece" a la actividad de una sesión: un curso (ej.
    "4° básico") se repite cada año, pero cada año es una instancia
    (curso_anio) distinta con distintos estudiantes matriculados.
    """
    statement = select(Matricula.id_matricula).where(
        Matricula.id_usuario == id_usuario,
        Matricula.id_curso_anio == id_curso_anio,
        Matricula.activa.is_(True),
    )
    return db.execute(statement).scalar_one_or_none() is not None
