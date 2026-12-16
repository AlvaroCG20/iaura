"""Respuestas de los cuestionarios de motivación (solo las ve el administrador). Sin nombres: se une por usuario."""
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, text
from sqlalchemy.dialects.postgresql import JSONB

from app.db.base_class import Base


class AplicacionMotivacion(Base):
    __tablename__ = "aplicaciones"
    # La unicidad (usuario, instrumento, sala; con sala NULL = 0) la da un índice en la migración.
    __table_args__ = {"schema": "motivacion"}

    id_aplicacion = Column(Integer, primary_key=True)
    id_usuario = Column(Integer, ForeignKey("auth.usuarios.id_usuario"), nullable=False, index=True)
    instrumento = Column(String(10), nullable=False)  # 'MMQ' | 'KIM'
    id_sesion = Column(Integer, ForeignKey("evaluacion.sesiones.id_sesion"), nullable=True)  # NULL en el MMQ
    items = Column(JSONB, nullable=False)  # {"A1": 4, "B2": null, ...}
    importado_por = Column(Integer, ForeignKey("auth.usuarios.id_usuario", ondelete="SET NULL"), nullable=True)
    importado_en = Column(DateTime(timezone=True), server_default=text("now()"), nullable=False)
