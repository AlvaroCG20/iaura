# app/modules/evaluacion/schemas_admin.py
# Esquemas Pydantic para los endpoints de "preparación de actividad"
# (uso del docente): crear preguntas, actividades, sesiones y asignar
# estudiantes. Aquí SÍ se expone cuál es la alternativa correcta.
from datetime import datetime

from pydantic import BaseModel, Field, field_validator, model_validator


# ---------------------------------------------------------------------------
# Preguntas / Alternativas
# ---------------------------------------------------------------------------
class AlternativaCreate(BaseModel):
    # El texto puede contener notación LaTeX (números, fórmulas, símbolos).
    # El backend lo almacena y retorna como texto plano; el renderizado
    # LaTeX es responsabilidad del cliente.
    texto: str = Field(..., min_length=1, description="Texto de la alternativa (puede incluir LaTeX).")
    es_correcta: bool = False
    orden: int | None = Field(default=None, ge=1)


class PreguntaCreate(BaseModel):
    enunciado: str = Field(..., min_length=1, description="Enunciado de la pregunta (puede incluir LaTeX).")
    tipo: str = "alternativas"
    dificultad: str | None = None
    creada_por: int | None = Field(default=None, description="id_usuario del docente que crea la pregunta.")
    alternativas: list[AlternativaCreate]

    @field_validator("alternativas")
    @classmethod
    def validar_alternativas(cls, alternativas: list[AlternativaCreate]) -> list[AlternativaCreate]:
        if len(alternativas) < 2:
            raise ValueError("Una pregunta debe tener al menos 2 alternativas.")
        correctas = [a for a in alternativas if a.es_correcta]
        if len(correctas) != 1:
            raise ValueError("Una pregunta debe tener exactamente 1 alternativa marcada como correcta.")
        return alternativas


class AlternativaOut(BaseModel):
    id_alternativa: int
    texto: str
    es_correcta: bool
    orden: int | None

    model_config = {"from_attributes": True}


class PreguntaOut(BaseModel):
    id_pregunta: int
    enunciado: str
    tipo: str | None
    dificultad: str | None
    activa: bool
    alternativas: list[AlternativaOut]

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Actividades
# ---------------------------------------------------------------------------
class ActividadCreate(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=200)
    descripcion: str | None = None
    tiempo_limite: int | None = Field(default=None, ge=1, description="Tiempo límite en minutos.")
    max_intentos: int | None = Field(default=None, ge=1)
    creada_por: int | None = Field(default=None, description="id_usuario del docente que crea la actividad.")


class ActividadOut(BaseModel):
    id_actividad: int
    nombre: str
    descripcion: str | None
    tiempo_limite: int | None
    max_intentos: int | None

    model_config = {"from_attributes": True}


class ActividadPreguntaAsociar(BaseModel):
    id_pregunta: int
    orden: int = Field(..., ge=1)


class ActividadAsociarPreguntasRequest(BaseModel):
    preguntas: list[ActividadPreguntaAsociar] = Field(..., min_length=1)


class ActividadPreguntaOut(BaseModel):
    orden: int
    pregunta: PreguntaOut

    model_config = {"from_attributes": True}


class ActividadDetalleOut(ActividadOut):
    preguntas: list[ActividadPreguntaOut] = []


# ---------------------------------------------------------------------------
# Sesiones (salas de juego)
# ---------------------------------------------------------------------------
class SesionCreate(BaseModel):
    id_actividad: int
    id_curso_anio: int
    id_docente: int | None = None
    fecha_inicio: datetime
    fecha_fin: datetime
    grupo_exp: str | None = None

    @model_validator(mode="after")
    def validar_fechas(self) -> "SesionCreate":
        if self.fecha_fin <= self.fecha_inicio:
            raise ValueError("fecha_fin debe ser posterior a fecha_inicio.")
        return self


class SesionOut(BaseModel):
    id_sesion: int
    codigo_sesion: str
    id_actividad: int
    id_curso_anio: int
    id_docente: int | None
    fecha_inicio: datetime
    fecha_fin: datetime
    grupo_exp: str | None

    model_config = {"from_attributes": True}


class ParticipanteSesionOut(BaseModel):
    """Estudiante que ya inició sesión en el juego para esta sala."""

    id_participacion: int
    id_usuario: int
    numero_estudiante: str
    nombre_usuario: str
    fecha_inicio: datetime | None

    model_config = {"from_attributes": True}
