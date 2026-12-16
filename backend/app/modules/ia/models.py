# app/modules/ia/models.py
# Modelos SQLAlchemy para el esquema ia (perfiles de interés y contextualización adaptativa).
from __future__ import annotations

from datetime import datetime
from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from app.db.base_class import Base


class CategoriaInteres(Base):
    __tablename__ = "categorias_interes"
    __table_args__ = {"schema": "ia"}

    id_categoria = Column(Integer, primary_key=True, autoincrement=True)
    nombre = Column(String(100), nullable=False, unique=True)
    descripcion = Column(Text, nullable=True)

    detalles = relationship("DetalleInteres", back_populates="categoria", cascade="all, delete-orphan")
    perfiles = relationship("PerfilInteres", back_populates="categoria")
    contextualizaciones = relationship("Contextualizacion", back_populates="categoria")


class DetalleInteres(Base):
    __tablename__ = "detalles_interes"
    __table_args__ = {"schema": "ia"}

    id_detalle = Column(Integer, primary_key=True, autoincrement=True)
    nombre_detalle = Column(String(150), nullable=False)
    id_categoria = Column(Integer, ForeignKey("ia.categorias_interes.id_categoria", ondelete="CASCADE"), nullable=False)
    tipo_detalle = Column(String(50), nullable=True)  # 'equipo', 'deportista', 'juego', 'artista', 'obra'
    articulo = Column(String(20), nullable=True)      # 'el', 'la', 'los', 'las', ''
    genero = Column(String(10), nullable=True)        # 'M', 'F', 'N'
    descripcion = Column(Text, nullable=True)

    categoria = relationship("CategoriaInteres", back_populates="detalles")
    perfiles_rel = relationship("PerfilDetalle", back_populates="detalle", cascade="all, delete-orphan")


class PerfilInteres(Base):
    __tablename__ = "perfiles_interes"
    __table_args__ = (
        UniqueConstraint("id_usuario", "id_categoria", name="uq_perfil_usr_cat"),
        {"schema": "ia"},
    )

    id_perfil = Column(Integer, primary_key=True, autoincrement=True)
    id_usuario = Column(Integer, ForeignKey("auth.usuarios.id_usuario", ondelete="CASCADE"), nullable=False)
    id_categoria = Column(Integer, ForeignKey("ia.categorias_interes.id_categoria", ondelete="CASCADE"), nullable=False)
    fecha_registro = Column(DateTime, server_default=text("CURRENT_TIMESTAMP"))

    usuario = relationship("Usuario")
    categoria = relationship("CategoriaInteres", back_populates="perfiles")
    detalles_asociados = relationship("PerfilDetalle", back_populates="perfil", cascade="all, delete-orphan")


class PerfilDetalle(Base):
    __tablename__ = "perfil_detalles"
    __table_args__ = {"schema": "ia"}

    id_perfil = Column(Integer, ForeignKey("ia.perfiles_interes.id_perfil", ondelete="CASCADE"), primary_key=True)
    id_detalle = Column(Integer, ForeignKey("ia.detalles_interes.id_detalle", ondelete="CASCADE"), primary_key=True)
    # Del cuestionario: favorito dentro de ese gusto (personaje, equipo, elemento) y lo que más le gusta hacer.
    favorito = Column(String(150), nullable=True)
    preferencia = Column(String(200), nullable=True)

    perfil = relationship("PerfilInteres", back_populates="detalles_asociados")
    detalle = relationship("DetalleInteres", back_populates="perfiles_rel")


class PromptContextualizacion(Base):
    __tablename__ = "prompts_contextualizacion"
    __table_args__ = {"schema": "ia"}

    id_prompt = Column(Integer, primary_key=True, autoincrement=True)
    nombre = Column(String(100), nullable=False)
    plantilla = Column(Text, nullable=False)
    version_prompt = Column(String(20), nullable=False, default="v1.0")
    activo = Column(Boolean, default=True)
    fecha_creacion = Column(DateTime, server_default=text("CURRENT_TIMESTAMP"))


