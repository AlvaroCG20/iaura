# app/modules/alumno/repository.py
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.evaluacion.models import Participacion, Sesion, Actividad


def get_actividades_realizadas(db: Session, id_usuario: int, incluir_no_enviadas: bool = False) -> list:
    """
    Retorna las actividades en las que el alumno participó y ya finalizaron,
    enriquecidas con métricas de puntaje, snapshot calculado y estado de la sesión.

    Con `incluir_no_enviadas` también salen las que empezó y no envió (solo para mostrarlas en su lista:
    nunca entran a promedios, logro ni analítica).
    """
    from datetime import datetime
    from app.modules.analytics.calculo import clasificar_nivel_logro
    from app.modules.analytics.models import SnapshotSesion
    from app.modules.analytics.service import actualizar_snapshots_obsoletos
    sesiones = list(db.scalars(select(Participacion.id_sesion).where(Participacion.id_usuario == id_usuario).distinct()))
    actualizar_snapshots_obsoletos(db, sesiones)

    statement = (
        select(
            Participacion.id_participacion,
            Actividad.nombre.label("nombre_actividad"),
            Actividad.id_actividad,
            Participacion.id_sesion,
            Participacion.fecha_inicio,
            Participacion.fecha_fin,
            Participacion.tiempo_demorado_total_segundos,
            Participacion.puntaje_final,
            Participacion.total_preguntas_actividad,
            Sesion.fecha_fin.label("sesion_fecha_fin"),
            SnapshotSesion.id_snapshot,
        )
        .join(Sesion, Participacion.id_sesion == Sesion.id_sesion)
        .join(Actividad, Sesion.id_actividad == Actividad.id_actividad)
        .outerjoin(SnapshotSesion, Sesion.id_sesion == SnapshotSesion.id_sesion)
        .where(Participacion.id_usuario == id_usuario)
        .order_by(func.coalesce(Participacion.fecha_fin, Participacion.fecha_inicio).desc())
    )
    if not incluir_no_enviadas:
        statement = statement.where(Participacion.fecha_fin.isnot(None))
    rows = db.execute(statement).mappings().all()
    ahora = datetime.utcnow()

    resultado = []
    for r in rows:
        pct = float(r["puntaje_final"]) if r["puntaje_final"] is not None else None
        s_fin = r["sesion_fecha_fin"]
        cerrada = bool(s_fin and ahora >= s_fin)
        enviada = r["fecha_fin"] is not None
        disp = enviada and cerrada and (r["id_snapshot"] is not None)


        resultado.append({
            "id_participacion": r["id_participacion"],
            "nombre_actividad": r["nombre_actividad"],
            "id_actividad": r["id_actividad"],
            "id_sesion": r["id_sesion"],
            "fecha_inicio": r["fecha_inicio"],
            "fecha_fin": r["fecha_fin"],
            "tiempo_demorado_total_segundos": r["tiempo_demorado_total_segundos"],
            "puntaje_final": r["puntaje_final"],
            "total_preguntas_actividad": r["total_preguntas_actividad"],
            "porcentaje_logro": pct if disp else None,
            "nivel_logro": clasificar_nivel_logro(pct) if disp and pct is not None else None,
            "resultados_disponibles": disp,
            "sesion_cerrada": cerrada,
            "enviada": enviada,
        })
    return resultado
