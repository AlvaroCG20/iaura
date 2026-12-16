"""Intereses: catálogo (categorías y gustos) y perfil de cada estudiante. Lo usan el panel y los scripts.

Los perfiles alimentan la contextualización con IA, pero la IA nunca recibe nombres ni ids de personas.
"""
import csv
import io

from fastapi import HTTPException
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.modules.admin.servicio_usuarios import obtener, obtener_por_numero
from app.modules.ia.models import CategoriaInteres, DetalleInteres, PerfilDetalle, PerfilInteres


def _error(codigo: int, detalle: str) -> HTTPException:
    return HTTPException(codigo, detalle)


LARGO_FAVORITO = 150
LARGO_PREFERENCIA = 200


def limpiar_detalle(valor: str | None, largo: int, campo: str) -> str | None:
    """Texto corto del cuestionario (favorito / lo que más le gusta). Vacío = sin dato. Sin llaves ni saltos de línea:
    el texto se inserta en las plantillas de la IA y no debe poder imitar un marcador como {INTERES}."""
    texto = " ".join((valor or "").split())
    if not texto or texto.lower() in ("no tengo", "no tiene", "ninguno", "ninguna", "-"):
        return None
    if "{" in texto or "}" in texto:
        raise _error(422, f"«{campo}» no puede llevar llaves.")
    if len(texto) > largo:
        raise _error(422, f"«{campo}» es muy largo (máximo {largo} letras).")
    return texto


# ================================================================= catálogo
def catalogo(db: Session) -> list[dict]:
    cats = db.execute(select(CategoriaInteres).order_by(CategoriaInteres.nombre)).scalars().all()
    perfiles = dict(db.execute(select(PerfilInteres.id_categoria, func.count()).group_by(PerfilInteres.id_categoria)).all())
    en_uso = {i for (i,) in db.execute(select(PerfilDetalle.id_detalle).distinct()).all()}
    salida = []
    for c in cats:
        detalles = sorted(c.detalles, key=lambda d: d.nombre_detalle)
        salida.append({"id_categoria": c.id_categoria, "nombre": c.nombre, "descripcion": c.descripcion,
                       "n_perfiles": int(perfiles.get(c.id_categoria, 0)),
                       "detalles": [{"id_detalle": d.id_detalle, "nombre_detalle": d.nombre_detalle, "tipo_detalle": d.tipo_detalle,
                                     "articulo": d.articulo, "genero": d.genero, "en_uso": d.id_detalle in en_uso} for d in detalles]})
    return salida


def _categoria(db: Session, id_categoria: int) -> CategoriaInteres:
    c = db.get(CategoriaInteres, id_categoria)
    if not c:
        raise _error(404, "No existe esa categoría.")
    return c


def crear_categoria(db: Session, nombre: str, descripcion: str | None) -> CategoriaInteres:
    nombre = (nombre or "").strip()
    if not nombre:
        raise _error(422, "La categoría necesita un nombre.")
    if db.execute(select(CategoriaInteres).where(func.lower(CategoriaInteres.nombre) == nombre.lower())).first():
        raise _error(409, "Ya existe una categoría con ese nombre.")
    c = CategoriaInteres(nombre=nombre, descripcion=descripcion)
    db.add(c)
    db.flush()
    return c


def actualizar_categoria(db: Session, id_categoria: int, nombre: str | None, descripcion: str | None) -> None:
    c = _categoria(db, id_categoria)
    if nombre is not None and nombre.strip():
        otro = db.execute(select(CategoriaInteres).where(func.lower(CategoriaInteres.nombre) == nombre.strip().lower(),
                                                         CategoriaInteres.id_categoria != id_categoria)).first()
        if otro:
            raise _error(409, "Ya existe una categoría con ese nombre.")
        c.nombre = nombre.strip()
    if descripcion is not None:
        c.descripcion = descripcion
    db.flush()


def eliminar_categoria(db: Session, id_categoria: int) -> None:
    c = _categoria(db, id_categoria)
    usos = db.execute(text("select (select count(*) from ia.perfiles_interes where id_categoria = :c)"
                           " + (select count(*) from ia.contextualizaciones where id_categoria = :c)"), {"c": id_categoria}).scalar()
    if usos:
        raise _error(409, "No se puede borrar: hay estudiantes o plantillas que usan esta categoría.")
    db.delete(c)
    db.flush()


