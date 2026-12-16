"""Reglas del resumen del docente: qué cursos entran y cómo se promedia.

Separadas del endpoint para poder probarlas sin base de datos.
"""
from datetime import datetime


def anio_vigente(cursos, hoy: datetime | None = None) -> int | None:
    """Año de los «cursos activos»: el año calendario si el docente tiene cursos de ese año; si no (por ejemplo, en
    enero, antes de que se asignen los nuevos), el más reciente que tenga asignado, para no mostrar un resumen vacío."""
    anios = {c["anio"] for c in cursos}
    if not anios:
        return None
    actual = (hoy or datetime.utcnow()).year
    return actual if actual in anios else max(anios)


def promedio_ponderado(resumenes) -> tuple[float | None, int]:
    """Logro promedio ponderado por los estudiantes considerados en cada actividad.

    Un promedio simple de promedios haría pesar igual una actividad de 9 estudiantes que una de 30; aquí pesa cada
    estudiante evaluado, que es la misma base de la distribución de resultados. Devuelve (promedio, estudiantes
    considerados); (None, 0) si no hay actividades con estudiantes.
    """
    validos = [(rc.promedio_porcentaje_logro, rc.n_alumnos_considerados) for rc in resumenes
               if rc.promedio_porcentaje_logro is not None and (rc.n_alumnos_considerados or 0) > 0]
    total = sum(n for _, n in validos)
    if not total:
        return None, 0
    return round(sum(logro * n for logro, n in validos) / total, 2), total


def promedio_tiempo_minutos(segundos) -> tuple[float | None, int]:
    """Tiempo promedio (en minutos) que registró el juego, y cuántas participaciones lo respaldan.

    Solo cuentan las entregas con un tiempo observado (> 0): un tiempo vacío o en 0 es «sin dato», no una entrega
    instantánea, y bajaría el promedio. Es una pista de contexto; no interviene en el logro ni en la prioridad.
    """
    validos = [float(s) for s in segundos if s is not None and s > 0]
    if not validos:
        return None, 0
    return round(sum(validos) / len(validos) / 60.0, 3), len(validos)


def distribucion_de_logro(resumenes) -> dict[str, int]:
    """Estudiantes evaluados por tramo de logro, sumando las actividades (una persona cuenta una vez por actividad)."""
    return {
        "bajo_50": sum(rc.n_alumnos_bajo_50 for rc in resumenes),
        "de_50_a_74": sum(rc.n_alumnos_50_a_74 for rc in resumenes),
        "75_o_mas": sum(rc.n_alumnos_75_mas for rc in resumenes),
    }
