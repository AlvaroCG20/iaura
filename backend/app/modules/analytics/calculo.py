# app/modules/analytics/calculo.py
"""
Motor de cálculo puro para la analítica del estudiante y del curso.
Funciones deterministas, sin efectos secundarios, 100% testeables en memoria.
"""
from __future__ import annotations

import math
import statistics
from dataclasses import dataclass, field
from typing import Literal


NivelLogro = Literal["Logrado", "Medio", "Por_Reforzar"]


def clasificar_nivel_logro(pct: float) -> NivelLogro:
    """
    Clasificación pedagógica estándar:
    - Logrado: >= 75%
    - Medio: 50% a 74.99%
    - Por reforzar: < 50%
    """
    if pct >= 75.0:
        return "Logrado"
    if pct >= 50.0:
        return "Medio"
    return "Por_Reforzar"



@dataclass(frozen=True)
class EstudianteInput:
    """Datos brutos de una participación que ingresó a la sesión."""
    id_participacion: int
    id_usuario: int
    finalizo: bool
    tiempo_total_seg: float | None
    # mapeo id_pregunta -> dict con:
    # estado: "Respondida_Correcta" | "Respondida_Incorrecta" | "Descubierta" | "No_Encontrada"
    # id_alternativa_marcada: int | None
    # aperturas: int
    # intentos_respuesta: int
    respuestas: dict[int, dict] = field(default_factory=dict)


@dataclass(frozen=True)
class CatalogoActividad:
    """Estructura de la actividad necesaria para el cálculo."""
    id_actividad: int
    ids_preguntas: list[int]
    # id_pregunta -> id_alternativa_correcta
    alternativas_correctas: dict[int, int]
    # id_pregunta -> list[id_eje]
    pregunta_ejes: dict[int, list[int]]
    # id_pregunta -> list[id_oa]
    pregunta_oas: dict[int, list[int]]


@dataclass
class ResumenEstudianteCalculado:
    id_participacion: int
    id_usuario: int
    finalizo: bool
    puntaje: int
    total_preguntas: int
    porcentaje_logro: float
    tiempo_total_seg: float | None
    total_correctas: int
    total_incorrectas: int
    total_descubiertas_sin_responder: int
    total_no_encontradas: int
    elegible_modo_no: bool
    cobertura_pct: float
    precision_pct: float
    # id_eje -> dict(n_preguntas, n_correctas, pct, nivel)
    desempeno_eje: dict[int, dict]
    # id_oa -> dict(n_preguntas, n_correctas, pct, nivel)
    desempeno_oa: dict[int, dict]
    # id_pregunta -> dict(estado, marcada, correcta, es_correcta, aperturas, intentos_respuesta)
    respuestas_pregunta: dict[int, dict]
    detalle: dict


@dataclass
class ResumenCursoCalculado:
    incluye_no_finalizados: bool
    n_alumnos_considerados: int
    promedio_puntaje: float
    promedio_porcentaje_logro: float
    mediana_porcentaje_logro: float
    desviacion_estandar_logro: float
    min_porcentaje_logro: float
    max_porcentaje_logro: float
    promedio_tiempo_seg: float
    n_alumnos_bajo_50: int
    n_alumnos_50_a_74: int
    n_alumnos_75_mas: int
    # id_eje -> dict(promedio_logro, desviacion_logro, n_alumnos)
    desempeno_eje: dict[int, dict]
    # id_oa -> dict(promedio_logro, desviacion_logro, n_alumnos)
    desempeno_oa: dict[int, dict]
    # id_pregunta -> dict(tasa_acierto_pct, n_correctas, n_incorrectas, n_no_respondidas,
    #                     id_distractor_mas_frecuente, promedio_aperturas, promedio_intentos_respuesta)
    desempeno_pregunta: dict[int, dict]
    detalle: dict


# ============================================================================
# CÁLCULO INDIVIDUAL DEL ESTUDIANTE
# ============================================================================