class Contextualizacion(Base):
    __tablename__ = "contextualizaciones"
    __table_args__ = (
        CheckConstraint(
            "id_categoria IS NOT NULL OR tipo_detalle IS NULL",
            name="ck_ctx_global_sin_tipo_detalle",
        ),
        Index("idx_ctx_sesion_preg_cat_tipo", "id_sesion", "id_actividad", "id_pregunta", "id_categoria", "tipo_detalle", unique=True),
        Index(
            "uq_ctx_global_por_pregunta",
            "id_sesion",
            "id_actividad",
            "id_pregunta",
            unique=True,
            postgresql_where=text("id_categoria IS NULL"),
        ),
        {"schema": "ia"},
    )

    id_contextualizacion = Column(Integer, primary_key=True, autoincrement=True)
    id_actividad = Column(Integer, ForeignKey("evaluacion.actividades.id_actividad", ondelete="CASCADE"), nullable=False)
    # Las plantillas son de una sala: borrar o regenerar las de una no toca las de otra con la misma actividad.
    id_sesion = Column(Integer, ForeignKey("evaluacion.sesiones.id_sesion", ondelete="CASCADE"), nullable=True)
    id_pregunta = Column(Integer, ForeignKey("evaluacion.preguntas.id_pregunta", ondelete="CASCADE"), nullable=False)
    id_categoria = Column(Integer, ForeignKey("ia.categorias_interes.id_categoria", ondelete="CASCADE"), nullable=True)
    tipo_detalle = Column(String(50), nullable=True)
    pregunta_ctx = Column(Text, nullable=False)
    estado = Column(String(30), nullable=False, default="generada")  # 'generada' | 'aprobada' | 'rechazada' | 'fallida'
    motivo_rechazo = Column(Text, nullable=True)
    es_contextualizable = Column(Boolean, nullable=False, default=True)
    modelo_usado = Column(String(100), nullable=True)
    tokens_usados = Column(Integer, nullable=True)
    meta_evaluacion = Column(JSONB, nullable=True)
    id_prompt_usado = Column(Integer, ForeignKey("ia.prompts_contextualizacion.id_prompt", ondelete="SET NULL"), nullable=True)
    fecha_creacion = Column(DateTime, server_default=text("CURRENT_TIMESTAMP"))
    fecha_actualizacion = Column(DateTime(timezone=True), server_default=text("now()"), onupdate=datetime.utcnow)

    categoria = relationship("CategoriaInteres", back_populates="contextualizaciones")
    pregunta = relationship("Pregunta")
    actividad = relationship("Actividad")
    prompt = relationship("PromptContextualizacion")
    alternativas_ctx = relationship("ContextualizacionAlternativa", back_populates="contextualizacion", cascade="all, delete-orphan")


class ContextualizacionAlternativa(Base):
    __tablename__ = "contextualizacion_alternativas"
    __table_args__ = (
        UniqueConstraint("id_contextualizacion", "id_alternativa", name="uq_ctx_alt_par"),
        {"schema": "ia"},
    )

    id_ctx_alt = Column(Integer, primary_key=True, autoincrement=True)
    id_contextualizacion = Column(Integer, ForeignKey("ia.contextualizaciones.id_contextualizacion", ondelete="CASCADE"), nullable=False)
    id_alternativa = Column(Integer, ForeignKey("evaluacion.alternativas.id_alternativa", ondelete="CASCADE"), nullable=False)
    texto_ctx = Column(Text, nullable=False)
    orden = Column(Integer, nullable=True)

    contextualizacion = relationship("Contextualizacion", back_populates="alternativas_ctx")
    alternativa = relationship("Alternativa")


class AsignacionContextualizacion(Base):
    __tablename__ = "asignaciones_contextualizacion"
    __table_args__ = (
        UniqueConstraint("id_sesion", "id_usuario", "id_pregunta", name="uq_asig_sesion_usr_preg"),
        {"schema": "ia"},
    )

    id_asignacion = Column(BigInteger, primary_key=True, autoincrement=True)
    id_sesion = Column(Integer, ForeignKey("evaluacion.sesiones.id_sesion", ondelete="CASCADE"), nullable=False)
    id_usuario = Column(Integer, ForeignKey("auth.usuarios.id_usuario", ondelete="CASCADE"), nullable=False)
    id_pregunta = Column(Integer, ForeignKey("evaluacion.preguntas.id_pregunta", ondelete="CASCADE"), nullable=False)
    id_contextualizacion = Column(Integer, ForeignKey("ia.contextualizaciones.id_contextualizacion", ondelete="SET NULL"), nullable=True)
    id_categoria = Column(Integer, ForeignKey("ia.categorias_interes.id_categoria", ondelete="SET NULL"), nullable=True)
    id_detalle = Column(Integer, ForeignKey("ia.detalles_interes.id_detalle", ondelete="SET NULL"), nullable=True)
    fue_contextualizada = Column(Boolean, nullable=False, default=False)
    enunciado_renderizado = Column(Text, nullable=False)
    alternativas_renderizadas = Column(JSONB, nullable=True)  # [{id_alternativa, texto, orden}]
    fecha_creacion = Column(DateTime(timezone=True), server_default=text("now()"), nullable=False)

    sesion = relationship("Sesion")
    usuario = relationship("Usuario")
    pregunta = relationship("Pregunta")
    contextualizacion = relationship("Contextualizacion")
    categoria = relationship("CategoriaInteres")
    detalle = relationship("DetalleInteres")


