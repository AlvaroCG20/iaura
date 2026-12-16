"""Arma el análisis Papel vs Juego a partir de lo cargado (MMQ, KIM) y del logro de las actividades.

Grupo de cada estudiante: sale de la sala de su KIM (o, si no lo tiene, de su participación en una de las salas elegidas).
Nunca se devuelven nombres: solo el número de estudiante cuando se pide exportar con identificación.
"""
import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.analytics.models import ResumenEstudiante, SnapshotSesion
from app.modules.auth.models import Usuario
from app.modules.evaluacion.models import Participacion
from app.modules.motivacion import estadistica as est
from app.modules.motivacion.instrumentos import KIM, MMQ, NOMBRES, factores
from app.modules.motivacion.models import AplicacionMotivacion
from app.modules.motivacion.puntajes import puntajes

PAPEL, JUEGO = "Papel", "Juego"
NOTAS = [
    "Diseño cuasiexperimental: cada grupo es un curso completo (no hubo sorteo). La diferencia entre grupos no se puede "
    "separar de la diferencia entre cursos, así que no prueba que el juego «cause» cambios.",
    "El MMQ (antes) y el KIM (después) son cuestionarios distintos: sus puntajes no se comparan entre sí. Cada uno se compara solo entre Papel y Juego.",
    "Con pocas personas por grupo las pruebas detectan solo diferencias medianas o grandes: «no hay diferencia clara» no es lo mismo que «son iguales».",
    "Se hacen varias comparaciones seguidas sin ajuste: un valor p cercano a 0,05 se lee con cautela.",
    "Los puntajes son medias de 1 a 5. En ansiedad ante pruebas (MMQ) y presión y tensión (KIM) más puntaje significa MÁS ansiedad o presión.",
    "La estructura de los cuestionarios (factores) se toma de los artículos originales.",
]


def _grupo_por_sala(salas_papel: list[int], salas_juego: list[int]) -> dict[int, str]:
    m = {s: JUEGO for s in salas_juego}
    m.update({s: PAPEL for s in salas_papel})  # si una sala está en ambas listas, manda Papel
    return m


def reunir(db: Session, salas_papel: list[int], salas_juego: list[int]) -> dict:
    """{id_usuario: {numero, grupo, mmq:{factor: puntaje}, kim:{...}, items_mmq, items_kim, logro}}."""
    por_sala = _grupo_por_sala(salas_papel, salas_juego)
    salas = list(por_sala)
    datos: dict[int, dict] = {}

    def nuevo(uid: int) -> dict:
        return datos.setdefault(uid, {"grupo": None, "mmq": None, "kim": None, "items_mmq": None, "items_kim": None, "logro": None})

    for a in db.execute(select(AplicacionMotivacion).where(
            (AplicacionMotivacion.instrumento == MMQ) |
            ((AplicacionMotivacion.instrumento == KIM) & AplicacionMotivacion.id_sesion.in_(salas or [0])))).scalars():
        d = nuevo(a.id_usuario)
        if a.instrumento == KIM:
            d["grupo"] = por_sala[a.id_sesion]
            d["items_kim"], d["kim"] = a.items, puntajes(KIM, a.items)
        else:
            d["items_mmq"], d["mmq"] = a.items, puntajes(MMQ, a.items)
    if salas:
        for uid, sala in db.execute(select(Participacion.id_usuario, Participacion.id_sesion)
                                    .where(Participacion.id_sesion.in_(salas))).all():
            if uid in datos and datos[uid]["grupo"] is None:
                datos[uid]["grupo"] = por_sala[sala]
        for uid, logro in db.execute(
                select(ResumenEstudiante.id_usuario, ResumenEstudiante.porcentaje_logro)
                .join(SnapshotSesion, SnapshotSesion.id_snapshot == ResumenEstudiante.id_snapshot)
                .where(SnapshotSesion.id_sesion.in_(salas), ResumenEstudiante.finalizo.is_(True))).all():
            if uid in datos:
                datos[uid]["logro"] = float(logro)
    numeros = dict(db.execute(select(Usuario.id_usuario, Usuario.numero_estudiante).where(Usuario.id_usuario.in_(list(datos) or [0]))).all())
    for uid, d in datos.items():
        d["numero"] = numeros.get(uid)
    return datos


