# app/modules/refuerzo/schemas.py
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator

MAX_TEMAS = 20
MAX_EJERCICIOS = 60


def cantidades_de_refuerzo(total_preguntas: int) -> list[int]:
    """Tamaños que puede elegir el estudiante: un tercio, dos tercios y el total de preguntas de la actividad
    (15 → 5, 10, 15; 21 → 7, 14, 21). Si no divide exacto se redondea; sin repetir valores (con 2 preguntas: 1, 2)."""
    total = min(max(total_preguntas, 0), MAX_EJERCICIOS)
    if total == 0:
        return []
    return sorted({max(1, (total * k + 1) // 3) for k in (1, 2)} | {total})


class ConfigRefuerzo(BaseModel):
    """Opciones que elige el estudiante. Son todas enumeradas: no hay texto libre que llegue a la IA."""
    que_reforzar: Literal["lo_que_necesito", "toda_la_actividad", "elegir_temas"] = "lo_que_necesito"
    temas: list[int] = Field(default_factory=list, description="id_oa de los temas elegidos (solo con 'elegir_temas').")
    cantidad: int = Field(default=8, ge=1, le=MAX_EJERCICIOS, description="Uno de los tamaños que ofrece `cantidades_de_refuerzo`.")
    dificultad: Literal["progresiva", "igual"] = "progresiva"
    contexto: Literal["intereses", "cotidiano", "sin_contexto"] = "cotidiano"
    tiempo: Literal["libre", "simulacro"] = "libre"

    @model_validator(mode="after")
    def _validar_temas(self):
        if self.que_reforzar == "elegir_temas":
            if not self.temas:
                raise ValueError("Elige al menos un tema.")
            if len(self.temas) > MAX_TEMAS or len(set(self.temas)) != len(self.temas):
                raise ValueError("Los temas elegidos no son válidos.")
        else:
            self.temas = []
        return self


class CrearRefuerzoIn(BaseModel):
    id_participacion: int
    config: ConfigRefuerzo = Field(default_factory=ConfigRefuerzo)


class RespuestaIn(BaseModel):
    alternativa: int | None = Field(default=None, ge=0, le=3, description="Índice 0-3 de la alternativa; null deja el ejercicio sin responder.")


# ---- Salidas ----

class OpcionTemaOut(BaseModel):
    id_oa: int
    tema: str
    explicacion: str | None = None
    logro: float | None = None
    recomendado: bool = False


class OpcionesRefuerzoOut(BaseModel):
    id_participacion: int
    nombre_actividad: str
    temas: list[OpcionTemaOut]
    nivel_estudiante: str | None = None
    tiempo_original_seg: int | None = None
    tiene_intereses: bool = False
    cantidades: list[int] = Field(default_factory=list, description="Tamaños ofrecidos: 1/3, 2/3 y el total de preguntas de la actividad.")
    nombres_pendientes: bool = False  # se están preparando los nombres sencillos de algunos temas
    cupo_total: int
    cupo_usado: int
    cupo_restante: int


class RefuerzoResumenOut(BaseModel):
    id: int
    nombre: str
    estado: str
    modalidad: Literal["libre", "simulacro"]
    cantidad: int
    creada_en: datetime
    finalizada_en: datetime | None = None
    puntaje: int | None = None
    total: int = 0


class HistorialRefuerzoOut(BaseModel):
    items: list[RefuerzoResumenOut]
    cupo_total: int
    cupo_usado: int
    cupo_restante: int


class EjercicioOut(BaseModel):
    """Ejercicio para resolver: sin la alternativa correcta ni la resolución."""
    numero: int
    tema: str | None = None
    enunciado: str
    alternativas: list[str]
    respuesta_marcada: int | None = None


class AlternativaResultadoOut(BaseModel):
    texto: str
    es_correcta: bool


class EjercicioResultadoOut(BaseModel):
    """Ejercicio ya finalizado: con la correcta, lo que marcó el estudiante y la resolución paso a paso."""
    numero: int
    tema: str | None = None
    enunciado: str
    alternativas: list[AlternativaResultadoOut]
    respuesta_marcada: int | None = None
    es_correcta: bool
    pasos: list[str]
    pregunta_origen: int | None = None
    verificado_numericamente: bool = False


class RefuerzoOut(BaseModel):
    id: int
    nombre: str
    estado: Literal["generando", "lista", "en_curso", "finalizada", "error"]
    config: ConfigRefuerzo
    modalidad: Literal["libre", "simulacro"]
    nivel_estudiante: str | None = None
    tiempo_limite_seg: int | None = None
    segundos_restantes: int | None = None
    creada_en: datetime
    iniciada_en: datetime | None = None
    finalizada_en: datetime | None = None
    puntaje: int | None = None
    total: int = 0
    mensaje: str | None = None
    ejercicios: list[EjercicioOut] | None = None
    resultados: list[EjercicioResultadoOut] | None = None


# ---- Resumen para el docente: solo cifras, nunca las preguntas ni las respuestas ----

class RefuerzoEstudianteResumenOut(BaseModel):
    id_usuario: int
    nombre_usuario: str
    creadas: int
    finalizadas: int
    promedio_pct: float | None = None


class RefuerzoDocenteResumenOut(BaseModel):
    id_sesion: int
    n_estudiantes: int
    n_actividades: int
    n_finalizadas: int
    promedio_pct: float | None = None
    estudiantes: list[RefuerzoEstudianteResumenOut]
