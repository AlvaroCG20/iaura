# app/modules/refuerzo/models.py
# Modelos del esquema "refuerzo": actividades de refuerzo que un estudiante genera con IA y resuelve en la web.
# Están aislados de `evaluacion` y `analitica`: nada de aquí cuenta para logro, prioridad ni analítica.
from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from app.db.base_class import Base

ESTADOS = ("generando", "lista", "en_curso", "finalizada", "error")


class ActividadRefuerzo(Base):
    __tablename__ = "actividades"
    __table_args__ = (
        CheckConstraint("estado IN ('generando', 'lista', 'en_curso', 'finalizada', 'error')", name="ck_refuerzo_estado"),
        {"schema": "refuerzo"},
    )

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    id_usuario = Column(Integer, ForeignKey("auth.usuarios.id_usuario", ondelete="CASCADE"), nullable=False)
    id_participacion_origen = Column(Integer, ForeignKey("evaluacion.participaciones.id_participacion", ondelete="SET NULL"))
    id_sesion_origen = Column(Integer, ForeignKey("evaluacion.sesiones.id_sesion", ondelete="SET NULL"))
    id_actividad_origen = Column(Integer, ForeignKey("evaluacion.actividades.id_actividad", ondelete="SET NULL"))
    nombre = Column(String(200), nullable=False)
    config = Column(JSONB, nullable=False)
    nivel_estudiante = Column(String(50))
    estado = Column(String(20), nullable=False, default="generando")
    tiempo_limite_seg = Column(Integer)  # NULL = modalidad libre
    creada_en = Column(DateTime(timezone=True), server_default=text("now()"), nullable=False)
    iniciada_en = Column(DateTime(timezone=True))
    expira_en = Column(DateTime(timezone=True))
    finalizada_en = Column(DateTime(timezone=True))
    puntaje = Column(Integer)
    total = Column(Integer, nullable=False, default=0)
    tiempo_usado_seg = Column(Float)
    modelo = Column(String(100))
    tokens_usados = Column(Integer, nullable=False, default=0)
    error = Column(Text)

    ejercicios = relationship("EjercicioRefuerzo", back_populates="actividad", order_by="EjercicioRefuerzo.numero",
                              cascade="all, delete-orphan")


class EjercicioRefuerzo(Base):
    __tablename__ = "ejercicios"
    __table_args__ = (UniqueConstraint("id_actividad", "numero", name="uq_ejercicio_numero"), {"schema": "refuerzo"})

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    id_actividad = Column(BigInteger, ForeignKey("refuerzo.actividades.id", ondelete="CASCADE"), nullable=False)
    numero = Column(Integer, nullable=False)
    id_pregunta_origen = Column(Integer, ForeignKey("evaluacion.preguntas.id_pregunta", ondelete="SET NULL"))
    id_oa = Column(Integer, ForeignKey("evaluacion.objetivos_aprendizaje.id_oa", ondelete="SET NULL"))
    tema = Column(String(120))
    enunciado = Column(Text, nullable=False)
    alternativas = Column(JSONB, nullable=False)  # [{"texto": str, "es_correcta": bool}]
    pasos = Column(JSONB, nullable=False)  # [str]
    verificado_numericamente = Column(Boolean, nullable=False, default=False)
    respuesta_marcada = Column(Integer)  # índice en `alternativas`; NULL = sin responder
    respondida_en = Column(DateTime(timezone=True))
    es_correcta = Column(Boolean)

    actividad = relationship("ActividadRefuerzo", back_populates="ejercicios")
