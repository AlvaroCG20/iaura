"""Esquemas de actividades, salas e intereses del panel de administración."""
from datetime import datetime

from pydantic import BaseModel


# ------------------------------------------------------------------ actividades
class ActividadFila(BaseModel):
    id_actividad: int
    nombre: str
    descripcion: str | None
    tiempo_limite: int | None
    max_intentos: int | None
    n_preguntas: int
    n_salas: int
    n_participaciones: int
    preguntas_bloqueadas: bool
    se_puede_borrar: bool


class PreguntaDeActividad(BaseModel):
    id_pregunta: int
    orden: int
    enunciado: str


class ActividadDetalle(ActividadFila):
    preguntas: list[PreguntaDeActividad]


class ActividadCrear(BaseModel):
    nombre: str
    descripcion: str | None = None
    tiempo_limite: int | None = None
    max_intentos: int | None = None
    ids_preguntas: list[int] = []


class ActividadActualizar(BaseModel):
    nombre: str | None = None
    descripcion: str | None = None
    tiempo_limite: int | None = None
    max_intentos: int | None = None
    ids_preguntas: list[int] | None = None


# ------------------------------------------------------------------ salas
class SalaFila(BaseModel):
    id_sesion: int
    codigo: str
    id_actividad: int | None
    actividad: str | None
    id_curso_anio: int
    curso: str | None
    id_docente: int | None
    docente: str | None
    grupo_exp: str | None
    estado: str  # programada | activa | cerrada
    inicio_chile: str | None  # «AAAA-MM-DDTHH:MM» en hora de Chile
    fin_chile: str | None
    n_participantes: int
    n_finalizaron: int


class ParticipanteSala(BaseModel):
    id_usuario: int
    numero_estudiante: str
    nombre: str
    finalizo: bool
    descubiertas: int | None
    total_preguntas: int | None
    correctas: int | None


class PreparacionSala(BaseModel):
    preguntas: int
    matriculados: int
    con_intereses: int
    plantillas_aprobadas: int
    asignaciones: int
    grupo_exp: str | None
    requiere_plantillas: bool
    estado: str


class DocenteDeSala(BaseModel):
    id_usuario: int
    nombre: str
    es_responsable: bool = False


class AccesoSala(BaseModel):
    restringida: bool
    ids_docentes: list[int]
    docentes_curso: list[DocenteDeSala]


class AccesoSalaIn(BaseModel):
    """`ids_docentes` vacío o ausente = la ven todos los docentes del curso."""
    ids_docentes: list[int] | None = None


class SalaDetalle(SalaFila):
    participantes: list[ParticipanteSala]
    preparacion: PreparacionSala
    acceso: AccesoSala | None = None


class SalaCrear(BaseModel):
    id_actividad: int
    id_curso_anio: int
    id_docente: int | None = None
    grupo_exp: str | None = None
    ahora_horas: float | None = None  # activa desde ahora por N horas
    inicio: datetime | None = None  # hora de Chile
    fin: datetime | None = None  # hora de Chile


class SalaActualizar(BaseModel):
    inicio: datetime | None = None  # hora de Chile
    fin: datetime | None = None
    grupo_exp: str | None = None
    id_docente: int | None = None


class ExtenderIn(BaseModel):
    horas: float


# ------------------------------------------------------------------ intereses
class DetalleInteresOut(BaseModel):
    id_detalle: int
    nombre_detalle: str
    tipo_detalle: str | None
    articulo: str | None
    genero: str | None
    en_uso: bool


class CategoriaInteresOut(BaseModel):
    id_categoria: int
    nombre: str
    descripcion: str | None
    n_perfiles: int
    detalles: list[DetalleInteresOut]


class CategoriaIn(BaseModel):
    nombre: str | None = None
    descripcion: str | None = None


class DetalleIn(BaseModel):
    nombre_detalle: str | None = None
    tipo_detalle: str | None = None
    articulo: str | None = None
    genero: str | None = None


class DetalleGusto(BaseModel):
    """Lo que el estudiante contestó dentro de un gusto: su favorito (personaje, equipo, elemento) y lo que más le gusta hacer."""
    id_detalle: int
    favorito: str | None = None
    preferencia: str | None = None


class PerfilItem(BaseModel):
    id_categoria: int
    ids_detalle: list[int] = []
    detalles: list[DetalleGusto] | None = None


class PerfilItemOut(PerfilItem):
    categoria: str


class PerfilIn(BaseModel):
    categorias: list[PerfilItem]


class ImportarPerfilesIn(BaseModel):
    texto: str


class ImportarPerfilesOut(BaseModel):
    gustos_agregados: int
    errores: list[dict]
