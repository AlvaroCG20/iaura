# app/modules/refuerzo/service.py
# Reglas de la actividad de refuerzo: cupo, máquina de estados y construcción de las respuestas.
#
# La máquina de estados trabaja sobre los objetos ORM sin tocar la base de datos, así se prueba sin ella.
# El servidor es quien manda el tiempo y quien decide qué se muestra: antes de finalizar nunca se entrega la alternativa
# correcta ni la resolución.
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Literal

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.modules.analytics import repository as an_repo
from app.modules.analytics.service import es_sesion_cerrada
from app.modules.evaluacion.models import Actividad, ActividadPregunta, Participacion
from app.modules.ia import glosario
from app.modules.refuerzo import generador
from app.modules.refuerzo.models import ActividadRefuerzo, EjercicioRefuerzo
from app.modules.refuerzo.schemas import (
    AlternativaResultadoOut, ConfigRefuerzo, cantidades_de_refuerzo, EjercicioOut, EjercicioResultadoOut, HistorialRefuerzoOut,
    OpcionesRefuerzoOut, OpcionTemaOut, RefuerzoOut, RefuerzoResumenOut,
)

MAX_REFUERZOS_POR_ESTUDIANTE = 2
LOGRO_RECOMENDADO = 75.0  # los temas por debajo de este logro se sugieren para reforzar


class ErrorRefuerzo(Exception):
    """Error de negocio. `codigo` es el estado HTTP con que se responde."""

    def __init__(self, mensaje: str, codigo: int = 409):
        super().__init__(mensaje)
        self.codigo = codigo


def _ahora() -> datetime:
    return datetime.now(timezone.utc)


# ============================================================================
# Máquina de estados (pura)
# ============================================================================

def modalidad(act: ActividadRefuerzo) -> Literal["libre", "simulacro"]:
    return "simulacro" if act.tiempo_limite_seg else "libre"


def segundos_restantes(act: ActividadRefuerzo, ahora: datetime) -> int | None:
    """Solo en simulacro en curso. Se calcula desde la hora de término que fijó el servidor, no desde el reloj del cliente."""
    if act.estado != "en_curso" or act.expira_en is None:
        return None
    return max(0, int((act.expira_en - ahora).total_seconds()))


def expirada(act: ActividadRefuerzo, ahora: datetime) -> bool:
    return act.estado == "en_curso" and act.expira_en is not None and ahora >= act.expira_en


def iniciar(act: ActividadRefuerzo, ahora: datetime) -> None:
    """lista → en_curso. Es idempotente: volver a entrar a una actividad en curso no reinicia el tiempo."""
    if act.estado == "en_curso":
        return
    if act.estado != "lista":
        raise ErrorRefuerzo("Esta actividad no se puede iniciar.")
    act.estado = "en_curso"
    act.iniciada_en = ahora
    act.expira_en = ahora + timedelta(seconds=act.tiempo_limite_seg) if act.tiempo_limite_seg else None


def finalizar(act: ActividadRefuerzo, ahora: datetime) -> None:
    """en_curso → finalizada, con el puntaje calculado aquí. Si el tiempo ya se había acabado, cuenta hasta la hora de término."""
    if act.estado == "finalizada":
        return
    if act.estado != "en_curso":
        raise ErrorRefuerzo("Solo se puede finalizar una actividad que está en curso.")
    fin = min(ahora, act.expira_en) if act.expira_en else ahora
    for ej in act.ejercicios:
        marcada = ej.respuesta_marcada
        ej.es_correcta = marcada is not None and 0 <= marcada < len(ej.alternativas) and bool(ej.alternativas[marcada]["es_correcta"])
    act.puntaje = sum(1 for ej in act.ejercicios if ej.es_correcta)
    act.total = len(act.ejercicios)
    act.finalizada_en = fin
    act.tiempo_usado_seg = max(0.0, (fin - act.iniciada_en).total_seconds()) if act.iniciada_en else None
    act.estado = "finalizada"


def aplicar_expiracion(act: ActividadRefuerzo, ahora: datetime) -> bool:
    """Si el simulacro se acabó, lo finaliza con lo guardado. Devuelve True si cambió el estado."""
    if expirada(act, ahora):
        finalizar(act, ahora)
        return True
    return False


def responder(act: ActividadRefuerzo, numero: int, indice: int | None, ahora: datetime) -> EjercicioRefuerzo:
    """Guarda (o cambia, o borra) la respuesta de un ejercicio."""
    if aplicar_expiracion(act, ahora):
        raise ErrorRefuerzo("El tiempo del simulacro terminó: tu actividad se finalizó con las respuestas guardadas.")
    if act.estado == "finalizada":
        raise ErrorRefuerzo("La actividad ya está finalizada: no se pueden cambiar las respuestas.")
    if act.estado != "en_curso":
        raise ErrorRefuerzo("Primero debes comenzar la actividad.")
    ejercicio = next((e for e in act.ejercicios if e.numero == numero), None)
    if ejercicio is None:
        raise ErrorRefuerzo("Ese ejercicio no existe.", 404)
    if indice is not None and not 0 <= indice < len(ejercicio.alternativas):
        raise ErrorRefuerzo("Esa alternativa no existe.", 422)
    ejercicio.respuesta_marcada = indice
    ejercicio.respondida_en = ahora if indice is not None else None
    return ejercicio


