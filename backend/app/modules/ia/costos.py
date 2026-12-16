# app/modules/ia/costos.py
# Registro único del consumo de IA (contextualización y recomendaciones) en ia.registro_costos_actividad.
from __future__ import annotations

from sqlalchemy.orm import Session

from app.modules.ia.llm_provider import PROVEEDOR, TARIFA_USD_POR_MILLON, ConsumoLLM
from app.modules.ia.models import RegistroCostosActividad

FUENTE_TARIFA = "https://docs.github.com/en/copilot/reference/copilot-billing/models-and-pricing"


def datos_registro(consumo: ConsumoLLM, *, modelo: str, duracion: float | None, metadata: dict | None = None) -> dict:
    """Columnas de consumo a partir de lo medido. El costo es el que informa la CLI; solo se estima si no lo informó."""
    return dict(
        proveedor=PROVEEDOR,
        modelo_usado=modelo,
        total_llamadas_ia=consumo.llamadas,
        total_input_tokens=consumo.input_tokens,
        total_cached_tokens=consumo.cache_read_tokens,
        total_cache_write_tokens=consumo.cache_write_tokens,
        total_output_tokens=consumo.output_tokens,
        total_tokens=consumo.total_tokens,
        nano_aiu=consumo.nano_aiu,
        costo_estimado_usd=round(consumo.usd, 6),
        costo_estimado_ai_credits=round(consumo.creditos, 4),
        estimacion_inexacta=not consumo.exacto,
        duracion_total_segundos=duracion,
        metadata_consumo={
            "tarifa_usd_por_millon_de_tokens": TARIFA_USD_POR_MILLON,
            "fuente_tarifa": FUENTE_TARIFA,
            "costo": "informado por la CLI (nano-AIU)" if consumo.exacto else "estimado con la tarifa oficial",
            **(metadata or {}),
        },
    )


def costos_por_usuario(db: Session) -> list[dict]:
    """Consumo de IA agrupado por tipo y por quien lo invocó (en el refuerzo, el estudiante que lo pidió)."""
    from sqlalchemy import func, select
    from app.modules.auth.models import Usuario
    c = RegistroCostosActividad
    filas = db.execute(
        select(c.tipo, c.id_usuario, Usuario.nombre_usuario, func.count().label("trabajos"), func.sum(c.total_tokens).label("tokens"),
               func.sum(c.costo_estimado_usd).label("usd"), func.sum(c.costo_estimado_ai_credits).label("creditos"),
               func.bool_or(c.estimacion_inexacta).label("estimado"))
        .outerjoin(Usuario, Usuario.id_usuario == c.id_usuario)
        .group_by(c.tipo, c.id_usuario, Usuario.nombre_usuario).order_by(c.tipo, Usuario.nombre_usuario)).all()
    return [dict(tipo=f.tipo, id_usuario=f.id_usuario, usuario=f.nombre_usuario, trabajos=f.trabajos, tokens=int(f.tokens or 0),
                 usd=float(f.usd or 0), creditos=float(f.creditos or 0), estimado=bool(f.estimado)) for f in filas]


def tabla_costos(filas: list[dict]) -> str:
    """Texto legible del reporte. Los costos anteriores a la corrección (estimacion_inexacta) se marcan con «*»."""
    if not filas:
        return "Todavía no hay costos registrados."
    lineas = [f"{'Tipo':<18}{'Usuario':<30}{'Trabajos':>9}{'Tokens':>12}{'Créditos':>10}{'USD':>10}"]
    for f in filas:
        quien = f["usuario"] or ("(sin usuario)" if f["id_usuario"] is None else f"#{f['id_usuario']}")
        lineas.append(f"{f['tipo']:<18}{quien[:28]:<30}{f['trabajos']:>9}{f['tokens']:>12,}{f['creditos']:>10.2f}{f['usd']:>9.4f}{'*' if f['estimado'] else ' '}".replace(",", "."))
    lineas.append("-" * 89)
    lineas.append(f"{'Total':<48}{sum(f['trabajos'] for f in filas):>9}{sum(f['tokens'] for f in filas):>12,}"
                  f"{sum(f['creditos'] for f in filas):>10.2f}{sum(f['usd'] for f in filas):>9.4f} ".replace(",", "."))
    if any(f["estimado"] for f in filas):
        lineas.append("* incluye costos anteriores a la corrección, que son estimaciones inexactas (sobrestimadas).")
    return "\n".join(lineas)


def registrar_costo(db: Session, *, tipo: str, id_sesion: int, id_actividad: int, consumo: ConsumoLLM, modelo: str,
                    duracion: float | None, metadata: dict | None = None, id_trabajo: int | None = None,
                    id_trabajo_recomendaciones: int | None = None,
                    id_actividad_refuerzo: int | None = None, id_usuario: int | None = None,
                    origen: str | None = None) -> RegistroCostosActividad:
    registro = RegistroCostosActividad(
        tipo=tipo, id_sesion=id_sesion, id_actividad=id_actividad, id_trabajo=id_trabajo,
        id_trabajo_recomendaciones=id_trabajo_recomendaciones, id_actividad_refuerzo=id_actividad_refuerzo,
        id_usuario=id_usuario, origen=origen,
        **datos_registro(consumo, modelo=modelo, duracion=duracion, metadata=metadata))
    db.add(registro)
    db.commit()
    return registro
