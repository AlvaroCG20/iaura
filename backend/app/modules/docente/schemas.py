# app/modules/docente/schemas.py
from datetime import datetime
from pydantic import BaseModel



class CursoOut(BaseModel):
    id_curso_anio: int
    nombre_curso: str
    anio: int
    asignatura: str | None
    total_alumnos: int

    model_config = {"from_attributes": True}


class AlumnoEnCursoOut(BaseModel):
    id_usuario: int
    nombre_usuario: str
    numero_estudiante: str

    model_config = {"from_attributes": True}


class AlternativaActividadOut(BaseModel):
    orden: int
    texto: str
    es_correcta: bool


class PreguntaActividadOut(BaseModel):
    numero: int
    id_pregunta: int
    enunciado: str
    objetivos: list[str] = []
    alternativas: list[AlternativaActividadOut]


class SesionResumenDocenteOut(BaseModel):
    id_sesion: int
    codigo_sesion: str
    id_actividad: int
    nombre_actividad: str
    id_curso_anio: int
    nombre_curso: str
    fecha_inicio: datetime | None
    fecha_fin: datetime | None
    estado_sesion: str  # "Programada" | "En_Curso" | "Cerrada" | "Calculando"
    total_matriculados: int
    total_ingresaron: int
    total_finalizaron: int
    promedio_logro_si: float | None = None
    promedio_logro_no: float | None = None
    tiene_snapshot: bool = False


class AlumnoSesionItemOut(BaseModel):
    id_usuario: int
    nombre_usuario: str
    numero_estudiante: str
    id_participacion: int | None = None
    finalizo: bool = False
    fecha_fin: datetime | None = None
    tiempo_total_segundos: float | None = None
    puntaje: int | None = None
    total_preguntas: int | None = None
    porcentaje_logro: float | None = None
    nivel_logro: str | None = None
    elegible_modo_no: bool = False


class OAReforzarOut(BaseModel):
    id_oa: int
    codigo: str
    descripcion: str
    eje: str
    logro: float
    n_preguntas: int
    n_estudiantes: int


class EstudianteRevisarOut(BaseModel):
    id_usuario: int
    nombre: str
    logro: float
    prioridad: str  # alta | media | sin_entrega
    n_oas_por_reforzar: int
    motivo: str


class FocoActividadOut(BaseModel):
    """Lectura rápida de la última actividad cerrada: qué reforzar y a quién revisar primero."""
    id_sesion: int
    nombre_actividad: str
    nombre_curso: str
    n_estudiantes: int
    umbral: float
    oas_a_reforzar: list[OAReforzarOut]
    estudiantes_a_revisar: list[EstudianteRevisarOut]


class DocenteDashboardResumenOut(BaseModel):
    nombre_docente: str
    # Cursos del año vigente.
    total_cursos_activos: int
    # Solo actividades CERRADAS dentro del alcance elegido; las abiertas se cuentan aparte.
    total_sesiones_realizadas: int
    total_sesiones_abiertas: int = 0
    # Cuántas actividades cerradas entran en el logro promedio y cuántos estudiantes evaluados lo respaldan.
    n_actividades_en_promedio: int = 0
    n_evaluaciones: int = 0
    # A qué se refiere el resumen: un curso (curso_seleccionado) o todos los del año (None).
    cursos_en_alcance: int = 0
    curso_seleccionado: CursoOut | None = None
    promedio_logro_general: float | None
    nivel_logro_general: str | None
    distribucion_logro: dict[str, int]
    cursos_activos: list[CursoOut]
    ultimas_sesiones: list[SesionResumenDocenteOut]
    foco_ultima_actividad: FocoActividadOut | None = None


class ActividadEstudianteOut(BaseModel):
    """Una participación del estudiante, vista por un docente que enseña en ese curso."""
    id_sesion: int
    id_participacion: int
    nombre_actividad: str
    nombre_curso: str
    fecha_inicio: datetime | None
    finalizo: bool
    resultados_disponibles: bool
    # None mientras la sesión sigue abierta: un resultado pendiente no es un cero.
    porcentaje_logro: float | None
    nivel_logro: str | None
