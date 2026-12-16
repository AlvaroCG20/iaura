"""Solo publicar procedimientos validados para la revisión exacta del contenido."""
import hashlib
import json
import re
from datetime import datetime, timezone
from sqlalchemy import func, select, text
from app.modules.analytics.models import ExplicacionPregunta


def hash_contenido(pregunta):
    base = {'enunciado': pregunta['enunciado'], 'alternativas': pregunta['alternativas']}
    return hashlib.sha256(json.dumps(base, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def explicaciones_validadas(db, catalogo):
    salida = {}
    for e in db.scalars(select(ExplicacionPregunta).where(
        ExplicacionPregunta.id_pregunta.in_(list(catalogo)),
        ExplicacionPregunta.validada_por.isnot(None), ExplicacionPregunta.validada_en.isnot(None))
        .order_by(ExplicacionPregunta.version.desc())):
        if e.id_pregunta not in salida and e.contenido_hash == hash_contenido(catalogo[e.id_pregunta]):
            salida[e.id_pregunta] = dict(procedimiento=e.procedimiento, fuente=e.fuente,
                version=e.version, validada_en=e.validada_en.isoformat())
    return salida


# ---------------------------------------------------------------------------
# Paso a paso de cada pregunta (lo escribe el docente o, si falta, lo redacta la IA una vez)
# ---------------------------------------------------------------------------

FUENTE_DOCENTE = "Docente"
FUENTE_IA = "IA (borrador automático)"


def a_pasos(procedimiento: str) -> list[str]:
    """Un paso por línea; se ignora la numeración que alguien haya escrito a mano («1.», «2)»)."""
    pasos = (re.sub(r"^\s*(?:\d+[.)]\s+|[-•*]\s+)", "", linea).strip() for linea in (procedimiento or "").splitlines())
    return [p for p in pasos if p]


def explicaciones_vigentes(db, catalogo) -> dict:
    """Para cada pregunta, el paso a paso que corresponde a su contenido actual: el del docente si existe;
    si no, el borrador de la IA. Devuelve {id_pregunta: dict(pasos, origen, version, validada)}."""
    salida: dict = {}
    if not catalogo:
        return salida
    hashes = {i: hash_contenido(p) for i, p in catalogo.items()}
    filas = db.scalars(select(ExplicacionPregunta).where(ExplicacionPregunta.id_pregunta.in_(list(catalogo)))
                       .order_by(ExplicacionPregunta.version.desc())).all()
    for e in filas:
        if e.contenido_hash != hashes.get(e.id_pregunta):
            continue                                   # la pregunta cambió después: ese paso a paso ya no sirve
        validada = e.validada_por is not None and e.validada_en is not None
        actual = salida.get(e.id_pregunta)
        if actual is None or (validada and not actual["validada"]):
            salida[e.id_pregunta] = dict(pasos=a_pasos(e.procedimiento), origen="docente" if validada else "ia",
                                         version=e.version, validada=validada, fuente=e.fuente,
                                         validada_en=e.validada_en.isoformat() if e.validada_en else None)
    return salida


def guardar_explicacion(db, id_pregunta: int, contenido_hash: str, pasos: list[str], *, fuente: str, validada_por: int | None) -> int:
    """Guarda una versión nueva (con candado para que dos guardados simultáneos no choquen). Devuelve la versión."""
    db.execute(text("SELECT pg_advisory_xact_lock(:id)"), {"id": 910000000 + id_pregunta})
    version = (db.scalar(select(func.max(ExplicacionPregunta.version)).where(ExplicacionPregunta.id_pregunta == id_pregunta)) or 0) + 1
    db.add(ExplicacionPregunta(id_pregunta=id_pregunta, version=version, contenido_hash=contenido_hash, procedimiento=chr(10).join(pasos),
                               fuente=fuente, validada_por=validada_por, validada_en=datetime.now(timezone.utc) if validada_por else None))
    db.flush()
    return version
