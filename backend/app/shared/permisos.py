"""Permisos especiales de las personas, decididos siempre por el servidor (nunca por el sitio ni por el token)."""
from app.core.config import settings
from app.modules.auth.repository import ROL_DOCENTE


def es_docente(usuario) -> bool:
    return bool(usuario and getattr(usuario, "rol", None) and usuario.rol.nombre == ROL_DOCENTE)


def puede_usar_ia(usuario) -> bool:
    """Único docente (o docentes marcados en la base) que puede usar la IA: `IA_DOCENTE_ID` o `puede_usar_ia`."""
    if not es_docente(usuario):
        return False
    return usuario.id_usuario == settings.IA_DOCENTE_ID or bool(getattr(usuario, "puede_usar_ia", False))


def es_admin(usuario) -> bool:
    """Administrador del panel: docente activo con `es_admin` en la base."""
    return es_docente(usuario) and bool(getattr(usuario, "activo", False)) and bool(getattr(usuario, "es_admin", False))
