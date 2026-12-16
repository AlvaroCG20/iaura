"""Respuestas de una prueba en papel: plantilla CSV (una fila por estudiante, una columna por pregunta) e importación.

Solo para salas del grupo «PAPEL». Cada fila con respuestas crea una participación ya enviada, con el resultado de cada
pregunta (correcta, incorrecta o en blanco). No hay tiempos ni recorrido: en papel no se miden, y por eso no se
generan «buenas prácticas». Una fila sin ninguna respuesta se trata como «no vino» y no se importa. Volver a importar
reemplaza lo anterior de esa persona en esa sala.
"""
import csv
import io
import re
import unicodedata
from datetime import datetime

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.academico.models import Matricula
from app.modules.admin import servicio_usuarios as su
from app.modules.analytics import repository as an_repo
from app.modules.analytics import service as an_service
from app.modules.auth.models import Usuario
from app.modules.evaluacion.models import (
    ActividadPregunta, Participacion, PreguntaAlternativa, ResultadosPregunta, Sesion,
)
from app.shared.utils import normalizar_numero_estudiante, validate_numero_estudiante

GRUPO_PAPEL = "PAPEL"
COL_NUMERO = "Número de estudiante"
COL_NOMBRE = "Nombre completo"
LETRAS = "ABCDEFGH"


def es_papel(sesion: Sesion | None) -> bool:
    return bool(sesion) and (sesion.grupo_exp or "").strip().upper() == GRUPO_PAPEL


def _error(codigo: int, detalle: str) -> HTTPException:
    return HTTPException(codigo, detalle)


def _sala_papel(db: Session, id_sesion: int) -> Sesion:
    s = db.get(Sesion, id_sesion)
    if not s:
        raise _error(404, "No existe esa sala.")
    if not es_papel(s):
        raise _error(409, "Esta sala no es de papel. Crea la sala con el grupo «Papel» para importar respuestas.")
    if not s.id_actividad:
        raise _error(422, "La sala no tiene actividad.")
    return s


def _preguntas(db: Session, id_actividad: int) -> list[dict]:
    """Preguntas de la actividad en orden, con sus alternativas por letra (A = orden 1)."""
    filas = db.execute(select(ActividadPregunta).where(ActividadPregunta.id_actividad == id_actividad)
                       .order_by(ActividadPregunta.orden)).scalars().all()
    salida = []
    for n, ap in enumerate(filas, start=1):
        alts = db.execute(select(PreguntaAlternativa).where(PreguntaAlternativa.id_pregunta == ap.id_pregunta)
                          .order_by(PreguntaAlternativa.orden)).scalars().all()
        salida.append({"numero": n, "id_pregunta": ap.id_pregunta,
                       "alternativas": {LETRAS[i]: a for i, a in enumerate(alts) if i < len(LETRAS)}})
    return salida


def _alumnos_del_curso(db: Session, id_curso_anio: int) -> list[Usuario]:
    return list(db.execute(select(Usuario).join(Matricula, Matricula.id_usuario == Usuario.id_usuario)
                           .where(Matricula.id_curso_anio == id_curso_anio, Matricula.activa.is_(True), Usuario.activo.is_(True))
                           .order_by(Usuario.nombre_usuario)).scalars())


# ================================================================= plantilla
def plantilla_csv(db: Session, id_sesion: int) -> str:
    """CSV con los estudiantes matriculados del curso y una columna (P1, P2…) por pregunta, para anotar la letra elegida."""
    s = _sala_papel(db, id_sesion)
    preguntas = _preguntas(db, s.id_actividad)
    salida = io.StringIO()
    w = csv.writer(salida, delimiter=";", lineterminator="\r\n")
    w.writerow([COL_NUMERO, COL_NOMBRE] + [f"P{p['numero']}" for p in preguntas])
    for u in _alumnos_del_curso(db, s.id_curso_anio):
        w.writerow([u.numero_estudiante, u.nombre_usuario] + [""] * len(preguntas))
    return "﻿" + salida.getvalue()