class TrabajoContextualizacion(Base):
    __tablename__ = "trabajos_contextualizacion"
    __table_args__ = {"schema": "ia"}

    id_trabajo = Column(BigInteger, primary_key=True, autoincrement=True)
    id_sesion = Column(Integer, ForeignKey("evaluacion.sesiones.id_sesion", ondelete="CASCADE"), nullable=False)
    id_actividad = Column(Integer, ForeignKey("evaluacion.actividades.id_actividad", ondelete="CASCADE"), nullable=False)
    estado = Column(String(30), nullable=False, default="en_progreso")  # 'en_progreso' | 'completado' | 'error' | 'cancelado'
    etapa = Column(String(50), nullable=False, default="analizando_intereses")
    mensaje = Column(String(255), nullable=True)
    total_preguntas = Column(Integer, nullable=False, default=0)
    preguntas_procesadas = Column(Integer, nullable=False, default=0)
    pregunta_actual_num = Column(Integer, nullable=True)
    total_plantillas_esperadas = Column(Integer, nullable=False, default=0)
    plantillas_listas = Column(Integer, nullable=False, default=0)
    plantillas_fallidas = Column(Integer, nullable=False, default=0)
    asignaciones_creadas = Column(Integer, nullable=False, default=0)
    tiempo_inicio = Column(DateTime(timezone=True), server_default=text("now()"), nullable=False)
    tiempo_fin = Column(DateTime(timezone=True), nullable=True)
    error_detalle = Column(Text, nullable=True)
    id_usuario = Column(Integer, ForeignKey("auth.usuarios.id_usuario", ondelete="SET NULL"), nullable=True)  # quién lo invocó

    sesion = relationship("Sesion")
    actividad = relationship("Actividad")


class RegistroCostosActividad(Base):
    """Consumo de IA por trabajo. Desde la migración b8d0f2a4c6e8 los tokens son excluyentes y el costo viene de la CLI.

    total_input_tokens = entrada sin caché; total_cached_tokens = lectura de caché; total_cache_write_tokens = escritura
    de caché; total_tokens = suma de los cuatro tipos. Las filas anteriores usaban otra fórmula y están marcadas con
    `estimacion_inexacta`.
    """
    __tablename__ = "registro_costos_actividad"
    __table_args__ = {"schema": "ia"}

    id_registro_costo = Column(BigInteger, primary_key=True, autoincrement=True)
    id_sesion = Column(Integer, ForeignKey("evaluacion.sesiones.id_sesion", ondelete="CASCADE"), nullable=False)
    id_actividad = Column(Integer, ForeignKey("evaluacion.actividades.id_actividad", ondelete="CASCADE"), nullable=False)
    tipo = Column(String(30), nullable=False, default="contextualizacion")  # 'contextualizacion' | 'recomendaciones' | 'refuerzo' | 'glosario' | 'notas_error'
    id_trabajo = Column(BigInteger, ForeignKey("ia.trabajos_contextualizacion.id_trabajo", ondelete="SET NULL"), nullable=True)
    id_trabajo_recomendaciones = Column(BigInteger, ForeignKey("ia.trabajos_recomendaciones.id_trabajo", ondelete="SET NULL"), nullable=True)
    id_actividad_refuerzo = Column(BigInteger, ForeignKey("refuerzo.actividades.id", ondelete="SET NULL"), nullable=True)
    # Quién lo invocó (en el refuerzo, el estudiante que lo pidió) y, si no fue una persona, qué lo disparó.
    id_usuario = Column(Integer, ForeignKey("auth.usuarios.id_usuario", ondelete="SET NULL"), nullable=True)  # quién lo invocó
    origen = Column(String(40), nullable=True)  # glosario: cierre_automatico | cierre_manual | formulario_refuerzo
    proveedor = Column(String(40), nullable=True)
    modelo_usado = Column(String(100), nullable=False)
    total_llamadas_ia = Column(Integer, nullable=False, default=0)
    total_input_tokens = Column(Integer, nullable=False, default=0)
    total_output_tokens = Column(Integer, nullable=False, default=0)
    total_cached_tokens = Column(Integer, nullable=False, default=0)
    total_cache_write_tokens = Column(Integer, nullable=False, default=0)
    total_tokens = Column(Integer, nullable=False, default=0)
    nano_aiu = Column(BigInteger, nullable=True)
    estimacion_inexacta = Column(Boolean, nullable=False, default=False)
    costo_estimado_usd = Column(Numeric(10, 6), nullable=False, default=0.0)
    costo_estimado_ai_credits = Column(Numeric(10, 4), nullable=False, default=0.0)
    duracion_total_segundos = Column(Float, nullable=True)
    metadata_consumo = Column(JSONB, nullable=True)
    fecha_registro = Column(DateTime(timezone=True), server_default=text("now()"), nullable=False)

    sesion = relationship("Sesion")
    actividad = relationship("Actividad")
    trabajo = relationship("TrabajoContextualizacion")



