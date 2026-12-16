"""Registro de lo que hace un administrador desde el panel (quién, qué y a quién)."""
from sqlalchemy.orm import Session

from app.modules.auth.models import AuditoriaAdmin


def registrar(db: Session, admin, accion: str, objetivo: str | None = None, detalle: dict | None = None) -> None:
    """Agrega la entrada a la sesión; la confirma quien llama junto con el cambio (mismo commit).

    Nunca guardes claves ni datos sensibles en `detalle`.
    """
    db.add(AuditoriaAdmin(id_usuario=getattr(admin, "id_usuario", None), accion=accion, objetivo=objetivo, detalle=detalle))