def _detalle(db: Session, id_detalle: int) -> DetalleInteres:
    d = db.get(DetalleInteres, id_detalle)
    if not d:
        raise _error(404, "No existe ese gusto.")
    return d


def crear_detalle(db: Session, id_categoria: int, datos: dict) -> DetalleInteres:
    _categoria(db, id_categoria)
    nombre = (datos.get("nombre_detalle") or "").strip()
    if not nombre:
        raise _error(422, "El gusto necesita un nombre.")
    if db.execute(select(DetalleInteres).where(DetalleInteres.id_categoria == id_categoria,
                                               func.lower(DetalleInteres.nombre_detalle) == nombre.lower())).first():
        raise _error(409, "Ya existe ese gusto en la categoría.")
    d = DetalleInteres(id_categoria=id_categoria, nombre_detalle=nombre, tipo_detalle=datos.get("tipo_detalle") or None,
                       articulo=datos.get("articulo"), genero=datos.get("genero") or None)
    db.add(d)
    db.flush()
    return d


def actualizar_detalle(db: Session, id_detalle: int, datos: dict) -> None:
    d = _detalle(db, id_detalle)
    for campo in ("nombre_detalle", "tipo_detalle", "articulo", "genero"):
        if campo in datos and datos[campo] is not None:
            valor = datos[campo].strip()
            if campo == "nombre_detalle" and not valor:
                raise _error(422, "El nombre no puede quedar vacío.")
            setattr(d, campo, valor)
    db.flush()


def eliminar_detalle(db: Session, id_detalle: int) -> None:
    d = _detalle(db, id_detalle)
    if db.execute(select(func.count()).select_from(PerfilDetalle).where(PerfilDetalle.id_detalle == id_detalle)).scalar():
        raise _error(409, "No se puede borrar: hay estudiantes que eligieron este gusto.")
    db.delete(d)
    db.flush()


# ================================================================= perfil de una persona
def perfil_usuario(db: Session, id_usuario: int) -> list[dict]:
    obtener(db, id_usuario)
    filas = db.execute(select(PerfilInteres, CategoriaInteres.nombre).join(CategoriaInteres, CategoriaInteres.id_categoria == PerfilInteres.id_categoria)
                       .where(PerfilInteres.id_usuario == id_usuario).order_by(CategoriaInteres.nombre)).all()
    salida = []
    for p, cat in filas:
        ids = [x.id_detalle for x in p.detalles_asociados]
        detalles = [{"id_detalle": x.id_detalle, "favorito": x.favorito, "preferencia": x.preferencia}
                    for x in sorted(p.detalles_asociados, key=lambda x: x.id_detalle)]
        salida.append({"id_categoria": p.id_categoria, "categoria": cat, "ids_detalle": sorted(ids), "detalles": detalles})
    return salida


def guardar_perfil(db: Session, id_usuario: int, categorias: list[dict]) -> None:
    """Reemplaza el perfil completo: [{id_categoria, ids_detalle[], detalles[{id_detalle, favorito, preferencia}]}].
    Los gustos deben pertenecer a su categoría. Si viene `detalles`, fija el favorito y «lo que más le gusta» de cada gusto
    (los que no aparezcan quedan sin dato); si no viene, no toca los que ya tenían."""
    obtener(db, id_usuario)
    vistas = set()
    for item in categorias:
        cat = _categoria(db, item["id_categoria"])
        if cat.id_categoria in vistas:
            raise _error(422, "Una categoría está repetida.")
        vistas.add(cat.id_categoria)
        validos = {i for (i,) in db.execute(select(DetalleInteres.id_detalle).where(DetalleInteres.id_categoria == cat.id_categoria))}
        if set(item.get("ids_detalle", [])) - validos:
            raise _error(422, f"Hay gustos que no pertenecen a la categoría «{cat.nombre}».")
    actuales = {p.id_categoria: p for p in db.execute(select(PerfilInteres).where(PerfilInteres.id_usuario == id_usuario)).scalars()}
    for id_cat, perfil in actuales.items():
        if id_cat not in vistas:
            db.delete(perfil)
    db.flush()
    for item in categorias:
        perfil = actuales.get(item["id_categoria"])
        if not perfil:
            perfil = PerfilInteres(id_usuario=id_usuario, id_categoria=item["id_categoria"])
            db.add(perfil)
            db.flush()
        quiere = set(item.get("ids_detalle", []))
        tiene = {x.id_detalle for x in perfil.detalles_asociados}
        for x in list(perfil.detalles_asociados):
            if x.id_detalle not in quiere:
                db.delete(x)
        for idd in quiere - tiene:
            db.add(PerfilDetalle(id_perfil=perfil.id_perfil, id_detalle=idd))
        db.flush()
        if item.get("detalles") is not None:
            extras = {}
            for d in item["detalles"]:
                if d["id_detalle"] not in quiere:
                    raise _error(422, "Un favorito pertenece a un gusto que no está elegido.")
                extras[d["id_detalle"]] = (limpiar_detalle(d.get("favorito"), LARGO_FAVORITO, "Favorito"),
                                           limpiar_detalle(d.get("preferencia"), LARGO_PREFERENCIA, "Lo que más le gusta"))
            db.refresh(perfil)
            for x in perfil.detalles_asociados:
                x.favorito, x.preferencia = extras.get(x.id_detalle, (None, None))
    db.flush()


