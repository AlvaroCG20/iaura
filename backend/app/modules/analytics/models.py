# app/modules/analytics/models.py
# Modelos SQLAlchemy para el esquema "analitica".
from sqlalchemy import (
    Boolean,
    Column,
    Float,
    ForeignKey,
    Integer,
    String,
    TIMESTAMP,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy import Text
from sqlalchemy.orm import relationship

from app.db.base_class import Base
import app.modules.auth.models  # noqa: asegura que 'Usuario' y 'Rol' estén registrados en el mapper



class HistorialSnapshot(Base):
    __tablename__ = 'historial_snapshots'
    __table_args__ = {'schema': 'analitica'}
    id = Column(Integer, primary_key=True)
    id_sesion = Column(Integer, nullable=False, index=True)
    id_snapshot_original = Column(Integer, nullable=False)
    archivado_en = Column(TIMESTAMP(timezone=True), server_default=text('NOW()'), nullable=False)
    contenido = Column(JSONB, nullable=False)


class ExplicacionPregunta(Base):
    __tablename__ = 'explicaciones_pregunta'
    __table_args__ = (UniqueConstraint('id_pregunta', 'version'), {'schema': 'analitica'})
    id = Column(Integer, primary_key=True)
    id_pregunta = Column(Integer, ForeignKey('evaluacion.preguntas.id_pregunta'), nullable=False)
    version = Column(Integer, nullable=False)
    contenido_hash = Column(String(64), nullable=False)
    procedimiento = Column(Text, nullable=False)
    fuente = Column(Text, nullable=False)
    validada_por = Column(Integer, ForeignKey('auth.usuarios.id_usuario'))
    validada_en = Column(TIMESTAMP(timezone=True))


class SnapshotSesion(Base):
    __tablename__ = "snapshots_sesion"
    __table_args__ = {"schema": "analitica"}

    id_snapshot = Column(Integer, primary_key=True, index=True)
    id_sesion = Column(
        Integer,
        ForeignKey("evaluacion.sesiones.id_sesion", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    id_actividad = Column(
        Integer,
        ForeignKey("evaluacion.actividades.id_actividad"),
        nullable=False,
    )
    id_curso_anio = Column(
        Integer,
        ForeignKey("academico.cursos_anio.id_curso_anio"),
        nullable=False,
    )
    calculado_en = Column(TIMESTAMP(timezone=True), server_default=text("NOW()"), nullable=False)
    version_calculo = Column(Integer, server_default=text("1"), nullable=False)
    n_matriculados = Column(Integer, nullable=False)
    n_ingresaron = Column(Integer, nullable=False)
    n_finalizaron = Column(Integer, nullable=False)
    total_preguntas = Column(Integer, nullable=False)
    tasa_participacion = Column(Float, nullable=False)
    detalle = Column(JSONB, server_default=text("'{}'::jsonb"), nullable=False)

    sesion = relationship("Sesion")
    actividad = relationship("Actividad")
    curso_anio = relationship("CursoAnio")
    resumenes_estudiantes = relationship(
        "ResumenEstudiante", back_populates="snapshot", cascade="all, delete-orphan"
    )
    resumenes_curso = relationship(
        "ResumenCurso", back_populates="snapshot", cascade="all, delete-orphan"
    )


class ResumenEstudiante(Base):
    __tablename__ = "resumen_estudiante"
    __table_args__ = {"schema": "analitica"}

    id_resumen = Column(Integer, primary_key=True, index=True)
    id_snapshot = Column(
        Integer,
        ForeignKey("analitica.snapshots_sesion.id_snapshot", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    id_participacion = Column(
        Integer,
        ForeignKey("evaluacion.participaciones.id_participacion", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    id_usuario = Column(
        Integer,
        ForeignKey("auth.usuarios.id_usuario"),
        nullable=False,
        index=True,
    )
    puntaje = Column(Integer, nullable=False)
    total_preguntas = Column(Integer, nullable=False)
    porcentaje_logro = Column(Float, nullable=False)
    tiempo_total_seg = Column(Float, nullable=True)
    total_correctas = Column(Integer, nullable=False)
    total_incorrectas = Column(Integer, nullable=False)
    total_descubiertas_sin_responder = Column(Integer, nullable=False)
    total_no_encontradas = Column(Integer, nullable=False)
    finalizo = Column(Boolean, nullable=False)
    elegible_modo_no = Column(Boolean, nullable=False)
    cobertura_pct = Column(Float, nullable=False)
    precision_pct = Column(Float, nullable=False)
    detalle = Column(JSONB, server_default=text("'{}'::jsonb"), nullable=False)

    snapshot = relationship("SnapshotSesion", back_populates="resumenes_estudiantes")
    participacion = relationship("Participacion")
    usuario = relationship("Usuario")
    desempenos_eje = relationship(
        "DesempenoEstudianteEje", back_populates="resumen", cascade="all, delete-orphan"
    )
    desempenos_oa = relationship(
        "DesempenoEstudianteOA", back_populates="resumen", cascade="all, delete-orphan"
    )
    respuestas_pregunta = relationship(
        "RespuestaEstudiantePregunta", back_populates="resumen", cascade="all, delete-orphan"
    )


class DesempenoEstudianteEje(Base):
    __tablename__ = "desempeno_estudiante_eje"
    __table_args__ = {"schema": "analitica"}

    id_resumen = Column(
        Integer,
        ForeignKey("analitica.resumen_estudiante.id_resumen", ondelete="CASCADE"),
        primary_key=True,
    )
    id_eje = Column(
        Integer,
        ForeignKey("evaluacion.ejes_tematicos.id_eje"),
        primary_key=True,
    )
    n_preguntas = Column(Integer, nullable=False)
    n_correctas = Column(Integer, nullable=False)
    porcentaje_logro = Column(Float, nullable=False)
    nivel_logro = Column(String(30), nullable=False)

    resumen = relationship("ResumenEstudiante", back_populates="desempenos_eje")
    eje = relationship("EjeTematico")


class DesempenoEstudianteOA(Base):
    __tablename__ = "desempeno_estudiante_oa"
    __table_args__ = {"schema": "analitica"}

    id_resumen = Column(
        Integer,
        ForeignKey("analitica.resumen_estudiante.id_resumen", ondelete="CASCADE"),
        primary_key=True,
    )
    id_oa = Column(
        Integer,
        ForeignKey("evaluacion.objetivos_aprendizaje.id_oa"),
        primary_key=True,
    )
    n_preguntas = Column(Integer, nullable=False)
    n_correctas = Column(Integer, nullable=False)
    porcentaje_logro = Column(Float, nullable=False)
    nivel_logro = Column(String(30), nullable=False)

    resumen = relationship("ResumenEstudiante", back_populates="desempenos_oa")
    oa = relationship("ObjetivoAprendizaje")


class RespuestaEstudiantePregunta(Base):
    __tablename__ = "respuesta_estudiante_pregunta"
    __table_args__ = {"schema": "analitica"}

    id_resumen = Column(
        Integer,
        ForeignKey("analitica.resumen_estudiante.id_resumen", ondelete="CASCADE"),
        primary_key=True,
    )
    id_pregunta = Column(
        Integer,
        ForeignKey("evaluacion.preguntas.id_pregunta"),
        primary_key=True,
    )
    estado = Column(String(30), nullable=False)
    id_alternativa_marcada = Column(
        Integer,
        ForeignKey("evaluacion.alternativas.id_alternativa"),
        nullable=True,
    )
    id_alternativa_correcta = Column(
        Integer,
        ForeignKey("evaluacion.alternativas.id_alternativa"),
        nullable=True,
    )
    es_correcta = Column(Boolean, nullable=False)
    cantidad_aperturas = Column(Integer, server_default=text("0"), nullable=False)
    cantidad_intentos_respuesta = Column(Integer, server_default=text("0"), nullable=False)

    resumen = relationship("ResumenEstudiante", back_populates="respuestas_pregunta")
    pregunta = relationship("Pregunta")
    alternativa_marcada = relationship(
        "Alternativa", foreign_keys=[id_alternativa_marcada]
    )
    alternativa_correcta = relationship(
        "Alternativa", foreign_keys=[id_alternativa_correcta]
    )


class ResumenCurso(Base):
    __tablename__ = "resumen_curso"
    __table_args__ = (
        UniqueConstraint("id_snapshot", "incluye_no_finalizados", name="uq_resumen_curso_snapshot_modo"),
        {"schema": "analitica"},
    )

    id_resumen_curso = Column(Integer, primary_key=True, index=True)
    id_snapshot = Column(
        Integer,
        ForeignKey("analitica.snapshots_sesion.id_snapshot", ondelete="CASCADE"),
        nullable=False,
    )
    incluye_no_finalizados = Column(Boolean, nullable=False)
    n_alumnos_considerados = Column(Integer, nullable=False)
    promedio_puntaje = Column(Float, nullable=False)
    promedio_porcentaje_logro = Column(Float, nullable=False)
    mediana_porcentaje_logro = Column(Float, nullable=False)
    desviacion_estandar_logro = Column(Float, nullable=False)
    min_porcentaje_logro = Column(Float, nullable=False)
    max_porcentaje_logro = Column(Float, nullable=False)
    promedio_tiempo_seg = Column(Float, nullable=False)
    n_alumnos_bajo_50 = Column(Integer, nullable=False)
    n_alumnos_50_a_74 = Column(Integer, nullable=False)
    n_alumnos_75_mas = Column(Integer, nullable=False)
    detalle = Column(JSONB, server_default=text("'{}'::jsonb"), nullable=False)

    snapshot = relationship("SnapshotSesion", back_populates="resumenes_curso")
    desempenos_eje = relationship(
        "DesempenoCursoEje", back_populates="resumen_curso", cascade="all, delete-orphan"
    )
    desempenos_oa = relationship(
        "DesempenoCursoOA", back_populates="resumen_curso", cascade="all, delete-orphan"
    )
    desempenos_pregunta = relationship(
        "DesempenoCursoPregunta", back_populates="resumen_curso", cascade="all, delete-orphan"
    )


class DesempenoCursoEje(Base):
    __tablename__ = "desempeno_curso_eje"
    __table_args__ = {"schema": "analitica"}

    id_resumen_curso = Column(
        Integer,
        ForeignKey("analitica.resumen_curso.id_resumen_curso", ondelete="CASCADE"),
        primary_key=True,
    )
    id_eje = Column(
        Integer,
        ForeignKey("evaluacion.ejes_tematicos.id_eje"),
        primary_key=True,
    )
    promedio_logro = Column(Float, nullable=False)
    desviacion_logro = Column(Float, nullable=False)
    n_alumnos = Column(Integer, nullable=False)

    resumen_curso = relationship("ResumenCurso", back_populates="desempenos_eje")
    eje = relationship("EjeTematico")


class DesempenoCursoOA(Base):
    __tablename__ = "desempeno_curso_oa"
    __table_args__ = {"schema": "analitica"}

    id_resumen_curso = Column(
        Integer,
        ForeignKey("analitica.resumen_curso.id_resumen_curso", ondelete="CASCADE"),
        primary_key=True,
    )
    id_oa = Column(
        Integer,
        ForeignKey("evaluacion.objetivos_aprendizaje.id_oa"),
        primary_key=True,
    )
    promedio_logro = Column(Float, nullable=False)
    desviacion_logro = Column(Float, nullable=False)
    n_alumnos = Column(Integer, nullable=False)

    resumen_curso = relationship("ResumenCurso", back_populates="desempenos_oa")
    oa = relationship("ObjetivoAprendizaje")


class DesempenoCursoPregunta(Base):
    __tablename__ = "desempeno_curso_pregunta"
    __table_args__ = {"schema": "analitica"}

    id_resumen_curso = Column(
        Integer,
        ForeignKey("analitica.resumen_curso.id_resumen_curso", ondelete="CASCADE"),
        primary_key=True,
    )
    id_pregunta = Column(
        Integer,
        ForeignKey("evaluacion.preguntas.id_pregunta"),
        primary_key=True,
    )
    tasa_acierto_pct = Column(Float, nullable=False)
    n_correctas = Column(Integer, nullable=False)
    n_incorrectas = Column(Integer, nullable=False)
    n_no_respondidas = Column(Integer, nullable=False)
    id_distractor_mas_frecuente = Column(
        Integer,
        ForeignKey("evaluacion.alternativas.id_alternativa"),
        nullable=True,
    )
    promedio_aperturas = Column(Float, nullable=False)
    promedio_intentos_respuesta = Column(Float, nullable=False)

    resumen_curso = relationship("ResumenCurso", back_populates="desempenos_pregunta")
    pregunta = relationship("Pregunta")
    distractor_mas_frecuente = relationship("Alternativa")
