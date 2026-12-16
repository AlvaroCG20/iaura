"""Buenas prácticas derivadas de los intentos registrados por el juego.

Son deterministas y no usan IA (reglas + textos fijos): no afectan el logro ni la prioridad de revisión, y se omiten
cuando el juego no registró lo necesario. Separan el hecho (`que_paso`, con cifras reales) de la interpretación
prudente (`que_aprender`) y de la acción concreta (`que_hacer`). Ningún tiempo se lee como esfuerzo ni capacidad.

Cada fila de entrada describe una pregunta para una persona:
    numero, estado ('Respondida_Correcta' | 'Respondida_Incorrecta' | 'Descubierta' | 'No_Encontrada'),
    clasificacion (ver `construir_evidencia_interaccion`), n_cambios (None si no es determinable),
    n_eventos, duracion_total (segundos; None si el juego no la informó).

Contrato de cada indicador (v2, compatible con el anterior): `codigo, titulo, detalle, preguntas, n, base, tono`
más los opcionales `tema, bloque, nivel_evidencia, que_paso, que_aprender, que_hacer, evidencia`.
`tono`: 'positivo' | 'atencion' (oportunidad de mejora) | 'neutro'.
"""
from __future__ import annotations

# ---- Umbrales (un solo lugar; revisar con partidas reales) ---------------------------------------------------------
CAMBIOS_ALTO = 0.30          # proporción de estudiantes que cambió de respuesta en una pregunta
MIN_PARA_CURSO = 5           # base mínima para interpretar una pregunta o hábito a nivel curso
MIN_ESTUDIANTES_PREGUNTA = 3 # personas mínimas para señalar una pregunta con muchos cambios
DESCUBRIMIENTO_BAJO = 0.60   # proporción de estudiantes que llegó a una pregunta
MIN_PREGUNTAS_RECORRIDO = 5  # con menos preguntas no se reconoce el «recorrido completo»
CORRECTA_A_INCORRECTA_CURSO = 0.25
MIN_ESTUDIANTES_CAMBIOS = 3
MIN_CAMBIOS_CIFRA = 10       # cambios del curso necesarios para mostrar «mejoraron / empeoraron»
RECORRIDO_COMPLETO_CURSO = 0.80
MAX_TARJETAS = 3
# Reglas de ritmo y revisión (Etapa 2). Provisorias: no hay partidas reales con eventos para calibrarlas
# (ver scripts/calibrar_buenas_practicas.py).
MIN_REVISION_SIN_DETECCION = 2   # preguntas reabiertas sin cambio y que terminaron incorrectas
MIN_VISITAS_RITMO = 6            # visitas con duración para comparar a una persona consigo misma
APURO_FRACCION = 0.40            # visita respondida que dura ≤ 40 % de su propia mediana
MIN_APUROS = 2
ATASCO_VECES = 2.0               # tiempo en una pregunta ≥ 2× la mediana de sus preguntas
MIN_ATASCOS = 2
MIN_PREGUNTAS_RITMO = 5          # preguntas con duración para calcular la mediana de tiempo
MIN_DEJO_Y_VOLVIO = 2
APURO_CURSO = 0.25               # proporción del curso con «apuro relativo» (base mínima: MIN_PARA_CURSO)

# Peso del tema al priorizar: revisión 3, ritmo 2, recorrido 2.
PESO_TEMA = {'revision': 3, 'ritmo': 2, 'recorrido': 2}
_NIVEL_EVIDENCIA = {'alto': 3, 'medio': 2, 'bajo': 1}   # estado y cambios > duraciones > aperturas

_CLASIFICACIONES_DETERMINABLES = {
    'sin_cambio', 'incorrecta_a_correcta', 'correcta_a_incorrecta', 'incorrecta_a_incorrecta',
}


