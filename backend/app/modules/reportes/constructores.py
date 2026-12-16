"""Constructores de reportes: arman el `Reporte` a partir de lo que el sistema YA calcula (no recalculan nada).

Reutilizan los mismos servicios que las pantallas del docente (incluidas sus validaciones de propiedad y de actividad
cerrada), así que un reporte nunca muestra una cifra distinta a la de la pantalla ni deja ver datos de otro docente.
"""
from __future__ import annotations

from datetime import datetime
from types import SimpleNamespace as NS

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.academico.models import Curso, CursoAnio, Matricula
from app.modules.alumno.foco import objetivos_del_foco
from app.modules.analytics import models as an_models
from app.modules.analytics import service as an_service
from app.modules.analytics.calculo import clasificar_nivel_logro
from app.modules.analytics.router import analitica_curso, analitica_estudiante_para_docente
from app.modules.auth.models import Rol, Usuario
from app.modules.docente.acceso import visible_para
from app.modules.docente.router import _validar_pertenencia_curso, lista_alumnos_sesion
from app.modules.evaluacion.models import Actividad, ObjetivoAprendizaje, Participacion, Sesion
from app.modules.evaluacion.question_text import latex_to_plain_text
from app.modules.refuerzo.models import ActividadRefuerzo
from app.modules.reportes.modelo import Reporte, Seccion, Tabla

NIVEL_TEXTO = {"Logrado": "Logrado", "Medio": "Necesita refuerzo", "Por_Reforzar": "Por reforzar"}
ESTADO_RESPUESTA = {"Respondida_Correcta": "Correcta", "Respondida_Incorrecta": "Incorrecta",
                    "Descubierta": "Sin responder", "No_Encontrada": "No la encontró"}
NOTA_LOGRO = ("El logro es el porcentaje de preguntas respondidas correctamente. Se clasifica en Logrado (75 % o más), "
              "Necesita refuerzo (50 % a 74 %) y Por reforzar (menos de 50 %).")


def _pct(valor) -> str:
    return "—" if valor is None else f"{valor:.1f} %".replace(".", ",")


def _fecha(d: datetime | None) -> str:
    return d.strftime("%d-%m-%Y %H:%M") if d else "—"


def _nivel(pct) -> str | None:
    return None if pct is None else NIVEL_TEXTO[clasificar_nivel_logro(pct)]


def _texto(s: str | None, largo: int = 160) -> str:
    plano = " ".join(latex_to_plain_text(s or "").split())
    return plano if len(plano) <= largo else plano[:largo - 1].rstrip() + "…"


def _nombre_archivo(*partes: str) -> str:
    base = "_".join(p for p in partes if p)
    limpio = "".join(c if c.isalnum() else "_" for c in base.replace(" ", "_"))
    while "__" in limpio:
        limpio = limpio.replace("__", "_")
    return limpio.strip("_")[:80] or "reporte"


def _curso_de(db: Session, id_curso_anio: int) -> str:
    ca = db.get(CursoAnio, id_curso_anio)
    return ca.curso.curso if ca and ca.curso else f"Curso {id_curso_anio}"


def _nombres_oa(db: Session, ids: list[int]) -> dict[int, ObjetivoAprendizaje]:
    if not ids:
        return {}
    return {o.id_oa: o for o in db.scalars(select(ObjetivoAprendizaje).where(ObjetivoAprendizaje.id_oa.in_(ids)))}


def _etiqueta_oa(o: ObjetivoAprendizaje | None, codigo: str | None = None) -> str:
    if o is None:
        return codigo or "—"
    nombre = o.nombre_sencillo or _texto(o.descripcion, 70)
    return f"{o.codigo} · {nombre}" if o.codigo else nombre


# ============================================================================
# 1. Informe de actividad
# ============================================================================

