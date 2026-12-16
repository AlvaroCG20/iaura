# app/shared/dependencies.py
from typing import Generator

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.shared.security import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_db() -> Generator:
    """
    Dependencia de FastAPI para obtener una sesión de base de datos.
    Asegura que la sesión se cierre después de cada petición.
    """
    db = None
    try:
        db = SessionLocal()
        yield db
    finally:
        if db:
            db.close()


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
):
    """
    Dependencia que valida el JWT y retorna el usuario autenticado.
    Se importa aquí para evitar importaciones circulares con el módulo auth.
    """
    from app.modules.auth.repository import get_by_id

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudo validar las credenciales.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(token)
        user_id: int | None = payload.get("sub")
        # El token del juego (solo sirve para finalizar su partida) nunca abre la API del sitio.
        if user_id is None or payload.get("tipo") == "juego":
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = get_by_id(db, int(user_id))
    if user is None or not user.activo:
        raise credentials_exception
    return user


def require_rol(*nombres: str):
    """Dependencia que exige que la persona autenticada tenga uno de estos roles."""
    def _dep(current_user=Depends(get_current_user)):
        if not current_user.rol or current_user.rol.nombre not in nombres:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "No tienes permiso para esta acción.")
        return current_user
    return _dep


def require_admin(current_user=Depends(get_current_user)):
    """Solo administradores (docentes con `es_admin`). Se lee de la base en cada llamada, no del token."""
    from app.shared.permisos import es_admin

    if not es_admin(current_user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Se requieren permisos de administrador.")
    return current_user
