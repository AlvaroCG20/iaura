# app/modules/auth/service.py
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.modules.auth.repository import get_by_numero
from app.shared.permisos import puede_usar_ia
from app.shared.security import verify_password, create_access_token, hash_password


def login(db: Session, numero_estudiante: str, password: str) -> str:
    """
    Valida credenciales y devuelve un JWT.
    Lanza 401 si el número de estudiante no existe, el usuario está inactivo,
    no tiene contraseña configurada o la contraseña no coincide.
    """
    user = get_by_numero(db, numero_estudiante)

    if not user or not user.activo:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas.",
        )

    if not user.password_hash:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="El usuario no tiene contraseña configurada. Usa el endpoint /auth/set-password.",
        )

    if not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas.",
        )

    # `auth_time`: cuándo se inició la sesión. Se conserva al renovar el token para poder limitar su duración total.
    token = create_access_token(data={"sub": str(user.id_usuario), "auth_time": int(datetime.now(timezone.utc).timestamp()),
                                      "ia": puede_usar_ia(user)})
    return token


def renovar_token(payload: dict, usuario=None) -> str:
    """
    Emite un token nuevo a partir de uno todavía válido (lo valida quien llama, con `get_current_user`).
    Conserva la hora en que se inició la sesión y se niega a renovar pasado `SESSION_MAX_HOURS`.
    """
    ahora = datetime.now(timezone.utc).timestamp()
    # Los tokens emitidos antes de existir `auth_time` empiezan a contar desde su primera renovación.
    inicio = float(payload.get("auth_time") or payload.get("iat") or ahora)
    if ahora - inicio > settings.SESSION_MAX_HOURS * 3600:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="La sesión alcanzó su duración máxima. Inicia sesión nuevamente.",
        )
    return create_access_token(data={"sub": str(payload["sub"]), "auth_time": int(inicio),
                                      "ia": puede_usar_ia(usuario) if usuario is not None else int(payload["sub"]) == settings.IA_DOCENTE_ID})


def set_password(db: Session, numero_estudiante: str, nueva_password: str) -> None:
    """
    Establece o actualiza la contraseña bcrypt de un usuario por su número de estudiante.
    Lanza 404 si el número no existe.
    """
    user = get_by_numero(db, numero_estudiante)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado.",
        )

    user.password_hash = hash_password(nueva_password)
    db.commit()