def informe_actividad(db: Session, docente: Usuario, id_sesion: int, *, incluir_numero: bool, incluir_ia: bool,
                      solo_recorrido_completo: bool) -> Reporte:
    # Mismas validaciones y mismas cifras que la pantalla de resultados (404/403 si no es suya, 409 si sigue abierta).
    a = analitica_curso(id_sesion=id_sesion, incluir_no_finalizados=not solo_recorrido_completo, db=db, current_user=docente)
    alumnos = lista_alumnos_sesion(id_sesion=id_sesion, db=db, current_user=docente)
    sesion = db.get(Sesion, id_sesion)
    actividad = db.get(Actividad, sesion.id_actividad)
    curso = _curso_de(db, sesion.id_curso_anio)
    poblacion = "Solo quienes descubrieron todas las preguntas" if solo_recorrido_completo else "Todos los que enviaron la actividad"

    enviaron = [x for x in alumnos if x.finalizo]
    no_ingresaron = [x for x in alumnos if not x.finalizo]
    considerados = [x for x in enviaron if x.elegible_modo_no or not solo_recorrido_completo]
    fuera = [x for x in enviaron if x not in considerados]

    # ---- Resumen
    dist = a.distribucion_logro
    resumen = Seccion("Resumen", destacados=[
        ("Logro promedio", _pct(a.promedio_porcentaje_logro)), ("Mediana", _pct(a.mediana_porcentaje_logro)),
        ("Estudiantes que enviaron", f"{a.n_finalizaron} de {a.n_matriculados}"),
        ("Por reforzar (< 50 %)", str(dist.get("bajo_50", 0))), ("Logrado (≥ 75 %)", str(dist.get("75_o_mas", 0)))])
    resumen.parrafos.append(f"Nivel general del curso: {_nivel(a.promedio_porcentaje_logro)}. " + NOTA_LOGRO)
    resumen.tablas.append(Tabla(["Tramo de logro", "Estudiantes"], [
        ["Por reforzar (menos de 50 %)", dist.get("bajo_50", 0)], ["Necesita refuerzo (50 % a 74 %)", dist.get("de_50_a_74", 0)],
        ["Logrado (75 % o más)", dist.get("75_o_mas", 0)]], numericas={1}, pesos=[3, 1]))
    if a.buenas_practicas:
        resumen.parrafos.append("Observaciones sobre cómo respondió el curso (no afectan el logro):")
        resumen.lista = [f"{i.titulo}: {i.detalle}" for i in a.buenas_practicas[:5]]

    # ---- Objetivos de aprendizaje
    oas = _nombres_oa(db, [o.id_oa for o in a.desempeno_por_oa])
    consulta = (select(an_models.DesempenoEstudianteOA.id_oa, an_models.DesempenoEstudianteOA.nivel_logro)
                .join(an_models.ResumenEstudiante, an_models.ResumenEstudiante.id_resumen == an_models.DesempenoEstudianteOA.id_resumen)
                .where(an_models.ResumenEstudiante.id_snapshot == a.id_snapshot, an_models.ResumenEstudiante.finalizo.is_(True)))
    if solo_recorrido_completo:
        consulta = consulta.where(an_models.ResumenEstudiante.elegible_modo_no.is_(True))
    por_reforzar: dict[int, int] = {}
    for id_oa, nivel in db.execute(consulta):
        if nivel == "Por_Reforzar":
            por_reforzar[id_oa] = por_reforzar.get(id_oa, 0) + 1
    objetivos = Seccion("Objetivos de aprendizaje", parrafos=["Ordenados del menor al mayor logro: los primeros son los que conviene reforzar."])
    objetivos.tablas.append(Tabla(
        ["Objetivo de aprendizaje", "Logro promedio", "Nivel", "Estudiantes por reforzar"],
        [[_etiqueta_oa(oas.get(o.id_oa), o.codigo_oa), _pct(o.promedio_logro), _nivel(o.promedio_logro), por_reforzar.get(o.id_oa, 0)]
         for o in sorted(a.desempeno_por_oa, key=lambda x: x.promedio_logro)], numericas={1, 3}, pesos=[5, 1.4, 1.4, 1.6]))

    # ---- Preguntas
    preguntas = Seccion("Preguntas", parrafos=["«Respuesta incorrecta más elegida» ayuda a descubrir el error más común. Las preguntas con menos de 40 % de acierto conviene revisarlas en clase."])
    preguntas.tablas.append(Tabla(
        ["N.º", "Pregunta", "Acierto", "Correctas / incorrectas / sin responder", "Respuesta incorrecta más elegida"],
        [[p.numero_pregunta, _texto(p.enunciado, 110), _pct(p.tasa_acierto_pct), f"{p.n_correctas} / {p.n_incorrectas} / {p.n_no_respondidas}",
          _texto(p.texto_distractor_mas_frecuente, 50) if p.texto_distractor_mas_frecuente else "—"] for p in a.analisis_preguntas],
        numericas={0, 2}, pesos=[0.6, 4, 1.1, 2.2, 2.2]))

    # ---- Estudiantes
    columnas = ["Estudiante"] + (["N.º de estudiante"] if incluir_numero else []) + ["Respuestas correctas", "Logro", "Nivel", "Tiempo en el juego"]
    n_extra = 1 if incluir_numero else 0
    filas = []
    for x in sorted(considerados, key=lambda x: (x.porcentaje_logro if x.porcentaje_logro is not None else 101, x.nombre_usuario)):
        filas.append([x.nombre_usuario] + ([x.numero_estudiante] if incluir_numero else []) + [
            f"{x.puntaje} de {x.total_preguntas}" if x.puntaje is not None else "—", _pct(x.porcentaje_logro), _nivel(x.porcentaje_logro),
            f"{round((x.tiempo_total_segundos or 0) / 60, 1)} min".replace(".", ",") if x.tiempo_total_segundos else "—"])
    estudiantes = Seccion("Estudiantes", parrafos=[f"Población incluida: {poblacion}. Orden: de menor a mayor logro, para ver primero a quién apoyar."])
    estudiantes.tablas.append(Tabla(columnas, filas, numericas={1 + n_extra, 2 + n_extra, 4 + n_extra}, pesos=[3.2] + ([1.6] if incluir_numero else []) + [1.4, 1.1, 1.4, 1.4]))
    if fuera:
        estudiantes.parrafos.append(f"{len(fuera)} estudiante(s) enviaron la actividad pero no descubrieron todas las preguntas, por lo que quedan fuera de esta población: "
                                    + ", ".join(x.nombre_usuario for x in fuera) + ".")

    # ---- Quienes no ingresaron
    ausentes = Seccion("No ingresaron", parrafos=[
        "Quien cerró el juego sin enviar la actividad no deja información, así que se cuenta como quien no ingresó. No se les atribuye ningún logro."])
    ausentes.tablas.append(Tabla(["Estudiante"] + (["N.º de estudiante"] if incluir_numero else []),
                                 [[x.nombre_usuario] + ([x.numero_estudiante] if incluir_numero else []) for x in no_ingresaron] or [["Todos los estudiantes enviaron la actividad."] + ([""] if incluir_numero else [])]))

    secciones = [resumen, objetivos, preguntas, estudiantes, ausentes]

    # ---- Matriz estudiante × pregunta (solo Excel: demasiado ancha para imprimir)
    secciones.append(_matriz_respuestas(db, a, considerados, incluir_numero))

    # ---- Recomendaciones de IA (opcional)
    if incluir_ia and a.recomendaciones_ia and a.recomendaciones_ia.items:
        ia = Seccion("Recomendaciones", parrafos=["Generadas con inteligencia artificial a partir de los resultados reales del curso. Pueden contener errores: revísalas con tu criterio pedagógico."])
        ia.tablas.append(Tabla(["Recomendación", "Detalle"], [[i.titulo, i.mensaje] for i in a.recomendaciones_ia.items], pesos=[2, 5]))
        secciones.append(ia)

    secciones.append(Seccion("Notas", lista=[
        NOTA_LOGRO,
        "El tiempo es el que registró el juego; no mide cuánto tardó cada estudiante en resolver cada pregunta.",
        f"Población: {poblacion}. «Todos los que enviaron» incluye a quienes no descubrieron todas las preguntas.",
        "Los resultados del refuerzo voluntario de los estudiantes no se mezclan con estas cifras.",
        f"Análisis calculado el {_fecha(a.calculado_en)}."]))

    meta = [("Actividad", a.nombre_actividad), ("Curso", curso), ("Docente", docente.nombre_usuario), ("Código de sala", sesion.codigo_sesion),
            ("Período", f"{_fecha(sesion.fecha_inicio)} a {_fecha(sesion.fecha_fin)}"), ("Población incluida", poblacion),
            ("Contiene datos personales", "Sí: nombres" + (" y número de estudiante" if incluir_numero else "") + " de estudiantes")]
    return Reporte("Informe de actividad", a.nombre_actividad, meta, secciones, _nombre_archivo("Informe", a.nombre_actividad, curso),
                   datetime.now(), contiene_datos_personales=True)


