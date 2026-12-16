"""Lecturas pedagógicas: agregaciones sobre una misma versión analítica."""
from collections import Counter, defaultdict
from statistics import mean, median

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.modules.analytics import models as m
from app.modules.analytics.service import construir_evidencia_interaccion
from app.modules.evaluacion.models import (
    ActividadPregunta, Pregunta, PreguntaAlternativa, PreguntaOA,
    ObjetivoAprendizaje, IntentosPregunta, ResultadosPregunta,
)


def cargar_revision_catalogo(db, id_actividad):
    preguntas = db.execute(select(Pregunta, ActividadPregunta.orden)
        .join(ActividadPregunta, ActividadPregunta.id_pregunta == Pregunta.id_pregunta)
        .where(ActividadPregunta.id_actividad == id_actividad)
        .options(selectinload(Pregunta.alternativas_asociadas).selectinload(PreguntaAlternativa.alternativa))
        .order_by(ActividadPregunta.orden)).all()
    ids = [p.id_pregunta for p, _ in preguntas]
    relaciones = db.execute(select(PreguntaOA.id_pregunta, ObjetivoAprendizaje)
        .join(ObjetivoAprendizaje, ObjetivoAprendizaje.id_oa == PreguntaOA.id_oa)
        .where(PreguntaOA.id_pregunta.in_(ids))
        .options(selectinload(ObjetivoAprendizaje.eje_rel))).all()
    oas = defaultdict(list)
    for pid, oa in relaciones:
        oas[pid].append(dict(id_oa=oa.id_oa, codigo=oa.codigo or 'OA', descripcion=oa.descripcion,
            id_eje=oa.id_eje, eje=oa.eje_rel.nombre, nivel=oa.nivel,
            nombre_sencillo=oa.nombre_sencillo, explicacion_sencilla=oa.explicacion_sencilla))
    return {p.id_pregunta: dict(id_pregunta=p.id_pregunta, numero=orden, enunciado=p.enunciado,
        procedencia='Enunciado base actual; la versión entregada históricamente no está acreditada.',
        oas=oas[p.id_pregunta], alternativas=[dict(id_alternativa=a.id_alternativa,
            texto=a.alternativa.texto, es_correcta=bool(a.es_correcta))
            for a in sorted(p.alternativas_asociadas, key=lambda a: (a.orden or 0, a.id_alternativa))])
        for p, orden in preguntas}


def cargar_cohorte(db, snapshot, incluir):
    # Solo quienes enviaron la actividad: sin envío no hay información para atribuirles desempeño.
    stmt = select(m.ResumenEstudiante).where(m.ResumenEstudiante.id_snapshot == snapshot.id_snapshot,
        m.ResumenEstudiante.finalizo.is_(True))
    if not incluir:
        stmt = stmt.where(m.ResumenEstudiante.elegible_modo_no.is_(True))
    return list(db.scalars(stmt.options(selectinload(m.ResumenEstudiante.usuario),
        selectinload(m.ResumenEstudiante.desempenos_oa),
        selectinload(m.ResumenEstudiante.respuestas_pregunta))))


# Tramos de logro general de la actividad; son los mismos de la barra de distribución del curso.
LOGRO_PRIORIDAD_ALTA = 50.0
LOGRO_SATISFACTORIO = 75.0


def prioridad_revision(logro, finalizo):
    """Regla de priorización: depende únicamente del logro general de la actividad.

    - sin_entrega: no terminó la actividad; su logro no se interpreta.
    - alta: logro general menor a 50 %.
    - media: logro general desde 50 % y menor a 75 %.
    - sin_prioridad: logro general de 75 % o más.
    Los objetivos por reforzar se informan aparte, pero no cambian la prioridad.
    """
    if not finalizo:
        return 'sin_entrega'
    if logro < LOGRO_PRIORIDAD_ALTA:
        return 'alta'
    return 'media' if logro < LOGRO_SATISFACTORIO else 'sin_prioridad'


def _motivo_revision(finalizo, logro, n_bajos, umbral):
    if not finalizo:
        return 'No completó la actividad. Conviene revisar su participación antes de interpretar su logro.'
    base = f'Logro general de {logro:g} %.'
    if n_bajos == 0:
        return f'{base} Ningún objetivo quedó por debajo del {umbral:g} %.'
    plural = 'objetivo quedó' if n_bajos == 1 else 'objetivos quedaron'
    return f'{base} {n_bajos} {plural} por debajo del {umbral:g} %.'


