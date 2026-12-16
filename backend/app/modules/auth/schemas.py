# app/modules/auth/schemas.py
from pydantic import AliasChoices, BaseModel, ConfigDict, Field

# Se acepta también `rut` (nombre antiguo del campo) para no romper clientes que aún no se actualizan.
_NUMERO = Field(validation_alias=AliasChoices("numero_estudiante", "rut"))


class LoginRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    numero_estudiante: str = _NUMERO
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class RolOut(BaseModel):
    id_rol: int
    nombre: str | None

    model_config = {"from_attributes": True}


class UsuarioOut(BaseModel):
    id_usuario: int
    numero_estudiante: str
    nombre_usuario: str
    email: str | None
    activo: bool | None
    rol: RolOut | None
    # ¿Es el docente autorizado a usar la IA (`IA_DOCENTE_ID`)? Lo decide el servidor; el sitio solo lo muestra.
    puede_usar_ia: bool = False
    # ¿Puede entrar al panel de administración? También lo decide el servidor.
    es_admin: bool = False

    model_config = {"from_attributes": True}


class SetPasswordRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    numero_estudiante: str = _NUMERO
    nueva_password: str