def notas_actividad(db: Session, docente: Usuario, id_sesion: int, *, incluir_numero: bool) -> Reporte:
    """Notas 1,0 a 7,0 de la actividad, con la escala GUARDADA (así el archivo coincide con la pantalla de Calificaciones)."""
    from app.modules.calificaciones import service as cal  # import tardío: evita ciclos con el router docente
    d = cal.construir(db, docente, id_sesion)  # 404/403/409 con las mismas reglas de la pantalla
    sesion = db.get(Sesion, id_sesion)
    curso = _curso_de(db, sesion.id_curso_anio)
    e, r = d["escala"], d["resumen"]
    fmt = lambda v: "—" if v is None else f"{v:.{e['decimales']}f}".replace(".", ",")  # noqa: E731
    resumen = Seccion("Resumen", destacados=[
        ("Promedio", fmt(r["promedio"])), ("Mediana", fmt(r["mediana"])), ("Nota más alta", fmt(r["maxima"])), ("Nota más baja", fmt(r["minima"])),
        ("Aprobados", "—" if r["pct_aprobados"] is None else f"{r['pct_aprobados']:.1f} %".replace(".", ",")),
        ("Con nota", str(r["n_con_nota"])), ("Sin nota (no ingresaron)", str(r["n_sin_nota"]))])
    resumen.tablas.append(Tabla(["Rango de notas", "Estudiantes"], [[x["rango"], x["cantidad"]] for x in r["distribucion"]], numericas={1}, pesos=[3, 1]))
    columnas = ["Estudiante"] + (["N.º de estudiante"] if incluir_numero else []) + ["Logro", "Nota", "Situación"]
    n = 1 if incluir_numero else 0
    filas = []
    for f in sorted(d["filas"], key=lambda f: f["nombre"]):
        if f["nota"] is None:
            situacion = "No ingresó"
        else:
            situacion = ("Aprobado" if f["aprobado"] else "Reprobado") + (" (nota ajustada)" if f["ajustada"] else "")
        filas.append([f["nombre"]] + ([f["numero_estudiante"]] if incluir_numero else []) + [_pct(f["porcentaje_logro"]), fmt(f["nota"]), situacion])
    notas = Seccion("Notas por estudiante")
    notas.tablas.append(Tabla(columnas, filas, numericas={1 + n, 2 + n}, pesos=[3.2] + ([1.6] if incluir_numero else []) + [1.2, 1.2, 2.2]))
    ajustadas = [f for f in d["filas"] if f["ajustada"]]
    secciones = [resumen, notas]
    if ajustadas:
        aj = Seccion("Notas ajustadas por el docente")
        aj.tablas.append(Tabla(["Estudiante", "Nota calculada", "Nota final", "Motivo"],
                               [[f["nombre"], fmt(f["nota_calculada"]), fmt(f["nota"]), f["motivo_ajuste"]] for f in ajustadas], numericas={1, 2}, pesos=[3, 1.4, 1.4, 4]))
        secciones.append(aj)
    secciones.append(Seccion("Notas", lista=[
        f"Escala: exigencia {str(e['exigencia']).replace('.', ',').rstrip('0').rstrip(',')} % para la nota {fmt(e['nota_aprob'])}; mínima {fmt(e['nota_min'])}, máxima {fmt(e['nota_max'])}.",
        "La nota se calcula con el porcentaje de logro (respuestas correctas sobre el total de preguntas). Quien no envió la actividad no tiene nota.",
        "Las notas son una conversión del logro y no cambian el análisis de la actividad."]))
    meta = [("Actividad", d["actividad"] or ""), ("Curso", curso), ("Docente", docente.nombre_usuario), ("Código de sala", sesion.codigo_sesion),
            ("Contiene datos personales", "Sí: nombres" + (" y número de estudiante" if incluir_numero else "") + " de estudiantes")]
    return Reporte("Calificaciones", d["actividad"] or "", meta, secciones, _nombre_archivo("Notas", d["actividad"] or "", curso),
                   datetime.now(), contiene_datos_personales=True)