def estado_respuesta(respuesta):
    """Qué pasó con una pregunta: acertó, se equivocó, la vio sin responder o no la encontró."""
    if respuesta is None:
        return 'no_vista'
    if respuesta.es_correcta:
        return 'correcta'
    if respuesta.id_alternativa_marcada is not None:
        return 'incorrecta'
    return 'sin_responder' if respuesta.estado == 'Descubierta' else 'no_vista'


def explorar_curriculo(db, snapshot, incluir, umbral):
    catalogo = cargar_revision_catalogo(db, snapshot.id_actividad)
    cohorte = cargar_cohorte(db, snapshot, incluir)
    # Resultado de cada estudiante en cada pregunta, para cruzarlo con los objetivos.
    estado_por_est = {e.id_usuario: {r.id_pregunta: estado_respuesta(r) for r in e.respuestas_pregunta} for e in cohorte}
    aciertos = Counter(pid for estados in estado_por_est.values() for pid, estado in estados.items() if estado == 'correcta')
    objetivos = {}
    for pregunta in catalogo.values():
        for oa in pregunta['oas']:
            objetivos.setdefault(oa['id_oa'], {**oa, 'preguntas': []})['preguntas'].append(
                dict(id_pregunta=pregunta['id_pregunta'], numero=pregunta['numero'], enunciado=pregunta['enunciado'],
                     n_correctas=aciertos[pregunta['id_pregunta']],
                     tasa_acierto=round(aciertos[pregunta['id_pregunta']] * 100 / len(cohorte), 2) if cohorte else None))
    estudiantes = []
    for est in cohorte:
        bajos_detalle = sorted((d for d in est.desempenos_oa if d.porcentaje_logro < umbral),
            key=lambda d: d.porcentaje_logro)
        bajos = [d.id_oa for d in bajos_detalle]
        estudiantes.append(dict(id_usuario=est.id_usuario, nombre=est.usuario.nombre_usuario,
            logro=est.porcentaje_logro, finalizo=est.finalizo, oas_por_reforzar=bajos,
            n_oas_por_reforzar=len(bajos),
            principales_dificultades=[dict(id_oa=d.id_oa, logro=d.porcentaje_logro,
                codigo=objetivos[d.id_oa]['codigo'] if d.id_oa in objetivos else 'OA',
                eje=objetivos[d.id_oa]['eje'] if d.id_oa in objetivos else None) for d in bajos_detalle[:3]],
            prioridad=prioridad_revision(est.porcentaje_logro, est.finalizo),
            motivo=_motivo_revision(est.finalizo, est.porcentaje_logro, len(bajos), umbral)))
    for oid, oa in objetivos.items():
        resultados = [(e, d) for e in cohorte for d in e.desempenos_oa if d.id_oa == oid]
        oa.update(n_preguntas=len(oa['preguntas']), n_estudiantes=len(resultados),
            n_oportunidades=sum(d.n_preguntas for _, d in resultados),
            n_correctas=sum(d.n_correctas for _, d in resultados),
            logro=round(mean(d.porcentaje_logro for _, d in resultados), 2) if resultados else None,
            estudiantes=[dict(id_usuario=e.id_usuario, nombre=e.usuario.nombre_usuario,
                logro=d.porcentaje_logro, correctas=d.n_correctas, preguntas=d.n_preguntas,
                finalizo=e.finalizo,
                resultados={p['id_pregunta']: estado_por_est[e.id_usuario].get(p['id_pregunta'], 'no_vista') for p in oa['preguntas']})
                for e, d in resultados if d.porcentaje_logro < umbral])
    return dict(id_snapshot=snapshot.id_snapshot, calculado_en=snapshot.calculado_en,
        n_estudiantes=len(cohorte), umbral=umbral, oas=list(objetivos.values()), estudiantes=estudiantes,
        nota='Logro medio de la población seleccionada. Los OA pueden compartir preguntas; sus totales no se suman. Un resultado no acredita por sí solo dominio del contenido.')


