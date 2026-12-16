"""Calificaciones (nota 1,0 a 7,0) de una actividad cerrada. Solo el docente del curso."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.modules.calificaciones import service
from app.modules.calificaciones.calculo import Escala
from app.modules.docente.router import _require_docente
from app.shared.dependencies import get_db

router = APIRouter()


class EscalaIn(BaseModel):
    exigencia: float = Field(60.0, ge=1, le=99)
    nota_min: float = Field(1.0, ge=1, le=7)
    nota_aprob: float = Field(4.0, ge=1, le=7)
    nota_max: float = Field(7.0, ge=1, le=7)
    decimales: int = Field(1, ge=1, le=2)


class AjusteIn(BaseModel):
    nota: float = Field(ge=1, le=7)
    motivo: str = Field(min_length=3, max_length=200)


@router.get("/sesiones/{id_sesion}/calificaciones", tags=["Calificaciones"])
def ver(id_sesion: int, db: Session = Depends(get_db), docente=Depends(_require_docente)):
    return service.construir(db, docente, id_sesion)


@router.put("/sesiones/{id_sesion}/calificaciones/escala", tags=["Calificaciones"])
def cambiar_escala(id_sesion: int, datos: EscalaIn, db: Session = Depends(get_db), docente=Depends(_require_docente)):
    service.sala_cerrada_del_docente(db, docente, id_sesion)
    service.guardar_escala(db, docente, id_sesion, Escala(datos.exigencia, datos.nota_min, datos.nota_aprob, datos.nota_max, datos.decimales))
    db.commit()
    return service.construir(db, docente, id_sesion)


@router.put("/sesiones/{id_sesion}/calificaciones/ajustes/{id_usuario}", tags=["Calificaciones"])
def ajustar(id_sesion: int, id_usuario: int, datos: AjusteIn, db: Session = Depends(get_db), docente=Depends(_require_docente)):
    service.ajustar(db, docente, id_sesion, id_usuario, datos.nota, datos.motivo)
    db.commit()
    return service.construir(db, docente, id_sesion)


@router.delete("/sesiones/{id_sesion}/calificaciones/ajustes/{id_usuario}", tags=["Calificaciones"])
def quitar(id_sesion: int, id_usuario: int, db: Session = Depends(get_db), docente=Depends(_require_docente)):
    service.quitar_ajuste(db, docente, id_sesion, id_usuario)
    db.commit()
    return service.construir(db, docente, id_sesion)