def _matriz_respuestas(db: Session, a, considerados, incluir_numero: bool) -> Seccion:
    ids_usuario = {x.id_usuario: x for x in considerados}
    filas_bd = db.execute(
        select(an_models.ResumenEstudiante.id_usuario, an_models.RespuestaEstudiantePregunta.id_pregunta, an_models.RespuestaEstudiantePregunta.estado)
        .join(an_models.RespuestaEstudiantePregunta, an_models.RespuestaEstudiantePregunta.id_resumen == an_models.ResumenEstudiante.id_resumen)
        .where(an_models.ResumenEstudiante.id_snapshot == a.id_snapshot)).all()
    por_alumno: dict[int, dict[int, str]] = {}
    for id_usuario, id_pregunta, estado in filas_bd:
        por_alumno.setdefault(id_usuario, {})[id_pregunta] = ESTADO_RESPUESTA.get(estado, estado)
    preguntas = a.analisis_preguntas
    columnas = ["Estudiante"] + (["N.º de estudiante"] if incluir_numero else []) + [f"P{p.numero_pregunta}" for p in preguntas]
    filas = [[x.nombre_usuario] + ([x.numero_estudiante] if incluir_numero else []) + [por_alumno.get(x.id_usuario, {}).get(p.id_pregunta, "—") for p in preguntas]
             for x in sorted(ids_usuario.values(), key=lambda x: x.nombre_usuario)]
    sec = Seccion("Respuestas", parrafos=["Resultado de cada estudiante en cada pregunta, para analizarlo con filtros y tablas dinámicas."], solo_excel=True)
    sec.tablas.append(Tabla(columnas, filas))
    return sec


