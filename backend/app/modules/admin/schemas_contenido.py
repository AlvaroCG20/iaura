"""Esquemas de preguntas, OA y ejes del panel de administración."""
from pydantic import BaseModel


class AlternativaIn(BaseModel):
    id_alternativa: int | None = None  # None = alternativa nueva
    texto: str
    es_correcta: bool = False
    nota_error: str | None = None


class AlternativaOut(BaseModel):
    id_alternativa: int
    texto: str
    es_correcta: bool
    orden: int | None
    nota_error: str | None
    nota_error_autor: str | None


class UsoPregunta(BaseModel):
    actividades: int
    partidas: int
    analitica: int
    contextualizaciones: int
    estructura_bloqueada: bool
    se_puede_borrar: bool


class PreguntaFila(BaseModel):
    id_pregunta: int
    enunciado: str
    dificultad: str | None
    activa: bool
    oa: list[str]
    n_actividades: int
    n_respuestas: int


class PreguntaDetalle(BaseModel):
    id_pregunta: int
    enunciado: str
    tipo: str | None
    dificultad: str | None
    activa: bool
    oa: list[str]
    ids_oa: list[int]
    alternativas: list[AlternativaOut]
    explicacion: str | None
    uso: UsoPregunta


class PreguntaCrear(BaseModel):
    enunciado: str
    dificultad: str | None = None
    oa: list[str] = []  # códigos (solo si no se repiten entre cursos)
    ids_oa: list[int] | None = None  # preferido: números internos de los OA
    alternativas: list[AlternativaIn]
    explicacion: str | None = None
    activa: bool = True


class PreguntaActualizar(BaseModel):
    enunciado: str | None = None
    dificultad: str | None = None
    activa: bool | None = None
    oa: list[str] | None = None
    ids_oa: list[int] | None = None
    alternativas: list[AlternativaIn] | None = None
    explicacion: str | None = None


# ------------------------------------------------------------------ OA y ejes
class EjeOut(BaseModel):
    id_eje: int
    nombre: str
    descripcion: str | None
    nivel: str | None
    asignatura: str | None
    n_oa: int


class EjeCrear(BaseModel):
    nombre: str
    descripcion: str | None = None
    nivel: str | None = None
    asignatura: str | None = None


class EjeActualizar(BaseModel):
    nombre: str | None = None
    descripcion: str | None = None
    nivel: str | None = None
    asignatura: str | None = None


class OAOut(BaseModel):
    id_oa: int
    codigo: str | None
    descripcion: str
    nivel: str | None
    asignatura: str | None
    id_eje: int
    eje: str
    nombre_sencillo: str | None
    explicacion_sencilla: str | None
    n_preguntas: int


class OACrear(BaseModel):
    codigo: str
    descripcion: str
    id_eje: int
    nivel: str | None = None
    asignatura: str | None = None
    nombre_sencillo: str | None = None
    explicacion_sencilla: str | None = None


class OAActualizar(BaseModel):
    codigo: str | None = None
    descripcion: str | None = None
    id_eje: int | None = None
    nivel: str | None = None
    asignatura: str | None = None
    nombre_sencillo: str | None = None
    explicacion_sencilla: str | None = None
