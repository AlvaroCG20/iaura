"""Pruebas en papel: la docente sube las respuestas de su propio curso con el mismo CSV del panel de administración.

La sala (grupo «Papel») la crea quien administra IAura; aquí la docente solo descarga la plantilla, sube lo anotado,
revisa y confirma. Al confirmar, los resultados se calculan solos (no hace falta «Cerrar ahora»), y volver a subir un
archivo recalcula. Solo ve y toca salas de cursos donde ella es docente.
"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.academico.models import Curso, CursoAnio, DocenteCurso
from app.modules.admin import auditoria
from app.modules.admin import servicio_respuestas_papel as papel
from app.modules.analytics import repository as an_repo
from app.modules.analytics import service as an_service
from app.modules.auth.models import Usuario
from app.modules.docente.acceso import exigir_visible, visible_para
from app.modules.docente.router import _require_docente, _validar_pertenencia_curso
from app.modules.evaluacion.models import Actividad, ActividadPregunta, Participacion, Sesion
from app.shared.dependencies import get_db

router = APIRouter(tags=["Docente · pruebas en papel"])


class ImportarPapelIn(BaseModel):
    texto: str
    aplicar: bool = False


def _sala_del_docente(db: Session, docente, id_sesion: int) -> Sesion:
    """404 si no existe, 403 si no es de un curso suyo, 409 si la sala no es de papel."""
    s = db.get(Sesion, id_sesion)
    if not s:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No encontramos esa prueba.")
    _validar_pertenencia_curso(db, docente.id_usuario, s.id_curso_anio)
    exigir_visible(db, docente.id_usuario, s)
    if not papel.es_papel(s):
        raise HTTPException(status.HTTP_409_CONFLICT, "Esta actividad no es una prueba en papel.")
    return s


def _recuento(db: Session, s: Sesion) -> dict:
    matriculados = len(papel._alumnos_del_curso(db, s.id_curso_anio))
    con_respuestas = db.execute(select(func.count()).select_from(Participacion)
                                .where(Participacion.id_sesion == s.id_sesion, Participacion.fecha_fin.is_not(None))).scalar() or 0
    return {"matriculados": matriculados, "con_respuestas": int(con_respuestas),
            "resultados_listos": an_repo.get_snapshot_por_sesion(db, s.id_sesion) is not None}


@router.get("/papel/salas")
def mis_pruebas_en_papel(db: Session = Depends(get_db), docente=Depends(_require_docente)):
    """Pruebas en papel de los cursos de la docente, de la más reciente a la más antigua."""
    cursos = select(DocenteCurso.id_curso_anio).where(DocenteCurso.id_usuario == docente.id_usuario)
    filas = db.execute(
        select(Sesion, Actividad.nombre, Curso.curso)
        .join(Actividad, Actividad.id_actividad == Sesion.id_actividad)
        .join(CursoAnio, CursoAnio.id_curso_anio == Sesion.id_curso_anio)
        .join(Curso, Curso.id_curso == CursoAnio.id_curso)
        .where(Sesion.id_curso_anio.in_(cursos), visible_para(docente.id_usuario), func.upper(func.coalesce(Sesion.grupo_exp, "")) == papel.GRUPO_PAPEL)
        .order_by(Sesion.fecha_inicio.desc())
    ).all()
    return [{"id_sesion": s.id_sesion, "codigo": s.codigo_sesion, "actividad": nombre, "curso": curso,
             "fecha": s.fecha_inicio, **_recuento(db, s)} for s, nombre, curso in filas]


@router.get("/papel/salas/{id_sesion}")
def detalle_prueba_en_papel(id_sesion: int, db: Session = Depends(get_db), docente=Depends(_require_docente)):
    """Datos de la prueba y, por estudiante del curso, si ya tiene respuestas subidas."""
    s = _sala_del_docente(db, docente, id_sesion)
    actividad = db.get(Actividad, s.id_actividad)
    curso = db.execute(select(Curso.curso).join(CursoAnio, CursoAnio.id_curso == Curso.id_curso)
                       .where(CursoAnio.id_curso_anio == s.id_curso_anio)).scalar()
    n_preguntas = db.execute(select(func.count()).select_from(ActividadPregunta)
                             .where(ActividadPregunta.id_actividad == s.id_actividad)).scalar() or 0
    subidas = {p.id_usuario: p for p in db.execute(select(Participacion).where(
        Participacion.id_sesion == id_sesion, Participacion.fecha_fin.is_not(None))).scalars()}
    estudiantes = [{"numero_estudiante": u.numero_estudiante, "nombre": u.nombre_usuario, "subio": u.id_usuario in subidas,
                    "correctas": subidas[u.id_usuario].total_respondidas_correctas if u.id_usuario in subidas else None,
                    "total": int(n_preguntas)} for u in papel._alumnos_del_curso(db, s.id_curso_anio)]
    return {"id_sesion": s.id_sesion, "codigo": s.codigo_sesion, "actividad": actividad.nombre if actividad else "",
            "curso": curso, "n_preguntas": int(n_preguntas), "estudiantes": estudiantes, **_recuento(db, s)}


@router.get("/papel/salas/{id_sesion}/plantilla")
def plantilla(id_sesion: int, db: Session = Depends(get_db), docente=Depends(_require_docente)):
    _sala_del_docente(db, docente, id_sesion)
    return Response(papel.plantilla_csv(db, id_sesion), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="respuestas-papel-{id_sesion}.csv"'})


@router.post("/papel/salas/{id_sesion}/importar")
def importar(id_sesion: int, datos: ImportarPapelIn, db: Session = Depends(get_db), docente=Depends(_require_docente)):
    """Revisa (aplicar=false, no escribe nada) o sube las respuestas. Al subir, los resultados quedan calculados."""
    s = _sala_del_docente(db, docente, id_sesion)
    r = papel.importar(db, id_sesion, datos.texto, datos.aplicar)
    if not datos.aplicar:
        db.rollback()
        return r
    if r["resumen"]["nuevos"] or r["resumen"]["reemplazos"]:
        auditoria.registrar(db, docente, "respuestas_papel_importadas", f"sala {id_sesion}", {**r["resumen"], "quien": "docente"})
        db.commit()
        _calcular_resultados(db, s)
    else:
        db.rollback()
    r["resultados_listos"] = an_repo.get_snapshot_por_sesion(db, id_sesion) is not None
    return r


def _calcular_resultados(db: Session, s: Sesion) -> None:
    """Si la prueba aún no tiene resultados, la deja cerrada y calculada (si ya los tenía, `importar` ya los recalculó)."""
    if an_repo.get_snapshot_por_sesion(db, s.id_sesion):
        return
    ahora = datetime.utcnow()
    if s.fecha_inicio and s.fecha_inicio > ahora:
        s.fecha_inicio = ahora  # la prueba ya se rindió: no puede quedar «programada»
        db.commit()
    an_service.cerrar_sesion_manual(db, s.id_sesion)
