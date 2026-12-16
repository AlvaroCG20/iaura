"""Calificaciones de una actividad cerrada: arma la tabla de notas con la escala guardada y los ajustes del docente."""
from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.analytics.service import es_sesion_cerrada
from app.modules.calificaciones import calculo
from app.modules.calificaciones.calculo import Escala
from app.modules.calificaciones.models import AjusteCalificacion, EscalaCalificacion
from app.modules.docente.acceso import exigir_visible
from app.modules.docente.router import _validar_pertenencia_curso, lista_alumnos_sesion
from app.modules.evaluacion.models import Actividad, Sesion


def sala_cerrada_del_docente(db: Session, docente, id_sesion: int) -> Sesion:
    """404 si no existe, 403 si no es de un curso suyo, 409 si todavía no termina (mismas reglas que la analítica)."""
    sesion = db.get(Sesion, id_sesion)
    if not sesion:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Sesión no encontrada.")
    _validar_pertenencia_curso(db, docente.id_usuario, sesion.id_curso_anio)
    exigir_visible(db, docente.id_usuario, sesion)
    if sesion.fecha_inicio and datetime.utcnow() < sesion.fecha_inicio:
        raise HTTPException(status.HTTP_409_CONFLICT, "La actividad está programada y todavía no empieza.")
    if not es_sesion_cerrada(sesion, margen_segundos=0):
        raise HTTPException(status.HTTP_409_CONFLICT, "Las calificaciones estarán disponibles cuando la actividad se cierre.")
    return sesion


def escala_de(db: Session, id_sesion: int) -> Escala:
    fila = db.get(EscalaCalificacion, id_sesion)
    if not fila:
        return calculo.POR_DEFECTO
    return Escala(fila.exigencia, fila.nota_min, fila.nota_aprob, fila.nota_max, int(fila.decimales))


def guardar_escala(db: Session, docente, id_sesion: int, e: Escala) -> None:
    errores = calculo.validar(e)
    if errores:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, " ".join(errores))
    fila = db.get(EscalaCalificacion, id_sesion)
    if not fila:
        fila = EscalaCalificacion(id_sesion=id_sesion)
        db.add(fila)
    fila.exigencia, fila.nota_min, fila.nota_aprob, fila.nota_max, fila.decimales = e.exigencia, e.nota_min, e.nota_aprob, e.nota_max, e.decimales
    fila.actualizado_por = docente.id_usuario
    fila.actualizado_en = datetime.utcnow()


def construir(db: Session, docente, id_sesion: int) -> dict:
    """Escala vigente, una fila por estudiante matriculado (sin nota si no envió), resumen y distribución."""
    sesion = sala_cerrada_del_docente(db, docente, id_sesion)
    e = escala_de(db, id_sesion)
    ajustes = {a.id_usuario: a for a in db.scalars(select(AjusteCalificacion).where(AjusteCalificacion.id_sesion == id_sesion))}
    actividad = db.get(Actividad, sesion.id_actividad) if sesion.id_actividad else None
    filas, notas = [], []
    for x in lista_alumnos_sesion(id_sesion=id_sesion, db=db, current_user=docente):
        calculada = nota = None
        ajuste = None
        if x.finalizo and x.porcentaje_logro is not None:
            calculada = nota = calculo.nota_para(x.porcentaje_logro, e)
            ajuste = ajustes.get(x.id_usuario)
            if ajuste:
                nota = ajuste.nota
            notas.append(nota)
        filas.append({"id_usuario": x.id_usuario, "nombre": x.nombre_usuario, "numero_estudiante": x.numero_estudiante,
                      "finalizo": bool(x.finalizo), "porcentaje_logro": x.porcentaje_logro, "nota_calculada": calculada, "nota": nota,
                      "ajustada": ajuste is not None, "motivo_ajuste": ajuste.motivo if ajuste else None,
                      "aprobado": None if nota is None else calculo.aprobado(nota, e)})
    resumen = calculo.resumir(notas, e)
    resumen["n_sin_nota"] = sum(1 for f in filas if f["nota"] is None)
    return {"id_sesion": id_sesion, "actividad": actividad.nombre if actividad else None,
            "escala": {"exigencia": e.exigencia, "nota_min": e.nota_min, "nota_aprob": e.nota_aprob, "nota_max": e.nota_max, "decimales": e.decimales},
            "es_escala_por_defecto": db.get(EscalaCalificacion, id_sesion) is None, "filas": filas, "resumen": resumen}


def ajustar(db: Session, docente, id_sesion: int, id_usuario: int, nota: float, motivo: str) -> None:
    sala_cerrada_del_docente(db, docente, id_sesion)
    e = escala_de(db, id_sesion)
    fila = next((f for f in construir(db, docente, id_sesion)["filas"] if f["id_usuario"] == id_usuario), None)
    if fila is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ese estudiante no está en la actividad.")
    if not fila["finalizo"]:
        raise HTTPException(status.HTTP_409_CONFLICT, "Quien no envió la actividad no tiene nota que ajustar.")
    nota = calculo.redondear(nota, e.decimales)
    if not e.nota_min <= nota <= e.nota_max:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"La nota debe estar entre {e.nota_min} y {e.nota_max}.")
    actual = db.scalar(select(AjusteCalificacion).where(AjusteCalificacion.id_sesion == id_sesion, AjusteCalificacion.id_usuario == id_usuario))
    if not actual:
        actual = AjusteCalificacion(id_sesion=id_sesion, id_usuario=id_usuario)
        db.add(actual)
    actual.nota, actual.motivo, actual.ajustado_por, actual.ajustado_en = nota, motivo.strip(), docente.id_usuario, datetime.utcnow()


def quitar_ajuste(db: Session, docente, id_sesion: int, id_usuario: int) -> None:
    sala_cerrada_del_docente(db, docente, id_sesion)
    actual = db.scalar(select(AjusteCalificacion).where(AjusteCalificacion.id_sesion == id_sesion, AjusteCalificacion.id_usuario == id_usuario))
    if actual:
        db.delete(actual)
