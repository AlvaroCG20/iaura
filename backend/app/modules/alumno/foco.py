"""«Tu foco» del estudiante: en qué objetivos de aprendizaje (OA) le fue mejor y en cuáles conviene repasar.

Se agrupa por OA y no por eje: una actividad suele tener un solo eje, y decir «tu fortaleza es el eje de la actividad»
no informa nada. Separado del endpoint para probarlo sin base de datos.
"""
from collections import defaultdict
from types import SimpleNamespace

from app.modules.analytics.calculo import clasificar_nivel_logro

MAX_POR_LISTA = 3


def objetivos_del_foco(desempenos) -> tuple[list[dict], list[dict]]:
    """Devuelve (fortalezas, por_repasar) a partir de los desempeños por OA de las actividades con resultados.

    Cada elemento de `desempenos` trae `oa` (con id_oa, codigo, nombre_sencillo, descripcion), `n_preguntas` y
    `n_correctas`. Si el mismo OA aparece en varias actividades se suman las preguntas, así pesa cada pregunta.
    Fortaleza = OA logrado (75 % o más); por repasar = OA aún no logrado. Un OA nunca está en las dos listas.
    """
    acumulado: dict[int, SimpleNamespace] = {}
    for d in desempenos:
        if d.oa is None or not d.n_preguntas:
            continue
        a = acumulado.setdefault(d.oa.id_oa, SimpleNamespace(oa=d.oa, preguntas=0, correctas=0))
        a.preguntas += d.n_preguntas
        a.correctas += d.n_correctas
    items = []
    for a in acumulado.values():
        logro = round(a.correctas / a.preguntas * 100.0, 1)
        items.append(dict(
            id_oa=a.oa.id_oa, codigo=a.oa.codigo, nombre=a.oa.nombre_sencillo or (a.oa.descripcion or "")[:80],
            explicacion=getattr(a.oa, "explicacion_sencilla", None), porcentaje_logro=logro,
            n_preguntas=a.preguntas, n_correctas=a.correctas, nivel_logro=clasificar_nivel_logro(logro)))
    # A igual logro, primero el que tiene más preguntas detrás (más evidencia).
    fortalezas = sorted((i for i in items if i["nivel_logro"] == "Logrado"), key=lambda i: (-i["porcentaje_logro"], -i["n_preguntas"], i["id_oa"]))
    por_repasar = sorted((i for i in items if i["nivel_logro"] != "Logrado"), key=lambda i: (i["porcentaje_logro"], -i["n_preguntas"], i["id_oa"]))
    return fortalezas[:MAX_POR_LISTA], por_repasar[:MAX_POR_LISTA]
