"""Plantilla CSV de estudiantes: se descarga, se llena (una fila por estudiante) y se importa.

Columnas: número de estudiante, nombre completo y curso (el nombre del curso, p. ej. «1º Medio A»). Así un solo archivo
sirve para varios cursos. Quien ya existe no se toca (ni su nombre ni su clave): solo se matricula si trae curso.
Cada estudiante nuevo recibe una clave aleatoria que se entrega UNA vez al importar.
"""
import csv
import io
import re
import unicodedata

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.academico.models import Curso, CursoAnio
from app.modules.admin import servicio_usuarios as su
from app.shared.utils import normalizar_numero_estudiante, validate_numero_estudiante

COL_NUMERO = "Número de estudiante"
COL_NOMBRE = "Nombre completo"
COL_CURSO = "Curso"
LARGO_NOMBRE = 100  # igual que auth.usuarios.nombre_usuario


def _error(codigo: int, detalle: str) -> HTTPException:
    return HTTPException(codigo, detalle)


def _norm(texto: str | None) -> str:
    """Para comparar: sin tildes, mayúsculas ni signos; «1º Medio A», «1° medio a» y «1ro Medio A» son lo mismo."""
    t = (texto or "").replace("º", "").replace("°", "").lower()
    t = re.sub(r"(\d)(ro|er|do|to|vo|mo|ero)\b", r"\1", t)
    sin_tildes = "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", sin_tildes)


# ================================================================= descargar
def plantilla_csv() -> str:
    """CSV vacío con los tres títulos (separador «;», con BOM para que Excel respete las tildes)."""
    salida = io.StringIO()
    escritor = csv.writer(salida, delimiter=";", lineterminator="\r\n")
    escritor.writerow([COL_NUMERO, COL_NOMBRE, COL_CURSO])
    escritor.writerow(["", "", ""])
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


_ALIAS = {
    "numero": {"numerodeestudiante", "numeroestudiante", "numero", "nestudiante", "nroestudiante", "nroestudiante"},
    "nombre": {"nombrecompleto", "nombre", "estudiante", "nombreyapellido", "nombreusuario"},
    "curso": {"curso", "nombredelcurso"},
}


def _columnas(encabezado: list[str]) -> dict[str, int]:
    indices: dict[str, int] = {}
    for i, titulo in enumerate(encabezado):
        n = _norm(titulo)
        for clave, alias in _ALIAS.items():
            if n in alias and clave not in indices:
                indices[clave] = i
    faltan = [t for k, t in (("numero", COL_NUMERO), ("nombre", COL_NOMBRE)) if k not in indices]
    if faltan:
        raise _error(422, f"Falta la columna «{faltan[0]}». Descarga la plantilla de nuevo y no cambies los títulos.")
    return indices


def _celda(fila: list[str], i: int | None) -> str:
    return fila[i].strip() if i is not None and 0 <= i < len(fila) else ""


def _cursos_disponibles(db: Session) -> tuple[dict[str, list[tuple[int, str, int]]], list[str]]:
    """Cursos de la base: nombre normalizado (con y sin año) -> [(id_curso_anio, nombre, año)]."""
    filas = db.execute(select(CursoAnio.id_curso_anio, Curso.curso, CursoAnio.anio)
                       .join(Curso, Curso.id_curso == CursoAnio.id_curso)).all()
    indice: dict[str, list[tuple[int, str, int]]] = {}
    for idc, nombre, anio in filas:
        for clave in (_norm(nombre), _norm(f"{nombre} {anio}")):
            indice.setdefault(clave, []).append((idc, nombre, anio))
    return indice, sorted({f"{n} {a}" for _, n, a in filas})


def _resolver_curso(indice: dict, texto: str) -> tuple[tuple[int, str, int] | None, str | None]:
    if not texto:
        return None, None
    candidatos = list(dict.fromkeys(indice.get(_norm(texto), [])))
    if not candidatos:
        return None, f"No existe el curso «{texto}». Créalo antes en Cursos o corrige el nombre."
    if len(candidatos) > 1:
        anios = ", ".join(str(a) for _, _, a in sorted(candidatos, key=lambda c: c[2]))
        return None, f"Hay varios cursos «{texto}» (años {anios}). Escríbelo con el año, p. ej. «{candidatos[0][1]} {candidatos[0][2]}»."
    return candidatos[0], None


