"""Cuestionarios de motivación (MMQ y KIM): plantilla CSV e importación de respuestas. Solo administradores.

MMQ: se carga por curso (se aplica al inicio, sin actividad). KIM: se carga por sala (se aplica justo después de la
actividad), y de la sala sale el grupo (Papel / Juego). Una fila sin ninguna respuesta se trata como «no respondió» y
no se importa. Volver a importar a la misma persona reemplaza lo anterior. Se guardan solo números de ítem, sin nombres.
"""
import csv
import io
import re

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.academico.models import CursoAnio
from app.modules.admin import servicio_usuarios as su
from app.modules.admin.servicio_respuestas_papel import COL_NOMBRE, COL_NUMERO, _alumnos_del_curso, _leer, _norm
from app.modules.evaluacion.models import Sesion
from app.modules.motivacion.instrumentos import KIM, MAX_VALOR, MIN_VALOR, MMQ, codigos_items, factores
from app.modules.motivacion.models import AplicacionMotivacion
from app.modules.motivacion.puntajes import puntajes
from app.shared.utils import normalizar_numero_estudiante, validate_numero_estudiante


def _error(codigo: int, detalle: str) -> HTTPException:
    return HTTPException(codigo, detalle)


def _contexto(db: Session, instrumento: str, id_curso_anio: int | None, id_sesion: int | None) -> tuple[int, int | None]:
    """(curso, sala). MMQ pide curso; KIM pide sala (el curso sale de la sala)."""
    if instrumento not in (MMQ, KIM):
        raise _error(422, "Instrumento no válido (usa MMQ o KIM).")
    if instrumento == KIM:
        if not id_sesion:
            raise _error(422, "Para el cuestionario situacional indica la sala de la actividad.")
        s = db.get(Sesion, id_sesion)
        if not s:
            raise _error(404, "No existe esa sala.")
        return s.id_curso_anio, s.id_sesion
    if not id_curso_anio:
        raise _error(422, "Para el cuestionario de motivación hacia la matemática indica el curso.")
    if not db.get(CursoAnio, id_curso_anio):
        raise _error(404, "No existe ese curso.")
    return id_curso_anio, None


def plantilla_csv(db: Session, instrumento: str, id_curso_anio: int | None = None, id_sesion: int | None = None) -> str:
    curso, _ = _contexto(db, instrumento, id_curso_anio, id_sesion)
    salida = io.StringIO()
    w = csv.writer(salida, delimiter=";", lineterminator="\r\n")
    codigos = codigos_items(instrumento)
    w.writerow([COL_NUMERO, COL_NOMBRE] + codigos)
    for u in _alumnos_del_curso(db, curso):
        w.writerow([u.numero_estudiante, u.nombre_usuario] + [""] * len(codigos))
    return "﻿" + salida.getvalue()


def _columnas(enc: list[str], codigos: list[str]) -> tuple[int, dict[str, int]]:
    col_num, col_item = None, {}
    permitidos = {c.lower(): c for c in codigos}
    for i, t in enumerate(enc):
        n = _norm(t)
        if col_num is None and n in {"numerodeestudiante", "numeroestudiante", "numero", "nestudiante", "nroestudiante"}:
            col_num = i
        elif n in permitidos and permitidos[n] not in col_item:
            col_item[permitidos[n]] = i
    if col_num is None:
        raise _error(422, f"Falta la columna «{COL_NUMERO}». Descarga la plantilla de nuevo y no cambies los títulos.")
    faltan = [c for c in codigos if c not in col_item]
    if faltan:
        raise _error(422, "Faltan las columnas: " + ", ".join(faltan) + ". Descarga la plantilla de nuevo.")
    return col_num, col_item


def _valor(texto: str) -> tuple[int | None, str | None]:
    v = (texto or "").strip().replace(",", ".")
    if v in ("", "-", "—"):
        return None, None
    if re.fullmatch(r"\d+(\.0+)?", v) and MIN_VALOR <= int(float(v)) <= MAX_VALOR:
        return int(float(v)), None
    return None, f"«{texto.strip()}» no es válido (usa un número del {MIN_VALOR} al {MAX_VALOR} o déjalo vacío)."