def calcular_estudiante(
    est: EstudianteInput, catalogo: CatalogoActividad
) -> ResumenEstudianteCalculado:
    total_preguntas = len(catalogo.ids_preguntas)

    # Si no finalizó (abandonó o sigue abierta sin entrega), cuenta 0 en todo
    if not est.finalizo:
        # Inicializar respuestas como No_Encontrada
        respuestas_pregunta = {}
        for id_p in catalogo.ids_preguntas:
            corr = catalogo.alternativas_correctas.get(id_p)
            respuestas_pregunta[id_p] = {
                "estado": "No_Encontrada",
                "id_alternativa_marcada": None,
                "id_alternativa_correcta": corr,
                "es_correcta": False,
                "cantidad_aperturas": 0,
                "cantidad_intentos_respuesta": 0,
            }
        desempeno_eje = _calcular_desempeno_agrupado(catalogo.pregunta_ejes, respuestas_pregunta)
        desempeno_oa = _calcular_desempeno_agrupado(catalogo.pregunta_oas, respuestas_pregunta)

        return ResumenEstudianteCalculado(
            id_participacion=est.id_participacion,
            id_usuario=est.id_usuario,
            finalizo=False,
            puntaje=0,
            total_preguntas=total_preguntas,
            porcentaje_logro=0.0,
            tiempo_total_seg=est.tiempo_total_seg,
            total_correctas=0,
            total_incorrectas=0,
            total_descubiertas_sin_responder=0,
            total_no_encontradas=total_preguntas,
            elegible_modo_no=False,
            cobertura_pct=0.0,
            precision_pct=0.0,
            desempeno_eje=desempeno_eje,
            desempeno_oa=desempeno_oa,
            respuestas_pregunta=respuestas_pregunta,
            detalle={"motivo": "no_finalizo"},
        )

    # Estudiante que sí finalizó
    n_correctas = 0
    n_incorrectas = 0
    n_descubiertas = 0
    n_no_encontradas = 0

    respuestas_pregunta = {}
    for id_p in catalogo.ids_preguntas:
        corr = catalogo.alternativas_correctas.get(id_p)
        info = est.respuestas.get(id_p, {})
        estado = info.get("estado", "No_Encontrada")
        marcada = info.get("id_alternativa_marcada")
        aperturas = int(info.get("aperturas", 0))
        intentos = int(info.get("intentos_respuesta", 0))

        es_corr = (estado == "Respondida_Correcta") or (
            marcada is not None and corr is not None and marcada == corr
        )
        if es_corr:
            estado = "Respondida_Correcta"
            n_correctas += 1
        elif estado in ("Respondida", "Respondida_Incorrecta") or (marcada is not None and not es_corr):
            estado = "Respondida_Incorrecta"
            n_incorrectas += 1
        elif estado == "Descubierta":
            n_descubiertas += 1
        else:
            estado = "No_Encontrada"
            n_no_encontradas += 1

        respuestas_pregunta[id_p] = {
            "estado": estado,
            "id_alternativa_marcada": marcada,
            "id_alternativa_correcta": corr,
            "es_correcta": es_corr,
            "cantidad_aperturas": aperturas,
            "cantidad_intentos_respuesta": intentos,
        }

    puntaje = n_correctas  # 1 punto por pregunta
    pct_logro = round((n_correctas / total_preguntas * 100.0), 2) if total_preguntas > 0 else 0.0

    # Cobertura: descubiertas + respondidas sobre total
    encontradas = n_correctas + n_incorrectas + n_descubiertas
    cobertura_pct = round((encontradas / total_preguntas * 100.0), 2) if total_preguntas > 0 else 0.0

    # Precisión: correctas sobre respondidas
    total_respondidas = n_correctas + n_incorrectas
    precision_pct = round((n_correctas / total_respondidas * 100.0), 2) if total_respondidas > 0 else 0.0

    # Regla MODO "NO": No incluir si tiene al menos 1 No_Encontrada
    elegible_modo_no = (n_no_encontradas == 0)

    desempeno_eje = _calcular_desempeno_agrupado(catalogo.pregunta_ejes, respuestas_pregunta)
    desempeno_oa = _calcular_desempeno_agrupado(catalogo.pregunta_oas, respuestas_pregunta)

    # Identificar fortalezas y debilidades
    fortalezas_eje = [
        id_e for id_e, d in desempeno_eje.items() if d["nivel_logro"] == "Logrado"
    ]
    por_reforzar_eje = [
        id_e for id_e, d in desempeno_eje.items() if d["nivel_logro"] == "Por_Reforzar"
    ]

    detalle = {
        "fortalezas_ejes": fortalezas_eje,
        "por_reforzar_ejes": por_reforzar_eje,
        "nivel_logro_general": clasificar_nivel_logro(pct_logro),
    }

    return ResumenEstudianteCalculado(
        id_participacion=est.id_participacion,
        id_usuario=est.id_usuario,
        finalizo=True,
        puntaje=puntaje,
        total_preguntas=total_preguntas,
        porcentaje_logro=pct_logro,
        tiempo_total_seg=est.tiempo_total_seg,
        total_correctas=n_correctas,
        total_incorrectas=n_incorrectas,
        total_descubiertas_sin_responder=n_descubiertas,
        total_no_encontradas=n_no_encontradas,
        elegible_modo_no=elegible_modo_no,
        cobertura_pct=cobertura_pct,
        precision_pct=precision_pct,
        desempeno_eje=desempeno_eje,
        desempeno_oa=desempeno_oa,
        respuestas_pregunta=respuestas_pregunta,
        detalle=detalle,
    )