# ============================================================================
# Respuestas: qué se muestra en cada estado
# ============================================================================

def resumen_de(act: ActividadRefuerzo) -> RefuerzoResumenOut:
    return RefuerzoResumenOut(
        id=act.id, nombre=act.nombre, estado=act.estado, modalidad=modalidad(act),
        cantidad=act.total or (act.config or {}).get("cantidad", 0), creada_en=act.creada_en,
        finalizada_en=act.finalizada_en, puntaje=act.puntaje, total=act.total or 0)


def detalle_de(act: ActividadRefuerzo, ahora: datetime, numeros_origen: dict[int, int] | None = None) -> RefuerzoOut:
    """Respuesta completa. Antes de finalizar no incluye `es_correcta` ni `pasos`; solo la entrega finalizada."""
    numeros_origen = numeros_origen or {}
    ejercicios = resultados = None
    if act.estado in ("lista", "en_curso"):
        ejercicios = [EjercicioOut(numero=e.numero, tema=e.tema, enunciado=e.enunciado,
                                   alternativas=[a["texto"] for a in e.alternativas],
                                   respuesta_marcada=e.respuesta_marcada if act.estado == "en_curso" else None)
                      for e in act.ejercicios]
    elif act.estado == "finalizada":
        resultados = [EjercicioResultadoOut(
            numero=e.numero, tema=e.tema, enunciado=e.enunciado,
            alternativas=[AlternativaResultadoOut(texto=a["texto"], es_correcta=bool(a["es_correcta"])) for a in e.alternativas],
            respuesta_marcada=e.respuesta_marcada, es_correcta=bool(e.es_correcta), pasos=list(e.pasos),
            pregunta_origen=numeros_origen.get(e.id_pregunta_origen), verificado_numericamente=e.verificado_numericamente)
            for e in act.ejercicios]
    mensaje = None
    if act.estado == "error":
        mensaje = "No pudimos crear tu actividad esta vez. No cuenta para tu límite: puedes intentarlo de nuevo."
    elif act.estado == "generando":
        mensaje = "Estamos creando tus ejercicios. Puedes salir y volver: seguirá en tu historial."
    return RefuerzoOut(
        id=act.id, nombre=act.nombre, estado=act.estado, config=ConfigRefuerzo(**{
            k: v for k, v in (act.config or {}).items() if k in ConfigRefuerzo.model_fields}),
        modalidad=modalidad(act), nivel_estudiante=act.nivel_estudiante, tiempo_limite_seg=act.tiempo_limite_seg,
        segundos_restantes=segundos_restantes(act, ahora), creada_en=act.creada_en, iniciada_en=act.iniciada_en,
        finalizada_en=act.finalizada_en, puntaje=act.puntaje, total=act.total or 0, mensaje=mensaje,
        ejercicios=ejercicios, resultados=resultados)


# ============================================================================
# Base de datos
# ============================================================================

def cupo_usado(db: Session, id_usuario: int) -> int:
    """Cuenta lo generado o en generación; una generación fallida no gasta cupo."""
    return db.scalar(select(func.count(ActividadRefuerzo.id)).where(
        ActividadRefuerzo.id_usuario == id_usuario, ActividadRefuerzo.estado != "error")) or 0


def _cupo(db: Session, id_usuario: int) -> tuple[int, int, int]:
    usado = cupo_usado(db, id_usuario)
    return MAX_REFUERZOS_POR_ESTUDIANTE, usado, max(0, MAX_REFUERZOS_POR_ESTUDIANTE - usado)


def historial(db: Session, id_usuario: int) -> HistorialRefuerzoOut:
    actividades = list(db.scalars(select(ActividadRefuerzo).where(ActividadRefuerzo.id_usuario == id_usuario)
                                  .order_by(ActividadRefuerzo.creada_en.desc())))
    ahora = _ahora()
    if any(aplicar_expiracion(a, ahora) for a in actividades):
        db.commit()
    total, usado, restante = _cupo(db, id_usuario)
    return HistorialRefuerzoOut(items=[resumen_de(a) for a in actividades], cupo_total=total, cupo_usado=usado, cupo_restante=restante)


def obtener_propia(db: Session, id_actividad: int, id_usuario: int) -> ActividadRefuerzo:
    """La actividad solo existe para su dueño: para cualquier otro es como si no existiera."""
    act = db.get(ActividadRefuerzo, id_actividad)
    if act is None or act.id_usuario != id_usuario:
        raise ErrorRefuerzo("No encontramos esa actividad de refuerzo.", 404)
    return act


def _participacion_entregada(db: Session, id_participacion: int, id_usuario: int) -> Participacion:
    part = db.get(Participacion, id_participacion)
    if part is None or part.id_usuario != id_usuario:
        raise ErrorRefuerzo("No encontramos esa actividad.", 404)
    if part.fecha_fin is None:
        raise ErrorRefuerzo("Solo puedes crear un refuerzo de una actividad que ya enviaste.", 409)
    if not es_sesion_cerrada(part.sesion):
        raise ErrorRefuerzo("Podrás crear el refuerzo cuando tu docente cierre la actividad.", 409)
    return part


