# app/modules/refuerzo/generador.py
# Generación con IA de una actividad de refuerzo. La IA solo redacta ejercicios nuevos y su resolución: la estructura,
# la aritmética y el formato se verifican aquí (ver verificacion.py) y lo que no pasa se rechaza o se vuelve a pedir.
#
# No entra ningún dato personal al prompt: solo el nivel del estudiante, nombres de temas, enunciados de las
# preguntas originales y —si el estudiante lo pidió— los nombres de sus intereses.
from __future__ import annotations

import json
import logging
import re
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.modules.academico.models import Curso, CursoAnio, Matricula
from app.modules.analytics.exploracion import cargar_revision_catalogo
from app.modules.evaluacion.models import ObjetivoAprendizaje, ResultadosPregunta
from app.modules.ia.costos import registrar_costo
from app.modules.ia.glosario import asegurar_nombres_sencillos
from app.modules.ia.llm_provider import ConsumoLLM, get_llm_provider
from app.modules.ia.service import obtener_perfil_estudiante
from app.modules.refuerzo.models import ActividadRefuerzo, EjercicioRefuerzo
from app.modules.refuerzo.resolucion_modelo import asegurar_modelos
from app.modules.refuerzo.verificacion import EjercicioInvalido, EjercicioValidado, validar_ejercicio

logger = logging.getLogger(__name__)

TAMANO_BLOQUE = 5
HILOS_PARALELOS = 2
INTENTOS_POR_BLOQUE = 2
MAX_INTERESES = 8
MAX_CONTENIDOS_VISTOS = 40
MAX_ENUNCIADO_ORIGEN = 600

PRIORIDAD_ESTADO = {"Respondida_Incorrecta": 0, "Descubierta": 1, "No_Encontrada": 2, "Respondida_Correcta": 3}


# ============================================================================
# Nivel del estudiante
# ============================================================================

_NIVEL = re.compile(r"(\d+)\s*(?:[º°o]|ero|ro|er|do|to|vo)?\s*(b[aá]sico|medio)", re.I)


def nivel_desde_curso(nombre_curso: str | None) -> str | None:
    """'1º Medio A' → '1° Medio'. El nivel no es un campo propio: va escrito dentro del nombre del curso."""
    m = _NIVEL.search(nombre_curso or "")
    if not m:
        return None
    return f"{int(m.group(1))}° {'Básico' if m.group(2).lower().startswith('b') else 'Medio'}"


def indice_nivel(nivel: str | None) -> int | None:
    """Orden de los cursos: 7° Básico = 7, 8° Básico = 8, 1° Medio = 9, 2° Medio = 10…"""
    m = _NIVEL.search(nivel or "")
    if not m:
        return None
    n = int(m.group(1))
    return n if m.group(2).lower().startswith("b") else 8 + n


# ============================================================================
# Qué ejercicios crear (ranuras)
# ============================================================================

def asignar_ranuras(preguntas: list[dict], que_reforzar: str, temas: list[int], cantidad: int) -> list[dict]:
    """Reparte `cantidad` ejercicios entre las preguntas originales.

    Cada pregunta trae: numero, id_oa, tema, estado y enunciado. Primero van las que erró, luego las que vio sin
    responder y las que no encontró. Si hay más ejercicios que preguntas, cada pregunta recibe varias variantes.
    """
    candidatas = [p for p in preguntas if p.get("tema") and p.get("alternativas")]
    if que_reforzar == "elegir_temas":
        candidatas = [p for p in candidatas if p.get("id_oa") in set(temas)]
    candidatas.sort(key=lambda p: (PRIORIDAD_ESTADO.get(p.get("estado"), 3), p["numero"]))
    if que_reforzar == "lo_que_necesito":
        con_dificultad = [p for p in candidatas if PRIORIDAD_ESTADO.get(p.get("estado"), 3) <= 2]
        candidatas = con_dificultad or candidatas  # si acertó todo, se practica toda la actividad
    if not candidatas or cantidad <= 0:
        return []
    base, resto = divmod(cantidad, len(candidatas))
    cuantas = [base + (1 if i < resto else 0) for i in range(len(candidatas))]
    # Se intercalan las preguntas para que las variantes de una misma no queden juntas.
    ranuras, ronda = [], 0
    while len(ranuras) < cantidad:
        for p, n in zip(candidatas, cuantas):
            if n > ronda and len(ranuras) < cantidad:
                ranuras.append(p)
        ronda += 1
    return [dict(n=i, **{k: p[k] for k in ("numero", "id_pregunta", "id_oa", "tema", "enunciado", "alternativas")}, modelo=p.get("modelo"))
            for i, p in enumerate(ranuras, start=1)]


