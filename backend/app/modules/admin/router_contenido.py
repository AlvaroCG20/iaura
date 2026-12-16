"""Preguntas, OA y ejes del panel de administración (solo administradores)."""
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.modules.admin import auditoria, servicio_preguntas as sp
from app.modules.admin.schemas_contenido import (
    EjeActualizar, EjeCrear, EjeOut, OAActualizar, OACrear, OAOut, PreguntaActualizar, PreguntaCrear, PreguntaDetalle, PreguntaFila,
)
from app.shared.dependencies import get_db, require_admin

router = APIRouter(dependencies=[Depends(require_admin)])


# ================================================================= preguntas
@router.get("/preguntas", response_model=list[PreguntaFila])
def listar_preguntas(q: str | None = None, id_oa: int | None = None, activa: bool | None = None,
                     limite: int = 100, offset: int = 0, db: Session = Depends(get_db)):
    return sp.listar(db, q, id_oa, activa, max(1, min(limite, 500)), max(0, offset))


@router.get("/preguntas/{id_pregunta}", response_model=PreguntaDetalle)
def detalle_pregunta(id_pregunta: int, db: Session = Depends(get_db)):
    return sp.detalle(db, id_pregunta)


@router.post("/preguntas", response_model=PreguntaDetalle, status_code=status.HTTP_201_CREATED)
def crear_pregunta(datos: PreguntaCrear, admin=Depends(require_admin), db: Session = Depends(get_db)):
    p = sp.crear_pregunta(db, datos.model_dump(), admin.id_usuario)
    auditoria.registrar(db, admin, "pregunta_creada", f"pregunta {p.id_pregunta}")
    db.commit()
    return sp.detalle(db, p.id_pregunta)


@router.put("/preguntas/{id_pregunta}", response_model=PreguntaDetalle)
def actualizar_pregunta(id_pregunta: int, datos: PreguntaActualizar, admin=Depends(require_admin), db: Session = Depends(get_db)):
    cambios = sp.actualizar_pregunta(db, id_pregunta, datos.model_dump(exclude_unset=True), admin.id_usuario)
    if cambios:
        auditoria.registrar(db, admin, "pregunta_actualizada", f"pregunta {id_pregunta}", {"campos": list(cambios)})
    db.commit()
    return sp.detalle(db, id_pregunta)


@router.post("/preguntas/{id_pregunta}/duplicar", response_model=PreguntaDetalle, status_code=status.HTTP_201_CREATED)
def duplicar_pregunta(id_pregunta: int, admin=Depends(require_admin), db: Session = Depends(get_db)):
    p = sp.duplicar_pregunta(db, id_pregunta, admin.id_usuario)
    auditoria.registrar(db, admin, "pregunta_duplicada", f"pregunta {id_pregunta} → {p.id_pregunta}")
    db.commit()
    return sp.detalle(db, p.id_pregunta)


@router.delete("/preguntas/{id_pregunta}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_pregunta(id_pregunta: int, admin=Depends(require_admin), db: Session = Depends(get_db)):
    sp.eliminar_pregunta(db, id_pregunta)
    auditoria.registrar(db, admin, "pregunta_eliminada", f"pregunta {id_pregunta}")
    db.commit()


# ================================================================= OA
@router.get("/oas", response_model=list[OAOut])
def listar_oas(db: Session = Depends(get_db)):
    return sp.listar_oas(db)


@router.post("/oas", response_model=list[OAOut], status_code=status.HTTP_201_CREATED)
def crear_oa(datos: OACrear, admin=Depends(require_admin), db: Session = Depends(get_db)):
    oa = sp.crear_oa(db, datos.model_dump())
    auditoria.registrar(db, admin, "oa_creado", oa.codigo)
    db.commit()
    return sp.listar_oas(db)


@router.patch("/oas/{id_oa}", response_model=list[OAOut])
def actualizar_oa(id_oa: int, datos: OAActualizar, admin=Depends(require_admin), db: Session = Depends(get_db)):
    cambios = sp.actualizar_oa(db, id_oa, datos.model_dump(exclude_unset=True))
    if cambios:
        auditoria.registrar(db, admin, "oa_actualizado", f"oa {id_oa}", {"campos": list(cambios)})
    db.commit()
    return sp.listar_oas(db)


@router.delete("/oas/{id_oa}", response_model=list[OAOut])
def eliminar_oa(id_oa: int, admin=Depends(require_admin), db: Session = Depends(get_db)):
    sp.eliminar_oa(db, id_oa)
    auditoria.registrar(db, admin, "oa_eliminado", f"oa {id_oa}")
    db.commit()
    return sp.listar_oas(db)


# ================================================================= ejes
@router.get("/ejes", response_model=list[EjeOut])
def listar_ejes(db: Session = Depends(get_db)):
    return sp.listar_ejes(db)


@router.post("/ejes", response_model=list[EjeOut], status_code=status.HTTP_201_CREATED)
def crear_eje(datos: EjeCrear, admin=Depends(require_admin), db: Session = Depends(get_db)):
    eje = sp.crear_eje(db, datos.model_dump())
    auditoria.registrar(db, admin, "eje_creado", eje.nombre)
    db.commit()
    return sp.listar_ejes(db)


@router.patch("/ejes/{id_eje}", response_model=list[EjeOut])
def actualizar_eje(id_eje: int, datos: EjeActualizar, admin=Depends(require_admin), db: Session = Depends(get_db)):
    cambios = sp.actualizar_eje(db, id_eje, datos.model_dump(exclude_unset=True))
    if cambios:
        auditoria.registrar(db, admin, "eje_actualizado", f"eje {id_eje}", {"campos": list(cambios)})
    db.commit()
    return sp.listar_ejes(db)


@router.delete("/ejes/{id_eje}", response_model=list[EjeOut])
def eliminar_eje(id_eje: int, admin=Depends(require_admin), db: Session = Depends(get_db)):
    sp.eliminar_eje(db, id_eje)
    auditoria.registrar(db, admin, "eje_eliminado", f"eje {id_eje}")
    db.commit()
    return sp.listar_ejes(db)