def _cantidades_permitidas(db: Session, id_actividad: int) -> list[int]:
    total = db.scalar(select(func.count()).select_from(ActividadPregunta).where(ActividadPregunta.id_actividad == id_actividad)) or 0
    return cantidades_de_refuerzo(total)


def opciones(db: Session, id_participacion: int, id_usuario: int) -> OpcionesRefuerzoOut:
    part = _participacion_entregada(db, id_participacion, id_usuario)
    actividad: Actividad = part.sesion.actividad
    resumen = an_repo.get_resumen_estudiante_por_participacion(db, id_participacion)
    temas, pendientes = [], False
    for d in (resumen.desempenos_oa if resumen else []):
        oa = d.oa
        if oa is None:
            continue
        pendientes = pendientes or not oa.nombre_sencillo
        temas.append(OpcionTemaOut(
            id_oa=d.id_oa, tema=oa.nombre_sencillo or (oa.descripcion or "")[:60], explicacion=oa.explicacion_sencilla,
            logro=d.porcentaje_logro, recomendado=d.porcentaje_logro < LOGRO_RECOMENDADO))
    temas.sort(key=lambda t: (not t.recomendado, t.logro if t.logro is not None else 0))
    if pendientes:
        # Mientras tanto se muestra el texto del currículo recortado; la pantalla vuelve a pedir las opciones en unos segundos.
        glosario.lanzar_nombres_de_sesion(part.id_sesion, origen='formulario_refuerzo', id_usuario=id_usuario)
    total, usado, restante = _cupo(db, id_usuario)
    return OpcionesRefuerzoOut(
        id_participacion=id_participacion, nombre_actividad=actividad.nombre, temas=temas,
        nivel_estudiante=generador._nivel_del_estudiante(db, id_usuario), tiempo_original_seg=actividad.tiempo_limite,
        tiene_intereses=bool(generador._intereses(db, id_usuario)), cantidades=_cantidades_permitidas(db, actividad.id_actividad), nombres_pendientes=pendientes, cupo_total=total, cupo_usado=usado, cupo_restante=restante)


def crear(db: Session, id_usuario: int, id_participacion: int, config: ConfigRefuerzo) -> ActividadRefuerzo:
    """Crea la actividad en estado `generando`. La generación con IA la lanza el router al terminar la transacción."""
    # Un candado por estudiante: dos clics casi simultáneos no pueden pasarse del cupo.
    db.execute(text("SELECT pg_advisory_xact_lock(:k)"), {"k": 710_000_000 + id_usuario})
    part = _participacion_entregada(db, id_participacion, id_usuario)
    if cupo_usado(db, id_usuario) >= MAX_REFUERZOS_POR_ESTUDIANTE:
        raise ErrorRefuerzo(f"Ya creaste tus {MAX_REFUERZOS_POR_ESTUDIANTE} actividades de refuerzo.", 409)
    actividad: Actividad = part.sesion.actividad
    if config.cantidad not in _cantidades_permitidas(db, actividad.id_actividad):
        raise ErrorRefuerzo("Esa cantidad de ejercicios no está disponible para esta actividad.", 422)
    tiempo_limite = None
    if config.tiempo == "simulacro":
        if not actividad.tiempo_limite:
            raise ErrorRefuerzo("La actividad original no tenía tiempo límite: elige la modalidad libre.", 422)
        tiempo_limite = int(actividad.tiempo_limite)
    if config.que_reforzar == "elegir_temas":
        resumen = an_repo.get_resumen_estudiante_por_participacion(db, id_participacion)
        validos = {d.id_oa for d in (resumen.desempenos_oa if resumen else [])}
        if not set(config.temas) <= validos:
            raise ErrorRefuerzo("Elegiste temas que no son de esa actividad.", 422)
    ordinal = cupo_usado(db, id_usuario) + 1
    act = ActividadRefuerzo(
        id_usuario=id_usuario, id_participacion_origen=part.id_participacion, id_sesion_origen=part.id_sesion,
        id_actividad_origen=actividad.id_actividad, nombre=f"Refuerzo {ordinal} · {actividad.nombre}"[:200],
        config=config.model_dump(), nivel_estudiante=generador._nivel_del_estudiante(db, id_usuario), estado="generando",
        tiempo_limite_seg=tiempo_limite, total=config.cantidad)
    db.add(act)
    db.flush()
    return act


def numeros_de_origen(db: Session, act: ActividadRefuerzo) -> dict[int, int]:
    """id de la pregunta original → su número en la actividad original (para «Basado en la pregunta N»)."""
    if not act.id_actividad_origen:
        return {}
    from app.modules.evaluacion.models import ActividadPregunta
    return {pid: orden for pid, orden in db.execute(select(ActividadPregunta.id_pregunta, ActividadPregunta.orden)
                                                     .where(ActividadPregunta.id_actividad == act.id_actividad_origen)).all()}