# ================================================================= importar perfiles (CSV pegado)
def importar_perfiles(db: Session, texto: str) -> dict:
    """Columnas: numero_estudiante, categoria, gustos (separados por «;») y, opcionales, favorito y preferencia (solo con un gusto
    por línea: son el favorito dentro de ese gusto y lo que más le gusta hacer). Suma gustos; no quita los que ya tenía."""
    lector = csv.DictReader(io.StringIO(texto.strip()))
    if not lector.fieldnames or "numero_estudiante" not in lector.fieldnames or "categoria" not in lector.fieldnames:
        raise _error(422, "La primera línea debe ser: numero_estudiante,categoria,gustos")
    agregados, errores = 0, []
    for n, fila in enumerate(lector, start=2):
        nuevos = 0
        try:
            with db.begin_nested():
                u = obtener_por_numero(db, fila["numero_estudiante"] or "")
                if not u:
                    raise ValueError(f"No existe el número {fila['numero_estudiante']!r}.")
                cat = db.execute(select(CategoriaInteres).where(func.lower(CategoriaInteres.nombre) == (fila["categoria"] or "").strip().lower())).scalar_one_or_none()
                if not cat:
                    raise ValueError(f"No existe la categoría {fila['categoria']!r}.")
                perfil = db.execute(select(PerfilInteres).where(PerfilInteres.id_usuario == u.id_usuario, PerfilInteres.id_categoria == cat.id_categoria)).scalar_one_or_none()
                if not perfil:
                    perfil = PerfilInteres(id_usuario=u.id_usuario, id_categoria=cat.id_categoria)
                    db.add(perfil)
                    db.flush()
                nombres = [g.strip() for g in (fila.get("gustos") or "").split(";") if g.strip()]
                favorito = limpiar_detalle(fila.get("favorito"), LARGO_FAVORITO, "Favorito")
                preferencia = limpiar_detalle(fila.get("preferencia"), LARGO_PREFERENCIA, "Lo que más le gusta")
                if (favorito or preferencia) and len(nombres) != 1:
                    raise ValueError("El favorito y lo que más le gusta van con un solo gusto por línea.")
                for nombre in nombres:
                    det = db.execute(select(DetalleInteres).where(DetalleInteres.id_categoria == cat.id_categoria,
                                                                  func.lower(DetalleInteres.nombre_detalle) == nombre.lower())).scalar_one_or_none()
                    if not det:
                        raise ValueError(f"El gusto {nombre!r} no existe en «{cat.nombre}».")
                    fila_pd = db.get(PerfilDetalle, (perfil.id_perfil, det.id_detalle))
                    if not fila_pd:
                        fila_pd = PerfilDetalle(id_perfil=perfil.id_perfil, id_detalle=det.id_detalle)
                        db.add(fila_pd)
                        nuevos += 1
                    if favorito:
                        fila_pd.favorito = favorito
                    if preferencia:
                        fila_pd.preferencia = preferencia
            agregados += nuevos
        except (ValueError, HTTPException) as err:
            errores.append({"linea": n, "motivo": str(getattr(err, "detail", err))})
    db.flush()
    return {"gustos_agregados": agregados, "errores": errores}
