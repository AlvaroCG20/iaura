# app/modules/ia/recomendaciones_ia.py
# Recomendaciones personalizadas redactadas por IA a partir de los resultados reales de una sesión cerrada.
#
# - La entrada al modelo nunca incluye nombre, número de estudiante ni id de personas.
# - La IA solo redacta: los hechos (logros, errores, observaciones de interacción) los calcula el backend.
# - La salida se valida de forma estricta; si no valida, las pantallas muestran solo las reglas.
from __future__ import annotations

import json
import logging
import re
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.modules.analytics import repository as an_repo
from app.modules.analytics import service as an_service
from app.modules.analytics.exploracion import cargar_cohorte, cargar_filas_interaccion, cargar_revision_catalogo
from app.modules.analytics.indicadores_practica import indicadores_curso
from app.modules.analytics.notas_error import cargar_notas
from app.modules.evaluacion.models import Sesion
from app.modules.ia.costos import registrar_costo
from app.modules.ia.glosario import asegurar_nombres_sencillos
from app.modules.ia.lenguaje import problemas_de_lenguaje
from app.modules.ia.llm_provider import ConsumoLLM, get_llm_provider
from app.modules.auth.models import Usuario
from app.modules.ia.models import RecomendacionIA, TrabajoRecomendaciones, ValoracionRecomendacion

logger = logging.getLogger(__name__)

# Los hábitos al responder viven en «Buenas prácticas» (reglas y textos fijos), no en la IA.
TIPOS_ESTUDIANTE = ("refuerzo", "practica")
TIPOS_CURSO = ("refuerzo", "practica")
# Formato = cómo se dibuja la recomendación. La IA elige uno; los datos que muestra salen de la base, no de la IA.
FORMATOS_ESTUDIANTE = ("error", "concepto", "logro")
FORMATOS_CURSO = ("diagnostico", "dificultad_comun", "grupo_apoyo", "sugerencia_clase", "revisar_pregunta", "logro_curso")
MIN_GRUPO = 3               # menos de 3 estudiantes no es un grupo: no se les puede dar una actividad común
MAX_GRUPOS = 4
LOGRO_GRUPO_TEMA = 50       # «Por reforzar»
UMBRAL_LOGRO = 75           # igual que el tramo «Logrado» de la analítica
MAX_PASO_CLASE = 220
MAX_ITEMS_ESTUDIANTE = 5
MAX_ITEMS_CURSO = 6
MAX_TITULO = 80
MAX_MENSAJE = 420
MAX_ENUNCIADO = 350
HILOS_PARALELOS = 3
INTENTOS_POR_LLAMADA = 2
TIEMPO_MAXIMO_TRABAJO_SEG = 30 * 60


# ============================================================================
# Prompts
# ============================================================================

_REGLAS_COMUNES = """REGLAS OBLIGATORIAS:
- Usa EXCLUSIVAMENTE los datos entregados. No inventes contenidos, preguntas ni resultados.
- Cuando hables de un contenido, usa su nombre exacto del campo "tema" y agrégalo a "temas". No uses otros nombres ni códigos.
- Las "observaciones de interacción" son orientaciones, no certezas: no las presentes como diagnóstico ni atribuyas intenciones, emociones o capacidades.
- No resuelvas ejercicios ni escribas la respuesta correcta: la pantalla ya muestra la pregunta con su paso a paso validado.
- No escribas porcentajes ni cifras de resultados dentro del texto: la pantalla los dibuja con los datos reales.
- Español neutro, cercano y respetuoso. Nunca uses expresiones como "fallaste", "mal" o "malo".
- Cada recomendación debe ser concreta y aplicable.
- "titulo": máximo 80 caracteres. "mensaje": máximo 400 caracteres. "temas" puede ir vacío.
- Varía los títulos y los formatos: no repitas la misma estructura en todas las recomendaciones. Pon primero la más importante."""

_LENGUAJE_ESTUDIANTE = """LENGUAJE (muy importante: el estudiante tiene entre 13 y 15 años):
- Frases cortas (máximo 25 palabras) y palabras de todos los días.
- Nunca uses códigos ni las palabras "OA", "objetivo de aprendizaje", "eje temático", "indicador", "competencia", "consolidar", "transferir" o "representaciones pictóricas".
- Puedes nombrar el contenido matemático con el nombre del campo "tema", porque así lo verá en su libro y en clases. Si usas un término que podría no conocer (pendiente, intercepto, potencia, racional…), explícalo entre paréntesis con palabras simples o con un ejemplo breve. Apóyate en el campo "que_es".
- Cada recomendación propone una tarea corta y concreta, por ejemplo: "dibuja la recta y = 2x + 1 y cámbiale el 2 por un 3: ¿qué le pasa a la línea?"."""

_LENGUAJE_DOCENTE = """LENGUAJE: claro, profesional y directo, sin relleno ni jerga pedagógica innecesaria.
- Nombra los contenidos por su "tema". Si menciona un código oficial, acompáñelo del nivel (por ejemplo "OA 1 de 1° Medio"), porque los códigos se repiten entre cursos."""

