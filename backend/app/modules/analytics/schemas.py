# app/modules/analytics/schemas.py
# Schemas Pydantic para las respuestas de analítica del Estudiante y del Docente.
from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, Field
from typing import Literal


# ============================================================================
# Schemas compartidos (Dimensiones pedagógicas)
# ============================================================================

class DesempenoEjeItem(BaseModel):
    id_eje: int
    nombre_eje: str
    n_preguntas: int
    n_correctas: int
    porcentaje_logro: float
    nivel_logro: str  # "Logrado" | "Medio" | "Por_Reforzar"



class DesempenoOAItem(BaseModel):
    id_oa: int
    codigo_oa: str | None
    descripcion_oa: str
    nivel_escolar: str | None
    n_preguntas: int
    n_correctas: int
    porcentaje_logro: float
    nivel_logro: str
    # Lenguaje cotidiano para estudiantes; si faltan, las pantallas usan la descripción oficial.
    nombre_sencillo: str | None = None
    explicacion_sencilla: str | None = None


class RevisionPreguntaItem(BaseModel):
    id_pregunta: int
    numero_pregunta: int | None = None
    enunciado: str
    estado: str
    id_alternativa_marcada: int | None
    texto_alternativa_marcada: str | None
    id_alternativa_correcta: int | None
    texto_alternativa_correcta: str | None
    es_correcta: bool
    cantidad_aperturas: int
    cantidad_intentos_respuesta: int
    alternativas: list[dict] = Field(default_factory=list)
    objetivos: list[dict] = Field(default_factory=list)
    procedencia: str = 'Enunciado base actual; entrega histórica no acreditada.'
    explicacion: dict | None = None
    version_asignada: dict | None = None
    # Nota del docente sobre la alternativa incorrecta que se eligió (qué suele confundir); None si no hay.
    nota_error_elegida: str | None = None
    # Nombre del docente que escribió esa nota (None si es una nota antigua sin autor).
    nota_error_autor_elegida: str | None = None
    # Gráfico por plantilla (plano cartesiano) con datos del enunciado original verificados con sympy; None si no aplica.
    visual: dict | None = None



# ============================================================================
# Perfil Estudiante (Feedback Individual)
# ============================================================================

class RecomendacionItem(BaseModel):
    codigo_oa: str | None = None
    tema: str | None = None  # nombre sencillo del contenido; es lo que se muestra al estudiante
    titulo: str
    mensaje: str
    prioridad: int  # 1 = por reforzar, 2 = en desarrollo, 3 = sin objetivos bajos


class ObjetivoCitado(BaseModel):
    codigo: str | None = None
    nivel: str | None = None
    nombre: str


class ItemRecomendacionIA(BaseModel):
    tipo: str  # estudiante: refuerzo | practica | habito; curso: refuerzo | practica | evaluacion
    titulo: str
    mensaje: str
    temas: list[str] = Field(default_factory=list)  # nombres sencillos de los contenidos citados
    objetivos: list[ObjetivoCitado] = Field(default_factory=list)  # lo mismo con su código y nivel (para el docente)
    oa_codigos: list[str] = Field(default_factory=list)  # solo en recomendaciones generadas antes del lenguaje sencillo
    # Desde el rediseño de formatos; las recomendaciones anteriores no los traen y se dibujan como texto simple.
    formato: str | None = None  # estudiante: error | concepto | estrategia | logro; curso: diagnostico | dificultad_comun | ...
    ancla: int | None = None  # número de la pregunta de la actividad en que se apoya
    indicador: str | None = None  # código de la observación de interacción (formato «estrategia»)
    objetivo: str | None = None  # formato «sugerencia_clase»
    actividad: str | None = None
    comprobacion: str | None = None
    # Formato «grupo_apoyo» (solo en las del curso, que lee el docente): qué comparte el grupo y quiénes lo forman.
    grupo: str | None = None
    grupo_que: str | None = None
    estudiantes: list[dict] = Field(default_factory=list)