def _lista(numeros: list[int]) -> str:
    """'4', '4 y 9', '3, 7 y 12'."""
    ordenados = [str(n) for n in sorted(numeros)]
    if len(ordenados) <= 1:
        return ''.join(ordenados)
    return f'{", ".join(ordenados[:-1])} y {ordenados[-1]}'


def _plural(n: int, singular: str, plural: str) -> str:
    return singular if n == 1 else plural


def _item(codigo: str, titulo: str, detalle: str, preguntas: list[int], n: int, base: int, tono: str,
          *, tema: str | None = None, bloque: str | None = None, nivel_evidencia: str | None = None,
          que_paso: str | None = None, que_aprender: str | None = None, que_hacer: str | None = None,
          evidencia: list[dict] | None = None, impacto: int = 0) -> dict:
    return dict(codigo=codigo, titulo=titulo, detalle=detalle, preguntas=sorted(preguntas), n=n, base=base, tono=tono,
                tema=tema, bloque=bloque, nivel_evidencia=nivel_evidencia, que_paso=que_paso,
                que_aprender=que_aprender, que_hacer=que_hacer, evidencia=evidencia or [], impacto=impacto,
                vista_antes=False, actividad_anterior=None)


def _preguntas(numeros: list[int]) -> str:
    return f'{_plural(len(numeros), "la pregunta", "las preguntas")} {_lista(numeros)}'


# ============================================================================
# Estudiante
# ============================================================================

def _balance_de_cambios(filas: list[dict]) -> dict | None:
    """Cambios de respuesta determinables: cuántos mejoraron, empeoraron o siguieron incorrectos."""
    determinables = [f for f in filas if f.get('clasificacion') in _CLASIFICACIONES_DETERMINABLES]
    mejoraron = [f['numero'] for f in determinables if f['clasificacion'] == 'incorrecta_a_correcta']
    empeoraron = [f['numero'] for f in determinables if f['clasificacion'] == 'correcta_a_incorrecta']
    siguieron = [f['numero'] for f in determinables if f['clasificacion'] == 'incorrecta_a_incorrecta']
    total = len(mejoraron) + len(empeoraron) + len(siguieron)
    if total == 0:
        return None
    partes = []
    if mejoraron:
        partes.append(f'{len(mejoraron)} {_plural(len(mejoraron), "mejoró", "mejoraron")} ({_lista(mejoraron)})')
    if empeoraron:
        partes.append(f'{len(empeoraron)} {_plural(len(empeoraron), "empeoró", "empeoraron")} ({_lista(empeoraron)})')
    if siguieron:
        partes.append(f'{len(siguieron)} {_plural(len(siguieron), "siguió incorrecta", "siguieron incorrectas")} ({_lista(siguieron)})')
    que_paso = (f'Cambiaste {total} {_plural(total, "respuesta", "respuestas")}: ' + ', '.join(partes[:-1])
                + (' y ' if len(partes) > 1 else '') + partes[-1] + '.')
    neto = len(mejoraron) - len(empeoraron)
    if neto > 0:
        tono, titulo = 'positivo', 'Revisar tus respuestas te ayudó'
        aprender = 'Puede que releer te haya servido cuando encontraste el motivo del cambio.'
        hacer = 'Antes de cambiar una respuesta, di en voz baja por qué la nueva es mejor; si no encuentras el motivo, deja la primera.'
    elif neto < 0 or not mejoraron:
        tono, titulo = 'atencion', 'Cambiar de respuesta no siempre ayudó'
        aprender = 'A veces dudar de una respuesta bien pensada lleva a cambiarla sin una razón clara.'
        hacer = 'Cambia una respuesta solo si puedes decir en una frase qué error encontraste; si no, deja la primera.'
    else:
        tono, titulo = 'neutro', 'Cambiaste respuestas, con resultados parejos'
        aprender = 'Los cambios mejoraron y empeoraron por igual: cambiar solo sirve cuando hay una razón clara.'
        hacer = 'Antes de cambiar una respuesta, escribe en el borrador por qué la nueva es mejor.'
    evidencia = ([dict(numero=n, antes='incorrecta', despues='correcta') for n in sorted(mejoraron)]
                 + [dict(numero=n, antes='correcta', despues='incorrecta') for n in sorted(empeoraron)]
                 + [dict(numero=n, antes='incorrecta', despues='incorrecta') for n in sorted(siguieron)])
    huella = mejoraron + empeoraron + siguieron
    return _item('balance_de_cambios', titulo, f'{que_paso} {aprender}', huella, total, len(determinables), tono,
                 tema='revision', nivel_evidencia='alto', que_paso=que_paso, que_aprender=aprender, que_hacer=hacer,
                 evidencia=evidencia, impacto=len(empeoraron) + len(siguieron))


