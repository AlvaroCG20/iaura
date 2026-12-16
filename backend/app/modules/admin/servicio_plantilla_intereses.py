"""Plantilla CSV de intereses: se descarga, se llena con nombres (sin artículos ni pronombres) y se importa.

Una fila por estudiante. Para cada una de las 5 categorías fijas hay tres columnas: el gusto principal, un favorito dentro de él y
lo que más le gusta (ver `ia/cuestionario.py`). Ejemplo para Videojuegos: «Fortnite», «Buggy», «jugar en equipo».
Si el gusto principal no está en el catálogo, se crea solo (con el artículo de su categoría); si se parece mucho a uno que ya existe,
la vista previa avisa para que se corrija antes de importar.
"""
import csv
import difflib
import io
import re
import unicodedata

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.academico.models import CursoAnio, Matricula
from app.modules.admin import servicio_intereses as si
from app.modules.admin.servicio_usuarios import obtener_por_numero
from app.modules.auth.models import Rol, Usuario
from app.modules.ia.cuestionario import CATEGORIAS, CategoriaCuestionario
from app.modules.ia.models import CategoriaInteres

COL_NUMERO = "Número de estudiante"
COL_NOMBRE = "Nombre (solo para ti, no se importa)"
SIMILITUD_MINIMA = 0.84


def _error(codigo: int, detalle: str) -> HTTPException:
    return HTTPException(codigo, detalle)


