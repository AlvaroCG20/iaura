"""Escala de notas y ajustes manuales por actividad (sala). Solo los ve el docente; no tocan la analítica."""
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, SmallInteger, String, UniqueConstraint, text

from app.db.base_class import Base


class EscalaCalificacion(Base):
    __tablename__ = "calificaciones_escala"
    __table_args__ = {"schema": "evaluacion"}

    id_sesion = Column(Integer, ForeignKey("evaluacion.sesiones.id_sesion", ondelete="CASCADE"), primary_key=True)
    exigencia = Column(Float, nullable=False)
    nota_min = Column(Float, nullable=False)
    nota_aprob = Column(Float, nullable=False)
    nota_max = Column(Float, nullable=False)
    decimales = Column(SmallInteger, nullable=False)
    actualizado_por = Column(Integer, ForeignKey("auth.usuarios.id_usuario", ondelete="SET NULL"), nullable=True)
    actualizado_en = Column(DateTime(timezone=True), server_default=text("now()"), nullable=False)


class AjusteCalificacion(Base):
    __tablename__ = "calificaciones_ajuste"
    __table_args__ = (UniqueConstraint("id_sesion", "id_usuario", name="uq_calificacion_ajuste"), {"schema": "evaluacion"})

    id_ajuste = Column(Integer, primary_key=True)
    id_sesion = Column(Integer, ForeignKey("evaluacion.sesiones.id_sesion", ondelete="CASCADE"), nullable=False)
    id_usuario = Column(Integer, ForeignKey("auth.usuarios.id_usuario"), nullable=False)
    nota = Column(Float, nullable=False)
    motivo = Column(String(200), nullable=False)
    ajustado_por = Column(Integer, ForeignKey("auth.usuarios.id_usuario", ondelete="SET NULL"), nullable=True)
    ajustado_en = Column(DateTime(timezone=True), server_default=text("now()"), nullable=False)