_PROMPT_ESTUDIANTE = """Eres un orientador pedagógico. Escribes recomendaciones breves y personalizadas para UN estudiante de enseñanza media, a partir de sus resultados en UNA actividad de matemática.
Háblale directamente de tú, con tono positivo y motivador.

{reglas}
{lenguaje}
- Entre 3 y {maximo} recomendaciones. Tipos permitidos:
  "refuerzo": SOLO para temas con logro bajo (menos de 75 %): qué conviene reforzar y cómo entender lo que pasó.
  "practica": cómo estudiar, repasar o profundizar un tema (por ejemplo, explicarse el procedimiento en voz alta, o ir más allá en un tema ya dominado).
- Cada recomendación tiene un "tipo" (SOLO uno de los dos de arriba) y además un "formato" distinto que decide cómo se dibuja. Elige el formato que mejor sirva a su propósito:
  "error": ayuda a entender UNA pregunta que se erró. Exige "ancla" = el "numero" de una pregunta de "preguntas_incorrectas". La pantalla muestra esa pregunta, lo que eligió el estudiante y el paso a paso correcto; tú solo escribes qué mirar para no repetir el error. Solo si la pregunta trae "nota_del_docente" puedes apoyarte en ella para decir qué suele confundirse; si no la trae, NO expliques por qué se equivocó: no lo sabes.
  "concepto": explica una idea de un tema en palabras simples. Puede ir con "ancla" si hay una pregunta que lo ilustra.
  "logro": reconoce algo concreto que salió bien, solo con temas de logro 75 % o más; sin elogios exagerados. Su "tipo" es "practica" (nunca "logro").
- Responde SOLO con un objeto JSON con la forma:
  {{"recomendaciones": [{{"tipo": "...", "formato": "...", "titulo": "...", "mensaje": "...", "temas": ["..."], "ancla": 3}}]}}
  ("ancla" solo cuando corresponde).
- Si el estudiante tuvo muy buen desempeño, usa "logro" y propone cómo profundizar con "practica".

DATOS DEL ESTUDIANTE (JSON):
{datos}
"""

_PROMPT_CURSO = """Eres un asesor pedagógico. Escribes recomendaciones breves para el DOCENTE de un curso, a partir de los resultados agregados de UNA actividad de matemática.
Trata al docente con respeto (trato de usted o forma impersonal) y habla de decisiones que él o ella puede tomar.

{reglas}
{lenguaje}
- Entre 3 y {maximo} recomendaciones. Tipos permitidos:
  "refuerzo": temas a reforzar en clase; SOLO temas con logro_promedio menor a 75.
  "practica": preguntas específicas que conviene revisar o retroalimentar con el curso.
- No juzgues a estudiantes individuales: los datos son del curso completo.
- Cada recomendación tiene un "formato" que decide cómo se dibuja; la pantalla agrega las cifras y los gráficos reales:
  "diagnostico": UNA sola, la primera: resume en una o dos frases cómo le fue al curso y dónde está la dificultad.
  "dificultad_comun": una confusión frecuente en una pregunta. Exige "ancla" = el "numero" de una pregunta de "preguntas". Usa su "alternativa_incorrecta_mas_elegida" y, si existe, su "nota_del_docente" para plantear qué confusión es probable; sin nota, con prudencia: son hipótesis, no certezas.
  "grupo_apoyo": una actividad breve para un grupo de estudiantes que comparten una dificultad. Solo si "grupos" trae elementos. Exige "grupo" = el "ref" de uno de "grupos" y "actividad" (máximo 220 caracteres). No escribas cuántos son ni quiénes: la pantalla lo muestra.
  "sugerencia_clase": una actividad para el aula. Exige "objetivo", "actividad" (10 a 15 minutos) y "comprobacion" (cómo saber si se entendió), cada una de máximo 220 caracteres.
  "revisar_pregunta": una pregunta que conviene revisar por su redacción o diseño. Exige "ancla" y respáldate en las observaciones.
  "logro_curso": temas con logro_promedio de 75 o más que se pueden dar por logrados y cómo profundizar.
- Responde SOLO con un objeto JSON con la forma:
  {{"recomendaciones": [{{"tipo": "...", "formato": "...", "titulo": "...", "mensaje": "...", "temas": ["..."], "ancla": 12, "grupo": "g1", "objetivo": "...", "actividad": "...", "comprobacion": "..."}}]}}
  (solo incluye "ancla", "grupo", "objetivo", "actividad" y "comprobacion" cuando corresponden).

DATOS DEL CURSO (JSON):
{datos}
"""


def _json(datos: dict) -> str:
    return json.dumps(datos, ensure_ascii=False, separators=(",", ":"))


def construir_prompt_estudiante(entrada: dict) -> str:
    return _PROMPT_ESTUDIANTE.format(reglas=_REGLAS_COMUNES, lenguaje=_LENGUAJE_ESTUDIANTE,
                                     maximo=MAX_ITEMS_ESTUDIANTE, datos=_json(entrada))


