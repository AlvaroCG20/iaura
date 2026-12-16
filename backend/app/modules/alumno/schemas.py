# app/modules/alumno/schemas.py
from datetime import datetime
from pydantic import BaseModel, Field


class ActividadRealizadaOut(BaseModel):
    id_participacion: int
    nombre_actividad: str
    id_sesion: int
    id_actividad: int
    fecha_inicio: datetime | None
    fecha_fin: datetime | None
    tiempo_demorado_total_segundos: float | None = None
    puntaje_final: float | None = None
    total_preguntas_actividad: int | None = None
    porcentaje_logro: float | None = None
    nivel_logro: str | None = None
    resultados_disponibles: bool = False
    sesion_cerrada: bool = False
    enviada: bool = True

    model_config = {"from_attributes": True}


class ObjetivoFocoOut(BaseModel):
    """Un objetivo de aprendizaje de «Tu foco», con el logro del estudiante en sus preguntas."""
    id_oa: int
    codigo: str | None = None
    nombre: str
    explicacion: str | None = None
    porcentaje_logro: float
    n_preguntas: int
    n_correctas: int


class AlumnoDashboardResumenOut(BaseModel):
    nombre_alumno: str
    total_actividades_realizadas: int
    total_resultados_disponibles: int = 0
    promedio_logro: float | None
    nivel_logro_general: str | None
    tiempo_promedio_minutos: float
    eje_destacado: str | None = None
    eje_por_reforzar: str | None = None
    fortalezas: list[ObjetivoFocoOut] = Field(default_factory=list)
    por_repasar: list[ObjetivoFocoOut] = Field(default_factory=list)
    ultimas_actividades: list[ActividadRealizadaOut]
