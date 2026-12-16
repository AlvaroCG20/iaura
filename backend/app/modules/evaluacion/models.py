# app/modules/evaluacion/models.py
from sqlalchemy import (
    Column, Integer, String, Text, Boolean, ForeignKey, TIMESTAMP, DateTime,
    UniqueConstraint, Float, BigInteger, text
)
from sqlalchemy.orm import relationship

from app.db.base_class import Base

class Pregunta(Base):
    __tablename__ = "preguntas"
    __table_args__ = {"schema": "evaluacion"}

    id_pregunta = Column(Integer, primary_key=True, index=True)
    enunciado = Column(Text, nullable=False)
    tipo = Column(String(30), nullable=True, default="alternativas")
    dificultad = Column(String(20), nullable=True)
    activa = Column(Boolean, default=True)
    creada_por = Column(Integer, ForeignKey("auth.usuarios.id_usuario"), nullable=True)
    fecha_creacion = Column(TIMESTAMP, server_default=text("CURRENT_TIMESTAMP"))

    alternativas_asociadas = relationship("PreguntaAlternativa", back_populates="pregunta", cascade="all, delete-orphan")
    actividades_asociadas = relationship("ActividadPregunta", back_populates="pregunta")
    resultados = relationship("ResultadosPregunta", back_populates="pregunta")

class Alternativa(Base):
    __tablename__ = "alternativas"
    __table_args__ = {"schema": "evaluacion"}

    id_alternativa = Column(Integer, primary_key=True, index=True)
    texto = Column(Text, nullable=False)

class PreguntaAlternativa(Base):
    __tablename__ = "pregunta_alternativa"
    __table_args__ = {"schema": "evaluacion"}

    id_pregunta = Column(Integer, ForeignKey("evaluacion.preguntas.id_pregunta"), primary_key=True)
    id_alternativa = Column(Integer, ForeignKey("evaluacion.alternativas.id_alternativa"), primary_key=True)
    es_correcta = Column(Boolean, default=False)
    orden = Column(Integer, nullable=True)
    # Qué suele confundir quien elige esta alternativa (lo escribe el docente; solo en alternativas incorrectas).
    nota_error = Column(Text, nullable=True)
    # Docente que la escribió (puede haber más de uno en una actividad); NULL en notas antiguas.
    nota_error_autor = Column(Integer, ForeignKey("auth.usuarios.id_usuario", ondelete="SET NULL"), nullable=True)

    pregunta = relationship("Pregunta", back_populates="alternativas_asociadas")
    alternativa = relationship("Alternativa")

class Actividad(Base):
    __tablename__ = "actividades"
    __table_args__ = {"schema": "evaluacion"}

    id_actividad = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(200), nullable=False)
    descripcion = Column(Text, nullable=True)
    tiempo_limite = Column(Integer, nullable=True)
    max_intentos = Column(Integer, nullable=True)
    creada_por = Column(Integer, ForeignKey("auth.usuarios.id_usuario"), nullable=True)
    fecha_creacion = Column(TIMESTAMP, server_default=text("CURRENT_TIMESTAMP"))

    preguntas_asociadas = relationship("ActividadPregunta", back_populates="actividad", cascade="all, delete-orphan")
    sesiones = relationship("Sesion", back_populates="actividad")

class ActividadPregunta(Base):
    __tablename__ = "actividad_preguntas"
    __table_args__ = {"schema": "evaluacion"}

    id_actividad = Column(Integer, ForeignKey("evaluacion.actividades.id_actividad"), primary_key=True)
    id_pregunta = Column(Integer, ForeignKey("evaluacion.preguntas.id_pregunta"), primary_key=True)
    orden = Column(Integer, nullable=False)

    actividad = relationship("Actividad", back_populates="preguntas_asociadas")
    pregunta = relationship("Pregunta", back_populates="actividades_asociadas")

class Sesion(Base):
    __tablename__ = "sesiones"
    __table_args__ = {"schema": "evaluacion"}

    id_sesion = Column(Integer, primary_key=True, index=True)
    codigo_sesion = Column(String(10), nullable=False, unique=True, index=True)
    id_actividad = Column(Integer, ForeignKey("evaluacion.actividades.id_actividad"), nullable=True)
    id_curso_anio = Column(Integer, ForeignKey("academico.cursos_anio.id_curso_anio"), nullable=False)
    id_docente = Column(Integer, ForeignKey("auth.usuarios.id_usuario"), nullable=True)
    grupo_exp = Column(String(100), nullable=True)
    fecha_inicio = Column(DateTime, nullable=True)
    fecha_fin = Column(DateTime, nullable=True)

    actividad = relationship("Actividad", back_populates="sesiones")
    participaciones = relationship("Participacion", back_populates="sesion")