# ============================================================================
# 2. Informe individual del estudiante
# ============================================================================

def informe_estudiante(db: Session, docente: Usuario, id_sesion: int, id_usuario: int, *, incluir_numero: bool, incluir_ia: bool) -> Reporte:
    e = analitica_estudiante_para_docente(id_sesion=id_sesion, id_usuario=id_usuario, db=db, current_user=docente)
    sesion = db.get(Sesion, id_sesion)
    curso = _curso_de(db, sesion.id_curso_anio)
    oas = _nombres_oa(db, [o.id_oa for o in e.desempeno_por_oa])

    resumen = Seccion("Resultado", destacados=[
        ("Logro", _pct(e.porcentaje_logro)), ("Nivel", _nivel(e.porcentaje_logro) or "—"),
        ("Respuestas correctas", f"{e.puntaje} de {e.total_preguntas}"),
        ("Tiempo en el juego", f"{round(e.tiempo_total_segundos / 60, 1)} min".replace(".", ",") if e.tiempo_total_segundos else "—")])
    resumen.parrafos.append(NOTA_LOGRO)

    fuertes, repasar = objetivos_del_foco([
        NS(oa=NS(id_oa=o.id_oa, codigo=o.codigo_oa, nombre_sencillo=(oas[o.id_oa].nombre_sencillo if o.id_oa in oas else None) or o.nombre_sencillo,
                 descripcion=o.descripcion_oa, explicacion_sencilla=None),
           n_preguntas=o.n_preguntas, n_correctas=o.n_correctas) for o in e.desempeno_por_oa])
    foco = Seccion("Fortalezas y objetivos por repasar")
    foco.tablas.append(Tabla(["Tipo", "Objetivo de aprendizaje", "Preguntas correctas", "Logro"],
        [["Fortaleza", f"{o['codigo']} · {o['nombre']}", f"{o['n_correctas']} de {o['n_preguntas']}", _pct(o["porcentaje_logro"])] for o in fuertes]
        + [["Por repasar", f"{o['codigo']} · {o['nombre']}", f"{o['n_correctas']} de {o['n_preguntas']}", _pct(o["porcentaje_logro"])] for o in repasar],
        numericas={2, 3}, pesos=[1.2, 5, 1.6, 1]))
    if not fuertes:
        foco.parrafos.append("Aún no logra un objetivo completo (75 % o más).")
    if not repasar:
        foco.parrafos.append("Logró todos los objetivos de esta actividad.")

    detalle = Seccion("Detalle por pregunta", parrafos=["Su respuesta y la respuesta correcta en cada pregunta."])
    detalle.tablas.append(Tabla(["N.º", "Pregunta", "Su respuesta", "Respuesta correcta", "Resultado"],
        [[p.numero_pregunta, _texto(p.enunciado, 120), _texto(p.texto_alternativa_marcada, 60) if p.texto_alternativa_marcada else "Sin respuesta",
          _texto(p.texto_alternativa_correcta, 60) if p.texto_alternativa_correcta else "—", "Correcta" if p.es_correcta else "Incorrecta"]
         for p in sorted(e.revision_preguntas, key=lambda x: x.numero_pregunta or 0)], numericas={0}, pesos=[0.6, 4, 2, 2, 1.3]))

    secciones = [resumen, foco, detalle]
    recomendaciones = [(r.titulo, r.mensaje) for r in e.recomendaciones]
    if recomendaciones:
        rec = Seccion("Recomendaciones")
        rec.tablas.append(Tabla(["Recomendación", "Detalle"], [list(x) for x in recomendaciones], pesos=[2, 5]))
        secciones.append(rec)
    if incluir_ia and e.recomendaciones_ia and e.recomendaciones_ia.items:
        ia = Seccion("Recomendaciones con inteligencia artificial", parrafos=["Generadas con IA a partir de sus resultados; pueden contener errores."])
        ia.tablas.append(Tabla(["Recomendación", "Detalle"], [[i.titulo, i.mensaje] for i in e.recomendaciones_ia.items], pesos=[2, 5]))
        secciones.append(ia)

    refuerzos = list(db.scalars(select(ActividadRefuerzo).where(ActividadRefuerzo.id_usuario == id_usuario, ActividadRefuerzo.id_sesion_origen == id_sesion)
                                .order_by(ActividadRefuerzo.creada_en)))
    if refuerzos:
        ref = Seccion("Refuerzo voluntario", parrafos=["Práctica adicional que el propio estudiante pidió. No afecta su logro."])
        etiqueta = {"finalizada": "Finalizada", "en_curso": "En curso", "lista": "Lista para comenzar", "generando": "Generándose", "error": "No se pudo crear"}
        ref.tablas.append(Tabla(["Actividad de refuerzo", "Estado", "Puntaje"],
            [[r.nombre, etiqueta.get(r.estado, r.estado), f"{r.puntaje} de {r.total}" if r.estado == "finalizada" and r.puntaje is not None else "—"] for r in refuerzos],
            numericas={2}, pesos=[4, 2, 1.2]))
        secciones.append(ref)
    secciones.append(Seccion("Notas", lista=[
        "El tiempo es el que registró el juego; no mide cuánto tardó el estudiante en resolver cada pregunta.",
        "Este informe es una fotografía de una actividad: no define por sí solo la capacidad del estudiante."]))

    nombre = e.nombre_estudiante or f"Estudiante {id_usuario}"
    meta = [("Estudiante", nombre)] + ([("N.º de estudiante", e.numero_estudiante)] if incluir_numero else []) + [
        ("Actividad", e.nombre_actividad), ("Curso", curso), ("Docente", docente.nombre_usuario), ("Fecha de la actividad", _fecha(sesion.fecha_inicio))]
    return Reporte("Informe individual", f"{nombre} · {e.nombre_actividad}", meta, secciones, _nombre_archivo("Informe", nombre, e.nombre_actividad),
                   datetime.now(), contiene_datos_personales=True)


