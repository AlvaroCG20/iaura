"""Recomendaciones para el estudiante, derivadas solo de sus resultados reales por tema.

Son deterministas: no usan IA ni suposiciones. Hablan de cada contenido por su nombre sencillo (el mismo que ve el
estudiante en el resto de la pantalla), no por el código ni la redacción oficial del currículo. Si el estudiante no
terminó la actividad no se generan, porque su logro no es interpretable (ver `calcular_estudiante`).
"""
from __future__ import annotations

MAX_REFUERZO = 4
MAX_EN_DESARROLLO = 2


def _limpiar(descripcion: str) -> str:
    return (descripcion or '').strip().rstrip('.').strip()


def _tema(o) -> tuple[str, str | None, str]:
    """(nombre, nombre sencillo si existe, explicación). Sin nombre sencillo se usa la descripción oficial como último recurso."""
    sencillo = (getattr(o, 'nombre_sencillo', None) or '').strip() or None
    explicacion = (getattr(o, 'explicacion_sencilla', None) or '').strip()
    return (sencillo or _limpiar(o.descripcion_oa)), sencillo, explicacion


def _preguntas(n: int) -> str:
    return 'pregunta' if n == 1 else 'preguntas'


def generar_recomendaciones(objetivos, finalizo: bool) -> list[dict]:
    """`objetivos`: elementos con codigo_oa, descripcion_oa, nombre_sencillo, explicacion_sencilla, n_preguntas, n_correctas, porcentaje_logro, nivel_logro."""
    if not finalizo:
        return []
    por_reforzar = sorted((o for o in objetivos if o.nivel_logro == 'Por_Reforzar'), key=lambda o: o.porcentaje_logro)
    en_desarrollo = sorted((o for o in objetivos if o.nivel_logro == 'Medio'), key=lambda o: o.porcentaje_logro)

    recomendaciones = []
    for o in por_reforzar[:MAX_REFUERZO]:
        nombre, sencillo, explicacion = _tema(o)
        detalle = f' {explicacion}' if explicacion else ''
        recomendaciones.append(dict(
            codigo_oa=o.codigo_oa, tema=sencillo,
            titulo='Te conviene reforzar',
            mensaje=(f'Te recomendamos practicar: {nombre}.{detalle} '
                     f'En esta actividad acertaste {o.n_correctas} de {o.n_preguntas} {_preguntas(o.n_preguntas)} de este tema.'),
            prioridad=1))
    for o in en_desarrollo[:MAX_EN_DESARROLLO]:
        nombre, sencillo, _ = _tema(o)
        recomendaciones.append(dict(
            codigo_oa=o.codigo_oa, tema=sencillo,
            titulo='Vas avanzando',
            mensaje=(f'Ya tienes una base en: {nombre}. '
                     f'Repasarlo un poco más te ayudará a dominarlo ({o.n_correctas} de {o.n_preguntas} '
                     f'{"correcta" if o.n_correctas == 1 else "correctas"}).'),
            prioridad=2))
    if not recomendaciones and objetivos:
        recomendaciones.append(dict(
            codigo_oa=None, tema=None,
            titulo='Sigue así',
            mensaje='En esta actividad no hubo temas con resultados bajos. Revisa tus respuestas para seguir afianzando lo aprendido.',
            prioridad=3))
    return recomendaciones