def _calcular_desempeno_agrupado(
    agrupacion: dict[int, list[int]], respuestas_pregunta: dict[int, dict]
) -> dict[int, dict]:
    """
    Agrupa el desempeño por id de categoría (eje u oa).
    agrupacion: id_pregunta -> list[id_grupo]
    """
    preguntas_por_grupo: dict[int, list[int]] = {}
    for id_p, grupos in agrupacion.items():
        for g in grupos:
            preguntas_por_grupo.setdefault(g, []).append(id_p)

    resultado = {}
    for g, p_list in preguntas_por_grupo.items():
        total_g = len(p_list)
        correctas_g = sum(
            1 for p in p_list if respuestas_pregunta.get(p, {}).get("es_correcta")
        )
        pct = round((correctas_g / total_g * 100.0), 2) if total_g > 0 else 0.0
        resultado[g] = {
            "n_preguntas": total_g,
            "n_correctas": correctas_g,
            "porcentaje_logro": pct,
            "nivel_logro": clasificar_nivel_logro(pct),
        }
    return resultado


# ============================================================================
# CÁLCULO GRUPAL DEL CURSO
# ============================================================================

def calcular_resumen_curso(
    estudiantes_calculados: list[ResumenEstudianteCalculado],
    catalogo: CatalogoActividad,
    incluye_no_finalizados: bool,
) -> ResumenCursoCalculado:
    """
    Calcula el agregado a nivel de curso para un modo específico:
    - incluye_no_finalizados=True: considera a todos los que enviaron la actividad.
    - incluye_no_finalizados=False: además exige haber descubierto TODAS las preguntas
      (elegible_modo_no=True).
    Quien no envió la actividad (cerró el juego sin entregar) no deja información de su
    desempeño: se trata igual que quien nunca ingresó y no entra en ninguno de los dos modos.
    """
    enviaron = [e for e in estudiantes_calculados if e.finalizo]
    if incluye_no_finalizados:
        seleccionados = enviaron
    else:
        seleccionados = [e for e in enviaron if e.elegible_modo_no]

    n = len(seleccionados)
    if n == 0:
        return _resumen_curso_vacio(incluye_no_finalizados, catalogo)

    logros = [e.porcentaje_logro for e in seleccionados]
    puntajes = [float(e.puntaje) for e in seleccionados]
    tiempos = [e.tiempo_total_seg for e in seleccionados if e.tiempo_total_seg is not None]

    prom_logro = round(statistics.mean(logros), 2)
    med_logro = round(statistics.median(logros), 2)
    desv_logro = round(statistics.stdev(logros), 2) if n > 1 else 0.0
    min_logro = round(min(logros), 2)
    max_logro = round(max(logros), 2)

    prom_puntaje = round(statistics.mean(puntajes), 2)
    prom_tiempo = round(statistics.mean(tiempos), 2) if tiempos else 0.0

    n_bajo_50 = sum(1 for x in logros if x < 50.0)
    n_50_74 = sum(1 for x in logros if 50.0 <= x < 75.0)
    n_75_mas = sum(1 for x in logros if x >= 75.0)

    # Desempeño por eje a nivel curso: promedio de los % de logro de cada alumno
    desempeno_eje = _promediar_dimension(
        [e.desempeno_eje for e in seleccionados]
    )

    # Desempeño por OA a nivel curso
    desempeno_oa = _promediar_dimension(
        [e.desempeno_oa for e in seleccionados]
    )

    # Análisis por pregunta (ítems)
    desempeno_pregunta = _calcular_analisis_preguntas(
        seleccionados, catalogo.ids_preguntas, catalogo.alternativas_correctas
    )

    # Identificar ejes más débiles del curso
    ejes_ordenados = sorted(
        desempeno_eje.items(), key=lambda item: item[1]["promedio_logro"]
    )
    ejes_debiles = [id_e for id_e, d in ejes_ordenados if d["promedio_logro"] < 50.0]

    detalle = {
        "ejes_debiles_curso": ejes_debiles,
        "distribucion_cuartiles": {
            "p25": round(statistics.quantiles(logros, n=4)[0], 2) if n >= 4 else min_logro,
            "p50": med_logro,
            "p75": round(statistics.quantiles(logros, n=4)[2], 2) if n >= 4 else max_logro,
        },
    }

    return ResumenCursoCalculado(
        incluye_no_finalizados=incluye_no_finalizados,
        n_alumnos_considerados=n,
        promedio_puntaje=prom_puntaje,
        promedio_porcentaje_logro=prom_logro,
        mediana_porcentaje_logro=med_logro,
        desviacion_estandar_logro=desv_logro,
        min_porcentaje_logro=min_logro,
        max_porcentaje_logro=max_logro,
        promedio_tiempo_seg=prom_tiempo,
        n_alumnos_bajo_50=n_bajo_50,
        n_alumnos_50_a_74=n_50_74,
        n_alumnos_75_mas=n_75_mas,
        desempeno_eje=desempeno_eje,
        desempeno_oa=desempeno_oa,
        desempeno_pregunta=desempeno_pregunta,
        detalle=detalle,
    )