def construir_prompt_curso(entrada: dict) -> str:
    return _PROMPT_CURSO.format(reglas=_REGLAS_COMUNES, lenguaje=_LENGUAJE_DOCENTE,
                                maximo=MAX_ITEMS_CURSO, datos=_json(entrada))


# ============================================================================
# Entradas al modelo (sin datos personales)
# ============================================================================

def _recorta(texto: str | None, largo: int = MAX_ENUNCIADO) -> str:
    texto = (texto or "").strip()
    return texto if len(texto) <= largo else texto[: largo - 1].rstrip() + "…"


def _observaciones(indicadores: list[dict]) -> list[dict]:
    return [dict(codigo=i["codigo"], detalle=i["detalle"], preguntas=i["preguntas"]) for i in indicadores]


def _nombre_tema(nombre_sencillo: str | None, descripcion: str | None, nivel: str | None, usados: set[str]) -> str:
    """Nombre con el que el modelo cita un contenido. Es único dentro de una misma entrada."""
    nombre = (nombre_sencillo or "").strip() or _recorta(descripcion, 60)
    if nombre in usados:
        nombre = f"{nombre} ({nivel})" if nivel else f"{nombre} (otro)"
    usados.add(nombre)
    return nombre


def _referencia(oa) -> dict:
    return dict(codigo=oa.codigo, nivel=oa.nivel)


def construir_entrada_estudiante(resumen, catalogo: dict, indicadores: list[dict], nombre_actividad: str,
                                 notas: dict | None = None) -> tuple[dict, dict]:
    """Datos del estudiante para el prompt, con los contenidos en lenguaje sencillo y sin códigos del currículo.

    Nunca incluye nombre, número de estudiante ni identificadores. Devuelve (entrada, referencias), donde `referencias` relaciona cada
    nombre de tema con su objetivo real para poder mostrarlo luego; no se envía al modelo.
    """
    usados: set[str] = set()
    tema_de: dict[int, str] = {}
    referencias: dict[str, dict] = {}
    temas = []
    for doa in resumen.desempenos_oa:
        oa = doa.oa
        tema = _nombre_tema(getattr(oa, "nombre_sencillo", None), getattr(oa, "descripcion", None), getattr(oa, "nivel", None), usados)
        tema_de[doa.id_oa] = tema
        referencias[tema] = dict(codigo=getattr(oa, "codigo", None), nivel=getattr(oa, "nivel", None), nombre=tema)
        temas.append(dict(tema=tema, que_es=getattr(oa, "explicacion_sencilla", None) or "", logro=doa.porcentaje_logro,
                          correctas=doa.n_correctas, preguntas=doa.n_preguntas))
    areas = [dict(area=de.eje.nombre if de.eje else "Área", logro=de.porcentaje_logro,
                  correctas=de.n_correctas, preguntas=de.n_preguntas) for de in resumen.desempenos_eje]
    erradas = []
    for rp in sorted(resumen.respuestas_pregunta, key=lambda r: catalogo.get(r.id_pregunta, {}).get("numero", 999)):
        if rp.estado != "Respondida_Incorrecta":
            continue
        info = catalogo.get(rp.id_pregunta, {})
        errada = dict(
            numero=info.get("numero"), enunciado=_recorta(rp.pregunta.enunciado if rp.pregunta else ""),
            eligio=_recorta(rp.alternativa_marcada.texto if rp.alternativa_marcada else None, 120),
            correcta=_recorta(rp.alternativa_correcta.texto if rp.alternativa_correcta else None, 120),
            temas=[tema_de[o["id_oa"]] for o in info.get("oas", []) if o["id_oa"] in tema_de])
        nota = (notas or {}).get((rp.id_pregunta, getattr(rp, "id_alternativa_marcada", None)))
        if nota:
            errada["nota_del_docente"] = nota
        erradas.append(errada)
    entrada = dict(
        actividad=nombre_actividad, logro_general=resumen.porcentaje_logro, total_preguntas=resumen.total_preguntas,
        correctas=resumen.total_correctas, incorrectas=resumen.total_incorrectas,
        vistas_sin_responder=resumen.total_descubiertas_sin_responder, no_encontradas=resumen.total_no_encontradas,
        areas=areas, temas=temas, preguntas_incorrectas=erradas,
        observaciones_de_interaccion=_observaciones(indicadores))
    return entrada, referencias