def _recorrido_completo(filas: list[dict]) -> dict | None:
    total = len(filas)
    if total < MIN_PREGUNTAS_RECORRIDO or any(f.get('estado') == 'No_Encontrada' for f in filas):
        return None
    que_paso = f'Encontraste las {total} preguntas de la actividad.'
    aprender = 'Eso te dio la oportunidad de responder todo.'
    hacer = 'La próxima vez, recorre todo el espacio antes de terminar, como esta vez.'
    return _item('recorrido_completo', 'Recorriste toda la actividad', f'{que_paso} {aprender}', [], total, total, 'positivo',
                 tema='recorrido', nivel_evidencia='alto', que_paso=que_paso, que_aprender=aprender, que_hacer=hacer)


def _preguntas_sin_ver(filas: list[dict], encontraron_curso: dict[int, float] | None) -> dict | None:
    total = len(filas)
    no_vistas = [f['numero'] for f in filas if f.get('estado') == 'No_Encontrada']
    if not no_vistas:
        return None
    n = len(no_vistas)
    que_paso = f'{n} {_plural(n, "pregunta", "preguntas")} de {total} {_plural(n, "no se encontró", "no se encontraron")} ({_lista(no_vistas)}).'
    # Si menos del 60 % del curso la encontró, es más probable que dependa del juego que del hábito personal.
    dificiles = [num for num in no_vistas if encontraron_curso and encontraron_curso.get(num, 1.0) < DESCUBRIMIENTO_BAJO]
    if dificiles and len(dificiles) == n:
        tono = 'neutro'
        aprender = (f'{_plural(n, "Esa pregunta", "Esas preguntas")} {_plural(n, "la encontró", "las encontró")} menos de la mitad '
                    'del curso: puede deberse a dónde están en el juego, no a algo que hiciste mal.')
        hacer = 'Si vuelves a jugar, recorre todo el espacio un momento antes de terminar.'
    else:
        tono = 'atencion'
        aprender = 'Las preguntas que no se encuentran no se pueden responder.'
        hacer = 'Antes de terminar, recorre todo el espacio y revisa que no te falte ninguna pregunta.'
    return _item('preguntas_sin_ver', 'Preguntas que no se llegaron a ver', f'{que_paso} {aprender}', no_vistas, n, total, tono,
                 tema='recorrido', nivel_evidencia='alto', que_paso=que_paso, que_aprender=aprender, que_hacer=hacer, impacto=n)


