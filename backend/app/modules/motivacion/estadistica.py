"""Estadística de los cuestionarios de motivación: funciones puras (numpy/scipy), sin base de datos.

Técnicas básicas a propósito (para poder explicarlas): promedio, desviación estándar, alfa de Cronbach (¿las preguntas
de un factor miden lo mismo?), t de Student para comparar dos cursos y d de Cohen para el tamaño de la diferencia.
El MMQ y el KIM son cuestionarios distintos: nunca se comparan entre sí, solo Papel vs Juego dentro de cada uno.
"""
import math

import numpy as np
from scipy import stats

ALFA = 0.05


def _a(x) -> np.ndarray:
    return np.asarray([v for v in x if v is not None and not (isinstance(v, float) and math.isnan(v))], dtype=float)


# ------------------------------------------------------------------ confiabilidad
def alfa_cronbach(matriz: np.ndarray) -> float | None:
    """α de Cronbach de una matriz personas × ítems (sin vacíos). None si no se puede calcular."""
    m = np.asarray(matriz, dtype=float)
    if m.ndim != 2 or m.shape[0] < 3 or m.shape[1] < 2:
        return None
    var_items = m.var(axis=0, ddof=1)
    var_total = m.sum(axis=1).var(ddof=1)
    if var_total <= 0:
        return None
    k = m.shape[1]
    return float(k / (k - 1) * (1 - var_items.sum() / var_total))


def fiabilidad(matriz: np.ndarray) -> dict:
    """Alfa de un factor. Usa solo las personas con todos los ítems respondidos."""
    m = np.asarray(matriz, dtype=float)
    if m.ndim == 2 and m.size:
        m = m[~np.isnan(m).any(axis=1)]
    n = int(m.shape[0]) if m.ndim == 2 else 0
    k = int(m.shape[1]) if m.ndim == 2 and m.size else 0
    return {"n": n, "k": k, "alfa": alfa_cronbach(m) if n else None}


def calificar_alfa(a: float | None) -> str:
    if a is None:
        return "No se pudo calcular"
    if a >= 0.9:
        return "Excelente"
    if a >= 0.8:
        return "Buena"
    if a >= 0.7:
        return "Aceptable"
    if a >= 0.6:
        return "Débil"
    return "Insuficiente"


# ------------------------------------------------------------------ descriptivos
def descriptivos(x) -> dict:
    v = _a(x)
    if v.size == 0:
        return {"n": 0, "media": None, "de": None, "mediana": None, "min": None, "max": None, "asimetria": None, "pct_4_5": None}
    return {"n": int(v.size), "media": float(v.mean()), "de": float(v.std(ddof=1)) if v.size > 1 else None,
            "mediana": float(np.median(v)), "min": float(v.min()), "max": float(v.max()),
            "asimetria": float(stats.skew(v, bias=False)) if v.size > 2 and v.std() > 0 else None,
            "pct_4_5": float((v >= 4).mean() * 100)}


# ------------------------------------------------------------------ comparación de dos grupos
def cohen_d(a: np.ndarray, b: np.ndarray) -> float | None:
    """d de Cohen (a − b): diferencia de promedios dividida por la desviación estándar combinada."""
    na, nb = len(a), len(b)
    if na < 2 or nb < 2:
        return None
    sp = math.sqrt(((na - 1) * a.var(ddof=1) + (nb - 1) * b.var(ddof=1)) / (na + nb - 2))
    if sp == 0:
        return None
    return float((a.mean() - b.mean()) / sp)


def comparar(a_in, b_in) -> dict:
    """Compara a vs b (p. ej. Papel vs Juego) con la t de Student para dos grupos independientes."""
    a, b = _a(a_in), _a(b_in)
    out = {"n_a": int(a.size), "n_b": int(b.size), "media_a": None, "media_b": None, "diferencia": None,
           "t": None, "gl": None, "p": None, "d": None}
    if a.size:
        out["media_a"] = float(a.mean())
    if b.size:
        out["media_b"] = float(b.mean())
    if a.size and b.size:
        out["diferencia"] = float(a.mean() - b.mean())
    if a.size < 3 or b.size < 3 or (a.std() == 0 and b.std() == 0):
        return out
    r = stats.ttest_ind(a, b, equal_var=True)
    out.update(t=float(r.statistic), gl=int(a.size + b.size - 2), p=float(r.pvalue), d=cohen_d(a, b))
    return out


def magnitud(g: float | None) -> str:
    if g is None:
        return "sin dato"
    x = abs(g)
    if x < 0.2:
        return "muy pequeña"
    if x < 0.5:
        return "pequeña"
    if x < 0.8:
        return "mediana"
    return "grande"