def construir_grupos(resumenes: list[tuple[int, Any]], catalogo: dict) -> dict[str, dict]:
    """Grupos de estudiantes que comparten una dificultad, calculados con reglas (la IA no decide quién está en cada uno).

    Dos clases: quienes eligieron la misma alternativa incorrecta en una pregunta, y quienes quedaron «Por reforzar»
    (< 50 %) en un contenido. Cada grupo necesita al menos MIN_GRUPO personas. Devuelve {ref: dict(que, n, ids, ...)};
    los ids se guardan para mostrárselos al docente y **nunca** viajan al modelo.
    """
    numero = {pid: info.get("numero") for pid, info in catalogo.items()}
    candidatos: list[dict] = []
    por_eleccion: dict[tuple[int, int], dict] = {}
    por_tema: dict[int, dict] = {}
    for id_usuario, resumen in resumenes:
        for rp in resumen.respuestas_pregunta:
            if rp.estado == "Respondida_Incorrecta" and rp.id_alternativa_marcada is not None:
                g = por_eleccion.setdefault((rp.id_pregunta, rp.id_alternativa_marcada), dict(ids=set(), texto=rp.alternativa_marcada.texto if rp.alternativa_marcada else ""))
                g["ids"].add(id_usuario)
        for doa in resumen.desempenos_oa:
            if doa.porcentaje_logro < LOGRO_GRUPO_TEMA:
                g = por_tema.setdefault(doa.id_oa, dict(ids=set(), oa=doa.oa))
                g["ids"].add(id_usuario)
    for (id_pregunta, _), g in por_eleccion.items():
        if len(g["ids"]) >= MIN_GRUPO and numero.get(id_pregunta) is not None:
            candidatos.append(dict(que=f"eligieron la misma alternativa incorrecta en la pregunta {numero[id_pregunta]}: «{_recorta(g['texto'], 80)}»",
                                   n=len(g["ids"]), ids=sorted(g["ids"]), pregunta=numero[id_pregunta]))
    usados: set[str] = set()
    for g in por_tema.values():
        if len(g["ids"]) >= MIN_GRUPO:
            oa = g["oa"]
            tema = _nombre_tema(getattr(oa, "nombre_sencillo", None), getattr(oa, "descripcion", None), getattr(oa, "nivel", None), usados)
            candidatos.append(dict(que=f"tienen logro menor a 50 % en el contenido «{tema}»", n=len(g["ids"]), ids=sorted(g["ids"]), tema=tema))
    candidatos.sort(key=lambda c: -c["n"])
    return {f"g{i + 1}": c for i, c in enumerate(candidatos[:MAX_GRUPOS])}


def construir_entrada_curso(resumen_curso, snapshot, catalogo: dict, indicadores: list[dict], nombre_actividad: str,
                            grupos: dict[str, dict] | None = None, notas: dict | None = None) -> tuple[dict, dict]:
    """Agregados del curso para el prompt. No contiene datos de estudiantes individuales. Devuelve (entrada, referencias)."""
    numero = {pid: info["numero"] for pid, info in catalogo.items()}
    usados: set[str] = set()
    tema_de: dict[int, str] = {}
    referencias: dict[str, dict] = {}
    temas = []
    for doa in resumen_curso.desempenos_oa:
        oa = doa.oa
        tema = _nombre_tema(getattr(oa, "nombre_sencillo", None), getattr(oa, "descripcion", None), getattr(oa, "nivel", None), usados)
        tema_de[doa.id_oa] = tema
        referencias[tema] = dict(codigo=getattr(oa, "codigo", None), nivel=getattr(oa, "nivel", None), nombre=tema)
        temas.append(dict(tema=tema, que_es=getattr(oa, "explicacion_sencilla", None) or "",
                          codigo_oficial=getattr(oa, "codigo", None), nivel=getattr(oa, "nivel", None),
                          descripcion_oficial=_recorta(getattr(oa, "descripcion", None), 200), logro_promedio=doa.promedio_logro))
    areas = [dict(area=de.eje.nombre if de.eje else "Área", logro_promedio=de.promedio_logro) for de in resumen_curso.desempenos_eje]
    preguntas = [dict(numero=numero.get(dp.id_pregunta), enunciado=_recorta(dp.pregunta.enunciado if dp.pregunta else ""),
                      acierto_pct=dp.tasa_acierto_pct, correctas=dp.n_correctas, incorrectas=dp.n_incorrectas,
                      sin_responder=dp.n_no_respondidas,
                      alternativa_incorrecta_mas_elegida=_recorta(dp.distractor_mas_frecuente.texto if dp.distractor_mas_frecuente else None, 120),
                      **({"nota_del_docente": nota} if (nota := (notas or {}).get((dp.id_pregunta, dp.id_distractor_mas_frecuente))) else {}),
                      temas=[tema_de[o["id_oa"]] for o in catalogo.get(dp.id_pregunta, {}).get("oas", []) if o["id_oa"] in tema_de])
                 for dp in sorted(resumen_curso.desempenos_pregunta, key=lambda d: numero.get(d.id_pregunta, 999))]
    entrada = dict(
        actividad=nombre_actividad, estudiantes_considerados=resumen_curso.n_alumnos_considerados,
        estudiantes_matriculados=snapshot.n_matriculados, logro_promedio=resumen_curso.promedio_porcentaje_logro,
        logro_mediana=resumen_curso.mediana_porcentaje_logro,
        distribucion=dict(bajo_50=resumen_curso.n_alumnos_bajo_50, de_50_a_74=resumen_curso.n_alumnos_50_a_74,
                          desde_75=resumen_curso.n_alumnos_75_mas),
        areas=areas, temas=temas, preguntas=preguntas, observaciones_de_interaccion=_observaciones(indicadores),
        grupos=[dict(ref=ref, que=g["que"], n=g["n"]) for ref, g in (grupos or {}).items()])
    return entrada, referencias