def _promediar_dimension(listas_desempeno: list[dict[int, dict]]) -> dict[int, dict]:
    """Promedia el % de logro de cada estudiante para cada categoría (eje u OA)."""
    valores_por_id: dict[int, list[float]] = {}
    for d in listas_desempeno:
        for cat_id, info in d.items():
            valores_por_id.setdefault(cat_id, []).append(info["porcentaje_logro"])

    resultado = {}
    for cat_id, valores in valores_por_id.items():
        n_al = len(valores)
        prom = round(statistics.mean(valores), 2) if n_al > 0 else 0.0
        desv = round(statistics.stdev(valores), 2) if n_al > 1 else 0.0
        resultado[cat_id] = {
            "promedio_logro": prom,
            "desviacion_logro": desv,
            "n_alumnos": n_al,
        }
    return resultado


def _calcular_analisis_preguntas(
    estudiantes: list[ResumenEstudianteCalculado],
    ids_preguntas: list[int],
    alternativas_correctas: dict[int, int],
) -> dict[int, dict]:
    n = len(estudiantes)
    analisis: dict[int, dict] = {}

    for id_p in ids_preguntas:
        corr = alternativas_correctas.get(id_p)
        n_correctas = 0
        n_incorrectas = 0
        n_no_resp = 0
        distractores: dict[int, int] = {}
        aperturas_lista: list[int] = []
        intentos_lista: list[int] = []

        for e in estudiantes:
            r = e.respuestas_pregunta.get(id_p, {})
            aperturas_lista.append(r.get("cantidad_aperturas", 0))
            intentos_lista.append(r.get("cantidad_intentos_respuesta", 0))

            if r.get("es_correcta"):
                n_correctas += 1
            else:
                marcada = r.get("id_alternativa_marcada")
                if marcada is not None:
                    n_incorrectas += 1
                    distractores[marcada] = distractores.get(marcada, 0) + 1
                else:
                    n_no_resp += 1

        tasa_acierto = round((n_correctas / n * 100.0), 2) if n > 0 else 0.0
        distractor_top = None
        if distractores:
            distractor_top = max(distractores.items(), key=lambda x: x[1])[0]

        analisis[id_p] = {
            "tasa_acierto_pct": tasa_acierto,
            "n_correctas": n_correctas,
            "n_incorrectas": n_incorrectas,
            "n_no_respondidas": n_no_resp,
            "id_distractor_mas_frecuente": distractor_top,
            "promedio_aperturas": round(statistics.mean(aperturas_lista), 2) if aperturas_lista else 0.0,
            "promedio_intentos_respuesta": round(statistics.mean(intentos_lista), 2) if intentos_lista else 0.0,
        }

    return analisis


def _resumen_curso_vacio(
    incluye_no_finalizados: bool, catalogo: CatalogoActividad
) -> ResumenCursoCalculado:
    """Retorna un objeto neutro cuando no hay alumnos elegibles."""
    desempeno_eje = {}
    for id_e in set(e for ejes in catalogo.pregunta_ejes.values() for e in ejes):
        desempeno_eje[id_e] = {"promedio_logro": 0.0, "desviacion_logro": 0.0, "n_alumnos": 0}

    desempeno_oa = {}
    for id_oa in set(o for oas in catalogo.pregunta_oas.values() for o in oas):
        desempeno_oa[id_oa] = {"promedio_logro": 0.0, "desviacion_logro": 0.0, "n_alumnos": 0}

    desempeno_pregunta = {}
    for id_p in catalogo.ids_preguntas:
        desempeno_pregunta[id_p] = {
            "tasa_acierto_pct": 0.0,
            "n_correctas": 0,
            "n_incorrectas": 0,
            "n_no_respondidas": 0,
            "id_distractor_mas_frecuente": None,
            "promedio_aperturas": 0.0,
            "promedio_intentos_respuesta": 0.0,
        }

    return ResumenCursoCalculado(
        incluye_no_finalizados=incluye_no_finalizados,
        n_alumnos_considerados=0,
        promedio_puntaje=0.0,
        promedio_porcentaje_logro=0.0,
        mediana_porcentaje_logro=0.0,
        desviacion_estandar_logro=0.0,
        min_porcentaje_logro=0.0,
        max_porcentaje_logro=0.0,
        promedio_tiempo_seg=0.0,
        n_alumnos_bajo_50=0,
        n_alumnos_50_a_74=0,
        n_alumnos_75_mas=0,
        desempeno_eje=desempeno_eje,
        desempeno_oa=desempeno_oa,
        desempeno_pregunta=desempeno_pregunta,
        detalle={"sin_alumnos": True},
    )
