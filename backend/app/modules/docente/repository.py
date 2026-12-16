# app/modules/docente/repository.py
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.modules.academico.models import DocenteCurso, CursoAnio, Curso, Matricula
from app.modules.auth.models import Usuario


def get_cursos_docente(db: Session, id_usuario: int) -> list:
    """
    Retorna los cursos asignados al docente con el total de alumnos matriculados activos
    (filtrando exclusivamente por rol 'Alumno' para evitar contar docentes).
    """
    from app.modules.auth.models import Usuario, Rol
    from app.modules.auth.repository import ROL_ALUMNO

    alumnos_subq = (
        select(
            Matricula.id_curso_anio,
            func.count(Matricula.id_matricula).label("total_alumnos"),
        )
        .join(Usuario, Matricula.id_usuario == Usuario.id_usuario)
        .join(Rol, Usuario.id_rol == Rol.id_rol)
        .where(Matricula.activa.is_(True), Rol.nombre == ROL_ALUMNO)
        .group_by(Matricula.id_curso_anio)
        .subquery()
    )

    statement = (
        select(
            CursoAnio.id_curso_anio,
            Curso.curso.label("nombre_curso"),
            CursoAnio.anio,
            DocenteCurso.asignatura,
            func.coalesce(alumnos_subq.c.total_alumnos, 0).label("total_alumnos"),
        )
        .join(CursoAnio, DocenteCurso.id_curso_anio == CursoAnio.id_curso_anio)
        .join(Curso, CursoAnio.id_curso == Curso.id_curso)
        .outerjoin(alumnos_subq, alumnos_subq.c.id_curso_anio == CursoAnio.id_curso_anio)
        .where(DocenteCurso.id_usuario == id_usuario)
        .order_by(CursoAnio.anio.desc(), Curso.curso)
    )
    return db.execute(statement).mappings().all()


def get_alumnos_curso(db: Session, id_curso_anio: int) -> list:
    """
    Retorna los alumnos con matrícula activa en el curso-año indicado
    (excluyendo a usuarios que no tengan rol de Alumno).
    """
    from app.modules.auth.models import Rol
    from app.modules.auth.repository import ROL_ALUMNO

    statement = (
        select(
            Usuario.id_usuario,
            Usuario.nombre_usuario,
            Usuario.numero_estudiante,
        )
        .join(Matricula, Matricula.id_usuario == Usuario.id_usuario)
        .join(Rol, Usuario.id_rol == Rol.id_rol)
        .where(
            Matricula.id_curso_anio == id_curso_anio,
            Matricula.activa.is_(True),
            Rol.nombre == ROL_ALUMNO,
        )
        .order_by(Usuario.nombre_usuario)
    )
    return db.execute(statement).mappings().all()

