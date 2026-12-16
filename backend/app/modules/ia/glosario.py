# app/modules/ia/glosario.py
# Nombre y explicación sencillos de cada objetivo de aprendizaje, para que los estudiantes los entiendan.
#
# Se generan una sola vez con IA (todos los estudiantes leen lo mismo) y quedan en la base de datos, donde se pueden
# corregir a mano. Nunca se pisan los que ya existen salvo que se pida expresamente.
from __future__ import annotations

import json
import logging
import threading
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.modules.evaluacion.models import ActividadPregunta, ObjetivoAprendizaje, PreguntaOA, Sesion
from app.modules.ia.costos import registrar_costo
from app.modules.ia.lenguaje import problemas_de_lenguaje
from app.modules.ia.llm_provider import ConsumoLLM, LLMProvider, get_llm_provider

logger = logging.getLogger(__name__)

MAX_NOMBRE = 60
MAX_EXPLICACION = 240
INTENTOS = 2

_PROMPT = """Eres un profesor de matemática que explica el currículo a estudiantes de 13 a 15 años.
Para cada objetivo de aprendizaje de la lista, escribe:
- "nombre": cómo se llama el tema, en 2 a 6 palabras y como lo diría un profesor en clase (máximo 60 caracteres). Puedes usar el nombre matemático del tema si es el que aparece en el libro (por ejemplo "Funciones afines (rectas)"), pero sin códigos ni palabras del currículo.
- "explicacion": qué se aprende, en una o dos frases cortas y con palabras cotidianas (máximo 240 caracteres). Si nombras un término matemático, explícalo entre paréntesis o con un ejemplo muy breve.

REGLAS OBLIGATORIAS:
- Los nombres deben ser distintos entre sí: algunos objetivos tienen un título parecido pero son de cursos distintos; diferéncialos por su contenido.
- Nunca escribas "OA", códigos, ni palabras como "objetivo de aprendizaje", "eje", "competencia", "indicador" o "consolidar".
- No menciones el curso ni el nivel.
- Tampoco repitas los nombres que ya usan otros objetivos (si se entrega esa lista).
- Responde SOLO con un objeto JSON: {{"objetivos": [{{"id_oa": 1, "nombre": "...", "explicacion": "..."}}]}}

{existentes}OBJETIVOS (JSON):
{datos}
"""


class GlosarioInvalido(ValueError):
    pass


def _clave(nombre: str) -> str:
    return " ".join(nombre.lower().split())


def validar_nombres(data, ids_esperados: set[int], existentes=frozenset()) -> dict[int, dict]:
    """Valida la respuesta del modelo. Lanza GlosarioInvalido ante cualquier irregularidad.

    `existentes`: nombres que ya usan otros objetivos; un nombre nuevo no puede repetirlos.
    """
    if not isinstance(data, dict) or not isinstance(data.get("objetivos"), list):
        raise GlosarioInvalido("Falta la lista 'objetivos'.")
    salida: dict[int, dict] = {}
    for crudo in data["objetivos"]:
        if not isinstance(crudo, dict) or not isinstance(crudo.get("id_oa"), int):
            raise GlosarioInvalido("Un elemento no tiene 'id_oa' entero.")
        nombre, explicacion = crudo.get("nombre"), crudo.get("explicacion")
        if not isinstance(nombre, str) or not nombre.strip() or len(nombre.strip()) > MAX_NOMBRE:
            raise GlosarioInvalido(f"Nombre vacío o de más de {MAX_NOMBRE} caracteres (objetivo {crudo['id_oa']}).")
        if not isinstance(explicacion, str) or not explicacion.strip() or len(explicacion.strip()) > MAX_EXPLICACION:
            raise GlosarioInvalido(f"Explicación vacía o de más de {MAX_EXPLICACION} caracteres (objetivo {crudo['id_oa']}).")
        problemas = problemas_de_lenguaje(nombre + ". " + explicacion)
        if problemas:
            raise GlosarioInvalido(f"Objetivo {crudo['id_oa']}: {'; '.join(problemas)}.")
        salida[crudo["id_oa"]] = dict(nombre=nombre.strip(), explicacion=explicacion.strip())
    if set(salida) != ids_esperados:
        raise GlosarioInvalido(f"Se esperaban los objetivos {sorted(ids_esperados)} y llegaron {sorted(salida)}.")
    repetidos = {n for n in (v["nombre"].lower() for v in salida.values()) if [v["nombre"].lower() for v in salida.values()].count(n) > 1}
    if repetidos:
        raise GlosarioInvalido(f"Nombres repetidos: {sorted(repetidos)}.")
    usados = {_clave(n) for n in existentes}
    ya_usados = sorted(v["nombre"] for v in salida.values() if _clave(v["nombre"]) in usados)
    if ya_usados:
        raise GlosarioInvalido(f"Esos nombres ya los usa otro objetivo: {ya_usados}. Usa otros, diferenciándolos por su contenido.")
    return salida


MAX_EXISTENTES_EN_PROMPT = 80