class RecomendacionesIAOut(BaseModel):
    """Recomendaciones redactadas por IA a partir de los resultados reales; siempre se muestran como generadas por IA."""
    items: list[ItemRecomendacionIA]
    generado_en: datetime
    modelo: str | None = None
    origen: Literal["ia"] = "ia"
    id_recomendacion: int | None = None
    # «¿Te ayudó?» del propio estudiante: {posición del ítem: sí/no}.
    valoraciones: dict[int, bool] = Field(default_factory=dict)


class IndicadorPracticaItem(BaseModel):
    """Observación determinista sobre cómo se respondió; nunca afecta el logro ni la prioridad."""
    codigo: str
    titulo: str
    detalle: str
    preguntas: list[int] = Field(default_factory=list)
    n: int
    base: int
    tono: Literal["positivo", "atencion", "neutro"]
    # v2 (opcionales): tema = revision | ritmo | recorrido; bloque (curso) = habitos | diseno.
    tema: str | None = None
    bloque: str | None = None
    nivel_evidencia: str | None = None
    que_paso: str | None = None
    que_aprender: str | None = None
    que_hacer: str | None = None
    evidencia: list[dict] = Field(default_factory=list)
    # Etapa 4: ya apareció (como oportunidad) en la actividad anterior de la misma persona.
    vista_antes: bool = False
    actividad_anterior: str | None = None


class AnaliticaEstudianteOut(BaseModel):
    id_resumen: int
    id_participacion: int
    id_usuario: int
    id_sesion: int
    id_actividad: int
    finalizo: bool
    puntaje: int
    total_preguntas: int
    porcentaje_logro: float
    nivel_logro_general: str
    tiempo_total_segundos: float | None
    total_correctas: int
    total_incorrectas: int
    total_descubiertas_sin_responder: int
    total_no_encontradas: int
    cobertura_pct: float
    precision_pct: float
    # Dimensiones pedagógicas
    desempeno_por_eje: list[DesempenoEjeItem]
    desempeno_por_oa: list[DesempenoOAItem]
    # Revisión detallada de preguntas con alternativas
    revision_preguntas: list[RevisionPreguntaItem]
    # Metadata y nombres
    nombre_actividad: str = ""
    nombre_estudiante: str = ""
    numero_estudiante: str = ""
    codigo_sesion: str = ""
    calculado_en: datetime
    # Recomendaciones pedagógicas por reglas
    fortalezas_principales: list[str] = Field(default_factory=list)
    aspectos_a_reforzar: list[str] = Field(default_factory=list)
    recomendaciones: list[RecomendacionItem] = Field(default_factory=list)
    comparacion_curso: dict[str, float | str | None] = Field(default_factory=dict)
    recomendaciones_ia: RecomendacionesIAOut | None = None
    buenas_practicas: list[IndicadorPracticaItem] = Field(default_factory=list)
    es_papel: bool = False  # prueba en papel: sin tiempos ni recorrido
    detalle: dict


# ============================================================================
# Perfil Docente (Análisis Grupal del Curso)
# ============================================================================

class DesempenoCursoEjeItem(BaseModel):
    id_eje: int
    nombre_eje: str
    promedio_logro: float
    desviacion_logro: float
    n_alumnos: int


class DesempenoCursoOAItem(BaseModel):
    id_oa: int
    codigo_oa: str | None
    descripcion_oa: str
    nivel_escolar: str | None
    promedio_logro: float
    desviacion_logro: float
    n_alumnos: int


class DesempenoCursoPreguntaItem(BaseModel):
    id_pregunta: int
    numero_pregunta: int | None = None
    enunciado: str
    tasa_acierto_pct: float
    n_correctas: int
    n_incorrectas: int
    n_no_respondidas: int
    id_distractor_mas_frecuente: int | None
    texto_distractor_mas_frecuente: str | None
    promedio_aperturas: float
    promedio_intentos_respuesta: float
    # Cuántos de los que enviaron eligieron la alternativa incorrecta más frecuente, y la nota del docente sobre ella.
    n_distractor: int | None = None
    nota_distractor: str | None = None