# ============================================================================
# Validación de la salida
# ============================================================================

class SalidaInvalida(ValueError):
    """La respuesta del modelo no sirvió. Lleva el consumo de los intentos, que se cobra igual."""

    def __init__(self, mensaje: str, consumo: ConsumoLLM | None = None):
        super().__init__(mensaje)
        self.consumo = consumo or ConsumoLLM()


def contexto_de(entrada: dict, curso: bool) -> dict:
    """Lo que la salida del modelo puede citar, sacado de la propia entrada: logro por tema, preguntas y observaciones."""
    clave = "logro_promedio" if curso else "logro"
    return dict(
        formatos=FORMATOS_CURSO if curso else FORMATOS_ESTUDIANTE, curso=curso,
        logro={t["tema"]: t.get(clave) for t in entrada.get("temas", [])},
        preguntas={p["numero"] for p in entrada.get("preguntas" if curso else "preguntas_incorrectas", []) if p.get("numero") is not None},
        indicadores={o["codigo"] for o in entrada.get("observaciones_de_interaccion", [])},
        grupos={g["ref"] for g in entrada.get("grupos", [])})


_CIFRA = re.compile(r"\d+\s?%|\d+[.,]\d+")


def _texto_corto(crudo: dict, campo: str) -> str:
    valor = crudo.get(campo)
    if not isinstance(valor, str) or not valor.strip() or len(valor.strip()) > MAX_PASO_CLASE:
        raise SalidaInvalida(f"«{campo}» debe ser un texto de hasta {MAX_PASO_CLASE} caracteres.")
    return valor.strip()


def _validar_formato(crudo: dict, tipo: str, temas: list[str], ctx: dict) -> dict:
    """Reglas del formato elegido. Devuelve los campos extra que se guardan con la recomendación."""
    formato = crudo.get("formato")
    if formato not in ctx["formatos"]:
        raise SalidaInvalida(f"Formato no permitido: {formato!r}. Usa uno de {list(ctx['formatos'])}.")
    logros = [ctx["logro"].get(t) for t in temas if ctx["logro"].get(t) is not None]
    if tipo == "refuerzo" and any(v >= UMBRAL_LOGRO for v in logros):
        raise SalidaInvalida("Un «refuerzo» solo puede citar temas con logro menor a 75; los de 75 o más ya están logrados.")
    extra: dict = dict(formato=formato)
    ancla = crudo.get("ancla")
    if ancla is not None:
        if isinstance(ancla, bool) or not isinstance(ancla, int) or ancla not in ctx["preguntas"]:
            raise SalidaInvalida(f"«ancla» {ancla!r} no es el número de una pregunta entregada en los datos.")
        extra["ancla"] = ancla
    if formato in ("error", "dificultad_comun", "revisar_pregunta") and "ancla" not in extra:
        raise SalidaInvalida(f"El formato «{formato}» necesita «ancla» (el número de una pregunta de los datos).")
    if formato in ("logro", "logro_curso"):
        if not logros or any(v < UMBRAL_LOGRO for v in logros):
            raise SalidaInvalida("Un reconocimiento debe citar temas (con su nombre exacto) de logro 75 o más.")
    if formato == "grupo_apoyo":
        if crudo.get("grupo") not in ctx["grupos"]:
            raise SalidaInvalida("«grupo_apoyo» necesita «grupo» = el «ref» de uno de los «grupos» entregados.")
        extra.update(grupo=crudo["grupo"], actividad=_texto_corto(crudo, "actividad"))
    if formato == "sugerencia_clase":
        extra.update({c: _texto_corto(crudo, c) for c in ("objetivo", "actividad", "comprobacion")})
    return extra


