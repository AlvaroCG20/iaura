from datetime import datetime

from pydantic import BaseModel


class ResumenAdmin(BaseModel):
    docentes: int
    estudiantes: int
    inactivos: int
    cursos: int
    preguntas: int
    actividades: int
    sesiones_activas: int
    sesiones_total: int


class AuditoriaOut(BaseModel):
    id: int
    fecha: datetime
    quien: str | None
    accion: str
    objetivo: str | None
    detalle: dict | None
