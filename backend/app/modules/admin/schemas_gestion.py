"""Esquemas de usuarios y cursos del panel de administración."""
from pydantic import BaseModel


# ----------------------------------------------------------------- usuarios
class UsuarioAdminOut(BaseModel):
    id_usuario: int
    numero_estudiante: str
    nombre_usuario: str
    email: str | None
    rol: str | None
    activo: bool
    es_admin: bool
    puede_usar_ia: bool
    cursos: list[str]


class UsuarioCrear(BaseModel):
    numero_estudiante: str
    nombre_usuario: str
    rol: str  # «Docente» o «Alumno»
    email: str | None = None
    clave: str | None = None  # si no se indica, se genera una
    id_curso_anio: int | None = None


class UsuarioCreado(BaseModel):
    usuario: UsuarioAdminOut
    clave: str  # se muestra una sola vez


class UsuarioActualizar(BaseModel):
    nombre_usuario: str | None = None
    email: str | None = None
    activo: bool | None = None
    es_admin: bool | None = None
    puede_usar_ia: bool | None = None


class ClaveIn(BaseModel):
    clave: str | None = None


class ClaveOut(BaseModel):
    clave: str


class ImportarUsuariosIn(BaseModel):
    texto: str  # una persona por línea: «numero,nombre»
    rol: str = "Alumno"
    id_curso_anio: int | None = None


class CreadoImportado(BaseModel):
    numero_estudiante: str
    nombre: str
    clave: str


class ErrorLinea(BaseModel):
    linea: int
    motivo: str


class ImportarUsuariosOut(BaseModel):
    creados: list[CreadoImportado]
    existentes: list[str]
    errores: list[ErrorLinea]


# ----------------------------------------------------------------- cursos
class DocenteCursoOut(BaseModel):
    id_usuario: int
    nombre_usuario: str


class CursoAdminOut(BaseModel):
    id_curso_anio: int
    nombre: str
    anio: int
    institucion: str | None
    n_estudiantes: int
    docentes: list[DocenteCursoOut]


class EstudianteCursoOut(BaseModel):
    id_usuario: int
    numero_estudiante: str
    nombre_usuario: str
    activo: bool


class CursoDetalleOut(CursoAdminOut):
    estudiantes: list[EstudianteCursoOut]


class CursoCrear(BaseModel):
    nombre: str
    anio: int
    institucion: str | None = None
    ciudad: str | None = None
    id_docente: int | None = None


class MatricularIn(BaseModel):
    numeros: list[str]  # números de estudiante


class MatricularOut(BaseModel):
    matriculados: int
    sin_cambios: int
    no_encontrados: list[str]


class AsignarDocenteIn(BaseModel):
    id_usuario: int