def validar_salida(data: Any, tipos: tuple[str, ...], referencias: dict[str, dict], maximo: int,
                   lenguaje_sencillo: bool = False, contexto: dict | None = None) -> list[dict]:
    """Valida y normaliza la respuesta del modelo. Lanza SalidaInvalida ante cualquier irregularidad.

    `referencias` relaciona los nombres de tema permitidos con su objetivo real. Con `lenguaje_sencillo` (estudiantes)
    también se rechaza la jerga del currículo y las frases demasiado largas. Con `contexto` (ver `contexto_de`) se
    exige además un formato válido, que las anclas existan y que los tramos de logro sean coherentes.
    """
    if not isinstance(data, dict) or not isinstance(data.get("recomendaciones"), list):
        raise SalidaInvalida("Falta la lista 'recomendaciones'.")
    items = []
    for crudo in data["recomendaciones"]:
        if not isinstance(crudo, dict):
            raise SalidaInvalida("Una recomendación no es un objeto.")
        tipo, titulo, mensaje = crudo.get("tipo"), crudo.get("titulo"), crudo.get("mensaje")
        if tipo not in tipos:
            raise SalidaInvalida(f"Tipo no permitido: {tipo!r}. «tipo» debe ser uno de {list(tipos)}; el «formato» es otro campo "
                                 f"(por ejemplo, un reconocimiento lleva tipo «practica» y formato «logro»).")
        if not isinstance(titulo, str) or not titulo.strip() or len(titulo.strip()) > MAX_TITULO:
            raise SalidaInvalida("Título vacío o demasiado largo.")
        if not isinstance(mensaje, str) or not mensaje.strip() or len(mensaje.strip()) > MAX_MENSAJE:
            raise SalidaInvalida("Mensaje vacío o demasiado largo.")
        temas = crudo.get("temas", [])
        if not isinstance(temas, list) or not all(isinstance(t, str) for t in temas):
            raise SalidaInvalida("'temas' debe ser una lista de textos.")
        desconocidos = [t for t in temas if t not in referencias]
        if desconocidos:
            raise SalidaInvalida(f"Cita temas que no estaban en los datos: {desconocidos}. Usa el nombre exacto del campo 'tema'.")
        if lenguaje_sencillo:
            problemas = problemas_de_lenguaje(f"{titulo}. {mensaje}")
            if problemas:
                raise SalidaInvalida(f"La recomendación «{titulo.strip()}» {'; '.join(problemas)}.")
        temas = list(dict.fromkeys(temas))
        extra = _validar_formato(crudo, tipo, temas, contexto) if contexto is not None else {}
        if extra.get("formato") in ("diagnostico", "dificultad_comun") and _CIFRA.search(f"{titulo} {mensaje}"):
            raise SalidaInvalida("No escribas porcentajes ni cifras en el texto: la pantalla muestra los datos reales.")
        items.append(dict(tipo=tipo, titulo=titulo.strip(), mensaje=mensaje.strip(), temas=temas, oa_codigos=[], **extra,
                          objetivos=[dict(codigo=referencias[t]["codigo"], nivel=referencias[t]["nivel"], nombre=t) for t in temas]))
    if not items:
        raise SalidaInvalida("La lista de recomendaciones está vacía.")
    if contexto is not None and contexto["curso"] and sum(i["formato"] == "diagnostico" for i in items) > 1:
        raise SalidaInvalida("Solo puede haber un «diagnostico».")
    return items[:maximo]


def generar_items(provider, prompt: str, tipos: tuple[str, ...], referencias: dict[str, dict], maximo: int,
                  lenguaje_sencillo: bool = False, contexto: dict | None = None) -> tuple[list[dict], ConsumoLLM]:
    """Llama al modelo y valida; reintenta una vez ante salida inválida o error del proveedor.

    En el reintento le explica al modelo por qué se rechazó su respuesta. Devuelve el consumo de todos los intentos;
    si falla, la excepción lo lleva en `.consumo`.
    """
    ultimo_error: Exception | None = None
    consumo = ConsumoLLM()
    for intento in range(1, INTENTOS_POR_LLAMADA + 1):
        aviso = (f"\n\nTU RESPUESTA ANTERIOR FUE RECHAZADA: {ultimo_error} Corrígela cumpliendo todas las reglas."
                 if isinstance(ultimo_error, SalidaInvalida) else "")
        try:
            data, usado = provider.generar_json_con_consumo(prompt + aviso)
            consumo.sumar(usado)
            return validar_salida(data, tipos, referencias, maximo, lenguaje_sencillo, contexto), consumo
        except Exception as exc:  # noqa: BLE001 - cualquier fallo del proveedor cuenta como intento fallido
            ultimo_error = exc
            logger.warning("Recomendaciones IA: intento %d/%d fallido: %s", intento, INTENTOS_POR_LLAMADA, exc)
    raise SalidaInvalida(str(ultimo_error), consumo)


# ============================================================================
# Persistencia y lectura
# ============================================================================

def obtener_recomendaciones_ia(db: Session, id_sesion: int, id_usuario: int | None) -> dict | None:
    """Recomendaciones generadas y vigentes para un estudiante (o el curso si id_usuario es None).

    Para el curso (solo lo lee el docente) cada ítem `grupo_apoyo` trae los estudiantes del grupo, resueltos aquí con
    sus nombres; para un estudiante, `valoraciones` trae sus propias respuestas a «¿Te ayudó?».
    """
    stmt = select(RecomendacionIA).where(RecomendacionIA.id_sesion == id_sesion, RecomendacionIA.estado == "generada")
    stmt = stmt.where(RecomendacionIA.id_usuario.is_(None) if id_usuario is None else RecomendacionIA.id_usuario == id_usuario)
    fila = db.scalars(stmt).first()
    if not fila:
        return None
    items = [dict(i) for i in fila.contenido.get("items", [])]
    valoraciones: dict[int, bool] = {}
    if id_usuario is None:
        _agregar_grupos(db, items, fila.contenido.get("grupos", {}))
    else:
        valoraciones = {v.indice_item: v.util for v in db.scalars(select(ValoracionRecomendacion).where(
            ValoracionRecomendacion.id_recomendacion == fila.id, ValoracionRecomendacion.generacion == fila.generado_en,
            ValoracionRecomendacion.id_usuario == id_usuario))}
    return dict(items=items, generado_en=fila.generado_en, modelo=fila.modelo, origen="ia", id_recomendacion=fila.id, valoraciones=valoraciones)


