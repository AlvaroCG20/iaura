"""Ingresos a la plataforma (web y juego) para el panel de administración. Solo lectura."""
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.modules.auth.models import IngresoUsuario as I, Rol, Usuario as U
from app.shared.dependencies import get_db, require_admin

router = APIRouter(dependencies=[Depends(require_admin)])


class PersonaIngresos(BaseModel):
    id_usuario: int
    nombre: str
    numero_estudiante: str
    rol: str
    ingresos: int
    ultimo: datetime | None
    canal: str | None
    dispositivo: str | None


class IngresoReciente(BaseModel):
    id: int
    fecha: datetime
    nombre: str
    numero_estudiante: str
    rol: str
    canal: str
    dispositivo: str


class ConteoIngresos(BaseModel):
    etiqueta: str
    cantidad: int


class IngresosOut(BaseModel):
    total: int
    personas_que_entraron: int
    personas_sin_ingreso: int
    por_dispositivo: list[ConteoIngresos]
    por_canal: list[ConteoIngresos]
    personas: list[PersonaIngresos]
    recientes: list[IngresoReciente]


@router.get("/ingresos", response_model=IngresosOut)
def ver_ingresos(dias: int = 30, canal: Literal["web", "juego", ""] = "", rol: Literal["Alumno", "Docente", ""] = "",
                 q: str = "", db: Session = Depends(get_db)):
    """Ingresos de los últimos `dias` (0 = todos), con filtros por canal, rol y nombre/número."""
    cond_i = []
    if dias > 0:
        cond_i.append(I.fecha >= datetime.now(timezone.utc) - timedelta(days=min(dias, 3650)))
    if canal:
        cond_i.append(I.canal == canal)
    cond_u = [U.activo.is_(True)]
    if rol:
        cond_u.append(Rol.nombre == rol)
    if q.strip():
        like = f"%{q.strip()}%"
        cond_u.append(U.nombre_usuario.ilike(like) | U.numero_estudiante.ilike(like))

    base = select(I.id).join(U, U.id_usuario == I.id_usuario).join(Rol, Rol.id_rol == U.id_rol).where(*cond_i, *cond_u)
    sub = base.subquery()
    total = db.execute(select(func.count()).select_from(sub)).scalar_one()

    def conteo(columna) -> list[ConteoIngresos]:
        filas = db.execute(select(columna, func.count()).join(U, U.id_usuario == I.id_usuario).join(Rol, Rol.id_rol == U.id_rol)
                           .where(*cond_i, *cond_u).group_by(columna).order_by(func.count().desc())).all()
        return [ConteoIngresos(etiqueta=e, cantidad=n) for e, n in filas]

    ultimo = (select(I.id_usuario, func.count().label("n"), func.max(I.fecha).label("ultimo")).where(*cond_i).group_by(I.id_usuario)).subquery()
    ult_fila = (select(I.id_usuario, I.canal, I.dispositivo, func.row_number().over(partition_by=I.id_usuario, order_by=I.fecha.desc()).label("r"))
                .where(*cond_i)).subquery()
    personas = db.execute(
        select(U.id_usuario, U.nombre_usuario, U.numero_estudiante, Rol.nombre, ultimo.c.n, ultimo.c.ultimo, ult_fila.c.canal, ult_fila.c.dispositivo)
        .join(Rol, Rol.id_rol == U.id_rol)
        .outerjoin(ultimo, ultimo.c.id_usuario == U.id_usuario)
        .outerjoin(ult_fila, and_(ult_fila.c.id_usuario == U.id_usuario, ult_fila.c.r == 1))
        .where(*cond_u).order_by(ultimo.c.ultimo.desc().nulls_last(), U.nombre_usuario).limit(1000)).all()
    salida = [PersonaIngresos(id_usuario=a, nombre=b, numero_estudiante=c, rol=d, ingresos=n or 0, ultimo=u, canal=ca, dispositivo=di)
              for a, b, c, d, n, u, ca, di in personas]
    recientes = db.execute(
        select(I.id, I.fecha, U.nombre_usuario, U.numero_estudiante, Rol.nombre, I.canal, I.dispositivo)
        .join(U, U.id_usuario == I.id_usuario).join(Rol, Rol.id_rol == U.id_rol)
        .where(*cond_i, *cond_u).order_by(I.fecha.desc()).limit(100)).all()
    return IngresosOut(
        total=total,
        personas_que_entraron=sum(1 for p in salida if p.ingresos),
        personas_sin_ingreso=sum(1 for p in salida if not p.ingresos),
        por_dispositivo=conteo(I.dispositivo), por_canal=conteo(I.canal), personas=salida,
        recientes=[IngresoReciente(id=a, fecha=b, nombre=c, numero_estudiante=d, rol=e, canal=f, dispositivo=g) for a, b, c, d, e, f, g in recientes],
    )