# ================================================================= importar
def _norm(t: str | None) -> str:
    sin = "".join(c for c in unicodedata.normalize("NFKD", (t or "").lower()) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", sin)


def _leer(texto: str) -> tuple[list[str], list[list[str]]]:
    texto = (texto or "").lstrip("﻿").strip()
    if not texto:
        raise _error(422, "El archivo está vacío.")
    primera = texto.splitlines()[0]
    sep = max((";", ",", "\t"), key=primera.count)
    filas = list(csv.reader(io.StringIO(texto), delimiter=sep))
    return filas[0], filas[1:]


def _columnas(enc: list[str], n_preguntas: int) -> tuple[int, dict[int, int]]:
    """Índice de la columna del número y {número de pregunta: índice de su columna}."""
    col_num, col_preg = None, {}
    for i, t in enumerate(enc):
        n = _norm(t)
        if col_num is None and n in {"numerodeestudiante", "numeroestudiante", "numero", "nestudiante", "nroestudiante"}:
            col_num = i
        m = re.fullmatch(r"p(?:regunta)?0*(\d+)", n)
        if m and 1 <= int(m.group(1)) <= n_preguntas and int(m.group(1)) not in col_preg:
            col_preg[int(m.group(1))] = i
    if col_num is None:
        raise _error(422, f"Falta la columna «{COL_NUMERO}». Descarga la plantilla de nuevo y no cambies los títulos.")
    faltan = [n for n in range(1, n_preguntas + 1) if n not in col_preg]
    if faltan:
        raise _error(422, "Faltan las columnas de las preguntas: " + ", ".join(f"P{n}" for n in faltan)
                     + ". Descarga la plantilla de nuevo.")
    return col_num, col_preg


def _letra(valor: str, n_alts: int) -> tuple[str | None, str | None]:
    """(letra, error). Vacío o «-» = en blanco. También acepta 1, 2, 3… como A, B, C…"""
    v = (valor or "").strip().upper()
    if v in ("", "-", "—", "X"):
        return None, None
    if v.isdigit() and 1 <= int(v) <= n_alts:
        v = LETRAS[int(v) - 1]
    if len(v) == 1 and v in LETRAS[:n_alts]:
        return v, None
    return None, f"«{valor.strip()}» no es una alternativa válida (usa {', '.join(LETRAS[:n_alts])} o déjala en blanco)."


def importar(db: Session, id_sesion: int, texto: str, aplicar: bool) -> dict:
    """Revisa (`aplicar=False`, no escribe nada) o importa las respuestas en papel. No confirma la transacción."""
    s = _sala_papel(db, id_sesion)
    preguntas = _preguntas(db, s.id_actividad)
    if not preguntas:
        raise _error(422, "La actividad no tiene preguntas.")
    enc, filas = _leer(texto)
    col_num, col_preg = _columnas(enc, len(preguntas))
    matriculados = {u.id_usuario for u in _alumnos_del_curso(db, s.id_curso_anio)}

    salida, vistos = [], set()
    for n, fila in enumerate(filas, start=2):
        crudo = fila[col_num].strip() if col_num < len(fila) else ""
        celdas = {k: (fila[i].strip() if i < len(fila) else "") for k, i in col_preg.items()}
        if not crudo and not any(celdas.values()):
            continue
        numero = normalizar_numero_estudiante(crudo)
        reg = {"linea": n, "numero": numero, "nombre": None, "estado": "error", "errores": [], "avisos": [],
               "correctas": None, "en_blanco": None, "total": len(preguntas)}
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
                reg["errores"].append("No está matriculado en el curso de esta sala.")
            else:
                reg["nombre"] = usuario.nombre_usuario
        vistos.add(numero)

        elegidas = {}
        for p in preguntas:
            letra, err = _letra(celdas[p["numero"]], len(p["alternativas"]))
            if err:
                reg["errores"].append(f"P{p['numero']}: {err}")
            elegidas[p["numero"]] = letra
        if reg["errores"]:
            continue
        en_blanco = sum(1 for v in elegidas.values() if v is None)
        reg["en_blanco"] = en_blanco
        if en_blanco == len(preguntas):
            reg["estado"] = "sin_respuestas"
            reg["avisos"].append("No tiene ninguna respuesta: se trata como que no participó y no se importa.")
            continue
        correctas = sum(1 for p in preguntas if elegidas[p["numero"]] and p["alternativas"][elegidas[p["numero"]]].es_correcta)
        reg["correctas"] = correctas
        if en_blanco:
            reg["avisos"].append(f"{en_blanco} {'pregunta en blanco' if en_blanco == 1 else 'preguntas en blanco'} (cuentan como no respondidas).")
        existente = db.execute(select(Participacion).where(Participacion.id_sesion == id_sesion,
                                                           Participacion.id_usuario == usuario.id_usuario)).scalar_one_or_none()
        reg["estado"] = "reemplaza" if existente else "nuevo"
        if existente:
            reg["avisos"].append("Ya tenía respuestas importadas: se reemplazan por las de este archivo.")
        if aplicar:
            if existente:
                db.delete(existente)
                db.flush()
            _guardar(db, s, usuario.id_usuario, preguntas, elegidas, correctas, en_blanco)

    resumen = {
        "nuevos": sum(1 for r in salida if r["estado"] == "nuevo"),
        "reemplazos": sum(1 for r in salida if r["estado"] == "reemplaza"),
        "sin_respuestas": sum(1 for r in salida if r["estado"] == "sin_respuestas"),
        "con_error": sum(1 for r in salida if r["estado"] == "error"),
    }
    if aplicar and (resumen["nuevos"] or resumen["reemplazos"]):
        db.flush()
        _recalcular_si_hay_snapshot(db, id_sesion)
    return {"aplicado": aplicar, "resumen": resumen, "filas": salida, "n_preguntas": len(preguntas)}


def _guardar(db: Session, s: Sesion, id_usuario: int, preguntas: list[dict], elegidas: dict, correctas: int, en_blanco: int) -> None:
    ahora = datetime.utcnow()
    total = len(preguntas)
    incorrectas = total - correctas - en_blanco
    part = Participacion(id_sesion=s.id_sesion, id_usuario=id_usuario, fecha_inicio=ahora, fecha_fin=ahora,
                         tiempo_demorado_total_segundos=None, puntaje_final=round(correctas / total * 100, 2),
                         total_preguntas_actividad=total, total_descubiertas=en_blanco,
                         total_respondidas_correctas=correctas, total_respondidas_incorrectas=incorrectas)
    db.add(part)
    db.flush()
    for p in preguntas:
        letra = elegidas[p["numero"]]
        if letra is None:
            estado, id_alt = "Descubierta", None  # la vio en la hoja pero no marcó nada
        else:
            alt = p["alternativas"][letra]
            estado = "Respondida_Correcta" if alt.es_correcta else "Respondida_Incorrecta"
            id_alt = alt.id_alternativa
        db.add(ResultadosPregunta(id_participacion=part.id_participacion, id_pregunta=p["id_pregunta"], estado=estado,
                                  id_alternativa_final=id_alt, cantidad_intentos=0 if letra is None else 1,
                                  tiempo_total_vista_segundos=None))


def _recalcular_si_hay_snapshot(db: Session, id_sesion: int) -> None:
    """Si la sala ya estaba cerrada y calculada, se actualiza su analítica con lo nuevo."""
    if an_repo.get_snapshot_por_sesion(db, id_sesion):
        db.commit()  # recalcular_snapshot_sesion confirma por su cuenta y necesita ver lo importado
        an_service.recalcular_snapshot_sesion(db, id_sesion, forzar=True)
