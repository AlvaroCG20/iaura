# app/modules/refuerzo/router.py
# Endpoints de las actividades de refuerzo: los del estudiante (dueño de cada actividad) y un resumen para el docente.
from __future__ import annotations

from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.auth.models import Usuario
from app.modules.auth.repository import ROL_ALUMNO
from app.modules.evaluacion.models import Sesion
from app.modules.refuerzo import generador, service
from app.modules.refuerzo.models import ActividadRefuerzo
from app.modules.refuerzo.schemas import (
    CrearRefuerzoIn, HistorialRefuerzoOut, OpcionesRefuerzoOut, RefuerzoDocenteResumenOut, RefuerzoEstudianteResumenOut,
    RefuerzoOut, RespuestaIn,
)
from app.shared.dependencies import get_current_user, get_db

router = APIRouter()
router_docente = APIRouter()


def _require_alumno(current_user: Usuario = Depends(get_current_user)) -> Usuario:
    if not current_user.rol or current_user.rol.nombre != ROL_ALUMNO:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Las actividades de refuerzo son para estudiantes.")
    return current_user


def _http(exc: service.ErrorRefuerzo) -> HTTPException:
    return HTTPException(exc.codigo, str(exc))


def _detalle(db: Session, act: service.ActividadRefuerzo, ahora) -> RefuerzoOut:
    origen = service.numeros_de_origen(db, act) if act.estado == "finalizada" else {}
    return service.detalle_de(act, ahora, origen)


# ---------------------------------------------------------------- estudiante

@router.get("/refuerzos/opciones", response_model=OpcionesRefuerzoOut, tags=["Refuerzo"])
def opciones(id_participacion: int = Query(...), db: Session = Depends(get_db), usuario: Usuario = Depends(_require_alumno)):
    """Temas disponibles, cupo restante y tiempo de la actividad original, para armar el refuerzo."""
    try:
        return service.opciones(db, id_participacion, usuario.id_usuario)
    except service.ErrorRefuerzo as exc:
        raise _http(exc) from exc


@router.get("/refuerzos", response_model=HistorialRefuerzoOut, tags=["Refuerzo"])
def listar(db: Session = Depends(get_db), usuario: Usuario = Depends(_require_alumno)):
    return service.historial(db, usuario.id_usuario)


@router.post("/refuerzos", response_model=RefuerzoOut, status_code=status.HTTP_201_CREATED, tags=["Refuerzo"])
def crear(payload: CrearRefuerzoIn, db: Session = Depends(get_db), usuario: Usuario = Depends(_require_alumno)):
    """Crea una actividad de refuerzo. La IA se invoca aquí, a pedido del estudiante, y nunca de forma automática."""
    try:
        act = service.crear(db, usuario.id_usuario, payload.id_participacion, payload.config)
        db.commit()
    except service.ErrorRefuerzo as exc:
        db.rollback()
        raise _http(exc) from exc
    generador.iniciar_generacion(act.id)
    return service.detalle_de(act, service._ahora())


@router.get("/refuerzos/{id_actividad}", response_model=RefuerzoOut, tags=["Refuerzo"])
def obtener(id_actividad: int, db: Session = Depends(get_db), usuario: Usuario = Depends(_require_alumno)):
    try:
        act = service.obtener_propia(db, id_actividad, usuario.id_usuario)
        ahora = service._ahora()
        if service.aplicar_expiracion(act, ahora):
            db.commit()
        return _detalle(db, act, ahora)
    except service.ErrorRefuerzo as exc:
        raise _http(exc) from exc


@router.post("/refuerzos/{id_actividad}/iniciar", response_model=RefuerzoOut, tags=["Refuerzo"])
def iniciar(id_actividad: int, db: Session = Depends(get_db), usuario: Usuario = Depends(_require_alumno)):
    try:
        act = service.obtener_propia(db, id_actividad, usuario.id_usuario)
        ahora = service._ahora()
        service.aplicar_expiracion(act, ahora)
        service.iniciar(act, ahora)
        db.commit()
        return _detalle(db, act, ahora)
    except service.ErrorRefuerzo as exc:
        db.rollback()
        raise _http(exc) from exc


