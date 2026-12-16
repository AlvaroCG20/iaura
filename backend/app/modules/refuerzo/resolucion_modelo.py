# app/modules/refuerzo/resolucion_modelo.py
# Paso a paso de las preguntas ORIGINALES, que el refuerzo usa como modelo para que cada ejercicio nuevo conserve
# el mismo tipo de ejercicio y el mismo método de resolución.
#
# Prioridad: 1) el que escribió el docente, 2) el borrador que la IA redactó antes (se guarda y se reutiliza), 3) uno nuevo
# que la IA redacta ahora (una sola vez por pregunta). Un paso a paso nuevo de la IA jamás reemplaza al del docente.
from __future__ import annotations

import json
import logging

from sqlalchemy.orm import Session

from app.modules.analytics.explicaciones import FUENTE_IA, explicaciones_vigentes, guardar_explicacion, hash_contenido
from app.modules.ia.lenguaje import encontrar_jerga
from app.modules.ia.llm_provider import ConsumoLLM
from app.modules.refuerzo.verificacion import (
    MAX_PALABRAS_PASO, MAX_PASO, MAX_PASOS, MIN_PASOS, _palabras, delimitadores_balanceados, dinero_sin_escapar,
    numeros_de, numero_de_alternativa,
)

logger = logging.getLogger(__name__)

PREGUNTAS_POR_LLAMADA = 5

_PROMPT = """Eres un profesor de matemática de enseñanza media en Chile. Resuelve paso a paso cada una de las preguntas que siguen, como se lo explicarías a un estudiante.

REGLAS DE LA RESOLUCIÓN ("pasos"):
- De 3 a 7 pasos, en orden, cada uno corto (una o dos frases, máximo 35 palabras). No numeres los pasos: se numeran solos.
- Habla en plural inclusivo ("calculamos", "multiplicamos"), con palabras de todos los días, y explica el porqué cuando apliques una regla.
- Usa solo métodos y fórmulas de enseñanza media. Debe llegar a la alternativa que viene marcada como correcta.
- El último paso entrega la respuesta y una comprobación breve.
- Nunca uses códigos ni las palabras "OA", "objetivo de aprendizaje", "eje temático", "indicador", "competencia", "consolidar" ni "transferir".

FORMATO (el texto se muestra con KaTeX):
- Toda la matemática va entre $…$ (en línea) o $$…$$ (en bloque), por ejemplo $\\frac{3}{4}$ o $12 \\cdot 5$.
- El dinero se escribe siempre con \\$ delante, por ejemplo \\$25\\,000. El porcentaje, con \\%, por ejemplo 15\\%.
- Dentro de una fórmula el decimal se escribe {,} (por ejemplo $0{,}25$); fuera de una fórmula, con coma normal.

RESPONDE SOLO con un objeto JSON con esta forma, con un elemento por pregunta y el mismo "id":
{"resoluciones": [{"id": 1, "pasos": ["...", "..."]}]}

PREGUNTAS (JSON):
__PREGUNTAS__
"""


class PasosInvalidos(ValueError):
    """El paso a paso no sirve; el mensaje explica por qué."""


def validar_pasos(pasos, correcta: str | None = None) -> list[str]:
    """Valida un paso a paso (escrito por el docente o por la IA). Devuelve los pasos limpios."""
    if not isinstance(pasos, list) or not all(isinstance(p, str) for p in pasos):
        raise PasosInvalidos("El paso a paso debe ser una lista de pasos de texto.")
    pasos = [p.strip() for p in pasos if p and p.strip()]
    if not (MIN_PASOS <= len(pasos) <= MAX_PASOS):
        raise PasosInvalidos(f"Debe tener entre {MIN_PASOS} y {MAX_PASOS} pasos (tiene {len(pasos)}).")
    for i, p in enumerate(pasos, start=1):
        if len(p) > MAX_PASO:
            raise PasosInvalidos(f"El paso {i} tiene más de {MAX_PASO} caracteres: divídelo en pasos más cortos.")
        if _palabras(p) > MAX_PALABRAS_PASO:
            raise PasosInvalidos(f"El paso {i} es demasiado largo: divídelo en pasos más cortos.")
        if not delimitadores_balanceados(p):
            raise PasosInvalidos(f"En el paso {i} hay un «$» sin pareja. El dinero se escribe \\$ y las fórmulas van entre $…$.")
        if dinero_sin_escapar(p):
            raise PasosInvalidos(f"En el paso {i} parece haber montos de dinero sin escapar (\\$) que se leerían como una fórmula.")
    jerga = encontrar_jerga(" ".join(pasos))
    if jerga:
        raise PasosInvalidos("Usa lenguaje técnico que el estudiante no conoce: " + ", ".join(jerga) + ".")
    if correcta and numero_de_alternativa(correcta) is not None:
        esperado = numeros_de(correcta)
        if esperado and not set(esperado) & set(numeros_de(pasos[-1])):
            raise PasosInvalidos("El último paso debe concluir con el resultado de la alternativa correcta.")
    return pasos


def _correcta(pregunta: dict) -> str | None:
    return next((a["texto"] for a in pregunta["alternativas"] if a["es_correcta"]), None)


def asegurar_modelos(db: Session, catalogo: dict, ids_pregunta: list[int], provider) -> tuple[dict[int, dict], ConsumoLLM]:
    """Devuelve {id_pregunta: dict(pasos, origen)} para las preguntas pedidas; las que no tienen paso a paso lo reciben de la IA
    (y queda guardado). Una pregunta cuya resolución no se pudo obtener simplemente no aparece: el refuerzo sigue sin modelo."""
    consumo = ConsumoLLM()
    ids = list(dict.fromkeys(ids_pregunta))
    vigentes = explicaciones_vigentes(db, {i: catalogo[i] for i in ids if i in catalogo})
    modelos = {i: dict(pasos=v["pasos"], origen=v["origen"]) for i, v in vigentes.items() if v["pasos"]}
    faltan = [i for i in ids if i in catalogo and i not in modelos]
    for inicio in range(0, len(faltan), PREGUNTAS_POR_LLAMADA):
        lote = faltan[inicio:inicio + PREGUNTAS_POR_LLAMADA]
        datos = [dict(id=i, enunciado=catalogo[i]["enunciado"][:700], alternativas=[a["texto"] for a in catalogo[i]["alternativas"]],
                      correcta=_correcta(catalogo[i])) for i in lote]
        try:
            data, usado = provider.generar_json_con_consumo(_PROMPT.replace("__PREGUNTAS__", json.dumps(datos, ensure_ascii=False, separators=(",", ":"))))
            consumo.sumar(usado)
        except Exception as exc:  # noqa: BLE001 - sin modelo el refuerzo igual se puede generar
            logger.warning("Refuerzo: no se pudo redactar el paso a paso de las preguntas %s: %s", lote, exc)
            continue
        lista = data.get("resoluciones") if isinstance(data, dict) else None
        for item in lista if isinstance(lista, list) else []:
            i = item.get("id") if isinstance(item, dict) else None
            if i not in lote or i in modelos:
                continue
            try:
                pasos = validar_pasos(item.get("pasos"), _correcta(catalogo[i]))
            except PasosInvalidos as exc:
                logger.warning("Refuerzo: el paso a paso redactado para la pregunta %s no sirve: %s", i, exc)
                continue
            guardar_explicacion(db, i, hash_contenido(catalogo[i]), pasos, fuente=FUENTE_IA, validada_por=None)
            modelos[i] = dict(pasos=pasos, origen="ia")
        db.commit()
    return modelos, consumo
