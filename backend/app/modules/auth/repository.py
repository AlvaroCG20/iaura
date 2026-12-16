# app/modules/auth/repository.py
# Acceso a datos de solo lectura para usuarios/roles.
# En esta etapa no se implementa creación de usuarios: se asume que los
# usuarios (docentes/estudiantes) ya existen en la base de datos.
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.modules.auth.models import Usuario
from app.shared.utils import normalizar_numero_estudiante

ROL_DOCENTE = "Docente"
ROL_ALUMNO = "Alumno"


def get_by_numero(db: Session, numero: str) -> Usuario | None:
    """Busca un usuario por su número de estudiante, incluyendo su rol."""
    statement = (
        select(Usuario)
        .options(joinedload(Usuario.rol))
        .where(Usuario.numero_estudiante == normalizar_numero_estudiante(numero))
    )
    return db.execute(statement).scalar_one_or_none()


def get_by_id(db: Session, id_usuario: int) -> Usuario | None:
    """Busca un usuario por su id, incluyendo su rol."""
    statement = (
        select(Usuario)
        .options(joinedload(Usuario.rol))
        .where(Usuario.id_usuario == id_usuario)
    )
    return db.execute(statement).scalar_one_or_none()
