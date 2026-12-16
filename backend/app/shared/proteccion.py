"""Protecciones para cuando la plataforma está en internet.

- `exigir_clave_admin`: en producción, los endpoints temporales (cambiar contraseñas, preparar actividades, borrar
  participaciones de prueba) solo responden si la petición trae la cabecera `X-Admin-Key` con la clave de
  `ADMIN_API_KEY`. En desarrollo (`ENTORNO != "produccion"`) quedan abiertos como siempre.
- `LimitadorIntentos`: frena la adivinanza de contraseñas (muchos intentos fallidos seguidos bloquean un rato).
"""
import hmac
import time
from datetime import timedelta
from collections import defaultdict, deque

from fastapi import Header, HTTPException, Request, status
from jose import JWTError

from app.core.config import settings
from app.shared.security import create_access_token, decode_access_token


def en_produccion() -> bool:
    return settings.ENTORNO.lower() == "produccion"


def exigir_clave_admin(x_admin_key: str | None = Header(default=None)) -> None:
    if not en_produccion():
        return
    esperada = settings.ADMIN_API_KEY
    if not esperada:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Este endpoint está deshabilitado en producción.")
    if not x_admin_key or not hmac.compare_digest(x_admin_key, esperada):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Falta la clave de administración.")


def juego_exige_token() -> bool:
    v = settings.JUEGO_EXIGE_TOKEN
    return en_produccion() if v is None else v


def crear_token_juego(id_usuario: int, id_participacion: int, id_actividad: int) -> str:
    """Token de corta vida que el juego recibe al iniciar sesión; solo vale para su propia partida."""
    return create_access_token({"sub": str(id_usuario), "tipo": "juego", "part": id_participacion, "act": id_actividad},
                               timedelta(hours=settings.JUEGO_TOKEN_HORAS))


def _claims_juego(authorization: str | None) -> dict:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Falta el token del juego.")
    try:
        claims = decode_access_token(authorization[7:].strip())
    except JWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token del juego inválido o vencido.")
    if claims.get("tipo") != "juego":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token del juego inválido.")
    return claims


def exigir_token_participacion(id_participacion: int, authorization: str | None = Header(default=None)) -> None:
    """Para finalizar una partida: el token debe ser de esa misma participación."""
    if not juego_exige_token():
        return
    if _claims_juego(authorization).get("part") != id_participacion:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "El token no corresponde a esta partida.")


def exigir_token_actividad(id_actividad: int, authorization: str | None = Header(default=None)) -> None:
    """Para pedir las preguntas: el token debe ser de una partida de esa actividad."""
    if not juego_exige_token():
        return
    if _claims_juego(authorization).get("act") != id_actividad:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "El token no corresponde a esta actividad.")


def ip_de(request: Request) -> str:
    """IP de quien consulta; detrás del proxy (Caddy) viene en `X-Forwarded-For`."""
    adelante = request.headers.get("x-forwarded-for")
    if adelante:
        return adelante.split(",")[0].strip()
    return request.client.host if request.client else "desconocida"


class LimitadorIntentos:
    """Cuenta fallos por clave (p. ej. «ip|número»). Pasado el máximo en la ventana, bloquea hasta que venzan."""

    def __init__(self, maximo: int, ventana_seg: int):
        self.maximo = maximo
        self.ventana = ventana_seg
        self._fallos: dict[str, deque[float]] = defaultdict(deque)

    def _limpiar(self, clave: str, ahora: float) -> deque[float]:
        fallos = self._fallos[clave]
        while fallos and ahora - fallos[0] > self.ventana:
            fallos.popleft()
        if not fallos:
            self._fallos.pop(clave, None)
        return fallos

    def exigir(self, clave: str) -> None:
        if len(self._limpiar(clave, time.monotonic())) >= self.maximo:
            raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS,
                                "Demasiados intentos. Espera unos minutos antes de volver a intentar.")

    def fallo(self, clave: str) -> None:
        self._fallos[clave].append(time.monotonic())

    def exito(self, clave: str) -> None:
        self._fallos.pop(clave, None)


# Una instancia para el inicio de sesión web y otra para el del juego: 8 fallos en 10 minutos bloquean 10 minutos.
limitador_login_web = LimitadorIntentos(maximo=8, ventana_seg=600)
limitador_login_juego = LimitadorIntentos(maximo=8, ventana_seg=600)
