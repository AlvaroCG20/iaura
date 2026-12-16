"""Nota chilena (1,0 a 7,0) a partir del porcentaje de logro y una escala de exigencia. Funciones puras.

Por encima de la exigencia: nota = aprob + (max − aprob)·(p − e)/(100 − e). Por debajo: nota = min + (aprob − min)·p/e.
Redondeo half-up. «Aprobado» = nota redondeada ≥ nota de aprobación. La nota nunca cambia el logro ni la analítica.
"""
import math
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal


@dataclass(frozen=True)
class Escala:
    exigencia: float = 60.0
    nota_min: float = 1.0
    nota_aprob: float = 4.0
    nota_max: float = 7.0
    decimales: int = 1


POR_DEFECTO = Escala()
RANGOS = ((1, "1,0 a 1,9"), (2, "2,0 a 2,9"), (3, "3,0 a 3,9"), (4, "4,0 a 4,9"), (5, "5,0 a 5,9"), (6, "6,0 a 7,0"))


def validar(e: Escala) -> list[str]:
    errores = []
    if not 1 <= e.exigencia <= 99:
        errores.append("La exigencia debe estar entre 1 % y 99 %.")
    if e.decimales not in (1, 2):
        errores.append("Los decimales deben ser 1 o 2.")
    if not (1.0 <= e.nota_min < e.nota_aprob < e.nota_max <= 7.0):
        errores.append("Las notas deben cumplir: mínima < aprobación < máxima, entre 1,0 y 7,0.")
    return errores


def redondear(valor: float, decimales: int) -> float:
    q = Decimal(1).scaleb(-decimales)
    return float(Decimal(repr(round(valor, 10))).quantize(q, rounding=ROUND_HALF_UP))


def nota_para(porcentaje: float, e: Escala = POR_DEFECTO) -> float:
    p = min(100.0, max(0.0, porcentaje))
    if p >= e.exigencia:
        bruta = e.nota_aprob + (e.nota_max - e.nota_aprob) * (p - e.exigencia) / (100 - e.exigencia)
    else:
        bruta = e.nota_min + (e.nota_aprob - e.nota_min) * p / e.exigencia
    return min(e.nota_max, max(e.nota_min, redondear(bruta, e.decimales)))


def aprobado(nota: float, e: Escala) -> bool:
    return nota >= e.nota_aprob - 1e-9


def resumir(notas: list[float], e: Escala) -> dict:
    """Promedio, mediana, extremos, % de aprobados y distribución por rangos."""
    n = len(notas)
    distribucion = [{"rango": texto, "cantidad": 0} for _, texto in RANGOS]
    if n == 0:
        return {"n_con_nota": 0, "promedio": None, "mediana": None, "maxima": None, "minima": None, "pct_aprobados": None, "distribucion": distribucion}
    ordenadas = sorted(notas)
    mediana = ordenadas[n // 2] if n % 2 else (ordenadas[n // 2 - 1] + ordenadas[n // 2]) / 2
    for x in notas:
        distribucion[min(6, max(1, math.floor(x + 1e-9))) - 1]["cantidad"] += 1
    return {"n_con_nota": n, "promedio": redondear(sum(notas) / n, e.decimales), "mediana": redondear(mediana, e.decimales),
            "maxima": max(notas), "minima": min(notas), "pct_aprobados": round(sum(1 for x in notas if aprobado(x, e)) / n * 100, 1),
            "distribucion": distribucion}
