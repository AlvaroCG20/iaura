from pydantic import AliasChoices, BaseModel, ConfigDict, Field
from typing import Literal

# ==========================================================================
# Schemas para JUEGO -> BACKEND (Finalizar Partida)
# ==========================================================================

class TelemetriaEventoIn(BaseModel):
    tipo_evento: Literal["Pregunta_Abierta", "Intento_Respuesta"]
    id_pregunta: int
    id_alternativa_seleccionada: int | None = None
    ocurrio_al_segundo: float
    # Obligatorio. Un evento por visita a la pregunta: 'Pregunta_Abierta' si se cerró sin responder,
    # 'Intento_Respuesta' si la visita terminó respondiendo. Es la duración de esa visita.
    # No es tiempo de resolución (el juego permite explorar libremente).
    duracion_segundos: float = Field(..., ge=0)

class ResumenPreguntaIn(BaseModel):
    id_pregunta: int
    estado: Literal["Respondida", "Descubierta", "No_Encontrada"]
    id_alternativa_final: int | None = None

class FinalizarJuegoRequest(BaseModel):
    id_participacion: int
    tiempo_demorado_total_segundos: float
    resumen_preguntas: list[ResumenPreguntaIn]
    telemetria_eventos: list[TelemetriaEventoIn]

# ==========================================================================
# Schemas para BACKEND -> JUEGO (Login y Preguntas)
# ==========================================================================

class GameLoginRequest(BaseModel):
    codigo_sesion: str = Field(..., min_length=1, max_length=10)
    model_config = ConfigDict(populate_by_name=True)
    # El juego puede seguir enviando `rut` (nombre antiguo): se acepta como sinónimo.
    numero_estudiante: str = Field(..., min_length=1, validation_alias=AliasChoices("numero_estudiante", "rut"))

class GameLoginData(BaseModel):
    id_participacion: int
    id_usuario: int
    numero_estudiante: str
    rut: str  # copia de numero_estudiante, solo por compatibilidad con la versión anterior del juego
    nombre_estudiante: str
    id_sesion: int
    codigo_sesion: str
    id_actividad: int
    nombre_actividad: str
    tiempo_limite: int | None
    max_intentos: int | None
    preguntas: list["PreguntaJuegoOut"]
    # Credencial de esta partida: el juego la envía como «Authorization: Bearer <token_juego>» al finalizar.
    token_juego: str | None = None

class GameLoginResponse(BaseModel):
    message: str
    data: GameLoginData

class AlternativaJuegoOut(BaseModel):
    id_alternativa: int
    texto: str
    orden: int | None
    model_config = {"from_attributes": True}

class PreguntaJuegoOut(BaseModel):
    id_pregunta: int
    enunciado: str
    imagen_url: str
    tipo: str | None
    dificultad: str | None
    orden: int
    alternativas: list[AlternativaJuegoOut]

class ActividadPreguntasOut(BaseModel):
    id_actividad: int
    nombre: str
    tiempo_limite: int | None
    max_intentos: int | None
    preguntas: list[PreguntaJuegoOut]