def detalle_pregunta(db, snapshot, incluir, pid):
    catalogo = cargar_revision_catalogo(db, snapshot.id_actividad)
    if pid not in catalogo:
        from fastapi import HTTPException
        raise HTTPException(404, 'La pregunta no pertenece a esta actividad.')
    pregunta = catalogo[pid]
    cohorte = cargar_cohorte(db, snapshot, incluir)
    part_ids = [e.id_participacion for e in cohorte]
    eventos = defaultdict(list)
    for evento in db.scalars(select(IntentosPregunta).where(
        IntentosPregunta.id_participacion.in_(part_ids), IntentosPregunta.id_pregunta == pid)):
        eventos[evento.id_participacion].append(evento)
    resultados = {r.id_participacion: r for r in db.scalars(select(ResultadosPregunta).where(
        ResultadosPregunta.id_participacion.in_(part_ids), ResultadosPregunta.id_pregunta == pid))}
    finales, omisiones, transiciones = Counter(), Counter(), Counter()
    cambios = determinables = sin_telemetria = 0
    tiempos = []
    textos = {a['id_alternativa']: a['texto'] for a in pregunta['alternativas']}
    correctas = {a['id_alternativa'] for a in pregunta['alternativas'] if a['es_correcta']}
    for e in cohorte:
        respuesta = next((r for r in e.respuestas_pregunta if r.id_pregunta == pid), None)
        if not e.finalizo:
            omisiones['sin_entrega'] += 1
        elif respuesta and respuesta.id_alternativa_marcada is not None:
            finales[respuesta.id_alternativa_marcada] += 1
        elif respuesta and respuesta.estado == 'Descubierta':
            omisiones['vista_sin_responder'] += 1
        else:
            omisiones['no_encontrada'] += 1
        ev = eventos[e.id_participacion]
        evidencia = construir_evidencia_interaccion(id_sesion=snapshot.id_sesion,
            id_usuario=e.id_usuario, id_participacion=e.id_participacion, id_pregunta=pid,
            eventos=ev, resultado=resultados.get(e.id_participacion),
            textos_alternativas=textos, alternativas_correctas=correctas)
        if not ev:
            sin_telemetria += 1
        if evidencia.cobertura.cambios_determinables:
            determinables += 1
            cambios += bool(evidencia.cambios_reales)
        primera, final = evidencia.primera_seleccion_registrada, evidencia.seleccion_final_consolidada
        if primera and final and primera.es_correcta is not None and final.es_correcta is not None:
            transiciones[('correcta' if primera.es_correcta else 'incorrecta') + '_a_' +
                ('correcta' if final.es_correcta else 'incorrecta')] += 1
        r = resultados.get(e.id_participacion)
        # 0 significa que la pregunta nunca se abrió: no es un tiempo observado y no debe bajar el promedio.
        if r and r.tiempo_total_vista_segundos:
            tiempos.append(r.tiempo_total_vista_segundos)
    n = len(cohorte)
    return {**pregunta, 'id_snapshot': snapshot.id_snapshot, 'n_estudiantes': n,
        'alternativas': [{**a, 'n_finales': finales[a['id_alternativa']],
            'porcentaje': round(finales[a['id_alternativa']] * 100 / n, 2) if n else 0}
            for a in pregunta['alternativas']],
        'omisiones': {k: omisiones[k] for k in ('sin_entrega', 'vista_sin_responder', 'no_encontrada')},
        'cambios': dict(estudiantes_con_cambios=cambios, determinables=determinables,
            sin_telemetria=sin_telemetria, indeterminados=n-determinables-sin_telemetria),
        'transiciones': dict(transiciones), 'transiciones_excluidas': n-sum(transiciones.values()),
        'tiempo': dict(n_registros=len(tiempos), promedio=mean(tiempos) if tiempos else None,
            mediana=median(tiempos) if tiempos else None),
        'nota': 'Una respuesta final por estudiante. Las marcas temporales no miden tiempo activo. La matriz compara extremos, no comprensión ni ausencia de cambios intermedios.'}