def _norm(texto: str | None) -> str:
    """Para comparar: sin tildes, sin mayúsculas ni signos («Spider-Man» = «spiderman»)."""
    sin_tildes = "".join(c for c in unicodedata.normalize("NFKD", texto or "") if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", sin_tildes.lower())


def _columnas(c: CategoriaCuestionario) -> tuple[str, str, str]:
    return (f"{c.nombre}: {c.pregunta_gusto}", f"{c.nombre}: {c.pregunta_favorito}", f"{c.nombre}: {c.pregunta_preferencia}")


# ================================================================= descargar
def plantilla_csv(db: Session, id_curso_anio: int | None = None) -> str:
    """CSV de la plantilla (separador «;», con BOM para que Excel respete las tildes). Con curso, trae a sus estudiantes."""
    encabezado = [COL_NUMERO, COL_NOMBRE] + [col for c in CATEGORIAS for col in _columnas(c)]
    filas: list[list[str]] = []
    if id_curso_anio is not None:
        if not db.get(CursoAnio, id_curso_anio):
            raise _error(404, "No existe ese curso.")
        alumnos = db.execute(select(Usuario).join(Matricula, Matricula.id_usuario == Usuario.id_usuario)
                             .join(Rol, Rol.id_rol == Usuario.id_rol)
                             .where(Matricula.id_curso_anio == id_curso_anio, Matricula.activa.is_(True), Rol.nombre == "Alumno")
                             .order_by(Usuario.nombre_usuario)).scalars().all()
        filas = [[u.numero_estudiante, u.nombre_usuario] + [""] * (3 * len(CATEGORIAS)) for u in alumnos]
    if not filas:
        filas = [[""] * len(encabezado)]
    salida = io.StringIO()
    escritor = csv.writer(salida, delimiter=";", lineterminator="\r\n")
    escritor.writerow(encabezado)
    escritor.writerows(filas)
    return "﻿" + salida.getvalue()


# ================================================================= importar
def _leer(texto: str) -> tuple[list[str], list[list[str]]]:
    texto = (texto or "").lstrip("﻿").strip()
    if not texto:
        raise _error(422, "El archivo está vacío.")
    primera = texto.splitlines()[0]
    separador = max((";", ",", "\t"), key=primera.count)
    filas = list(csv.reader(io.StringIO(texto), delimiter=separador))
    return filas[0], filas[1:]


def _mapa_columnas(encabezado: list[str]) -> tuple[int, dict[str, tuple[int, int, int]]]:
    norm = {_norm(h): i for i, h in enumerate(encabezado) if h.strip()}
    if _norm(COL_NUMERO) not in norm:
        raise _error(422, f"Falta la columna «{COL_NUMERO}». Descarga la plantilla de nuevo y no cambies los títulos.")
    cols = {}
    for c in CATEGORIAS:
        indices = [norm.get(_norm(t)) for t in _columnas(c)]
        if indices[0] is None and any(i is not None for i in indices):
            raise _error(422, f"En «{c.nombre}» falta la columna «{_columnas(c)[0]}». Descarga la plantilla de nuevo.")
        if indices[0] is not None:
            cols[c.nombre] = (indices[0], indices[1] if indices[1] is not None else -1, indices[2] if indices[2] is not None else -1)
    if not cols:
        raise _error(422, "No encontré ninguna columna de intereses. Descarga la plantilla de nuevo y no cambies los títulos.")
    return norm[_norm(COL_NUMERO)], cols


def _celda(fila: list[str], i: int) -> str:
    return fila[i] if 0 <= i < len(fila) else ""


def importar_plantilla(db: Session, texto: str, aplicar: bool) -> dict:
    """Lee la plantilla llena. Con `aplicar=False` solo muestra qué pasaría (no cambia nada). No confirma la transacción."""
    encabezado, filas = _leer(texto)
    i_numero, cols = _mapa_columnas(encabezado)
    categorias = {c.nombre.lower(): c for c in db.execute(select(CategoriaInteres)).scalars()}
    faltan = [c.nombre for c in CATEGORIAS if c.nombre in cols and c.nombre.lower() not in categorias]
    if faltan:
        raise _error(409, f"Faltan estas categorías en la base: {', '.join(faltan)}.")
    # índice de gustos por categoría: texto normalizado -> detalle
    indice = {c.nombre: {_norm(d.nombre_detalle): d for d in categorias[c.nombre.lower()].detalles} for c in CATEGORIAS if c.nombre in cols}

    salida, nuevos_total, con_error = [], 0, 0
    punto = db.begin_nested()
    try:
        for n, fila in enumerate(filas, start=2):
            numero = _celda(fila, i_numero).strip()
            datos = [_celda(fila, i) for ind in cols.values() for i in ind]
            if not numero and not any(d.strip() for d in datos):
                continue
            registro = {"linea": n, "numero": numero, "estudiante": None, "cambios": [], "errores": []}
            creados_en_fila: list[tuple[str, str]] = []
            try:
                with db.begin_nested():
                    usuario = obtener_por_numero(db, numero) if numero else None
                    if not usuario:
                        raise ValueError(f"No existe el estudiante número «{numero}».")
                    registro["estudiante"] = usuario.nombre_usuario
                    elegidos: dict[int, dict] = {}
                    for c in CATEGORIAS:
                        if c.nombre not in cols:
                            continue
                        ig, ifav, ipref = cols[c.nombre]
                        gusto = si.limpiar_detalle(_celda(fila, ig), 150, f"{c.nombre}: gusto")
                        favorito = si.limpiar_detalle(_celda(fila, ifav), si.LARGO_FAVORITO, f"{c.nombre}: favorito")
                        preferencia = si.limpiar_detalle(_celda(fila, ipref), si.LARGO_PREFERENCIA, f"{c.nombre}: lo que más le gusta")
                        if not gusto:
                            if favorito or preferencia:
                                raise ValueError(f"En «{c.nombre}» hay un favorito o una preferencia, pero falta el gusto principal.")
                            continue
                        cat = categorias[c.nombre.lower()]
                        det = indice[c.nombre].get(_norm(gusto))
                        parecido, es_nuevo = None, det is None
                        if det is None:
                            cerca = difflib.get_close_matches(_norm(gusto), list(indice[c.nombre]), n=1, cutoff=SIMILITUD_MINIMA)
                            if cerca:
                                parecido = indice[c.nombre][cerca[0]].nombre_detalle
                            det = si.crear_detalle(db, cat.id_categoria, {"nombre_detalle": gusto, "tipo_detalle": c.tipo_gusto,
                                                                          "articulo": c.articulo_gusto, "genero": c.genero_gusto})
                            indice[c.nombre][_norm(gusto)] = det
                            creados_en_fila.append((c.nombre, _norm(gusto)))
                        elegidos[cat.id_categoria] = {"id_categoria": cat.id_categoria, "ids_detalle": [det.id_detalle],
                                                      "detalles": [{"id_detalle": det.id_detalle, "favorito": favorito, "preferencia": preferencia}]}
                        registro["cambios"].append({"categoria": c.nombre, "gusto": det.nombre_detalle, "gusto_nuevo": es_nuevo,
                                                    "parecido_a": parecido, "favorito": favorito, "preferencia": preferencia})
                    if elegidos:
                        actual = {p["id_categoria"]: {"id_categoria": p["id_categoria"], "ids_detalle": p["ids_detalle"], "detalles": p["detalles"]}
                                  for p in si.perfil_usuario(db, usuario.id_usuario)}
                        actual.update(elegidos)
                        si.guardar_perfil(db, usuario.id_usuario, list(actual.values()))
            except (ValueError, HTTPException) as err:
                for nombre_cat, clave in creados_en_fila:
                    indice[nombre_cat].pop(clave, None)
                registro["cambios"] = []
                registro["errores"].append(str(getattr(err, "detail", err)))
                con_error += 1
            else:
                nuevos_total += sum(1 for c in registro["cambios"] if c["gusto_nuevo"])
            salida.append(registro)
    except BaseException:
        punto.rollback()
        raise
    if aplicar:
        punto.commit()
    else:
        punto.rollback()
    db.flush()
    correctas = [f for f in salida if not f["errores"]]
    return {"aplicado": aplicar, "filas": salida,
            "resumen": {"estudiantes": len(correctas), "gustos_nuevos": nuevos_total, "con_error": con_error,
                        "con_aviso": sum(1 for f in correctas if any(c["parecido_a"] for c in f["cambios"]))}}
