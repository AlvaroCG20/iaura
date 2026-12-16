from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class ReferenciaOA(BaseModel):
    id_oa: int
    codigo: str
    descripcion: str
    id_eje: int
    eje: str
    nivel: str | None


class PreguntaOA(BaseModel):
    id_pregunta: int
    numero: int
    enunciado: str
    # Acierto del curso en esta pregunta (población seleccionada); None si no hay estudiantes considerados.
    tasa_acierto: float | None = None
    n_correctas: int = 0


EstadoRespuestaOA = Literal['correcta', 'incorrecta', 'sin_responder', 'no_vista']


class EstudianteOA(BaseModel):
    id_usuario: int
    nombre: str
    logro: float
    correctas: int
    preguntas: int
    finalizo: bool
    # Qué pasó con cada pregunta del objetivo: id_pregunta -> estado.
    resultados: dict[int, EstadoRespuestaOA] = {}


class ObjetivoExplorable(ReferenciaOA):
    n_preguntas: int
    n_estudiantes: int
    n_oportunidades: int
    n_correctas: int
    logro: float | None
    preguntas: list[PreguntaOA]
    estudiantes: list[EstudianteOA]


class DificultadOA(BaseModel):
    id_oa: int
    codigo: str
    eje: str | None = None  # el mismo código puede repetirse en otros niveles
    logro: float


class EstudiantePrioridad(BaseModel):
    id_usuario: int
    nombre: str
    logro: float
    finalizo: bool
    oas_por_reforzar: list[int]
    n_oas_por_reforzar: int = 0
    principales_dificultades: list[DificultadOA] = []
    # alta | media | sin_prioridad | sin_entrega. Solo usa resultados académicos, nunca tiempos ni cambios de respuesta.
    prioridad: Literal['alta', 'media', 'sin_prioridad', 'sin_entrega'] = 'sin_prioridad'
    motivo: str


class ExploracionCurricular(BaseModel):
    id_snapshot: int
    calculado_en: datetime
    n_estudiantes: int
    umbral: float
    oas: list[ObjetivoExplorable]
    estudiantes: list[EstudiantePrioridad]
    nota: str


class AlternativaFinal(BaseModel):
    id_alternativa: int
    texto: str
    es_correcta: bool
    n_finales: int
    porcentaje: float


class Omisiones(BaseModel):
    sin_entrega: int
    vista_sin_responder: int
    no_encontrada: int


class Cambios(BaseModel):
    estudiantes_con_cambios: int
    determinables: int
    sin_telemetria: int
    indeterminados: int


class TiempoPregunta(BaseModel):
    n_registros: int
    promedio: float | None
    mediana: float | None


class PreguntaExplorable(PreguntaOA):
    procedencia: str
    id_snapshot: int
    n_estudiantes: int
    oas: list[ReferenciaOA]
    alternativas: list[AlternativaFinal]
    omisiones: Omisiones
    cambios: Cambios
    transiciones: dict[str, int]
    transiciones_excluidas: int
    tiempo: TiempoPregunta
    nota: str


class SeleccionResumen(BaseModel):
    id_alternativa: int
    texto: str | None
    es_correcta: bool | None


class InteraccionPreguntaResumen(BaseModel):
    id_pregunta: int
    numero: int
    enunciado: str
    estado: str | None
    aperturas: int
    selecciones: int
    primera: SeleccionResumen | None
    final: SeleccionResumen | None
    # None cuando el orden de las selecciones no permite contar cambios de forma confiable.
    n_cambios: int | None
    clasificacion: Literal['sin_cambio', 'incorrecta_a_correcta', 'correcta_a_incorrecta',
                           'incorrecta_a_incorrecta', 'indeterminada']
    hay_eventos: bool


class ResumenInteraccionEstudiante(BaseModel):
    id_sesion: int
    id_usuario: int
    id_participacion: int
    preguntas: list[InteraccionPreguntaResumen]
    nota: str


class ExplicacionPreguntaOut(BaseModel):
    """Paso a paso de una pregunta de la actividad. `origen`: docente (validado), ia (borrador automático) o None (falta)."""
    id_pregunta: int
    pasos: list[str] = []
    origen: Literal['docente', 'ia'] | None = None
    version: int | None = None
    fuente: str | None = None
    validada_en: str | None = None


class ExplicacionPreguntaIn(BaseModel):
    pasos: list[str]


class NotaErrorItem(BaseModel):
    """Una alternativa de la pregunta con la nota del docente (solo las incorrectas pueden tenerla)."""
    id_alternativa: int
    texto: str
    es_correcta: bool
    nota: str | None = None
    autor: str | None = None   # docente que la escribió


class NotasErrorOut(BaseModel):
    id_pregunta: int
    alternativas: list[NotaErrorItem]


class SugerenciasNotasOut(BaseModel):
    """Borrador de la IA para llenar el editor. No está guardado: el docente lo revisa y lo guarda si le sirve."""
    sugerencias: dict[int, str]


class NotasErrorIn(BaseModel):
    """{id_alternativa: nota}. Una nota vacía borra la que había."""
    notas: dict[int, str | None]