def importar_plantilla(db: Session, texto: str, aplicar: bool, id_curso_anio: int | None = None) -> dict:
    """Lee la plantilla llena. Con `aplicar=False` solo muestra qué pasaría (no escribe nada). No confirma la transacción.

    `id_curso_anio` es el curso para las filas que no traen uno. Devuelve las claves nuevas solo cuando se aplica.
    """
    encabezado, filas = _leer(texto)
    col = _columnas(encabezado)
    indice, disponibles = _cursos_disponibles(db)
    por_defecto = None
    if id_curso_anio is not None:
        ca = db.get(CursoAnio, id_curso_anio)
        if not ca:
            raise _error(404, "No existe ese curso.")
        por_defecto = (ca.id_curso_anio, ca.curso.curso if ca.curso else "", ca.anio)

    salida, claves = [], []
    vistos: set[str] = set()
    for n, fila in enumerate(filas, start=2):
        numero = normalizar_numero_estudiante(_celda(fila, col["numero"]))
        nombre = _celda(fila, col["nombre"])
        curso_txt = _celda(fila, col.get("curso"))
        if not (numero or nombre or curso_txt):
            continue
        reg = {"linea": n, "numero": numero, "nombre": nombre, "curso": None, "id_curso_anio": None,
               "estado": "error", "errores": [], "avisos": []}
        salida.append(reg)
        if not validate_numero_estudiante(numero):
            reg["errores"].append(f"El número «{numero}» no es válido: son solo dígitos (1 a 12).")
        elif numero in vistos:
            reg["errores"].append(f"El número {numero} está repetido en el archivo.")
        vistos.add(numero)
        if not nombre:
            reg["errores"].append("Falta el nombre.")
        elif len(nombre) > LARGO_NOMBRE:
            reg["errores"].append(f"El nombre es demasiado largo (máximo {LARGO_NOMBRE} letras).")
        curso, motivo = _resolver_curso(indice, curso_txt)
        if motivo:
            reg["errores"].append(motivo)
        elif curso is None and por_defecto is not None:
            curso = por_defecto
        if curso:
            reg["curso"], reg["id_curso_anio"] = f"{curso[1]} {curso[2]}", curso[0]
        elif not reg["errores"]:
            reg["avisos"].append("Sin curso: se crea la cuenta pero no queda matriculado en ninguno.")
        if reg["errores"]:
            continue
        existente = su.obtener_por_numero(db, numero)
        if existente:
            reg["estado"] = "existente"
            if existente.nombre_usuario.strip().casefold() != nombre.casefold():
                reg["avisos"].append(f"Ya existe como «{existente.nombre_usuario}»: no se cambia su nombre ni su clave.")
            if existente.rol and existente.rol.nombre != "Alumno":
                reg["errores"].append("Ese número pertenece a un docente.")
                reg["estado"] = "error"
                continue
        else:
            reg["estado"] = "nuevo"
        if aplicar:
            try:
                with db.begin_nested():
                    usuario = existente
                    if usuario is None:
                        clave = su.clave_aleatoria()
                        usuario = su.crear_usuario(db, numero, nombre, "Alumno", clave)
                        claves.append({"numero_estudiante": numero, "nombre": nombre, "clave": clave, "curso": reg["curso"]})
                    if usuario is not None and reg["id_curso_anio"]:
                        su.matricular(db, reg["id_curso_anio"], usuario)
            except HTTPException as err:
                reg["estado"], reg["errores"] = "error", [str(err.detail)]
                if claves and claves[-1]["numero_estudiante"] == numero:
                    claves.pop()

    resumen = {
        "nuevos": sum(1 for r in salida if r["estado"] == "nuevo"),
        "existentes": sum(1 for r in salida if r["estado"] == "existente"),
        "con_error": sum(1 for r in salida if r["estado"] == "error"),
        "con_aviso": sum(1 for r in salida if r["avisos"] and r["estado"] != "error"),
    }
    return {"aplicado": aplicar, "resumen": resumen, "filas": salida, "claves": claves, "cursos_disponibles": disponibles}
