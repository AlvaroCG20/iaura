# app/modules/alumno/router.py
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.modules.alumno.schemas import ActividadRealizadaOut, AlumnoDashboardResumenOut
from app.modules.alumno.repository import get_actividades_realizadas
from app.modules.analytics.calculo import clasificar_nivel_logro
from app.modules.alumno.foco import objetivos_del_foco
from app.modules.docente.dashboard import promedio_tiempo_minutos
from app.modules.analytics.models import ResumenEstudiante, DesempenoEstudianteEje, DesempenoEstudianteOA
from app.modules.evaluacion.models import EjeTematico
from app.shared.dependencies import get_db, get_current_user
from sqlalchemy import select, func
from sqlalchemy.orm import joinedload

router = APIRouter()

ROL_ALUMNO = "Alumno"


def _require_alumno(current_user=Depends(get_current_user)):
    """Verifica que el usuario autenticado tenga rol Alumno."""
    if not current_user.rol or current_user.rol.nombre != ROL_ALUMNO:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acceso permitido solo para alumnos.",
        )
    return current_user


@router.get("/actividades", response_model=list[ActividadRealizadaOut])
def actividades_realizadas(
    db: Session = Depends(get_db),
    current_user=Depends(_require_alumno),
):
    """
    Devuelve las actividades en las que el alumno participó, aunque la sala siga abierta.
    Las no enviadas (sin fecha_fin) salen marcadas con `enviada=false` y sin resultados.
    """
    return get_actividades_realizadas(db, current_user.id_usuario, incluir_no_enviadas=True)


@router.get("/resumen", response_model=AlumnoDashboardResumenOut)
def dashboard_resumen(
    db: Session = Depends(get_db),
    current_user=Depends(_require_alumno),
):
    """
    Devuelve las métricas consolidadas del dashboard del estudiante:
    promedio general, nivel de logro, tiempos, fortalezas/debilidades y últimas actividades.
    """
    actividades = get_actividades_realizadas(db, current_user.id_usuario)
    total_acts = len(actividades)

    if total_acts == 0:
        return AlumnoDashboardResumenOut(
            nombre_alumno=current_user.nombre_usuario,
            total_actividades_realizadas=0,
            promedio_logro=None,
            nivel_logro_general=None,
            tiempo_promedio_minutos=0.0,
            eje_destacado=None,
            eje_por_reforzar=None,
            ultimas_actividades=[],
        )

    disponibles = [a for a in actividades if a["resultados_disponibles"] and a["porcentaje_logro"] is not None]
    logros = [a["porcentaje_logro"] for a in disponibles]
    promedio = round(sum(logros) / len(logros), 2) if logros else None

    # El tiempo no depende del cierre de la sala: cuenta cada actividad enviada que tenga un tiempo registrado.
    tiempo_prom_min = promedio_tiempo_minutos(a["tiempo_demorado_total_segundos"] for a in actividades)[0] or 0.0

    # Determinar eje destacado y por reforzar a partir de los resúmenes calculados
    stmt_ejes = (
        select(
            EjeTematico.nombre,
            func.avg(DesempenoEstudianteEje.porcentaje_logro).label("prom"),
        )
        .join(ResumenEstudiante, DesempenoEstudianteEje.id_resumen == ResumenEstudiante.id_resumen)
        .join(EjeTematico, DesempenoEstudianteEje.id_eje == EjeTematico.id_eje)
        .where(ResumenEstudiante.id_usuario == current_user.id_usuario,
               ResumenEstudiante.id_participacion.in_([a["id_participacion"] for a in disponibles]))
        .group_by(EjeTematico.nombre)
        .order_by(func.avg(DesempenoEstudianteEje.porcentaje_logro).desc())
    )
    ejes_stats = db.execute(stmt_ejes).all()

    eje_dest = ejes_stats[0][0] if ejes_stats else None
    eje_ref = ejes_stats[-1][0] if len(ejes_stats) > 1 else None

    desempenos_oa = db.scalars(
        select(DesempenoEstudianteOA).options(joinedload(DesempenoEstudianteOA.oa))
        .join(ResumenEstudiante, DesempenoEstudianteOA.id_resumen == ResumenEstudiante.id_resumen)
        .where(ResumenEstudiante.id_usuario == current_user.id_usuario,
               ResumenEstudiante.id_participacion.in_([a["id_participacion"] for a in disponibles]))
    ).all()
    fortalezas, por_repasar = objetivos_del_foco(desempenos_oa)

    return AlumnoDashboardResumenOut(
        nombre_alumno=current_user.nombre_usuario,
        total_actividades_realizadas=total_acts,
        total_resultados_disponibles=len(disponibles),
        promedio_logro=promedio,
        nivel_logro_general=clasificar_nivel_logro(promedio) if promedio is not None else None,
        tiempo_promedio_minutos=tiempo_prom_min,
        eje_destacado=eje_dest,
        eje_por_reforzar=eje_ref,
        fortalezas=fortalezas,
        por_repasar=por_repasar,
        ultimas_actividades=actividades[:5],
    )


class ValoracionIn(BaseModel):
    indice: int
    util: bool


@router.post("/recomendaciones/{id_recomendacion}/valoracion", status_code=status.HTTP_204_NO_CONTENT)
def valorar_recomendacion(id_recomendacion: int, cuerpo: ValoracionIn, db: Session = Depends(get_db), current_user=Depends(_require_alumno)):
    """«¿Te ayudó?»: sí o no sobre una de sus recomendaciones (una respuesta por ítem y generación; se puede cambiar. Al regenerar, las anteriores se conservan). Sin texto libre."""
    from app.modules.ia.models import RecomendacionIA, ValoracionRecomendacion
    fila = db.get(RecomendacionIA, id_recomendacion)
    if fila is None or fila.id_usuario != current_user.id_usuario or fila.estado != "generada":
        raise HTTPException(status_code=404, detail="Recomendación no encontrada.")
    if not 0 <= cuerpo.indice < len(fila.contenido.get("items", [])):
        raise HTTPException(status_code=422, detail="Esa recomendación no existe.")
    previa = db.scalars(select(ValoracionRecomendacion).where(
        ValoracionRecomendacion.id_recomendacion == id_recomendacion, ValoracionRecomendacion.generacion == fila.generado_en,
        ValoracionRecomendacion.indice_item == cuerpo.indice,
        ValoracionRecomendacion.id_usuario == current_user.id_usuario)).first()
    if previa:
        previa.util = cuerpo.util
    else:
        db.add(ValoracionRecomendacion(id_recomendacion=id_recomendacion, generacion=fila.generado_en, indice_item=cuerpo.indice,
                                       item=fila.contenido["items"][cuerpo.indice], id_usuario=current_user.id_usuario, util=cuerpo.util))
    db.commit()
