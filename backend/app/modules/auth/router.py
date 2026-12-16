# app/modules/auth/router.py
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.config import settings

from app.modules.auth.schemas import LoginRequest, TokenResponse, UsuarioOut, SetPasswordRequest
from app.modules.auth.ingresos import registrar_ingreso
from app.modules.auth.service import login, renovar_token, set_password
from app.shared.dependencies import get_db, get_current_user, oauth2_scheme
from app.shared.permisos import es_admin, puede_usar_ia
from app.shared.proteccion import exigir_clave_admin, ip_de, limitador_login_web
from app.shared.security import decode_access_token

router = APIRouter()


@router.post("/login", response_model=TokenResponse)
def login_endpoint(body: LoginRequest, request: Request, db: Session = Depends(get_db)):
    """
    Autentica un usuario por número de estudiante + contraseña y devuelve un JWT.
    """
    clave = f"{ip_de(request)}|{body.numero_estudiante.strip()}"
    limitador_login_web.exigir(clave)
    try:
        token = login(db, numero_estudiante=body.numero_estudiante, password=body.password)
    except HTTPException as err:
        if err.status_code == 401:
            limitador_login_web.fallo(clave)
        raise
    limitador_login_web.exito(clave)
    registrar_ingreso(db, int(decode_access_token(token)["sub"]), "web", request)
    return TokenResponse(access_token=token)


@router.post("/refresh", response_model=TokenResponse)
def refresh_endpoint(token: str = Depends(oauth2_scheme), current_user=Depends(get_current_user)):
    """
    Renueva el token mientras la persona sigue activa (lo invoca el frontend; no se llama en segundo plano sin actividad).
    Requiere un token todavía válido y respeta la duración máxima de la sesión.
    """
    return TokenResponse(access_token=renovar_token(decode_access_token(token), current_user))


@router.get("/me", response_model=UsuarioOut)
def me_endpoint(current_user=Depends(get_current_user)):
    """
    Devuelve los datos del usuario autenticado a partir del JWT.
    """
    salida = UsuarioOut.model_validate(current_user)
    salida.puede_usar_ia = puede_usar_ia(current_user)
    salida.es_admin = es_admin(current_user)
    return salida


@router.post("/set-password", status_code=204, dependencies=[Depends(exigir_clave_admin)])
def set_password_endpoint(body: SetPasswordRequest, db: Session = Depends(get_db)):
    """
    Establece o actualiza la contraseña de un usuario por su número de estudiante.
    No requiere autenticación (uso administrativo/inicial).
    """
    set_password(db, numero_estudiante=body.numero_estudiante, nueva_password=body.nueva_password)
