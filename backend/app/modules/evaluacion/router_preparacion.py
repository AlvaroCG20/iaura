# app/modules/evaluacion/router_preparacion.py
# Endpoints para que el docente prepare una actividad: preguntas,
# actividades, sesiones (salas de juego) y asignación de estudiantes.
#
# Nota: sin autenticación por ahora (acordado para esta primera etapa).
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.modules.evaluacion import mappers, service_preparacion
from app.modules.evaluacion.schemas_admin import (
    ActividadAsociarPreguntasRequest,
    ActividadCreate,
    ActividadDetalleOut,
    ActividadOut,
    ParticipanteSesionOut,
    PreguntaCreate,
    PreguntaOut,
    SesionCreate,
    SesionOut,
)
from app.shared.dependencies import get_db

router = APIRouter()


# ---------------------------------------------------------------------------
# Preguntas
# ---------------------------------------------------------------------------
@router.post("/preguntas", response_model=PreguntaOut, status_code=201)
def crear_pregunta(datos: PreguntaCreate, db: Session = Depends(get_db)):
    pregunta = service_preparacion.crear_pregunta(db, datos)
    return mappers.pregunta_to_admin_out(pregunta)


@router.get("/actividades/{id_actividad}/preguntas", response_model=list[PreguntaOut])
def listar_preguntas_de_actividad(id_actividad: int, db: Session = Depends(get_db)):
    preguntas = service_preparacion.listar_preguntas_de_actividad(db, id_actividad)
    return [mappers.pregunta_to_admin_out(p) for p in preguntas]


@router.get("/preguntas/{id_pregunta}", response_model=PreguntaOut)
def obtener_pregunta(id_pregunta: int, db: Session = Depends(get_db)):
    pregunta = service_preparacion.obtener_pregunta(db, id_pregunta)
    return mappers.pregunta_to_admin_out(pregunta)


# ---------------------------------------------------------------------------
# Actividades
# ---------------------------------------------------------------------------
@router.post("/actividades", response_model=ActividadOut, status_code=201)
def crear_actividad(datos: ActividadCreate, db: Session = Depends(get_db)):
    actividad = service_preparacion.crear_actividad(db, datos)
    return mappers.actividad_to_out(actividad)


@router.get("/actividades", response_model=list[ActividadOut])
def listar_actividades(db: Session = Depends(get_db)):
    actividades = service_preparacion.listar_actividades(db)
    return [mappers.actividad_to_out(a) for a in actividades]


@router.get("/actividades/{id_actividad}", response_model=ActividadDetalleOut)
def obtener_actividad(id_actividad: int, db: Session = Depends(get_db)):
    actividad = service_preparacion.obtener_actividad(db, id_actividad)
    return mappers.actividad_to_detalle_out(actividad)


@router.post("/actividades/{id_actividad}/preguntas", response_model=ActividadDetalleOut)
def asociar_preguntas_a_actividad(
    id_actividad: int,
    datos: ActividadAsociarPreguntasRequest,
    db: Session = Depends(get_db),
):
    actividad = service_preparacion.asociar_preguntas_a_actividad(db, id_actividad, datos)
    return mappers.actividad_to_detalle_out(actividad)


# ---------------------------------------------------------------------------
# Sesiones (salas de juego)
# ---------------------------------------------------------------------------
@router.post("/sesiones", response_model=SesionOut, status_code=201)
def crear_sesion(datos: SesionCreate, db: Session = Depends(get_db)):
    sesion = service_preparacion.crear_sesion(db, datos)
    return sesion


@router.get("/sesiones/{id_sesion}", response_model=SesionOut)
def obtener_sesion(id_sesion: int, db: Session = Depends(get_db)):
    return service_preparacion.obtener_sesion(db, id_sesion)


@router.get("/sesiones/{id_sesion}/estudiantes", response_model=list[ParticipanteSesionOut])
def listar_estudiantes_de_sesion(id_sesion: int, db: Session = Depends(get_db)):
    """
    Lista los estudiantes que ya iniciaron sesión en el juego para esta
    sala (no existe un paso previo de asignación manual: la pertenencia
    se valida en vivo, contra la matrícula del curso, en el login).
    """
    return service_preparacion.listar_estudiantes_de_sesion(db, id_sesion)
