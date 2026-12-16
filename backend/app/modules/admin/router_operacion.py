"""Actividades, salas e intereses del panel de administración (solo administradores)."""
from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.modules.admin import servicio_respuestas_papel as papel
from app.modules.admin import auditoria, servicio_actividades as sa, servicio_intereses as si, servicio_plantilla_intereses as plantilla
from app.modules.admin.schemas_operacion import (
    AccesoSalaIn, ActividadActualizar, ActividadCrear, ActividadDetalle, ActividadFila, CategoriaInteresOut, DetalleIn, ExtenderIn,
    ImportarPerfilesIn, ImportarPerfilesOut, PerfilIn, PerfilItemOut, SalaActualizar, SalaCrear, SalaDetalle, SalaFila,
)
from app.shared.dependencies import get_db, require_admin

router = APIRouter(dependencies=[Depends(require_admin)])


# ================================================================= actividades
@router.get("/actividades", response_model=list[ActividadFila])
def listar_actividades(db: Session = Depends(get_db)):
    return sa.listar_actividades(db)


@router.get("/actividades/{id_actividad}", response_model=ActividadDetalle)
def detalle_actividad(id_actividad: int, db: Session = Depends(get_db)):
    return sa.detalle_actividad(db, id_actividad)


@router.post("/actividades", response_model=ActividadDetalle, status_code=status.HTTP_201_CREATED)
def crear_actividad(datos: ActividadCrear, admin=Depends(require_admin), db: Session = Depends(get_db)):
    a = sa.crear_actividad(db, datos.model_dump(), admin.id_usuario)
    auditoria.registrar(db, admin, "actividad_creada", f"actividad {a.id_actividad}")
    db.commit()
    return sa.detalle_actividad(db, a.id_actividad)


@router.put("/actividades/{id_actividad}", response_model=ActividadDetalle)
def actualizar_actividad(id_actividad: int, datos: ActividadActualizar, admin=Depends(require_admin), db: Session = Depends(get_db)):
    cambios = sa.actualizar_actividad(db, id_actividad, datos.model_dump(exclude_unset=True))
    if cambios:
        auditoria.registrar(db, admin, "actividad_actualizada", f"actividad {id_actividad}", {"campos": list(cambios)})
    db.commit()
    return sa.detalle_actividad(db, id_actividad)


@router.post("/actividades/{id_actividad}/duplicar", response_model=ActividadDetalle, status_code=status.HTTP_201_CREATED)
def duplicar_actividad(id_actividad: int, admin=Depends(require_admin), db: Session = Depends(get_db)):
    a = sa.duplicar_actividad(db, id_actividad, admin.id_usuario)
    auditoria.registrar(db, admin, "actividad_duplicada", f"actividad {id_actividad} → {a.id_actividad}")
    db.commit()
    return sa.detalle_actividad(db, a.id_actividad)