# ============================================================================
# 3. Planilla del curso
# ============================================================================

def planilla_curso(db: Session, docente: Usuario, id_curso_anio: int, *, incluir_numero: bool) -> Reporte:
    _validar_pertenencia_curso(db, docente.id_usuario, id_curso_anio)
    curso = _curso_de(db, id_curso_anio)
    sesiones = [s for s in db.scalars(select(Sesion).where(Sesion.id_curso_anio == id_curso_anio, visible_para(docente.id_usuario)).order_by(Sesion.fecha_inicio, Sesion.id_sesion))
                if an_service.es_sesion_cerrada(s)]
    for s in sesiones:   # asegura que cada actividad cerrada tenga su análisis calculado (usa el guardado si está al día)
        an_service.recalcular_snapshot_sesion(db, s.id_sesion)
    db.commit()
    nombres = {a.id_actividad: a.nombre for a in db.scalars(select(Actividad).where(Actividad.id_actividad.in_([s.id_actividad for s in sesiones] or [0])))}

    alumnos = db.execute(
        select(Usuario.id_usuario, Usuario.nombre_usuario, Usuario.numero_estudiante)
        .join(Matricula, Matricula.id_usuario == Usuario.id_usuario).join(Rol, Usuario.id_rol == Rol.id_rol)
        .where(Matricula.id_curso_anio == id_curso_anio, Matricula.activa.is_(True), Rol.nombre == "Alumno").order_by(Usuario.nombre_usuario)).all()
    logros: dict[tuple[int, int], float] = {}
    if sesiones:
        for id_usuario, id_sesion, pct in db.execute(
                select(Participacion.id_usuario, Participacion.id_sesion, an_models.ResumenEstudiante.porcentaje_logro)
                .join(an_models.ResumenEstudiante, an_models.ResumenEstudiante.id_participacion == Participacion.id_participacion)
                .where(Participacion.id_sesion.in_([s.id_sesion for s in sesiones]), Participacion.fecha_fin.is_not(None))):
            logros[(id_usuario, id_sesion)] = pct

    columnas = ["Estudiante"] + (["N.º de estudiante"] if incluir_numero else []) + [f"{nombres.get(s.id_actividad, 'Actividad')} ({s.fecha_inicio:%d-%m-%Y})" for s in sesiones] + ["Promedio", "Nivel", "Actividades enviadas"]
    filas = []
    for id_usuario, nombre, numero in alumnos:
        valores = [logros.get((id_usuario, s.id_sesion)) for s in sesiones]
        enviados = [v for v in valores if v is not None]
        promedio = round(sum(enviados) / len(enviados), 1) if enviados else None
        filas.append([nombre] + ([numero] if incluir_numero else []) + [None if v is None else round(v, 1) for v in valores]
                     + [promedio, _nivel(promedio), f"{len(enviados)} de {len(sesiones)}"])
    n0 = 2 if incluir_numero else 1
    numericas = set(range(n0, n0 + len(sesiones) + 1)) | {n0 + len(sesiones) + 2}
    hoja = Seccion("Planilla", parrafos=["Porcentaje de logro de cada estudiante en cada actividad cerrada. Una celda vacía significa que no envió esa actividad (no ingresó): no es un 0 %."])
    hoja.tablas.append(Tabla(columnas, filas, numericas=numericas, pesos=[3] + ([1.6] if incluir_numero else []) + [1.2] * len(sesiones) + [1.1, 1.3, 1.4]))
    leyenda = Seccion("Leyenda", lista=[
        NOTA_LOGRO,
        "Promedio: promedio simple de las actividades que el estudiante envió; no incluye las que no envió.",
        "Solo se incluyen actividades ya cerradas. Las abiertas aparecen cuando se cierran.",
        "El refuerzo voluntario no se incluye ni afecta estos porcentajes."])
    meta = [("Curso", curso), ("Docente", docente.nombre_usuario), ("Actividades cerradas incluidas", str(len(sesiones))), ("Estudiantes", str(len(alumnos))),
            ("Contiene datos personales", "Sí: nombres" + (" y número de estudiante" if incluir_numero else "") + " de estudiantes")]
    return Reporte("Planilla del curso", curso, meta, [hoja, leyenda], _nombre_archivo("Planilla", curso), datetime.now(), horizontal=True)