class Participacion(Base):
    __tablename__ = "participaciones"
    __table_args__ = (UniqueConstraint("id_sesion", "id_usuario"), {"schema": "evaluacion"})

    id_participacion = Column(Integer, primary_key=True, index=True)
    id_sesion = Column(Integer, ForeignKey("evaluacion.sesiones.id_sesion"), nullable=False)
    id_usuario = Column(Integer, ForeignKey("auth.usuarios.id_usuario"), nullable=False)
    fecha_inicio = Column(DateTime, nullable=True)
    fecha_fin = Column(DateTime, nullable=True)
    tiempo_demorado_total_segundos = Column(Float, nullable=True)
    puntaje_final = Column(Float, nullable=True)
    total_preguntas_actividad = Column(Integer, nullable=True)
    total_descubiertas = Column(Integer, nullable=True)
    total_respondidas_correctas = Column(Integer, nullable=True)
    total_respondidas_incorrectas = Column(Integer, nullable=True)

    sesion = relationship("Sesion", back_populates="participaciones")
    usuario = relationship("Usuario")
    intentos = relationship("IntentosPregunta", back_populates="participacion", cascade="all, delete-orphan")
    resultados = relationship("ResultadosPregunta", back_populates="participacion", cascade="all, delete-orphan")

class IntentosPregunta(Base):
    __tablename__ = "intentos_pregunta"
    __table_args__ = {"schema": "evaluacion"}

    id_intento = Column(BigInteger, primary_key=True)
    id_participacion = Column(Integer, ForeignKey("evaluacion.participaciones.id_participacion"), nullable=False)
    id_pregunta = Column(Integer, ForeignKey("evaluacion.preguntas.id_pregunta"), nullable=False)
    id_alternativa_seleccionada = Column(Integer, ForeignKey("evaluacion.alternativas.id_alternativa"), nullable=True)
    es_correcta = Column(Boolean, nullable=True)
    ocurrio_al_segundo = Column(Float, nullable=True)
    # Duración de la visita a la pregunta que originó este evento (abierta y cerrada, o abierta y respondida).
    duracion_segundos = Column(Float, nullable=True)
    intento_nro_global = Column(Integer, nullable=True)
    intento_nro_por_pregunta = Column(Integer, nullable=True)
    fecha_registro = Column(TIMESTAMP(timezone=True), server_default=text('NOW()'))

    participacion = relationship("Participacion", back_populates="intentos")

class ResultadosPregunta(Base):
    __tablename__ = "resultados_pregunta"
    __table_args__ = (UniqueConstraint("id_participacion", "id_pregunta"), {"schema": "evaluacion"})

    id_resultado = Column(BigInteger, primary_key=True)
    id_participacion = Column(Integer, ForeignKey("evaluacion.participaciones.id_participacion"), nullable=False)
    id_pregunta = Column(Integer, ForeignKey("evaluacion.preguntas.id_pregunta"), nullable=False)
    estado = Column(String(30), nullable=False)
    id_alternativa_final = Column(Integer, ForeignKey("evaluacion.alternativas.id_alternativa"), nullable=True)
    cantidad_intentos = Column(Integer, nullable=True)
    tiempo_total_vista_segundos = Column(Float, nullable=True)

    participacion = relationship("Participacion", back_populates="resultados")
    pregunta = relationship("Pregunta", back_populates="resultados")


class EjeTematico(Base):
    __tablename__ = "ejes_tematicos"
    __table_args__ = {"schema": "evaluacion"}

    id_eje = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), nullable=False)
    descripcion = Column(Text, nullable=True)
    nivel = Column(String(50), nullable=True)
    asignatura = Column(String(100), nullable=True)

    objetivos = relationship("ObjetivoAprendizaje", back_populates="eje_rel")


class ObjetivoAprendizaje(Base):
    __tablename__ = "objetivos_aprendizaje"
    __table_args__ = {"schema": "evaluacion"}

    id_oa = Column(Integer, primary_key=True, index=True)
    codigo = Column(String(50), nullable=True)
    descripcion = Column(Text, nullable=False)
    asignatura = Column(String(100), nullable=True)
    nivel = Column(String(50), nullable=True)
    id_eje = Column(Integer, ForeignKey("evaluacion.ejes_tematicos.id_eje"), nullable=False)
    # Lenguaje cotidiano para estudiantes (se generan una vez con IA y se pueden corregir a mano).
    nombre_sencillo = Column(String(80), nullable=True)
    explicacion_sencilla = Column(String(300), nullable=True)

    eje_rel = relationship("EjeTematico", back_populates="objetivos")


class PreguntaEje(Base):
    __tablename__ = "pregunta_eje"
    __table_args__ = {"schema": "evaluacion"}

    id_pregunta = Column(Integer, ForeignKey("evaluacion.preguntas.id_pregunta"), primary_key=True)
    id_eje = Column(Integer, ForeignKey("evaluacion.ejes_tematicos.id_eje"), primary_key=True)


class PreguntaOA(Base):
    __tablename__ = "pregunta_oa"
    __table_args__ = {"schema": "evaluacion"}

    id_pregunta = Column(Integer, ForeignKey("evaluacion.preguntas.id_pregunta"), primary_key=True)
    id_oa = Column(Integer, ForeignKey("evaluacion.objetivos_aprendizaje.id_oa"), primary_key=True)



class SesionDocente(Base):
    """Docentes elegidos que pueden ver una sala. Sin filas = la ven todos los docentes del curso (como siempre)."""
    __tablename__ = "sesiones_docentes"
    __table_args__ = {"schema": "evaluacion"}

    id_sesion = Column(Integer, ForeignKey("evaluacion.sesiones.id_sesion", ondelete="CASCADE"), primary_key=True)
    id_usuario = Column(Integer, ForeignKey("auth.usuarios.id_usuario", ondelete="CASCADE"), primary_key=True)