class TrabajoRecomendaciones(Base):
    """Progreso de la generación de recomendaciones con IA para una sesión cerrada."""
    __tablename__ = "trabajos_recomendaciones"
    __table_args__ = {"schema": "ia"}

    id_trabajo = Column(BigInteger, primary_key=True, autoincrement=True)
    id_sesion = Column(Integer, ForeignKey("evaluacion.sesiones.id_sesion", ondelete="CASCADE"), nullable=False)
    estado = Column(String(30), nullable=False, default="en_progreso")  # 'en_progreso' | 'completado' | 'error'
    mensaje = Column(String(255), nullable=True)
    total = Column(Integer, nullable=False, default=0)
    procesados = Column(Integer, nullable=False, default=0)
    fallidos = Column(Integer, nullable=False, default=0)
    tiempo_inicio = Column(DateTime(timezone=True), server_default=text("now()"), nullable=False)
    tiempo_fin = Column(DateTime(timezone=True), nullable=True)
    error_detalle = Column(Text, nullable=True)
    id_usuario = Column(Integer, ForeignKey("auth.usuarios.id_usuario", ondelete="SET NULL"), nullable=True)  # quién lo invocó


class RecomendacionIA(Base):
    """Recomendaciones redactadas por IA. `id_usuario` NULL = recomendaciones del curso para el docente."""
    __tablename__ = "recomendaciones_ia"
    __table_args__ = (
        Index("uq_reco_ia_sesion_usuario", "id_sesion", text("coalesce(id_usuario, 0)"), unique=True),
        {"schema": "ia"},
    )

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    id_sesion = Column(Integer, ForeignKey("evaluacion.sesiones.id_sesion", ondelete="CASCADE"), nullable=False)
    id_usuario = Column(Integer, ForeignKey("auth.usuarios.id_usuario", ondelete="CASCADE"), nullable=True)
    contenido = Column(JSONB, nullable=False)
    modelo = Column(String(100), nullable=True)
    tokens_usados = Column(Integer, nullable=False, default=0)
    estado = Column(String(20), nullable=False, default="generada")  # 'generada' | 'fallida'
    error = Column(Text, nullable=True)
    generado_en = Column(DateTime(timezone=True), server_default=text("now()"), nullable=False)
    id_trabajo = Column(BigInteger, ForeignKey("ia.trabajos_recomendaciones.id_trabajo", ondelete="SET NULL"), nullable=True)


class ValoracionRecomendacion(Base):
    """«¿Te ayudó?»: una respuesta sí/no por persona y recomendación; sin texto libre."""
    __tablename__ = "valoraciones_recomendacion"
    __table_args__ = (
        UniqueConstraint("id_recomendacion", "generacion", "indice_item", "id_usuario", name="uq_valoracion_reco_gen_item_usuario"),
        {"schema": "ia"},
    )

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    id_recomendacion = Column(BigInteger, ForeignKey("ia.recomendaciones_ia.id", ondelete="CASCADE"), nullable=False)
    indice_item = Column(Integer, nullable=False)
    # Generación (`generado_en` de la recomendación) y copia del ítem valorado: al regenerar, el ítem N cambia y la
    # respuesta anterior se conserva intacta, ligada a lo que de verdad se valoró.
    generacion = Column(DateTime(timezone=True), nullable=False)
    item = Column(JSONB, nullable=True)
    id_usuario = Column(Integer, ForeignKey("auth.usuarios.id_usuario", ondelete="CASCADE"), nullable=False)
    util = Column(Boolean, nullable=False)
    creada_en = Column(DateTime(timezone=True), server_default=text("now()"), nullable=False)