@router.delete("/actividades/{id_actividad}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_actividad(id_actividad: int, admin=Depends(require_admin), db: Session = Depends(get_db)):
    sa.eliminar_actividad(db, id_actividad)
    auditoria.registrar(db, admin, "actividad_eliminada", f"actividad {id_actividad}")
    db.commit()


# ================================================================= salas
@router.get("/salas", response_model=list[SalaFila])
def listar_salas(db: Session = Depends(get_db)):
    return sa.listar_salas(db)


@router.get("/salas/{id_sesion}", response_model=SalaDetalle)
def detalle_sala(id_sesion: int, db: Session = Depends(get_db)):
    return sa.detalle_sala(db, id_sesion)


@router.post("/salas", response_model=SalaDetalle, status_code=status.HTTP_201_CREATED)
def crear_sala(datos: SalaCrear, admin=Depends(require_admin), db: Session = Depends(get_db)):
    s = sa.crear_sala(db, datos.model_dump(), admin.id_usuario)
    auditoria.registrar(db, admin, "sala_creada", f"sala {s.codigo_sesion}", {"id_sesion": s.id_sesion, "grupo_exp": s.grupo_exp})
    db.commit()
    return sa.detalle_sala(db, s.id_sesion)


@router.patch("/salas/{id_sesion}", response_model=SalaDetalle)
def actualizar_sala(id_sesion: int, datos: SalaActualizar, admin=Depends(require_admin), db: Session = Depends(get_db)):
    cambios = sa.actualizar_sala(db, id_sesion, datos.model_dump(exclude_unset=True))
    if cambios:
        auditoria.registrar(db, admin, "sala_actualizada", f"sala {id_sesion}", {"campos": list(cambios)})
    db.commit()
    return sa.detalle_sala(db, id_sesion)


@router.put("/salas/{id_sesion}/acceso", response_model=SalaDetalle)
def cambiar_acceso_sala(id_sesion: int, datos: AccesoSalaIn, admin=Depends(require_admin), db: Session = Depends(get_db)):
    """Elige qué docentes del curso pueden ver la sala (sin lista = todos los docentes del curso)."""
    sa.guardar_acceso_sala(db, id_sesion, datos.ids_docentes)
    auditoria.registrar(db, admin, "sala_acceso_docentes", f"sala {id_sesion}", {"ids_docentes": datos.ids_docentes or []})
    db.commit()
    return sa.detalle_sala(db, id_sesion)


@router.post("/salas/{id_sesion}/extender", response_model=SalaDetalle)
def extender_sala(id_sesion: int, datos: ExtenderIn, admin=Depends(require_admin), db: Session = Depends(get_db)):
    sa.extender_sala(db, id_sesion, datos.horas)
    auditoria.registrar(db, admin, "sala_extendida", f"sala {id_sesion}", {"horas": datos.horas})
    db.commit()
    return sa.detalle_sala(db, id_sesion)


@router.post("/salas/{id_sesion}/cerrar", response_model=SalaDetalle)
def cerrar_sala(id_sesion: int, admin=Depends(require_admin), db: Session = Depends(get_db)):
    sa.cerrar_sala(db, id_sesion)  # confirma por su cuenta
    auditoria.registrar(db, admin, "sala_cerrada", f"sala {id_sesion}")
    db.commit()
    return sa.detalle_sala(db, id_sesion)


class ImportarPapelIn(BaseModel):
    texto: str
    aplicar: bool = False


@router.get("/salas/{id_sesion}/papel/plantilla")
def plantilla_papel(id_sesion: int, db: Session = Depends(get_db)):
    """CSV con los estudiantes del curso y una columna por pregunta (solo salas del grupo Papel)."""
    return Response(papel.plantilla_csv(db, id_sesion), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="respuestas-papel-sala-{id_sesion}.csv"'})


@router.post("/salas/{id_sesion}/papel/importar")
def importar_papel(id_sesion: int, datos: ImportarPapelIn, admin=Depends(require_admin), db: Session = Depends(get_db)):
    """Revisa (aplicar=false) o importa las respuestas de una prueba en papel."""
    r = papel.importar(db, id_sesion, datos.texto, datos.aplicar)
    if datos.aplicar:
        auditoria.registrar(db, admin, "respuestas_papel_importadas", f"sala {id_sesion}", r["resumen"])
        db.commit()
    else:
        db.rollback()
    return r


@router.delete("/salas/{id_sesion}/participantes/{id_usuario}", response_model=SalaDetalle)
def reiniciar_participacion(id_sesion: int, id_usuario: int, admin=Depends(require_admin), db: Session = Depends(get_db)):
    """Borra la partida de una persona en esta sala para que pueda jugar de nuevo."""
    hubo = sa.reiniciar_participacion(db, id_sesion, id_usuario)
    if hubo:
        auditoria.registrar(db, admin, "participacion_reiniciada", f"sala {id_sesion} · usuario {id_usuario}")
        db.commit()
    return sa.detalle_sala(db, id_sesion)


@router.delete("/salas/{id_sesion}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_sala(id_sesion: int, admin=Depends(require_admin), db: Session = Depends(get_db)):
    sa.eliminar_sala(db, id_sesion)
    auditoria.registrar(db, admin, "sala_eliminada", f"sala {id_sesion}")
    db.commit()


# ================================================================= intereses
@router.get("/intereses", response_model=list[CategoriaInteresOut])
def catalogo(db: Session = Depends(get_db)):
    return si.catalogo(db)


@router.post("/intereses/categorias/{id_categoria}/detalles", response_model=list[CategoriaInteresOut], status_code=status.HTTP_201_CREATED)
def crear_detalle(id_categoria: int, datos: DetalleIn, admin=Depends(require_admin), db: Session = Depends(get_db)):
    d = si.crear_detalle(db, id_categoria, datos.model_dump())
    auditoria.registrar(db, admin, "gusto_creado", d.nombre_detalle, {"id_categoria": id_categoria})
    db.commit()
    return si.catalogo(db)


@router.patch("/intereses/detalles/{id_detalle}", response_model=list[CategoriaInteresOut])
def actualizar_detalle(id_detalle: int, datos: DetalleIn, admin=Depends(require_admin), db: Session = Depends(get_db)):
    si.actualizar_detalle(db, id_detalle, datos.model_dump(exclude_unset=True))
    auditoria.registrar(db, admin, "gusto_actualizado", f"gusto {id_detalle}")
    db.commit()
    return si.catalogo(db)


@router.delete("/intereses/detalles/{id_detalle}", response_model=list[CategoriaInteresOut])
def eliminar_detalle(id_detalle: int, admin=Depends(require_admin), db: Session = Depends(get_db)):
    si.eliminar_detalle(db, id_detalle)
    auditoria.registrar(db, admin, "gusto_eliminado", f"gusto {id_detalle}")
    db.commit()
    return si.catalogo(db)


@router.get("/usuarios/{id_usuario}/intereses", response_model=list[PerfilItemOut])
def perfil_usuario(id_usuario: int, db: Session = Depends(get_db)):
    return si.perfil_usuario(db, id_usuario)


@router.put("/usuarios/{id_usuario}/intereses", response_model=list[PerfilItemOut])
def guardar_perfil(id_usuario: int, datos: PerfilIn, admin=Depends(require_admin), db: Session = Depends(get_db)):
    si.guardar_perfil(db, id_usuario, [c.model_dump() for c in datos.categorias])
    auditoria.registrar(db, admin, "perfil_intereses_actualizado", f"usuario {id_usuario}")
    db.commit()
    return si.perfil_usuario(db, id_usuario)


@router.post("/intereses/importar", response_model=ImportarPerfilesOut)
def importar_perfiles(datos: ImportarPerfilesIn, admin=Depends(require_admin), db: Session = Depends(get_db)):
    res = si.importar_perfiles(db, datos.texto)
    auditoria.registrar(db, admin, "perfiles_importados", None, {"gustos_agregados": res["gustos_agregados"], "errores": len(res["errores"])})
    db.commit()
    return res


# La plantilla de intereses: se descarga, se llena con nombres y se importa (las 5 categorías son fijas).
class ImportarPlantillaIn(BaseModel):
    texto: str
    aplicar: bool = False  # False = solo mostrar qué pasaría (vista previa)


@router.get("/intereses/plantilla")
def descargar_plantilla(id_curso_anio: int | None = None, db: Session = Depends(get_db)):
    contenido = plantilla.plantilla_csv(db, id_curso_anio)
    return Response(content=contenido.encode("utf-8"), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="plantilla-intereses.csv"'})


@router.post("/intereses/importar-plantilla")
def importar_plantilla(datos: ImportarPlantillaIn, admin=Depends(require_admin), db: Session = Depends(get_db)):
    res = plantilla.importar_plantilla(db, datos.texto, datos.aplicar)
    if datos.aplicar:
        auditoria.registrar(db, admin, "plantilla_intereses_importada", None, res["resumen"])
    db.commit()
    return res