def generar_nombres(provider: LLMProvider, objetivos: list[ObjetivoAprendizaje], existentes=()) -> tuple[dict[int, dict], ConsumoLLM]:
    """Pide al modelo el nombre y la explicación de todos los objetivos en una sola llamada (con un reintento).

    `existentes` son los nombres que ya tienen otros objetivos: se le muestran al modelo y, si repite alguno, se rechaza.
    """
    datos = [dict(id_oa=o.id_oa, descripcion_oficial=o.descripcion, nivel=o.nivel,
                  area=o.eje_rel.nombre if o.eje_rel else None) for o in objetivos]
    existentes = list(existentes)
    seccion = ("NOMBRES QUE YA USAN OTROS OBJETIVOS (no los repitas):\n"
               + "\n".join(f"- {n}" for n in existentes[:MAX_EXISTENTES_EN_PROMPT]) + "\n\n") if existentes else ""
    prompt = _PROMPT.format(datos=json.dumps(datos, ensure_ascii=False, separators=(",", ":")), existentes=seccion)
    consumo, ultimo_error = ConsumoLLM(), None
    for intento in range(1, INTENTOS + 1):
        aviso = f"\n\nTU RESPUESTA ANTERIOR FUE RECHAZADA: {ultimo_error}. Corrígela cumpliendo todas las reglas." if ultimo_error else ""
        try:
            data, usado = provider.generar_json_con_consumo(prompt + aviso)
            consumo.sumar(usado)
            return validar_nombres(data, {o.id_oa for o in objetivos}, existentes), consumo
        except Exception as exc:  # noqa: BLE001
            ultimo_error = exc
            logger.warning("Glosario: intento %d/%d fallido: %s", intento, INTENTOS, exc)
    raise GlosarioInvalido(str(ultimo_error))


def asegurar_nombres_sencillos(db: Session, ids_oa, provider: LLMProvider, forzar: bool = False) -> ConsumoLLM:
    """Genera y guarda el nombre sencillo de los objetivos que aún no lo tienen. Devuelve el consumo de la IA."""
    stmt = select(ObjetivoAprendizaje).where(ObjetivoAprendizaje.id_oa.in_(list(ids_oa)))
    if not forzar:
        stmt = stmt.where(ObjetivoAprendizaje.nombre_sencillo.is_(None))
    pendientes = list(db.scalars(stmt))
    if not pendientes:
        return ConsumoLLM()
    # Los nombres nuevos no pueden repetir los de otros objetivos: se le muestran al modelo y además se verifican.
    existentes = list(db.scalars(select(ObjetivoAprendizaje.nombre_sencillo).where(
        ObjetivoAprendizaje.nombre_sencillo.is_not(None), ObjetivoAprendizaje.id_oa.not_in([o.id_oa for o in pendientes]))))
    nombres, consumo = generar_nombres(provider, pendientes, existentes)
    for oa in pendientes:
        oa.nombre_sencillo = nombres[oa.id_oa]["nombre"]
        oa.explicacion_sencilla = nombres[oa.id_oa]["explicacion"]
    db.commit()
    return consumo


# ============================================================================
# Automático: al cerrarse una actividad y al abrir el formulario de refuerzo
# ============================================================================

_cerrojo = threading.Lock()


def ids_oa_de_sesion(db: Session, id_sesion: int) -> list[int]:
    """Objetivos de las preguntas de la actividad de una sesión."""
    sesion = db.get(Sesion, id_sesion)
    if sesion is None or not sesion.id_actividad:
        return []
    return sorted(set(db.scalars(select(PreguntaOA.id_oa).join(ActividadPregunta, ActividadPregunta.id_pregunta == PreguntaOA.id_pregunta)
                                 .where(ActividadPregunta.id_actividad == sesion.id_actividad))))


def asegurar_nombres_de_sesion(id_sesion: int, provider: LLMProvider | None = None, origen: str | None = None,
                               id_usuario: int | None = None) -> None:
    """Completa los nombres sencillos que falten en los objetivos de la actividad de una sesión y registra el costo.

    No hace nada (y no llama a la IA) si ya están todos. Nunca lanza: se ejecuta en segundo plano y un fallo solo se
    registra; los nombres se completarán después, al generar recomendaciones o un refuerzo.
    """
    if not _cerrojo.acquire(blocking=False):  # ya hay una tanda en curso: no se duplica la llamada
        return
    inicio = datetime.now(timezone.utc)
    db = SessionLocal()
    try:
        ids = ids_oa_de_sesion(db, id_sesion)
        if not ids:
            return
        provider = provider or get_llm_provider()
        consumo = asegurar_nombres_sencillos(db, ids, provider)
        if consumo.llamadas:
            sesion = db.get(Sesion, id_sesion)
            registrar_costo(db, tipo="glosario", id_sesion=id_sesion, id_actividad=sesion.id_actividad, consumo=consumo,
                            modelo=getattr(provider, "model_name", type(provider).__name__),
                            duracion=(datetime.now(timezone.utc) - inicio).total_seconds(), metadata={"objetivos": len(ids)},
                            origen=origen, id_usuario=id_usuario)
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        logger.warning("Glosario: no se pudieron completar los nombres de la sesión %s: %s", id_sesion, exc)
    finally:
        db.close()
        _cerrojo.release()


def lanzar_nombres_de_sesion(id_sesion: int, origen: str = "cierre_automatico", id_usuario: int | None = None) -> None:
    """Dispara `asegurar_nombres_de_sesion` en un hilo, para no hacer esperar a quien cierra la actividad o abre el formulario."""
    threading.Thread(target=asegurar_nombres_de_sesion, args=(id_sesion, None, origen, id_usuario), daemon=True,
                     name=f"glosario-{id_sesion}").start()
