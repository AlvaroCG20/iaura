# app/modules/ia/schemas.py
# Esquemas Pydantic para el módulo de Inteligencia Artificial y Contextualización.
from __future__ import annotations

from datetime import datetime
from typing import Any, List
from pydantic import BaseModel, ConfigDict


class EstadoRecomendacionesOut(BaseModel):
    """Progreso de la generación de recomendaciones con IA para una sesión."""
    model_config = ConfigDict(from_attributes=True)

    id_trabajo: int
    id_sesion: int
    estado: str  # en_progreso | completado | error
    mensaje: str | None = None
    total: int
    procesados: int
    fallidos: int
    tiempo_inicio: datetime
    tiempo_fin: datetime | None = None


class DetalleInteresOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_detalle: int
    nombre_detalle: str
    tipo_detalle: str | None = None
    articulo: str | None = None
    genero: str | None = None


class CategoriaInteresOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_categoria: int
    nombre: str
    descripcion: str | None = None
    detalles: List[DetalleInteresOut] = []


class PerfilAlumnoItemOut(BaseModel):
    id_categoria: int
    nombre_categoria: str
    detalles: List[DetalleInteresOut] = []


class PerfilAlumnoOut(BaseModel):
    id_usuario: int
    nombre_usuario: str
    numero_estudiante: str
    categorias: List[PerfilAlumnoItemOut] = []


class ContextualizarSesionRequest(BaseModel):
    forzar: bool = False


class AlternativaCtxOut(BaseModel):
    id_alternativa: int
    texto_original: str
    texto_ctx: str
    orden: int | None = None


class ContextualizacionItemOut(BaseModel):
    id_contextualizacion: int
    id_actividad: int
    id_pregunta: int
    numero_pregunta: int | None = None
    enunciado_original: str
    id_categoria: int | None = None
    nombre_categoria: str
    tipo_detalle: str | None = None
    enunciado_plantilla: str
    enunciado_ejemplo_renderizado: str
    estado: str  # 'generada' | 'aprobada' | 'rechazada' | 'fallida'
    es_contextualizable: bool
    motivo_rechazo: str | None = None
    modelo_usado: str | None = None
    tokens_usados: int | None = None
    alternativas: List[AlternativaCtxOut] = []
    fecha_creacion: datetime | None = None


class AlternativaBaseOut(BaseModel):
    id_alternativa: int
    texto: str
    es_correcta: bool
    orden: int | None = None


class OABaseOut(BaseModel):
    id_oa: int
    codigo: str | None = None
    eje: str | None = None


class PreguntaBaseOut(BaseModel):
    """Pregunta original de la actividad: la que se contextualizará (existe antes de generar cualquier plantilla)."""
    id_pregunta: int
    numero_pregunta: int
    enunciado: str
    alternativas: List[AlternativaBaseOut] = []
    oas: List[OABaseOut] = []
    n_plantillas: int = 0
    n_aprobadas: int = 0


class ContextualizacionesSesionOut(BaseModel):
    id_sesion: int
    id_actividad: int
    codigo_sesion: str
    nombre_actividad: str = ""
    nombre_curso: str | None = None
    sesion_cerrada: bool = False
    grupo_exp: str | None = None
    es_grupo_experimental: bool
    total_plantillas: int
    total_aprobadas: int
    total_generadas: int
    total_fallidas: int
    preguntas_base: List[PreguntaBaseOut] = []
    plantillas: List[ContextualizacionItemOut] = []


class AlternativaEstudianteOut(BaseModel):
    id_alternativa: int
    texto: str
    es_correcta: bool
    orden: int | None = None


class PreguntaEstudianteOut(BaseModel):
    """Una pregunta tal como la recibe un estudiante: contextualizada para él o, si no, la base."""
    id_pregunta: int
    numero_pregunta: int
    contextualizada: bool
    categoria: str | None = None
    interes: str | None = None
    enunciado: str
    enunciado_original: str
    alternativas: List[AlternativaEstudianteOut] = []


class PreguntasEstudianteOut(BaseModel):
    id_sesion: int
    id_usuario: int
    nombre_usuario: str
    es_grupo_experimental: bool
    # Preguntas que ya tienen una versión contextualizada calculada para este estudiante, se entregue o no.
    contextualizadas_disponibles: int = 0
    preguntas: List[PreguntaEstudianteOut] = []


class AprobarPorCategoriaRequest(BaseModel):
    id_categoria: int


class ActualizarPlantillaRequest(BaseModel):
    estado: str | None = None  # 'aprobada' | 'rechazada'
    pregunta_ctx: str | None = None
    motivo_rechazo: str | None = None


class EstadoTrabajoOut(BaseModel):

    id_trabajo: int
    id_sesion: int
    id_actividad: int
    estado: str  # 'en_progreso' | 'completado' | 'error' | 'cancelado'
    etapa: str   # 'analizando_intereses' | 'generando_plantillas' | 'asignando_alumnos' | 'finalizado'
    mensaje: str | None = None
    total_preguntas: int
    preguntas_procesadas: int
    pregunta_actual_num: int | None = None
    total_plantillas_esperadas: int
    plantillas_listas: int
    plantillas_fallidas: int
    asignaciones_creadas: int
    porcentaje_avance: float
    segundos_transcurridos: int
    segundos_estimados_restantes: int | None = None
    tiempo_inicio: datetime | None = None
    tiempo_fin: datetime | None = None
    error_detalle: str | None = None


class ExportarPlantillasJsonOut(BaseModel):
    id_actividad: int
    nombre_actividad: str
    fecha_exportacion: datetime
    total_plantillas: int
    plantillas: List[dict[str, Any]]


class ImportarPlantillasJsonIn(BaseModel):
    plantillas: List[dict[str, Any]]


class AprobarPlantillasRequest(BaseModel):
    ids_contextualizacion: List[int]