def _vista_sin_responder(filas: list[dict]) -> dict | None:
    total = len(filas)
    sin_responder = [f for f in filas if f.get('estado') == 'Descubierta']
    if not sin_responder:
        return None
    numeros = [f['numero'] for f in sin_responder]
    n = len(numeros)
    que_paso = f'{n} {_plural(n, "pregunta", "preguntas")} de {total} {_plural(n, "se vio", "se vieron")} ({_lista(numeros)}) sin dejar una respuesta.'
    con_duracion = [f['duracion_total'] for f in filas if f.get('duracion_total')]
    propia = sorted(con_duracion)[len(con_duracion) // 2] if con_duracion else None
    largas = [f['numero'] for f in sin_responder if propia and (f.get('duracion_total') or 0) >= 2 * propia]
    if largas and len(largas) == n:
        aprender = 'Pasaste bastante tiempo en ' + ('esa pregunta' if n == 1 else 'esas preguntas') + ' sin decidir una respuesta.'
        hacer = 'Si te trabas, elige la alternativa que te parezca más probable, márcala para volver y sigue con las demás.'
    else:
        aprender = 'Una respuesta, aunque tengas dudas, siempre da más opciones que dejarla en blanco.'
        hacer = 'Antes de terminar, revisa que todas las preguntas tengan una respuesta, aunque sea tentativa.'
    return _item('vista_sin_responder', 'Preguntas vistas y sin responder', f'{que_paso} {aprender}', numeros, n, total, 'atencion',
                 tema='recorrido', nivel_evidencia='alto', que_paso=que_paso, que_aprender=aprender, que_hacer=hacer, impacto=n)


def _mediana(valores: list[float]) -> float:
    ordenados = sorted(valores)
    medio = len(ordenados) // 2
    return ordenados[medio] if len(ordenados) % 2 else (ordenados[medio - 1] + ordenados[medio]) / 2


def _revision_sin_deteccion(filas: list[dict]) -> dict | None:
    """Reabrió preguntas, no cambió la respuesta y igual quedaron incorrectas. Reabrir no prueba que haya revisado."""
    numeros = [f['numero'] for f in filas if f.get('estado') == 'Respondida_Incorrecta'
               and (f.get('n_eventos') or 0) >= 2 and f.get('n_cambios') == 0]
    if len(numeros) < MIN_REVISION_SIN_DETECCION:
        return None
    n = len(numeros)
    que_paso = f'Volviste a abrir {_preguntas(numeros)} y {_plural(n, "la respuesta final fue la misma", "las respuestas finales fueron las mismas")}; {_plural(n, "quedó incorrecta", "quedaron incorrectas")}.'
    aprender = 'Volver a leer no siempre alcanza para encontrar un error: a veces ayuda comprobar la respuesta de otra forma.'
    hacer = 'Al revisar, comprueba tu respuesta de otra forma: reemplázala en el enunciado o resuelve por otro camino.'
    return _item('revision_sin_deteccion', 'Releer no siempre encuentra el error', f'{que_paso} {aprender}', numeros, n,
                 sum(1 for f in filas if (f.get('n_eventos') or 0) >= 2), 'atencion',
                 tema='revision', nivel_evidencia='medio', que_paso=que_paso, que_aprender=aprender, que_hacer=hacer, impacto=n)


def _apuro_relativo(filas: list[dict]) -> dict | None:
    """Respuestas incorrectas dadas mucho más rápido que el ritmo habitual de la misma persona (y con más error)."""
    visitas = [v['duracion'] for f in filas for v in (f.get('visitas') or []) if v.get('duracion') is not None]
    if len(visitas) < MIN_VISITAS_RITMO:
        return None
    propia = _mediana(visitas)
    if propia <= 0:
        return None
    respondidas = [f for f in filas if f.get('estado') in ('Respondida_Correcta', 'Respondida_Incorrecta')
                   and f.get('duracion_respuesta') is not None]
    cortas = [f for f in respondidas if f['duracion_respuesta'] <= APURO_FRACCION * propia]
    resto = [f for f in respondidas if f['duracion_respuesta'] > APURO_FRACCION * propia]
    incorrectas = [f['numero'] for f in cortas if f['estado'] == 'Respondida_Incorrecta']
    if len(incorrectas) < MIN_APUROS or not resto:
        return None
    if len(incorrectas) / len(cortas) <= sum(1 for f in resto if f['estado'] == 'Respondida_Incorrecta') / len(resto):
        return None
    n = len(incorrectas)
    que_paso = (f'{_plural(n, "Una respuesta incorrecta", f"{n} respuestas incorrectas")} ({_lista(incorrectas)}) '
                f'{_plural(n, "se dio", "se dieron")} mucho más rápido que tu ritmo habitual en esta actividad.')
    aprender = 'Con las respuestas rápidas hubo más errores que con las demás; puede que valga la pena frenar un poco en esas preguntas.'
    hacer = 'Antes de elegir, lee de nuevo qué te preguntan y descarta las alternativas que no pueden ser.'
    return _item('apuro_relativo', 'Algunas respuestas fueron más rápidas que tu ritmo', f'{que_paso} {aprender}', incorrectas, n,
                 len(respondidas), 'atencion', tema='ritmo', nivel_evidencia='medio', que_paso=que_paso,
                 que_aprender=aprender, que_hacer=hacer, impacto=n)


def _atasco(filas: list[dict]) -> dict | None:
    """Mucho más tiempo que en sus otras preguntas y la pregunta no quedó resuelta. No afirma esfuerzo ni comprensión."""
    con_tiempo = [f for f in filas if f.get('duracion_total')]
    if len(con_tiempo) < MIN_PREGUNTAS_RITMO:
        return None
    propia = _mediana([f['duracion_total'] for f in con_tiempo])
    atascos = [f['numero'] for f in con_tiempo if f['duracion_total'] >= ATASCO_VECES * propia
               and f.get('estado') in ('Respondida_Incorrecta', 'Descubierta')]
    if len(atascos) < MIN_ATASCOS:
        return None
    n = len(atascos)
    que_paso = f'En {_preguntas(atascos)} pasaste bastante más tiempo que en tus otras preguntas y no {_plural(n, "quedó resuelta", "quedaron resueltas")}.'
    aprender = 'A veces ayuda soltar una pregunta y volver con la cabeza fresca.'
    hacer = 'Marca la pregunta, sigue con las demás y vuelve a ella al final.'
    return _item('atasco', 'Preguntas que te tomaron mucho tiempo', f'{que_paso} {aprender}', atascos, n, len(con_tiempo),
                 'atencion', tema='ritmo', nivel_evidencia='medio', que_paso=que_paso, que_aprender=aprender,
                 que_hacer=hacer, impacto=n)


def _dejo_y_volvio(filas: list[dict]) -> dict | None:
    """Preguntas vistas sin responder en la primera visita y respondidas al volver. Requiere orden de visitas confiable."""
    numeros = [f['numero'] for f in filas if f.get('estado') in ('Respondida_Correcta', 'Respondida_Incorrecta')
               and f.get('visitas') and not f['visitas'][0]['respondio'] and any(v['respondio'] for v in f['visitas'][1:])]
    if len(numeros) < MIN_DEJO_Y_VOLVIO:
        return None
    correctas = [f['numero'] for f in filas if f['numero'] in numeros and f['estado'] == 'Respondida_Correcta']
    n = len(numeros)
    que_paso = (f'Dejaste {_preguntas(numeros)} para después y volviste a responder{_plural(n, "la", "las")}'
                f'; {len(correctas)} de {n} {_plural(len(correctas), "quedó correcta", "quedaron correctas")}.')
    mitad = len(correctas) * 2 >= n
    tono = 'positivo' if mitad else 'neutro'
    aprender = ('Dejar una pregunta para después y volver te dio otra oportunidad de resolverla.' if mitad
                else 'Volver a una pregunta dejada para después no siempre alcanza: conviene dejar anotado dónde te trabaste.')
    hacer = ('Si una pregunta se te hace difícil, márcala, sigue y vuelve al final, como lo hiciste.' if mitad
             else 'Antes de dejarla para después, anota en el papel qué datos tienes y dónde te trabaste.')
    return _item('dejo_y_volvio', 'Dejaste preguntas para después y volviste', f'{que_paso} {aprender}', numeros, n, len(filas),
                 tono, tema='recorrido', nivel_evidencia='medio', que_paso=que_paso, que_aprender=aprender,
                 que_hacer=hacer, impacto=0 if mitad else n)


def _puntaje(item: dict) -> float:
    return (PESO_TEMA.get(item.get('tema') or '', 1) * 10 + _NIVEL_EVIDENCIA.get(item.get('nivel_evidencia') or '', 1) * 2
            + min(item.get('impacto') or 0, 5))


def priorizar(candidatos: list[dict], maximo: int = MAX_TARJETAS) -> list[dict]:
    """Elige las tarjetas a mostrar: máximo `maximo`, una por tema, una oportunidad principal y a lo más una positiva.

    Una tarjeta cuyas preguntas ya están todas citadas por otra elegida se descarta (gana la de mayor puntaje).
    """
    ordenados = sorted(candidatos, key=lambda i: -_puntaje(i))
    elegidos: list[dict] = []
    temas: set[str] = set()
    for item in ordenados:
        tema = item.get('tema') or item['codigo']
        if tema in temas:
            continue
        if item['tono'] == 'positivo' and any(e['tono'] == 'positivo' for e in elegidos):
            continue
        if item['preguntas'] and set(item['preguntas']) <= {n for e in elegidos for n in e['preguntas']}:
            continue   # no aporta preguntas nuevas
        elegidos.append(item)
        temas.add(tema)
        if len(elegidos) == maximo:
            break
    # La principal (una oportunidad, si existe) va primero.
    elegidos.sort(key=lambda i: (i['tono'] == 'positivo', -_puntaje(i)))
    return elegidos


def indicadores_estudiante(filas: list[dict], encontraron_curso: dict[int, float] | None = None) -> list[dict]:
    """Buenas prácticas de una persona. Lista vacía si no hay evidencia suficiente (nunca se rellena).

    `encontraron_curso`: {número de pregunta: proporción del curso que la encontró}, para no presentar como falla
    personal una pregunta que casi nadie encontró.
    """
    candidatos = [c for c in (
        _balance_de_cambios(filas),
        _recorrido_completo(filas),
        _preguntas_sin_ver(filas, encontraron_curso),
        _vista_sin_responder(filas),
        _revision_sin_deteccion(filas),
        _apuro_relativo(filas),
        _atasco(filas),
        _dejo_y_volvio(filas),
    ) if c]
    return priorizar(candidatos)


def marcar_continuidad(items: list[dict], items_anteriores: list[dict], actividad_anterior: str | None) -> list[dict]:
    """Marca las oportunidades que ya aparecieron en la actividad anterior de la misma persona.

    Solo informa la repetición («ya te apareció la vez pasada: ¿lo probaste?»); no la juzga ni cambia el orden.
    """
    previos = {i['codigo'] for i in items_anteriores if i['tono'] == 'atencion'}
    for item in items:
        if item['tono'] == 'atencion' and item['codigo'] in previos:
            item['vista_antes'] = True
            item['actividad_anterior'] = actividad_anterior
    return items


def proporcion_que_encontro(filas_por_estudiante: list[list[dict]]) -> dict[int, float]:
    """Por pregunta, qué proporción de quienes enviaron la actividad la encontró."""
    total = len(filas_por_estudiante)
    if total < MIN_PARA_CURSO:
        return {}
    vistas: dict[int, int] = {}
    for filas in filas_por_estudiante:
        for f in filas:
            vistas[f['numero']] = vistas.get(f['numero'], 0) + (0 if f.get('estado') == 'No_Encontrada' else 1)
    return {num: n / total for num, n in vistas.items()}


# ============================================================================
# Curso: dos bloques, «habitos» (qué practicar en clase) y «diseno» (qué revisar de la actividad)
# ============================================================================

def indicadores_curso(filas_por_estudiante: list[list[dict]]) -> list[dict]:
    """Observaciones del curso sobre quienes enviaron la actividad (misma cohorte que el resto de la analítica)."""
    n_est = len(filas_por_estudiante)
    if n_est == 0:
        return []
    salida: list[dict] = []

    por_pregunta: dict[int, dict] = {}
    for filas in filas_por_estudiante:
        for f in filas:
            d = por_pregunta.setdefault(f['numero'], dict(det=0, cambiaron=0, vieron=0))
            if f.get('n_cambios') is not None:
                d['det'] += 1
                d['cambiaron'] += 1 if f['n_cambios'] > 0 else 0
            if f.get('estado') != 'No_Encontrada':
                d['vieron'] += 1
    total_preguntas = len(por_pregunta)

    # ---- Diseño de la actividad ------------------------------------------------------------------------------
    muchos_cambios = [num for num, d in por_pregunta.items()
                      if d['det'] >= MIN_PARA_CURSO and d['cambiaron'] >= MIN_ESTUDIANTES_PREGUNTA
                      and d['cambiaron'] / d['det'] >= CAMBIOS_ALTO]
    if muchos_cambios:
        una = len(muchos_cambios) == 1
        salida.append(_item(
            'preguntas_muchos_cambios', 'Preguntas donde muchos cambiaron de respuesta',
            f'En {"la pregunta" if una else "las preguntas"} {_lista(muchos_cambios)} al menos el {CAMBIOS_ALTO * 100:g} % '
            f'de los estudiantes con registro cambió su respuesta. Conviene revisar si {"el enunciado" if una else "los enunciados"} '
            'o las alternativas pueden prestarse a dudas.',
            muchos_cambios, len(muchos_cambios), total_preguntas, 'atencion', bloque='diseno', nivel_evidencia='alto'))

    if n_est >= MIN_PARA_CURSO:
        poco_vistas = [num for num, d in por_pregunta.items() if d['vieron'] / n_est < DESCUBRIMIENTO_BAJO]
        if poco_vistas:
            una = len(poco_vistas) == 1
            salida.append(_item(
                'preguntas_poco_descubiertas', 'Preguntas a las que pocos llegaron',
                f'Menos del {DESCUBRIMIENTO_BAJO * 100:g} % de los estudiantes llegó a {"la pregunta" if una else "las preguntas"} '
                f'{_lista(poco_vistas)}. Puede deberse a su ubicación en el juego o al tiempo disponible; '
                f'los resultados de {"esa pregunta tienen" if una else "esas preguntas tienen"} menos base.',
                poco_vistas, len(poco_vistas), total_preguntas, 'atencion', bloque='diseno', nivel_evidencia='alto'))

    # ---- Hábitos del curso -----------------------------------------------------------------------------------
    cambios_malos = cambios_buenos = 0
    con_empeoro = 0
    for filas in filas_por_estudiante:
        empeoro = False
        for f in filas:
            if f.get('clasificacion') == 'correcta_a_incorrecta':
                cambios_malos += 1
                empeoro = True
            elif f.get('clasificacion') == 'incorrecta_a_correcta':
                cambios_buenos += 1
        con_empeoro += 1 if empeoro else 0
    if n_est >= MIN_PARA_CURSO and con_empeoro >= MIN_ESTUDIANTES_CAMBIOS and con_empeoro / n_est >= CORRECTA_A_INCORRECTA_CURSO:
        detalle = (f'{con_empeoro} de {n_est} estudiantes cambiaron al menos una respuesta correcta por una incorrecta. '
                   'Puede ayudar recordar que conviene cambiar una respuesta solo si hay una razón clara.')
        if cambios_malos + cambios_buenos >= MIN_CAMBIOS_CIFRA:
            detalle += (f' De {cambios_malos + cambios_buenos} cambios hechos en el curso, {cambios_buenos} '
                        f'{_plural(cambios_buenos, "mejoró", "mejoraron")} la respuesta y {cambios_malos} {_plural(cambios_malos, "la empeoró", "la empeoraron")}.')
        salida.append(_item('estudiantes_correcta_a_incorrecta', 'Cambios que empeoraron la respuesta', detalle,
                            [], con_empeoro, n_est, 'atencion', bloque='habitos', nivel_evidencia='alto'))

    sin_recorrido = sum(1 for filas in filas_por_estudiante if any(f.get('estado') == 'No_Encontrada' for f in filas))
    if sin_recorrido:
        una = sin_recorrido == 1
        salida.append(_item(
            'sin_recorrido_completo', 'Estudiantes que no vieron todas las preguntas',
            f'{sin_recorrido} de {n_est} estudiantes que enviaron la actividad {_plural(sin_recorrido, "no encontró", "no encontraron")} '
            f'todas las preguntas. {"Su resultado no permite saber qué habría respondido en las que no vio." if una else "Sus resultados no permiten saber qué habrían respondido en las que no vieron."}',
            [], sin_recorrido, n_est, 'atencion', bloque='habitos', nivel_evidencia='alto'))
    con_apuro = sum(1 for filas in filas_por_estudiante if _apuro_relativo(filas))
    if n_est >= MIN_PARA_CURSO and con_apuro / n_est >= APURO_CURSO:
        salida.append(_item(
            'curso_apuro', 'Respuestas más rápidas de lo habitual',
            f'{con_apuro} de {n_est} estudiantes dieron varias respuestas incorrectas mucho más rápido que su propio ritmo '
            'en esta actividad. Puede ayudar practicar en clase leer de nuevo qué preguntan antes de elegir.',
            [], con_apuro, n_est, 'atencion', bloque='habitos', nivel_evidencia='medio'))
    completos = n_est - sin_recorrido
    if n_est >= MIN_PARA_CURSO and total_preguntas >= MIN_PREGUNTAS_RECORRIDO and completos / n_est >= RECORRIDO_COMPLETO_CURSO:
        salida.append(_item(
            'curso_recorrido_completo', 'Casi todos recorrieron la actividad',
            f'{completos} de {n_est} estudiantes que enviaron la actividad encontraron todas las preguntas.',
            [], completos, n_est, 'positivo', bloque='habitos', nivel_evidencia='alto'))
    return salida


def _visitas(eventos: list) -> list[dict] | None:
    """Visitas en orden cronológico ({duracion, respondio}); None si los segundos no permiten ordenarlas con certeza."""
    if len(eventos) <= 1:
        return [dict(duracion=getattr(e, 'duracion_segundos', None), respondio=getattr(e, 'id_alternativa_seleccionada', None) is not None)
                for e in eventos]
    segundos = [getattr(e, 'ocurrio_al_segundo', None) for e in eventos]
    if any(x is None for x in segundos) or len(set(segundos)) != len(segundos):
        return None
    return [dict(duracion=getattr(e, 'duracion_segundos', None), respondio=getattr(e, 'id_alternativa_seleccionada', None) is not None)
            for e in sorted(eventos, key=lambda e: e.ocurrio_al_segundo)]


def fila_interaccion(numero: int, estado: str | None, clasificacion: str, n_cambios: int | None,
                     eventos: list) -> dict:
    """Arma la fila de entrada a partir de los eventos crudos de una pregunta.

    `visitas` (None si el orden no es confiable) y `duracion_respuesta` (duración de la última visita que respondió)
    alimentan las reglas de ritmo.
    """
    duraciones = [e.duracion_segundos for e in eventos if getattr(e, 'duracion_segundos', None) is not None]
    visitas = _visitas(eventos)
    con_respuesta = [v['duracion'] for v in (visitas or []) if v['respondio'] and v['duracion'] is not None]
    return dict(numero=numero, estado=estado, clasificacion=clasificacion, n_cambios=n_cambios,
                n_eventos=len(eventos), duracion_total=sum(duraciones) if duraciones else None,
                visitas=visitas, duracion_respuesta=con_respuesta[-1] if con_respuesta else None)