def _agregar_grupos(db: Session, items: list[dict], grupos: dict) -> None:
    """Completa los ítems `grupo_apoyo` con qué comparte el grupo y quiénes lo forman (solo para el docente)."""
    ids = {i for g in grupos.values() for i in g.get("ids", [])}
    nombres = {u.id_usuario: u.nombre_usuario for u in db.scalars(select(Usuario).where(Usuario.id_usuario.in_(ids)))} if ids else {}
    for item in items:
        g = grupos.get(item.get("grupo") or "")
        if g:
            item["grupo_que"] = g["que"]
            item["estudiantes"] = [dict(id_usuario=i, nombre_usuario=nombres[i]) for i in g["ids"] if i in nombres]


def _guardar(db: Session, id_sesion: int, id_usuario: int | None, items: list[dict] | None, tokens: int,
             modelo: str, error: str | None, id_trabajo: int | None, grupos: dict | None = None) -> None:
    """Reemplaza lo anterior si hay resultado nuevo. Un fallo nunca pisa una generación buena previa."""
    stmt = select(RecomendacionIA).where(RecomendacionIA.id_sesion == id_sesion)
    stmt = stmt.where(RecomendacionIA.id_usuario.is_(None) if id_usuario is None else RecomendacionIA.id_usuario == id_usuario)
    previa = db.scalars(stmt).first()
    if items is None and previa is not None and previa.estado == "generada":
        return
    fila = previa or RecomendacionIA(id_sesion=id_sesion, id_usuario=id_usuario)
    fila.contenido = dict(items=items or [], grupos=grupos or {})
    fila.estado = "generada" if items else "fallida"
    fila.error = error
    fila.modelo = modelo
    fila.tokens_usados = tokens
    fila.generado_en = datetime.now(timezone.utc)
    fila.id_trabajo = id_trabajo
    db.add(fila)
    db.commit()


# ============================================================================
# Trabajo en segundo plano
# ============================================================================

def obtener_trabajo_actual(db: Session, id_sesion: int) -> TrabajoRecomendaciones | None:
    return db.scalars(select(TrabajoRecomendaciones).where(TrabajoRecomendaciones.id_sesion == id_sesion)
                      .order_by(TrabajoRecomendaciones.id_trabajo.desc())).first()


def iniciar_trabajo(id_sesion: int, id_usuario: int | None = None) -> TrabajoRecomendaciones:
    """Crea el trabajo y lanza el hilo. Si ya hay uno en progreso para la sesión, lo devuelve sin duplicar.

    `id_usuario`: quién lo pidió; queda en el trabajo y en su costo.
    """
    db = SessionLocal()
    try:
        en_progreso = db.scalars(select(TrabajoRecomendaciones).where(
            TrabajoRecomendaciones.id_sesion == id_sesion, TrabajoRecomendaciones.estado == "en_progreso")).first()
        if en_progreso:
            antiguedad = datetime.now(timezone.utc) - en_progreso.tiempo_inicio
            if antiguedad.total_seconds() < TIEMPO_MAXIMO_TRABAJO_SEG:
                return en_progreso
            # Se perdió el hilo (por ejemplo, el servidor se reinició): se cierra para poder empezar de nuevo.
            en_progreso.estado, en_progreso.tiempo_fin = "error", datetime.now(timezone.utc)
            en_progreso.mensaje = "La generación se interrumpió"
            db.commit()
        trabajo = TrabajoRecomendaciones(id_sesion=id_sesion, id_usuario=id_usuario, estado="en_progreso", mensaje="Preparando los resultados…")
        db.add(trabajo)
        db.commit()
        db.refresh(trabajo)
        threading.Thread(target=_ejecutar, args=(trabajo.id_trabajo, id_sesion), daemon=True,
                         name=f"recomendaciones-ia-{id_sesion}").start()
        return trabajo
    finally:
        db.close()


def _actualizar(db: Session, id_trabajo: int, **campos) -> None:
    trabajo = db.get(TrabajoRecomendaciones, id_trabajo)
    for clave, valor in campos.items():
        setattr(trabajo, clave, valor)
    db.commit()


