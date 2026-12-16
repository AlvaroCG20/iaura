# app/modules/reportes/schemas.py
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, model_validator

TipoReporte = Literal["informe_actividad", "informe_estudiante", "planilla_curso", "notas_actividad"]
Formato = Literal["pdf", "xlsx"]


class GenerarReporteIn(BaseModel):
    """Todo son valores enumerados o identificadores: no hay texto libre."""
    tipo: TipoReporte
    formato: Formato = "pdf"
    id_sesion: int | None = None
    id_usuario: int | None = None
    id_curso_anio: int | None = None
    incluir_numero: bool = False
    incluir_recomendaciones_ia: bool = False
    solo_recorrido_completo: bool = False

    @model_validator(mode="after")
    def _alcance(self):
        pide = {"informe_actividad": ("id_sesion",), "informe_estudiante": ("id_sesion", "id_usuario"), "planilla_curso": ("id_curso_anio",), "notas_actividad": ("id_sesion",)}[self.tipo]
        faltan = [c for c in pide if getattr(self, c) is None]
        if faltan:
            raise ValueError(f"Falta indicar: {', '.join(faltan)}.")
        return self


class HistorialItemOut(BaseModel):
    id: int
    tipo: TipoReporte
    formato: Formato
    titulo: str
    alcance: dict
    incluye_numero: bool
    creado_en: datetime

    model_config = {"from_attributes": True}
