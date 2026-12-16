# app/modules/auth/models.py
# Modelos correspondientes al schema "auth" de la base de datos:
# usuarios (estudiantes y docentes) y sus roles.
from sqlalchemy import BigInteger, Column, DateTime, Integer, String, Boolean, ForeignKey, TIMESTAMP, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from app.db.base_class import Base


class Rol(Base):
    __tablename__ = "roles"
    __table_args__ = {"schema": "auth"}

    id_rol = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(50), nullable=True)
    descripcion = Column(String, nullable=True)

    usuarios = relationship("Usuario", back_populates="rol")


class Usuario(Base):
    __tablename__ = "usuarios"
    __table_args__ = {"schema": "auth"}

    id_usuario = Column(Integer, primary_key=True, index=True)
    numero_estudiante = Column(String(50), nullable=False, unique=True, index=True)
    nombre_usuario = Column(String(100), nullable=False)
    email = Column(String(150), nullable=True)
    password_hash = Column(String, nullable=False)
    id_rol = Column(Integer, ForeignKey("auth.roles.id_rol"), nullable=True)
    activo = Column(Boolean, default=True)
    fecha_creacion = Column(TIMESTAMP, server_default="CURRENT_TIMESTAMP")
    # Permisos que decide el servidor (el sitio solo los muestra): panel de administración y uso de la IA.
    es_admin = Column(Boolean, nullable=False, default=False, server_default=text("false"))
    puede_usar_ia = Column(Boolean, nullable=False, default=False, server_default=text("false"))

    rol = relationship("Rol", back_populates="usuarios")


class AuditoriaAdmin(Base):
    """Quién hizo qué desde el panel de administración."""
    __tablename__ = "auditoria_admin"
    __table_args__ = {"schema": "auth"}

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    id_usuario = Column(Integer, ForeignKey("auth.usuarios.id_usuario", ondelete="SET NULL"), nullable=True)
    accion = Column(String(60), nullable=False)
    objetivo = Column(String(200), nullable=True)
    detalle = Column(JSONB, nullable=True)
    fecha = Column(DateTime(timezone=True), server_default=text("now()"), nullable=False)


class IngresoUsuario(Base):
    """Cada ingreso correcto (web o juego): quién, cuándo y desde qué tipo de dispositivo. Sin IP ni datos finos."""
    __tablename__ = "ingresos"
    __table_args__ = {"schema": "auth"}

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    id_usuario = Column(Integer, ForeignKey("auth.usuarios.id_usuario", ondelete="CASCADE"), nullable=False, index=True)
    fecha = Column(DateTime(timezone=True), server_default=text("now()"), nullable=False)
    canal = Column(String(10), nullable=False)  # 'web' o 'juego'
    dispositivo = Column(String(40), nullable=False)  # grueso: «Celular · Android», «Computador · Windows»…