def _col(datos: dict, instr: str, clave: str, grupo: str | None = None) -> list[float | None]:
    k = "mmq" if instr == MMQ else "kim"
    return [d[k][clave] if d[k] else None for d in datos.values() if grupo is None or d["grupo"] == grupo]


def _matriz(datos: dict, instr: str, factor) -> np.ndarray:
    k = "items_mmq" if instr == MMQ else "items_kim"
    filas = [[d[k].get(c) for c in factor.codigos()] for d in datos.values() if d[k]]
    if not filas:
        return np.empty((0, len(factor.items)))
    return np.array([[np.nan if v is None else v for v in f] for f in filas], dtype=float)


def _interpretar(c: dict, negativo: bool) -> str:
    if c["p"] is None or c["d"] is None:
        return "No hay datos suficientes para comparar."
    mas = "Papel" if c["diferencia"] > 0 else "Juego"
    if c["p"] < est.ALFA:
        base = f"Hay una diferencia estadísticamente clara: {mas} puntúa más alto"
    else:
        base = "No se puede concluir que los grupos difieran"
    txt = f"{base}; tamaño de la diferencia {est.magnitud(c['d'])} (d = {abs(c['d']):.2f})."
    if min(c["n_a"], c["n_b"]) < 20:
        txt += " Hay menos de 20 personas en un grupo: tómalo con cautela."
    if negativo and c["p"] < est.ALFA:
        txt += " Recuerda que en este factor más puntaje es algo desfavorable."
    return txt


def _comparaciones(datos: dict, instr: str) -> list[dict]:
    filas = []
    for f in factores(instr):
        c = est.comparar(_col(datos, instr, f.clave, PAPEL), _col(datos, instr, f.clave, JUEGO))
        c.update(factor=f.nombre, clave=f.clave, negativo=f.negativo)
        filas.append(c)
    for c in filas:
        c["interpretacion"] = _interpretar(c, c["negativo"])
    return filas


def analizar(db: Session, salas_papel: list[int], salas_juego: list[int]) -> dict:
    datos = reunir(db, salas_papel, salas_juego)
    con_grupo = {u: d for u, d in datos.items() if d["grupo"]}
    sin_grupo = len(datos) - len(con_grupo)

    calidad = {
        "grupos": {g: {"con_kim": sum(1 for d in con_grupo.values() if d["grupo"] == g and d["kim"]),
                       "con_mmq": sum(1 for d in con_grupo.values() if d["grupo"] == g and d["mmq"]),
                       "con_ambos": sum(1 for d in con_grupo.values() if d["grupo"] == g and d["kim"] and d["mmq"])}
                   for g in (PAPEL, JUEGO)},
        "sin_grupo": sin_grupo,
    }

    fiab = {}
    for instr in (MMQ, KIM):
        fiab[instr] = []
        for f in factores(instr):
            r = est.fiabilidad(_matriz(con_grupo, instr, f))
            r.update(factor=f.nombre, clave=f.clave, calificacion=est.calificar_alfa(r["alfa"]))
            fiab[instr].append(r)

    desc = []
    for instr in (MMQ, KIM):
        for f in factores(instr):
            for g in (PAPEL, JUEGO):
                desc.append({"instrumento": instr, "factor": f.nombre, "clave": f.clave, "grupo": g,
                             **est.descriptivos(_col(con_grupo, instr, f.clave, g))})

    comparaciones = {instr: _comparaciones(con_grupo, instr) for instr in (MMQ, KIM)}

    return {"instrumentos": NOMBRES, "calidad": calidad, "fiabilidad": fiab, "descriptivos": desc,
            "comparaciones": comparaciones, "notas": NOTAS,
            "alfa_nivel": est.ALFA}
