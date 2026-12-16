"""Nota por distractor: qué suele confundir quien elige una alternativa incorrecta.

La escribe el docente (nunca la inventa la IA): es el único respaldo para decir *por qué* alguien pudo equivocarse.
La lee también el estudiante que eligió esa alternativa (bloque «Qué suele confundirse»), por eso debe estar redactada en tono neutro.
Vive en `evaluacion.pregunta_alternativa.nota_error`, junto a la alternativa, y no forma parte del contenido que
identifica a la pregunta (no cambia el hash del paso a paso).
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.evaluacion.models import PreguntaAlternativa
from app.modules.refuerzo.verificacion import delimitadores_balanceados, dinero_sin_escapar

MAX_NOTA = 300


class NotaInvalida(ValueError):
    pass


def validar_nota(texto: str | None) -> str | None:
    """Devuelve la nota limpia (None si queda vacía) o lanza NotaInvalida explicando el motivo."""
    nota = (texto or "").strip()
    if not nota:
        return None
    if len(nota) > MAX_NOTA:
        raise NotaInvalida(f"La nota es demasiado larga ({len(nota)} de {MAX_NOTA} caracteres).")
    if not delimitadores_balanceados(nota):
        raise NotaInvalida("Hay un signo $ sin pareja: las fórmulas van entre dos signos $.")
    if dinero_sin_escapar(nota):
        raise NotaInvalida("El dinero se escribe con \\$ delante, por ejemplo \\$500.")
    return nota


def cargar_notas(db: Session, ids_pregunta: list[int]) -> dict[tuple[int, int], str]:
    """{(id_pregunta, id_alternativa): nota} de las alternativas que tienen nota."""
    if not ids_pregunta:
        return {}
    filas = db.execute(select(PreguntaAlternativa.id_pregunta, PreguntaAlternativa.id_alternativa, PreguntaAlternativa.nota_error)
                       .where(PreguntaAlternativa.id_pregunta.in_(ids_pregunta), PreguntaAlternativa.nota_error.isnot(None)))
    return {(p, a): n for p, a, n in filas if n}


def cargar_autores(db: Session, ids_pregunta: list[int]) -> dict[tuple[int, int], str]:
    """{(id_pregunta, id_alternativa): nombre del docente que escribió la nota}; solo las notas con autor conocido."""
    if not ids_pregunta:
        return {}
    from app.modules.auth.models import Usuario
    filas = db.execute(select(PreguntaAlternativa.id_pregunta, PreguntaAlternativa.id_alternativa, Usuario.nombre_usuario)
                       .join(Usuario, Usuario.id_usuario == PreguntaAlternativa.nota_error_autor)
                       .where(PreguntaAlternativa.id_pregunta.in_(ids_pregunta), PreguntaAlternativa.nota_error.isnot(None)))
    return {(p, a): nombre for p, a, nombre in filas}


def guardar_notas(db: Session, id_pregunta: int, notas: dict[int, str | None], id_autor: int | None = None) -> None:
    """Guarda las notas de las alternativas **incorrectas** indicadas (None o vacío = borrar). No hace commit.

    El autor cambia solo cuando el texto cambia: si otro docente guarda sin tocar una nota, esa nota sigue siendo de quien la escribió.
    """
    filas = {f.id_alternativa: f for f in db.scalars(select(PreguntaAlternativa).where(PreguntaAlternativa.id_pregunta == id_pregunta))}
    for id_alt, texto in notas.items():
        fila = filas.get(id_alt)
        if fila is None:
            raise NotaInvalida("Esa alternativa no pertenece a la pregunta.")
        if fila.es_correcta:
            raise NotaInvalida("Solo las alternativas incorrectas llevan nota.")
        nueva = validar_nota(texto)
        if nueva != fila.nota_error:
            fila.nota_error = nueva
            fila.nota_error_autor = id_autor if nueva else None


# ---------------------------------------------------------------------------
# Sugerencias de la IA (nunca se guardan solas: el docente las revisa y, si quiere, las guarda)
# ---------------------------------------------------------------------------

_PROMPT_SUGERENCIA = """Eres un profesor de matemática de enseñanza media. Para una pregunta de alternativas, escribe para cada alternativa INCORRECTA qué error típico lleva a elegirla.

REGLAS:
- Describe solo errores que se deduzcan del cálculo o del procedimiento de la propia alternativa (por ejemplo: "Suma las dos ecuaciones pero no despeja la otra letra"). Si no se puede identificar un error plausible, pon null: es mejor no decir nada que inventar.
- Una frase de máximo 200 caracteres, en español sencillo. La leerá el estudiante que elija esa alternativa, además del docente: escríbela en tono neutro y amable, sin hablar de "tú", sin reproche ni palabras como "error tonto" o "no entendió". Por ejemplo: "Quien elige esta opción suele sumar las ecuaciones sin despejar la otra letra."
- Las fórmulas van entre signos $ (por ejemplo $x^2-9$) y el dinero se escribe con \\$ delante.
- No resuelvas la pregunta ni repitas la respuesta correcta.
- Responde SOLO con JSON: {"notas": [{"id": <id de la alternativa>, "nota": "..." o null}]}

PREGUNTA (JSON):
__PREGUNTA__
"""


def sugerir_notas(provider, pregunta: dict) -> tuple[dict[int, str], "ConsumoLLM"]:
    """Pide a la IA un borrador de nota para cada alternativa incorrecta **sin nota**. Devuelve ({id_alternativa: nota}, consumo).

    Solo se aceptan sugerencias de alternativas incorrectas que existan y que pasen `validar_nota`; el resto se descarta.
    Nada se guarda: la sugerencia solo llena el editor del docente.
    """
    import json
    from app.modules.ia.llm_provider import ConsumoLLM
    incorrectas = [a for a in pregunta["alternativas"] if not a["es_correcta"] and not a.get("nota")]
    if not incorrectas:
        return {}, ConsumoLLM()
    datos = dict(enunciado=pregunta["enunciado"][:700], correcta=next((a["texto"] for a in pregunta["alternativas"] if a["es_correcta"]), None),
                 incorrectas=[dict(id=a["id_alternativa"], texto=a["texto"]) for a in incorrectas])
    crudo, consumo = provider.generar_json_con_consumo(_PROMPT_SUGERENCIA.replace("__PREGUNTA__", json.dumps(datos, ensure_ascii=False, separators=(",", ":"))))
    permitidas = {a["id_alternativa"] for a in incorrectas}
    sugeridas: dict[int, str] = {}
    for item in (crudo.get("notas") if isinstance(crudo, dict) else None) or []:
        i = item.get("id") if isinstance(item, dict) else None
        if i not in permitidas or not isinstance(item.get("nota"), str):
            continue
        try:
            nota = validar_nota(item["nota"])
        except NotaInvalida:
            continue
        if nota and len(nota) <= 200:
            sugeridas[i] = nota
    return sugeridas, consumo
