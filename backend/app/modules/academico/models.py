# app/modules/academico/models.py
# Modelos correspondientes al schema "academico" de la base de datos.
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, TIMESTAMP
from sqlalchemy.orm import relationship

from app.db.base_class import Base


class Institucion(Base):
    __tablename__ = "instituciones"
    __table_args__ = {"schema": "academico"}

    id_institucion = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(200), nullable=False)
    ciudad = Column(String(100), nullable=False)
    comuna = Column(String(100), nullable=True)
    region = Column(String(100), nullable=True)


class Curso(Base):
    __tablename__ = "cursos"
    __table_args__ = {"schema": "academico"}

    id_curso = Column(Integer, primary_key=True, index=True)
    curso = Column(String(100), nullable=False)
    id_institucion = Column(Integer, ForeignKey("academico.instituciones.id_institucion"), nullable=True)
    fecha_creacion = Column(TIMESTAMP, server_default="CURRENT_TIMESTAMP")

    anios = relationship("CursoAnio", back_populates="curso")


class CursoAnio(Base):
    __tablename__ = "cursos_anio"
    __table_args__ = {"schema": "academico"}

    id_curso_anio = Column(Integer, primary_key=True, index=True)
    id_curso = Column(Integer, ForeignKey("academico.cursos.id_curso"), nullable=True)
    anio = Column(Integer, nullable=False)
    fecha_creacion = Column(TIMESTAMP, server_default="CURRENT_TIMESTAMP")

    curso = relationship("Curso", back_populates="anios")
    matriculas = relationship("Matricula", back_populates="curso_anio")
    docentes = relationship("DocenteCurso", back_populates="curso_anio")


class DocenteCurso(Base):
    """Tabla puente docente <-> curso-año con la asignatura que imparte."""

    __tablename__ = "docentes_cursos"
    __table_args__ = {"schema": "academico"}

    id_curso_anio = Column(
        Integer, ForeignKey("academico.cursos_anio.id_curso_anio"), primary_key=True
    )
    id_usuario = Column(
        Integer, ForeignKey("auth.usuarios.id_usuario"), primary_key=True
    )
    asignatura = Column(String(100), nullable=True)

    curso_anio = relationship("CursoAnio", back_populates="docentes")
    usuario = relationship("Usuario")


class Matricula(Base):
    __tablename__ = "matriculas"
    __table_args__ = {"schema": "academico"}

    id_matricula = Column(Integer, primary_key=True, index=True)
    id_curso_anio = Column(Integer, ForeignKey("academico.cursos_anio.id_curso_anio"), nullable=True)
    id_usuario = Column(Integer, ForeignKey("auth.usuarios.id_usuario"), nullable=True)
    fecha_ingreso = Column(TIMESTAMP, server_default="CURRENT_TIMESTAMP")
    activa = Column(Boolean, default=True)

    curso_anio = relationship("CursoAnio", back_populates="matriculas")
    usuario = relationship("Usuario")

