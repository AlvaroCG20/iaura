"""Registro de ingresos: id del usuario, fecha y hora, canal y tipo de dispositivo (grueso). No guarda IP ni el User-Agent completo."""
import logging

from fastapi import Request
from sqlalchemy.orm import Session

from app.modules.auth.models import IngresoUsuario

log = logging.getLogger(__name__)


def clasificar_dispositivo(user_agent: str | None) -> str:
    """«Celular · Android», «Computador · Windows»… A partir del User-Agent, sin guardarlo."""
    ua = (user_agent or "").lower()
    if not ua:
        return "Desconocido"
    if "ipad" in ua or "tablet" in ua or ("android" in ua and "mobile" not in ua):
        tipo = "Tablet"
    elif "mobile" in ua or "iphone" in ua or "android" in ua:
        tipo = "Celular"
    else:
        tipo = "Computador"
    if "android" in ua:
        sistema = "Android"
    elif "iphone" in ua or "ipad" in ua or "ios" in ua:
        sistema = "iOS"
    elif "windows" in ua:
        sistema = "Windows"
    elif "mac os" in ua or "macintosh" in ua:
        sistema = "macOS"
    elif "linux" in ua or "cros" in ua:
        sistema = "Linux"
    else:
        sistema = "otro"
    return f"{tipo} · {sistema}"


def registrar_ingreso(db: Session, id_usuario: int, canal: str, request: Request) -> None:
    """Anota el ingreso. Si falla, el ingreso de la persona no se ve afectado."""
    try:
        db.add(IngresoUsuario(id_usuario=id_usuario, canal=canal, dispositivo=clasificar_dispositivo(request.headers.get("user-agent"))))
        db.commit()
    except Exception:  # noqa: BLE001 - registrar no debe impedir entrar
        db.rollback()
        log.warning("No se pudo registrar el ingreso", exc_info=True)