def _ejecutar(id_trabajo: int, id_sesion: int) -> None:
    db = SessionLocal()
    try:
        sesion = db.get(Sesion, id_sesion)
        snapshot = an_service.recalcular_snapshot_sesion(db, id_sesion)
        provider = get_llm_provider()
        modelo = getattr(provider, "model_name", type(provider).__name__)
        total_consumo = ConsumoLLM()
        por_destinatario = {"estudiante": ConsumoLLM(), "curso": ConsumoLLM(), "nombres_sencillos": ConsumoLLM()}

        # Antes de redactar, cada objetivo necesita su nombre en lenguaje sencillo (se genera una sola vez si falta).
        catalogo = cargar_revision_catalogo(db, snapshot.id_actividad)
        consumo_nombres = asegurar_nombres_sencillos(db, {o["id_oa"] for p in catalogo.values() for o in p["oas"]}, provider)
        total_consumo.sumar(consumo_nombres)
        por_destinatario["nombres_sencillos"].sumar(consumo_nombres)

        nombre_actividad = sesion.actividad.nombre if sesion.actividad else ""
        notas = cargar_notas(db, list(catalogo))
        cohorte = cargar_cohorte(db, snapshot, True)
        filas = cargar_filas_interaccion(db, id_sesion, snapshot.id_actividad,
                                         [(e.id_participacion, e.id_usuario) for e in cohorte])

        tareas: list[tuple[int | None, str, tuple[str, ...], dict, int, bool, dict]] = []
        resumenes: list[tuple[int, Any]] = []
        grupos_curso: dict[str, dict] = {}
        for est in cohorte:
            resumen = an_repo.get_resumen_estudiante_por_participacion(db, est.id_participacion)
            resumenes.append((est.id_usuario, resumen))
            entrada, referencias = construir_entrada_estudiante(
                resumen, catalogo, [], nombre_actividad, notas)
            tareas.append((est.id_usuario, construir_prompt_estudiante(entrada), TIPOS_ESTUDIANTE,
                           referencias, MAX_ITEMS_ESTUDIANTE, True, contexto_de(entrada, False)))
        resumen_curso = an_repo.get_resumen_curso_por_snapshot(db, snapshot.id_snapshot, True)
        if resumen_curso is not None and cohorte:
            grupos_curso = construir_grupos(resumenes, catalogo)
            entrada_curso, referencias_curso = construir_entrada_curso(
                resumen_curso, snapshot, catalogo, [] if (db.get(Sesion, snapshot.id_sesion).grupo_exp or "").strip().upper() == "PAPEL" else [i for i in indicadores_curso(list(filas.values())) if i["bloque"] == "diseno"],
                nombre_actividad, grupos_curso, notas)
            tareas.append((None, construir_prompt_curso(entrada_curso), TIPOS_CURSO,
                           referencias_curso, MAX_ITEMS_CURSO, False, contexto_de(entrada_curso, True)))

        _actualizar(db, id_trabajo, total=len(tareas), mensaje="Redactando recomendaciones…")
        procesados = fallidos = 0

        with ThreadPoolExecutor(max_workers=HILOS_PARALELOS) as pool:
            futuros = {pool.submit(generar_items, provider, prompt, tipos, referencias, maximo, sencillo, contexto): id_usuario
                       for id_usuario, prompt, tipos, referencias, maximo, sencillo, contexto in tareas}
            for futuro in as_completed(futuros):
                id_usuario = futuros[futuro]
                destinatario = "curso" if id_usuario is None else "estudiante"
                try:
                    items, consumo = futuro.result()
                    _guardar(db, id_sesion, id_usuario, items, consumo.total_tokens, modelo, None, id_trabajo,
                             grupos_curso if id_usuario is None else None)
                except Exception as exc:  # noqa: BLE001 - un fallo individual no detiene el lote
                    fallidos += 1
                    consumo = getattr(exc, "consumo", None) or ConsumoLLM()
                    _guardar(db, id_sesion, id_usuario, None, consumo.total_tokens, modelo, str(exc)[:500], id_trabajo)
                total_consumo.sumar(consumo)
                por_destinatario[destinatario].sumar(consumo)
                procesados += 1
                _actualizar(db, id_trabajo, procesados=procesados, fallidos=fallidos)

        trabajo = db.get(TrabajoRecomendaciones, id_trabajo)
        duracion = (datetime.now(timezone.utc) - trabajo.tiempo_inicio).total_seconds() if trabajo.tiempo_inicio else None
        registrar_costo(
            db, tipo="recomendaciones", id_sesion=id_sesion, id_actividad=snapshot.id_actividad,
            id_trabajo_recomendaciones=id_trabajo, id_usuario=trabajo.id_usuario, consumo=total_consumo, modelo=modelo, duracion=duracion,
            metadata={"estudiantes": len(cohorte), "fallidos": fallidos,
                      "por_destinatario": {k: dict(llamadas=v.llamadas, tokens=v.total_tokens, creditos=round(v.creditos, 4))
                                           for k, v in por_destinatario.items()}})

        _actualizar(db, id_trabajo, estado="completado", tiempo_fin=datetime.now(timezone.utc),
                    mensaje="Listo" if not fallidos else f"Listo; {fallidos} sin generar")
    except Exception as exc:  # noqa: BLE001
        logger.exception("Trabajo de recomendaciones IA %s falló", id_trabajo)
        db.rollback()
        _actualizar(db, id_trabajo, estado="error", tiempo_fin=datetime.now(timezone.utc),
                    mensaje="No se pudo completar la generación", error_detalle=str(exc)[:1000])
    finally:
        db.close()
