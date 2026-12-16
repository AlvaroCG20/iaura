# app/modules/reportes/models.py
# Historial mínimo de reportes generados: qué, quién y cuándo. NO guarda el contenido (se reconstruye al pedirlo de nuevo).
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, text
from sqlalchemy.dialects.postgresql import JSONB

from app.db.base_class import Base


class HistorialReporte(Base):
    __tablename__ = "historial"
    __table_args__ = {"schema": "reportes"}

    id = Column(Integer, primary_key=True)
    id_docente = Column(Integer, ForeignKey("auth.usuarios.id_usuario", ondelete="CASCADE"), nullable=False, index=True)
    tipo = Column(String(30), nullable=False)
    formato = Column(String(10), nullable=False)
    alcance = Column(JSONB, nullable=False)   # id_sesion / id_usuario / id_curso_anio y las opciones elegidas
    titulo = Column(String(200), nullable=False)
    incluye_numero = Column(Boolean, nullable=False, server_default=text("false"))
    creado_en = Column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
