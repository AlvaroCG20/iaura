"""Qué docentes ven una sala.

Regla: además de estar asignado al curso (o ser quien tiene la sala a su cargo, `sesion.id_docente`), la sala puede tener una
lista de docentes elegidos (`evaluacion.sesiones_docentes`). Sin lista, la ven todos los docentes del curso; con lista, solo
los de la lista. Quien tiene la sala a su cargo siempre la ve. La lista la define el administrador desde `/admin` → Salas.
"""
from fastapi import HTTPException, status
from sqlalchemy import and_, exists, not_, or_, select
from sqlalchemy.orm import Session

from app.modules.evaluacion.models import Sesion, SesionDocente

MENSAJE = "Esta actividad no está compartida contigo."


def ids_elegidos(db: Session, id_sesion: int) -> list[int]:
    """Docentes elegidos para ver la sala (vacío = todos los del curso)."""
    return list(db.execute(select(SesionDocente.id_usuario).where(SesionDocente.id_sesion == id_sesion)).scalars())


def bloqueada_para(db: Session, id_usuario: int, sesion: Sesion, id_sesion: int | None = None) -> bool:
    """True si la sala tiene lista de docentes y esta persona no está en ella (ni la tiene a su cargo)."""
    if getattr(sesion, "id_docente", None) == id_usuario:
        return False
    elegidos = ids_elegidos(db, id_sesion if id_sesion is not None else sesion.id_sesion)
    return bool(elegidos) and id_usuario not in elegidos


def exigir_visible(db: Session, id_usuario: int, sesion: Sesion, id_sesion: int | None = None) -> None:
    if bloqueada_para(db, id_usuario, sesion, id_sesion):
        raise HTTPException(status.HTTP_403_FORBIDDEN, MENSAJE)


def visible_para(id_usuario: int):
    """Condición SQL sobre `Sesion` para dejar solo las salas que ese docente puede ver."""
    con_lista = exists().where(SesionDocente.id_sesion == Sesion.id_sesion)
    en_lista = exists().where(and_(SesionDocente.id_sesion == Sesion.id_sesion, SesionDocente.id_usuario == id_usuario))
    return or_(not_(con_lista), en_lista, Sesion.id_docente == id_usuario)


def guardar(db: Session, id_sesion: int, ids_docentes: list[int]) -> None:
    """Reemplaza la lista (vacía = todos los docentes del curso). No confirma la transacción."""
    db.query(SesionDocente).filter(SesionDocente.id_sesion == id_sesion).delete()
    for i in sorted(set(ids_docentes)):
        db.add(SesionDocente(id_sesion=id_sesion, id_usuario=i))
    db.flush()
