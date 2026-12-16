"""Cursos, docentes asignados y listados de estudiantes (panel de administración y scripts)."""
from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.academico.models import Curso, CursoAnio, DocenteCurso, Institucion, Matricula
from app.modules.admin.servicio_usuarios import obtener
from app.modules.auth.models import Rol, Usuario


def crear_curso(db: Session, nombre: str, anio: int, institucion: str | None = None, ciudad: str | None = None,
                id_docente: int | None = None) -> CursoAnio:
    """Crea (o reutiliza) el curso y su año. No confirma la transacción."""
    if not nombre.strip():
        raise HTTPException(422, "Falta el nombre del curso.")
    inst = None
    if institucion and institucion.strip():
        inst = db.execute(select(Institucion).where(Institucion.nombre == institucion.strip())).scalar_one_or_none()
        if not inst:
            inst = Institucion(nombre=institucion.strip(), ciudad=(ciudad or "Sin indicar").strip())
            db.add(inst)
            db.flush()
    curso = db.execute(select(Curso).where(Curso.curso == nombre.strip())).scalars().first()
    if not curso:
        curso = Curso(curso=nombre.strip(), id_institucion=inst.id_institucion if inst else None)
        db.add(curso)
        db.flush()
    ca = db.execute(select(CursoAnio).where(CursoAnio.id_curso == curso.id_curso, CursoAnio.anio == anio)).scalar_one_or_none()
    if not ca:
        ca = CursoAnio(id_curso=curso.id_curso, anio=anio)
        db.add(ca)
        db.flush()
    if id_docente:
        asignar_docente(db, ca.id_curso_anio, obtener(db, id_docente))
    return ca


def obtener_curso(db: Session, id_curso_anio: int) -> CursoAnio:
    ca = db.get(CursoAnio, id_curso_anio)
    if not ca:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No existe ese curso.")
    return ca


def asignar_docente(db: Session, id_curso_anio: int, docente: Usuario, asignatura: str = "Matemática") -> bool:
    if not docente.rol or docente.rol.nombre != "Docente":
        raise HTTPException(422, "Solo se puede asignar a un docente.")
    if db.get(DocenteCurso, (id_curso_anio, docente.id_usuario)):
        return False
    db.add(DocenteCurso(id_curso_anio=id_curso_anio, id_usuario=docente.id_usuario, asignatura=asignatura))
    return True


def quitar_docente(db: Session, id_curso_anio: int, docente: Usuario) -> bool:
    fila = db.get(DocenteCurso, (id_curso_anio, docente.id_usuario))
    if not fila:
        return False
    db.delete(fila)
    return True


def _docentes(db: Session, id_curso_anio: int) -> list[dict]:
    filas = db.execute(select(Usuario.id_usuario, Usuario.nombre_usuario).join(DocenteCurso, DocenteCurso.id_usuario == Usuario.id_usuario)
                       .where(DocenteCurso.id_curso_anio == id_curso_anio).order_by(Usuario.nombre_usuario)).all()
    return [{"id_usuario": i, "nombre_usuario": n} for i, n in filas]


def listar_cursos(db: Session) -> list[dict]:
    filas = db.execute(select(CursoAnio, Curso.curso, Institucion.nombre)
                       .join(Curso, Curso.id_curso == CursoAnio.id_curso)
                       .join(Institucion, Institucion.id_institucion == Curso.id_institucion, isouter=True)
                       .order_by(CursoAnio.anio.desc(), Curso.curso)).all()
    conteo = dict(db.execute(select(Matricula.id_curso_anio, func.count()).join(Usuario, Usuario.id_usuario == Matricula.id_usuario)
                             .join(Rol, Rol.id_rol == Usuario.id_rol)
                             .where(Matricula.activa.is_(True), Rol.nombre == "Alumno").group_by(Matricula.id_curso_anio)).all())
    return [{"id_curso_anio": ca.id_curso_anio, "nombre": nombre, "anio": ca.anio, "institucion": inst,
             "n_estudiantes": conteo.get(ca.id_curso_anio, 0), "docentes": _docentes(db, ca.id_curso_anio)}
            for ca, nombre, inst in filas]


def detalle_curso(db: Session, id_curso_anio: int) -> dict:
    ca = obtener_curso(db, id_curso_anio)
    base = next(c for c in listar_cursos(db) if c["id_curso_anio"] == ca.id_curso_anio)
    estudiantes = db.execute(select(Usuario.id_usuario, Usuario.numero_estudiante, Usuario.nombre_usuario, Usuario.activo)
                             .join(Matricula, Matricula.id_usuario == Usuario.id_usuario)
                             .join(Rol, Rol.id_rol == Usuario.id_rol)
                             .where(Matricula.id_curso_anio == id_curso_anio, Matricula.activa.is_(True), Rol.nombre == "Alumno")
                             .order_by(Usuario.nombre_usuario)).all()
    base["estudiantes"] = [{"id_usuario": i, "numero_estudiante": n, "nombre_usuario": nom, "activo": bool(a)}
                           for i, n, nom, a in estudiantes]
    return base