def etiqueta_dificultad(posicion: int, total: int, modo: str) -> str:
    """Dificultad pedida para el ejercicio `posicion` (1-based) de `total`."""
    if modo == "igual":
        return "similar a la pregunta original"
    fraccion = (posicion - 1) / max(total - 1, 1)
    if fraccion < 0.34:
        return "un poco más sencillo que la pregunta original (números más amigables, menos pasos)"
    if fraccion < 0.67:
        return "similar a la pregunta original"
    return "igual de exigente que la pregunta original"


def trocear(ranuras: list[dict], tamano: int = TAMANO_BLOQUE) -> list[list[dict]]:
    """Bloques parejos de hasta `tamano` ranuras (8 → 4 + 4; 10 → 5 + 5)."""
    if not ranuras:
        return []
    bloques = -(-len(ranuras) // tamano)
    por_bloque = -(-len(ranuras) // bloques)
    return [ranuras[i:i + por_bloque] for i in range(0, len(ranuras), por_bloque)]


# ============================================================================
# Prompt
# ============================================================================

_PROMPT = """Eres un profesor de matemática de enseñanza __NIVEL_TXT__ en Chile. Creas ejercicios de refuerzo NUEVOS para UN estudiante, con su resolución paso a paso.

NIVEL DEL ESTUDIANTE: __NIVEL__. Solo puede usar lo que ya aprendió. Contenidos que ya conoce (no uses nada más avanzado ni métodos de cursos posteriores):
__VISTOS__

QUÉ DEBES CREAR: un ejercicio por cada ranura de la lista de más abajo, en el mismo orden. Cada ranura trae la pregunta original en que se basa, su resolución paso a paso ("resolucion_original", cuando existe), el tema y la dificultad pedida.

REGLAS DE LOS EJERCICIOS:
- Cada ejercicio es una RÉPLICA de su pregunta original: el MISMO TIPO de ejercicio, con la misma forma de enunciado y la misma pregunta final (si el original pide simplificar, el tuyo pide simplificar; si pide factorizar, factorizar; si pide el punto de corte de dos rectas, lo mismo), el mismo método de resolución y casi la misma cantidad de pasos que su "resolucion_original". Cambian SOLO los valores (coeficientes y números, de forma notoria: no sumes ni restes 1) __REGLA_CONTEXTO__
- Exactamente 4 alternativas y UNA sola correcta, del mismo tipo que las del original (número, expresión, punto, conjunto…). Las 3 incorrectas deben ser los errores típicos de ESE método: lo que resultaría al equivocarse en alguno de los pasos de la "resolucion_original" (error de signo, operación equivocada, olvidar un paso, no convertir unidades…). No deben repetirse.
- La letra de la alternativa correcta debe variar entre los ejercicios (no siempre la misma).
- Las alternativas son breves y de formato parecido entre sí.
- La dificultad de cada ejercicio es la que dice el campo "dificultad" de su ranura.

REGLAS DE LA RESOLUCIÓN ("pasos"):
- De 3 a 7 pasos, en orden, cada uno corto (una o dos frases, máximo 35 palabras). No numeres los pasos: se numeran solos.
- Habla en plural inclusivo ("calculamos", "multiplicamos"), con palabras de todos los días, y explica el porqué cuando apliques una regla.
- Usa solo métodos y fórmulas que el estudiante ya conoce a su nivel.
- Sigue la misma estructura y el mismo método de la "resolucion_original" de su ranura (los mismos tipos de pasos, en el mismo orden), con los valores nuevos. Si la ranura no trae "resolucion_original", usa el método habitual a su nivel.
- El último paso entrega la respuesta y una comprobación breve.
- Nunca uses códigos ni las palabras "OA", "objetivo de aprendizaje", "eje temático", "indicador", "competencia", "consolidar" ni "transferir".

FORMATO (el texto se muestra con KaTeX):
- Toda la matemática va entre $…$ (en línea) o $$…$$ (en bloque), por ejemplo $\\frac{3}{4}$ o $12 \\cdot 5$.
- El dinero se escribe siempre con \\$ delante, por ejemplo \\$25\\,000. El porcentaje, con \\%, por ejemplo 15\\%.
- Dentro de una fórmula el decimal se escribe {,} (por ejemplo $0{,}25$); fuera de una fórmula, con coma normal (por ejemplo 28,8). Los miles se separan con \\,.

CÁLCULO: en "calculo" escribe una expresión aritmética que dé exactamente el valor numérico de la alternativa correcta, usando solo números con punto decimal, + - * / ** , paréntesis y sqrt(). Ejemplo: "(45 - 38) * 24". Es obligatorio cuando la respuesta es un número; si la respuesta no es un número, pon null.

CÁLCULO SIMBÓLICO: cuando la respuesta NO es un número (expresión con letras, factorización, punto, conjunto, función…), en "calculo_simbolico" escribe CÓMO se calcula la respuesta, usando solo estas funciones: simplify, factor, expand, cancel, together, apart, solve, Eq, sqrt, Abs, Rational, FiniteSet, Tuple. Las variables son letras sueltas (x, y…); se multiplica con * y las potencias van con **. Ejemplos: "simplify((12*x**3)/(18*x))", "factor(x**2 + 11*x + 28)", "solve([Eq(y, 3*x - 2), Eq(y, -2*x + 8)], [x, y])" (da el punto (x, y)), "FiniteSet(1, 4, 7, 10)". Parte SIEMPRE de los datos de tu enunciado, no de la respuesta que quieres. En "alternativas_sympy" escribe las 4 alternativas en esa misma notación y en el mismo orden (un punto como "(2, 4)", un conjunto como "{1, 4, 7}", una factorización como "(x + 4)*(x + 7)"); null solo para una alternativa incorrecta que no se pueda escribir, nunca para la correcta. Se ejecutará tu cálculo: debe dar exactamente la alternativa correcta y ninguna otra. Si la respuesta es un número, pon ambos campos en null.

RESPONDE SOLO con un objeto JSON con esta forma, con un elemento por ranura y el mismo "n":
{"ejercicios": [{"n": 1, "enunciado": "...", "alternativas": ["...", "...", "...", "..."], "correcta": "B", "pasos": ["...", "..."], "calculo": "...", "calculo_simbolico": null, "alternativas_sympy": null}]}

RANURAS (JSON):
__RANURAS__
__CORRECCIONES__"""

_REGLA_CONTEXTO = {
    "cotidiano": ("y cambia también la situación (usa contextos cotidianos variados: compras, deporte, cocina, transporte, tiempo libre…). "
                  "El contexto debe ser natural y parte del problema, nunca una frase decorativa del tipo «una persona usa la expresión…». "
                  "Si el original es puramente simbólico (sin historia), puedes plantearlo en una situación natural (por ejemplo, de áreas y medidas) "
                  "solo si conservas exactamente la misma operación pedida y la misma forma de las alternativas; si no calza, déjalo simbólico."),
    "sin_contexto": "y plantéalo SIN historia ni contexto: un ejercicio directo, con las cantidades y operaciones expresadas de forma matemática.",
    "intereses": "y cambia también la situación usando los intereses del estudiante de forma natural y variada: __INTERESES__. No fuerces un interés si no calza con la matemática.",
}


def construir_prompt(*, nivel: str | None, vistos: list[str], ranuras: list[dict], contexto: str,
                     intereses: list[str], dificultad: str, total: int, correcciones: dict[int, str] | None = None) -> str:
    regla = _REGLA_CONTEXTO["intereses" if contexto == "intereses" and intereses else
                            ("sin_contexto" if contexto == "sin_contexto" else "cotidiano")]
    regla = regla.replace("__INTERESES__", ", ".join(intereses))
    datos = []
    for r in ranuras:
        ranura = dict(n=r["n"], dificultad=etiqueta_dificultad(r["posicion"], total, dificultad), tema=r["tema"],
                      pregunta_original=dict(enunciado=r["enunciado"][:MAX_ENUNCIADO_ORIGEN],
                                             alternativas=[a["texto"] for a in r["alternativas"]],
                                             correcta=next((a["texto"] for a in r["alternativas"] if a["es_correcta"]), None)))
        if r.get("modelo"):
            ranura["resolucion_original"] = r["modelo"]["pasos"]      # paso a paso del docente (o el redactado por la IA)
        datos.append(ranura)
    texto_correcciones = ""
    if correcciones:
        lineas = "\n".join(f"- ejercicio n={n}: {motivo}" for n, motivo in sorted(correcciones.items()))
        texto_correcciones = f"\nTU RESPUESTA ANTERIOR TUVO PROBLEMAS. Vuelve a escribir SOLO estos ejercicios, corrigiéndolos:\n{lineas}\n"
    return (_PROMPT
            .replace("__NIVEL_TXT__", "media" if nivel and "Medio" in nivel else "básica")
            .replace("__NIVEL__", nivel or "enseñanza media")
            .replace("__VISTOS__", "\n".join(f"- {v}" for v in vistos) or "- (no se dispone de la lista; usa solo contenidos propios del nivel)")
            .replace("__REGLA_CONTEXTO__", regla)
            .replace("__RANURAS__", json.dumps(datos, ensure_ascii=False, separators=(",", ":")))
            .replace("__CORRECCIONES__", texto_correcciones))


# ============================================================================
# Validación de un bloque
# ============================================================================

def validar_bloque(data, ranuras: list[dict]) -> tuple[dict[int, EjercicioValidado], dict[int, str]]:
    """Valida lo que devolvió la IA para un bloque. Devuelve (válidos por n, motivo de rechazo por n)."""
    esperados = {r["n"]: r for r in ranuras}
    validos: dict[int, EjercicioValidado] = {}
    errores: dict[int, str] = {}
    lista = data.get("ejercicios") if isinstance(data, dict) else None
    if not isinstance(lista, list):
        return {}, {n: "La respuesta no trae la lista 'ejercicios'." for n in esperados}
    vistos: set[int] = set()
    for crudo in lista:
        n = crudo.get("n") if isinstance(crudo, dict) else None
        if not isinstance(n, int) or n not in esperados or n in vistos:
            continue
        vistos.add(n)
        try:
            ranura = esperados[n]
            correcta_original = next((a["texto"] for a in ranura["alternativas"] if a["es_correcta"]), None)
            validos[n] = validar_ejercicio(
                crudo, enunciado_original=ranura["enunciado"], alternativas_original=[correcta_original] if correcta_original else None,
                pasos_modelo=len(ranura["modelo"]["pasos"]) if ranura.get("modelo") else None, exigir_verificacion=True)
        except EjercicioInvalido as exc:
            errores[n] = str(exc)
    for n in esperados:
        if n not in validos and n not in errores:
            errores[n] = "Falta este ejercicio en la respuesta."
    return validos, errores


def generar_bloque(provider, ranuras: list[dict], **opciones) -> tuple[dict[int, EjercicioValidado], dict[int, str], ConsumoLLM, int]:
    """Pide un bloque a la IA y reintenta solo las ranuras rechazadas. Devuelve (válidos, rechazos finales, consumo, reintentos)."""
    validos: dict[int, EjercicioValidado] = {}
    pendientes = list(ranuras)
    correcciones: dict[int, str] | None = None
    consumo, reintentos, errores = ConsumoLLM(), 0, {}
    for intento in range(1, INTENTOS_POR_BLOQUE + 1):
        prompt = construir_prompt(ranuras=pendientes, correcciones=correcciones, **opciones)
        try:
            data, usado = provider.generar_json_con_consumo(prompt)
            consumo.sumar(usado)
            nuevos, errores = validar_bloque(data, pendientes)
        except Exception as exc:  # noqa: BLE001 - un fallo del proveedor cuenta como intento fallido
            logger.warning("Refuerzo: intento %d/%d del bloque falló: %s", intento, INTENTOS_POR_BLOQUE, exc)
            nuevos, errores = {}, {r["n"]: f"Error al generar: {exc}" for r in pendientes}
        validos.update(nuevos)
        pendientes = [r for r in pendientes if r["n"] not in validos]
        if not pendientes:
            return validos, {}, consumo, reintentos
        correcciones = {n: errores.get(n, "Falta este ejercicio.") for n in (r["n"] for r in pendientes)}
        reintentos += 1
    return validos, {n: errores.get(n, "Falta este ejercicio.") for n in (r["n"] for r in pendientes)}, consumo, reintentos - 1


# ============================================================================
# Orquestación (hilo en segundo plano)
# ============================================================================

def _nivel_del_estudiante(db: Session, id_usuario: int) -> str | None:
    nombre = db.scalars(
        select(Curso.curso).join(CursoAnio, CursoAnio.id_curso == Curso.id_curso)
        .join(Matricula, Matricula.id_curso_anio == CursoAnio.id_curso_anio)
        .where(Matricula.id_usuario == id_usuario, Matricula.activa.is_(True))
        .order_by(CursoAnio.anio.desc()).limit(1)).first()
    return nivel_desde_curso(nombre)


def _contenidos_vistos(db: Session, nivel: str | None) -> list[str]:
    """Nombres de los contenidos del nivel del estudiante y anteriores: el límite de los métodos que puede usar."""
    tope = indice_nivel(nivel)
    nombres = []
    for oa in db.scalars(select(ObjetivoAprendizaje).order_by(ObjetivoAprendizaje.id_oa)):
        idx = indice_nivel(oa.nivel)
        if tope is not None and idx is not None and idx > tope:
            continue
        nombre = oa.nombre_sencillo or (oa.descripcion or "")[:80].strip()
        if nombre and nombre not in nombres:
            nombres.append(nombre)
    return nombres[:MAX_CONTENIDOS_VISTOS]


def _intereses(db: Session, id_usuario: int) -> list[str]:
    """Solo los nombres de lo que le gusta (categoría y detalle); nunca el número de estudiante ni el nombre de la persona."""
    perfil = obtener_perfil_estudiante(db, id_usuario)
    nombres = []
    for cat in perfil["categorias"]:
        nombres.extend(d["nombre_detalle"] for d in cat["detalles"])
        if not cat["detalles"]:
            nombres.append(cat["nombre_categoria"])
    return list(dict.fromkeys(n for n in nombres if n))[:MAX_INTERESES]


def preparar_fuentes(db: Session, act: ActividadRefuerzo) -> list[dict]:
    """Las preguntas de la actividad original con el estado en que las dejó el estudiante y el nombre sencillo de su tema."""
    catalogo = cargar_revision_catalogo(db, act.id_actividad_origen)
    estados = {r.id_pregunta: r.estado for r in db.scalars(
        select(ResultadosPregunta).where(ResultadosPregunta.id_participacion == act.id_participacion_origen))}
    fuentes = []
    for id_pregunta, p in catalogo.items():
        oa = p["oas"][0] if p["oas"] else None
        tema = (oa.get("nombre_sencillo") or (oa["descripcion"][:60] if oa else None)) if oa else None
        fuentes.append(dict(numero=p["numero"], id_pregunta=id_pregunta, id_oa=oa["id_oa"] if oa else None, tema=tema,
                            estado=estados.get(id_pregunta, "No_Encontrada"), enunciado=p["enunciado"],
                            alternativas=p["alternativas"]))
    return fuentes


def generar_actividad(id_actividad_refuerzo: int, provider=None) -> None:
    """Genera los ejercicios de una actividad de refuerzo. Deja la actividad `lista` o, si no se pudo, `error`."""
    inicio = datetime.now(timezone.utc)
    db = SessionLocal()
    consumo = ConsumoLLM()
    contexto_costo: dict = {}
    try:
        act = db.get(ActividadRefuerzo, id_actividad_refuerzo)
        if act is None or act.estado != "generando":
            return
        provider = provider or get_llm_provider()
        modelo = getattr(provider, "model_name", type(provider).__name__)
        # Se guarda aparte para poder registrar el costo aunque la generación falle más adelante.
        contexto_costo = dict(id_sesion=act.id_sesion_origen, id_actividad=act.id_actividad_origen,
                              id_actividad_refuerzo=act.id, id_usuario=act.id_usuario, modelo=modelo)
        cfg = act.config

        # Todos los temas de la actividad necesitan su nombre sencillo antes de armar los ejercicios.
        catalogo = cargar_revision_catalogo(db, act.id_actividad_origen)
        consumo.sumar(asegurar_nombres_sencillos(db, {o["id_oa"] for p in catalogo.values() for o in p["oas"]}, provider))

        fuentes = preparar_fuentes(db, act)
        ranuras = asignar_ranuras(fuentes, cfg["que_reforzar"], cfg.get("temas", []), cfg["cantidad"])
        if not ranuras:
            raise ValueError("No hay preguntas de la actividad original que se puedan reforzar con estas opciones.")
        # Paso a paso de cada pregunta original: el del docente o, si falta, uno que la IA redacta (una sola vez) y se guarda.
        modelos, consumo_modelos = asegurar_modelos(db, catalogo, [r["id_pregunta"] for r in ranuras], provider)
        consumo.sumar(consumo_modelos)
        for r in ranuras:
            r["modelo"] = modelos.get(r["id_pregunta"])
        for i, r in enumerate(ranuras, start=1):
            r["posicion"] = i

        opciones = dict(
            nivel=act.nivel_estudiante, vistos=_contenidos_vistos(db, act.nivel_estudiante),
            contexto=cfg["contexto"], intereses=_intereses(db, act.id_usuario) if cfg["contexto"] == "intereses" else [],
            dificultad=cfg["dificultad"], total=len(ranuras))

        validos: dict[int, EjercicioValidado] = {}
        rechazos: dict[int, str] = {}
        reintentos = 0
        bloques = trocear(ranuras)
        with ThreadPoolExecutor(max_workers=HILOS_PARALELOS) as pool:
            for v, e, c, r in pool.map(lambda b: generar_bloque(provider, b, **opciones), bloques):
                validos.update(v)
                rechazos.update(e)
                consumo.sumar(c)
                reintentos += r

        # Se entrega la actividad si salió al menos la mitad de lo pedido; si no, se informa el error.
        if len(validos) * 2 < len(ranuras):
            raise ValueError(f"Solo se pudieron generar {len(validos)} de {len(ranuras)} ejercicios. Inténtalo de nuevo.")

        por_n = {r["n"]: r for r in ranuras}
        for numero, n in enumerate(sorted(validos), start=1):
            ej, fuente = validos[n], por_n[n]
            act.ejercicios.append(EjercicioRefuerzo(
                numero=numero, id_pregunta_origen=fuente["id_pregunta"], id_oa=fuente["id_oa"], tema=fuente["tema"],
                enunciado=ej.enunciado, alternativas=ej.alternativas, pasos=ej.pasos,
                verificado_numericamente=ej.verificado_numericamente))
        act.total = len(validos)
        act.modelo = modelo
        act.tokens_usados = consumo.total_tokens
        act.estado = "lista"
        act.config = {**cfg, "generados": len(validos), "pedidos": len(ranuras),
                      "sin_modelo": sorted({r["numero"] for r in ranuras if not r.get("modelo")}),
                      "modelo_docente": sorted({r["numero"] for r in ranuras if (r.get("modelo") or {}).get("origen") == "docente"})}
        db.commit()

        _registrar_costo(db, consumo, contexto_costo, inicio,
                         {"ejercicios_pedidos": len(ranuras), "ejercicios_generados": len(validos), "modelos_ia_nuevos": consumo_modelos.llamadas,
                          "reintentos": reintentos, "bloques": len(bloques)})
    except Exception as exc:  # noqa: BLE001
        logger.exception("Refuerzo %s: la generación falló", id_actividad_refuerzo)
        db.rollback()
        act = db.get(ActividadRefuerzo, id_actividad_refuerzo)
        if act is not None:
            act.estado = "error"
            act.error = str(exc)[:1000]
            db.commit()
        # La IA ya se usó aunque no haya salido una actividad: el gasto igual queda registrado.
        _registrar_costo(db, consumo, contexto_costo, inicio, {"fallo": str(exc)[:300]})
    finally:
        db.close()


def _registrar_costo(db: Session, consumo: ConsumoLLM, contexto: dict, inicio: datetime, metadata: dict) -> None:
    """Deja el consumo en ia.registro_costos_actividad. Nunca debe tirar abajo la actividad ni ocultar el error original."""
    if not contexto or contexto.get("id_sesion") is None or consumo.llamadas == 0:
        return
    try:
        registrar_costo(db, tipo="refuerzo", consumo=consumo, duracion=(datetime.now(timezone.utc) - inicio).total_seconds(),
                        metadata=metadata, **contexto)
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        logger.error("Refuerzo %s: no se pudo registrar el costo: %s", contexto.get("id_actividad_refuerzo"), exc)


def iniciar_generacion(id_actividad_refuerzo: int) -> None:
    """Lanza la generación en un hilo de fondo; el estudiante consulta el estado de la actividad."""
    threading.Thread(target=generar_actividad, args=(id_actividad_refuerzo,), daemon=True,
                     name=f"refuerzo-{id_actividad_refuerzo}").start()