def _buscar(id_usuario: int, instrumento: str, sala: int | None):
    q = select(AplicacionMotivacion).where(AplicacionMotivacion.id_usuario == id_usuario,
                                           AplicacionMotivacion.instrumento == instrumento)
    return q.where(AplicacionMotivacion.id_sesion.is_(None) if sala is None else AplicacionMotivacion.id_sesion == sala)


def importar(db: Session, instrumento: str, texto: str, aplicar: bool, id_curso_anio: int | None = None,
             id_sesion: int | None = None, id_admin: int | None = None) -> dict:
    """Revisa (`aplicar=False`, no escribe) o importa. No confirma la transacción."""
    curso, sala = _contexto(db, instrumento, id_curso_anio, id_sesion)
    codigos = codigos_items(instrumento)
    enc, filas = _leer(texto)
    col_num, col_item = _columnas(enc, codigos)
    matriculados = {u.id_usuario for u in _alumnos_del_curso(db, curso)}
    nombres_factor = {f.clave: f.nombre for f in factores(instrumento)}

    salida, vistos = [], set()
    for n, fila in enumerate(filas, start=2):
        crudo = fila[col_num].strip() if col_num < len(fila) else ""
        celdas = {c: (fila[i].strip() if i < len(fila) else "") for c, i in col_item.items()}
        if not crudo and not any(celdas.values()):
            continue
        numero = normalizar_numero_estudiante(crudo)
        reg = {"linea": n, "numero": numero, "nombre": None, "estado": "error", "errores": [], "avisos": [], "puntajes": None}
        salida.append(reg)
        usuario = None
        if not validate_numero_estudiante(numero):
            reg["errores"].append(f"El número «{crudo}» no es válido.")
        elif numero in vistos:
            reg["errores"].append(f"El número {numero} está repetido en el archivo.")
        else:
            usuario = su.obtener_por_numero(db, numero)
            if usuario is None:
                reg["errores"].append(f"No existe un estudiante con el número {numero}. Cárgalo antes en Usuarios.")
            elif not usuario.rol or usuario.rol.nombre != "Alumno":
                reg["errores"].append("Ese número no es de un estudiante.")
            elif usuario.id_usuario not in matriculados:
                reg["errores"].append("No está matriculado en el curso de esta aplicación.")
            else:
                reg["nombre"] = usuario.nombre_usuario
        vistos.add(numero)

        items = {}
        for c in codigos:
            v, err = _valor(celdas[c])
            if err:
                reg["errores"].append(f"{c}: {err}")
            items[c] = v
        if reg["errores"]:
            continue
        if all(v is None for v in items.values()):
            reg["estado"] = "sin_respuestas"
            reg["avisos"].append("No tiene ninguna respuesta: se trata como que no respondió y no se importa.")
            continue
        p = puntajes(instrumento, items)
        reg["puntajes"] = {nombres_factor[k]: v for k, v in p.items()}
        for k, v in p.items():
            if v is None:
                reg["avisos"].append(f"«{nombres_factor[k]}» tiene demasiadas respuestas vacías: no se calcula ese puntaje.")
        existente = db.execute(_buscar(usuario.id_usuario, instrumento, sala)).scalar_one_or_none()
        reg["estado"] = "reemplaza" if existente else "nuevo"
        if existente:
            reg["avisos"].append("Ya tenía respuestas cargadas: se reemplazan por las de este archivo.")
        if aplicar:
            if existente:
                db.delete(existente)
                db.flush()
            db.add(AplicacionMotivacion(id_usuario=usuario.id_usuario, instrumento=instrumento, id_sesion=sala,
                                        items=items, importado_por=id_admin))
    resumen = {
        "nuevos": sum(1 for r in salida if r["estado"] == "nuevo"),
        "reemplazos": sum(1 for r in salida if r["estado"] == "reemplaza"),
        "sin_respuestas": sum(1 for r in salida if r["estado"] == "sin_respuestas"),
        "con_error": sum(1 for r in salida if r["estado"] == "error"),
    }
    if aplicar:
        db.flush()
    return {"aplicado": aplicar, "resumen": resumen, "filas": salida}