def resumen_interaccion_estudiante(db, sesion, participacion, id_usuario):
    """Interacción del estudiante con cada pregunta, en una sola lectura (sin consultas por pregunta)."""
    catalogo = cargar_revision_catalogo(db, sesion.id_actividad)
    eventos = defaultdict(list)
    for ev in db.scalars(select(IntentosPregunta).where(IntentosPregunta.id_participacion == participacion.id_participacion)):
        eventos[ev.id_pregunta].append(ev)
    resultados = {r.id_pregunta: r for r in db.scalars(select(ResultadosPregunta).where(
        ResultadosPregunta.id_participacion == participacion.id_participacion))}
    preguntas = []
    for pid, p in sorted(catalogo.items(), key=lambda kv: kv[1]['numero']):
        textos = {a['id_alternativa']: a['texto'] for a in p['alternativas']}
        correctas = {a['id_alternativa'] for a in p['alternativas'] if a['es_correcta']}
        ev = eventos.get(pid, [])
        evidencia = construir_evidencia_interaccion(id_sesion=sesion.id_sesion, id_usuario=id_usuario,
            id_participacion=participacion.id_participacion, id_pregunta=pid, eventos=ev,
            resultado=resultados.get(pid), textos_alternativas=textos, alternativas_correctas=correctas)

        def sel(s):
            return None if s is None else dict(id_alternativa=s.id_alternativa, texto=s.texto_alternativa, es_correcta=s.es_correcta)
        determinables = evidencia.cobertura.cambios_determinables
        preguntas.append(dict(id_pregunta=pid, numero=p['numero'], enunciado=p['enunciado'],
            estado=getattr(resultados.get(pid), 'estado', None),
            aperturas=len(ev),   # visitas a la pregunta: el juego emite un evento por visita (cierre sin responder o respuesta)
            selecciones=evidencia.cobertura.total_selecciones_registradas,
            primera=sel(evidencia.primera_seleccion_registrada), final=sel(evidencia.seleccion_final_consolidada),
            n_cambios=len(evidencia.cambios_reales) if determinables else None,
            clasificacion=evidencia.clasificacion_transicion, hay_eventos=bool(ev)))
    return dict(id_sesion=sesion.id_sesion, id_usuario=id_usuario, id_participacion=participacion.id_participacion,
        preguntas=preguntas,
        nota='Resume lo que registró el juego. Las marcas de tiempo no miden tiempo activo y un cambio de respuesta no prueba comprensión.')


def cargar_filas_interaccion(db, id_sesion, id_actividad, participaciones):
    """Filas por pregunta para los indicadores de buenas prácticas, con una lectura por tabla.

    `participaciones`: lista de (id_participacion, id_usuario). Devuelve {id_participacion: [fila, ...]}.
    """
    from app.modules.analytics.indicadores_practica import fila_interaccion
    ids = [pid for pid, _ in participaciones]
    if not ids:
        return {}
    catalogo = cargar_revision_catalogo(db, id_actividad)
    eventos = defaultdict(list)
    for ev in db.scalars(select(IntentosPregunta).where(IntentosPregunta.id_participacion.in_(ids))):
        eventos[(ev.id_participacion, ev.id_pregunta)].append(ev)
    resultados = {(r.id_participacion, r.id_pregunta): r for r in db.scalars(select(ResultadosPregunta).where(
        ResultadosPregunta.id_participacion.in_(ids)))}
    salida = {}
    for id_participacion, id_usuario in participaciones:
        filas = []
        for pid, p in sorted(catalogo.items(), key=lambda kv: kv[1]['numero']):
            textos = {a['id_alternativa']: a['texto'] for a in p['alternativas']}
            correctas = {a['id_alternativa'] for a in p['alternativas'] if a['es_correcta']}
            ev = eventos.get((id_participacion, pid), [])
            resultado = resultados.get((id_participacion, pid))
            evidencia = construir_evidencia_interaccion(id_sesion=id_sesion, id_usuario=id_usuario,
                id_participacion=id_participacion, id_pregunta=pid, eventos=ev, resultado=resultado,
                textos_alternativas=textos, alternativas_correctas=correctas)
            determinables = evidencia.cobertura.cambios_determinables
            filas.append(fila_interaccion(p['numero'], getattr(resultado, 'estado', None) or 'No_Encontrada',
                evidencia.clasificacion_transicion,
                len(evidencia.cambios_reales) if determinables else None, ev))
        salida[id_participacion] = filas
    return salida


def buenas_practicas_anteriores(db, snapshot, id_usuario):
    """Buenas prácticas de la actividad anterior (cerrada) de la misma persona: (items, nombre de la actividad) o ([], None).

    «Anterior» = la sesión de menor número inmediatamente previa en la que esa persona envió su actividad.
    """
    from app.modules.analytics.indicadores_practica import indicadores_estudiante
    fila = db.execute(select(m.ResumenEstudiante, m.SnapshotSesion).join(
        m.SnapshotSesion, m.SnapshotSesion.id_snapshot == m.ResumenEstudiante.id_snapshot).where(
        m.ResumenEstudiante.id_usuario == id_usuario, m.ResumenEstudiante.finalizo.is_(True),
        m.SnapshotSesion.id_sesion < snapshot.id_sesion).order_by(m.SnapshotSesion.id_sesion.desc()).limit(1)).first()
    if fila is None:
        return [], None
    resumen, previo = fila
    filas = cargar_filas_interaccion(db, previo.id_sesion, previo.id_actividad, [(resumen.id_participacion, id_usuario)])
    nombre = previo.actividad.nombre if previo.actividad else None
    return indicadores_estudiante(filas[resumen.id_participacion]), nombre