@router.put("/refuerzos/{id_actividad}/ejercicios/{numero}/respuesta", response_model=RefuerzoOut, tags=["Refuerzo"])
def responder(id_actividad: int, numero: int, payload: RespuestaIn, db: Session = Depends(get_db),
              usuario: Usuario = Depends(_require_alumno)):
    """Guarda la respuesta de un ejercicio (se puede cambiar o dejar en blanco hasta finalizar)."""
    try:
        act = service.obtener_propia(db, id_actividad, usuario.id_usuario)
        ahora = service._ahora()
        try:
            service.responder(act, numero, payload.alternativa, ahora)
        except service.ErrorRefuerzo:
            db.commit()  # si el error fue por tiempo vencido, la finalización automática debe quedar guardada
            raise
        db.commit()
        return _detalle(db, act, ahora)
    except service.ErrorRefuerzo as exc:
        raise _http(exc) from exc


@router.post("/refuerzos/{id_actividad}/finalizar", response_model=RefuerzoOut, tags=["Refuerzo"])
def finalizar(id_actividad: int, db: Session = Depends(get_db), usuario: Usuario = Depends(_require_alumno)):
    try:
        act = service.obtener_propia(db, id_actividad, usuario.id_usuario)
        ahora = service._ahora()
        service.finalizar(act, ahora)
        db.commit()
        return _detalle(db, act, ahora)
    except service.ErrorRefuerzo as exc:
        db.rollback()
        raise _http(exc) from exc


# ------------------------------------------------------------------- docente

@router_docente.get("/sesiones/{id_sesion}/refuerzo/resumen", response_model=RefuerzoDocenteResumenOut, tags=["Refuerzo"])
def resumen_docente(id_sesion: int, db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_user)):
    """Cuántos estudiantes crearon y finalizaron refuerzos de esta actividad y su puntaje. Nunca las preguntas ni las respuestas."""
    from app.modules.analytics.router import _require_docente, _validar_docente_de_sesion
    docente = _require_docente(usuario)
    sesion = db.get(Sesion, id_sesion)
    if not sesion:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Sesión no encontrada.")
    _validar_docente_de_sesion(db, docente.id_usuario, sesion)

    filas = db.execute(select(ActividadRefuerzo, Usuario.nombre_usuario).join(Usuario, Usuario.id_usuario == ActividadRefuerzo.id_usuario)
                       .where(ActividadRefuerzo.id_sesion_origen == id_sesion, ActividadRefuerzo.estado != "error")).all()
    por_estudiante: dict[int, dict] = defaultdict(lambda: dict(nombre="", creadas=0, finalizadas=0, porcentajes=[]))
    todos = []
    for act, nombre in filas:
        e = por_estudiante[act.id_usuario]
        e["nombre"], e["creadas"] = nombre, e["creadas"] + 1
        if act.estado == "finalizada" and act.total:
            e["finalizadas"] += 1
            e["porcentajes"].append(100.0 * (act.puntaje or 0) / act.total)
            todos.append(100.0 * (act.puntaje or 0) / act.total)

    def promedio(valores: list[float]) -> float | None:
        return round(sum(valores) / len(valores), 1) if valores else None

    return RefuerzoDocenteResumenOut(
        id_sesion=id_sesion, n_estudiantes=len(por_estudiante), n_actividades=len(filas), n_finalizadas=len(todos),
        promedio_pct=promedio(todos),
        estudiantes=sorted((RefuerzoEstudianteResumenOut(id_usuario=uid, nombre_usuario=e["nombre"], creadas=e["creadas"],
                                                         finalizadas=e["finalizadas"], promedio_pct=promedio(e["porcentajes"]))
                            for uid, e in por_estudiante.items()), key=lambda x: x.nombre_usuario))
