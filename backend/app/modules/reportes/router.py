# app/modules/reportes/router.py
# Reportes descargables del docente (PDF y Excel). Se construyen al pedirlos a partir de lo ya calculado.
from __future__ import annotations

import logging
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.auth.models import Usuario
from app.modules.reportes import constructores
from app.modules.reportes.excel import renderizar_excel
from app.modules.reportes.models import HistorialReporte
from app.modules.reportes.pdf import renderizar_pdf
from app.modules.reportes.schemas import GenerarReporteIn, HistorialItemOut
from app.shared.dependencies import get_current_user, get_db

logger = logging.getLogger(__name__)
router = APIRouter()
MAX_HISTORIAL = 20
TIPOS_MIME = {"pdf": "application/pdf", "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}


def _require_docente(current_user: Usuario = Depends(get_current_user)) -> Usuario:
    if not current_user.rol or current_user.rol.nombre != "Docente":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Acceso permitido solo para docentes.")
    return current_user


def _construir(db: Session, docente: Usuario, datos: GenerarReporteIn):
    if datos.tipo == "informe_actividad":
        return constructores.informe_actividad(db, docente, datos.id_sesion, incluir_numero=datos.incluir_numero,
                                               incluir_ia=datos.incluir_recomendaciones_ia, solo_recorrido_completo=datos.solo_recorrido_completo)
    if datos.tipo == "notas_actividad":
        return constructores.notas_actividad(db, docente, datos.id_sesion, incluir_numero=datos.incluir_numero)
    if datos.tipo == "informe_estudiante":
        return constructores.informe_estudiante(db, docente, datos.id_sesion, datos.id_usuario, incluir_numero=datos.incluir_numero,
                                                incluir_ia=datos.incluir_recomendaciones_ia)
    return constructores.planilla_curso(db, docente, datos.id_curso_anio, incluir_numero=datos.incluir_numero)


@router.post("", summary="Genera y descarga un reporte")
def generar_reporte(datos: GenerarReporteIn, db: Session = Depends(get_db), docente: Usuario = Depends(_require_docente)):
    reporte = _construir(db, docente, datos)   # 403/404/409 los decide cada constructor con las mismas reglas de las pantallas
    try:
        contenido = renderizar_pdf(reporte) if datos.formato == "pdf" else renderizar_excel(reporte)
    except Exception:
        logger.exception("No se pudo generar el reporte %s", datos.tipo)
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "No pudimos generar el reporte. Inténtalo de nuevo.")
    alcance = datos.model_dump(exclude={"tipo", "formato", "incluir_numero"}, exclude_none=True)
    db.add(HistorialReporte(id_docente=docente.id_usuario, tipo=datos.tipo, formato=datos.formato, alcance=alcance,
                            titulo=f"{reporte.titulo} · {reporte.subtitulo}"[:200], incluye_numero=datos.incluir_numero))
    db.commit()
    nombre = f"{reporte.nombre_archivo}.{datos.formato}"
    return Response(contenido, media_type=TIPOS_MIME[datos.formato], headers={
        "Content-Disposition": f"attachment; filename=\"reporte.{datos.formato}\"; filename*=UTF-8''{quote(nombre)}",
        "Access-Control-Expose-Headers": "Content-Disposition", "Cache-Control": "no-store"})


@router.get("/historial", response_model=list[HistorialItemOut], summary="Últimos reportes generados por el docente")
def historial(db: Session = Depends(get_db), docente: Usuario = Depends(_require_docente)):
    return list(db.scalars(select(HistorialReporte).where(HistorialReporte.id_docente == docente.id_usuario)
                           .order_by(HistorialReporte.creado_en.desc(), HistorialReporte.id.desc()).limit(MAX_HISTORIAL)))