class AnaliticaCursoOut(BaseModel):
    id_snapshot: int
    id_sesion: int
    id_actividad: int
    nombre_actividad: str
    id_curso_anio: int
    incluye_no_finalizados: bool
    n_matriculados: int
    n_ingresaron: int
    n_finalizaron: int
    n_alumnos_considerados: int
    tasa_participacion: float
    total_preguntas: int
    # Estadísticos agregados
    promedio_puntaje: float
    promedio_porcentaje_logro: float
    mediana_porcentaje_logro: float
    desviacion_estandar_logro: float
    min_porcentaje_logro: float
    max_porcentaje_logro: float
    promedio_tiempo_segundos: float
    # Distribución por tramo de desempeño
    distribucion_logro: dict[str, int] = Field(
        ...,
        description="Conteo de alumnos: 'bajo_50', 'de_50_a_74', '75_o_mas'",
    )
    # Dimensiones del curso
    desempeno_por_eje: list[DesempenoCursoEjeItem]
    desempeno_por_oa: list[DesempenoCursoOAItem]
    analisis_preguntas: list[DesempenoCursoPreguntaItem]
    calculado_en: datetime
    # Recomendaciones pedagógicas a nivel curso (basadas en reglas)
    recomendaciones_pedagogicas: list[dict[str, str]] = Field(default_factory=list)
    alumnos_criticos: list[dict[str, str | float | int]] = Field(default_factory=list)
    recomendaciones_ia: RecomendacionesIAOut | None = None
    buenas_practicas: list[IndicadorPracticaItem] = Field(default_factory=list)
    es_papel: bool = False  # prueba en papel: sin tiempos ni recorrido
    detalle: dict


class CierreSesionResponse(BaseModel):
    message: str
    id_sesion: int
    id_snapshot: int
    fecha_fin: datetime
    calculado_en: datetime


# ============================================================================
# Evidencia de interacción por pregunta (consulta docente)
# ============================================================================

class SeleccionInteraccion(BaseModel):
    id_alternativa: int
    texto_alternativa: str | None = None
    es_correcta: bool | None = None


class EventoInteraccionItem(BaseModel):
    id_evento: int
    orden_presentacion: int
    tipo_evento: Literal["pregunta_abierta", "seleccion_alternativa"]
    fecha_registro: datetime | None = None
    segundo_reportado: float | None = Field(
        default=None,
        description="Marca relativa informada por el cliente; no representa tiempo activo de resolución.",
    )
    duracion_segundos: float | None = Field(
        default=None,
        description="Duración informada por el juego para este evento; None en partidas anteriores a este dato.",
    )
    intento_nro_por_pregunta: int | None = None
    intento_nro_global: int | None = None
    seleccion: SeleccionInteraccion | None = None


class CambioAlternativaItem(BaseModel):
    orden_cambio: int
    desde: SeleccionInteraccion
    hacia: SeleccionInteraccion


class CoberturaInteraccion(BaseModel):
    total_eventos_registrados: int
    total_selecciones_registradas: int
    orden_determinado: bool
    evidencia_orden: str | None = None
    primera_seleccion_determinable: bool
    resultado_consolidado_disponible: bool
    cambios_determinables: bool


class EvidenciaInteraccionPreguntaOut(BaseModel):
    id_sesion: int
    id_usuario: int
    id_participacion: int
    id_pregunta: int
    eventos: list[EventoInteraccionItem]
    primera_seleccion_registrada: SeleccionInteraccion | None = None
    seleccion_final_consolidada: SeleccionInteraccion | None = None
    cambios_reales: list[CambioAlternativaItem]
    clasificacion_transicion: Literal[
        "incorrecta_a_correcta",
        "correcta_a_incorrecta",
        "incorrecta_a_incorrecta",
        "sin_cambio",
        "indeterminada",
    ]
    cobertura: CoberturaInteraccion
    limitaciones: list[str]
