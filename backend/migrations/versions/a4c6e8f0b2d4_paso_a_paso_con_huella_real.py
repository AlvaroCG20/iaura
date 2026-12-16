"""paso a paso escrito en el panel con la huella real de la pregunta

Revision ID: a4c6e8f0b2d4
Revises: c3d4e5f6a7b8
Create Date: 2026-11-06 12:00:00

El paso a paso que el docente escribía en el panel de administración (o traía un paquete de contenido) se guardaba
con la huella «admin» en vez de la huella real del enunciado y las alternativas, y la analítica lo daba por no vigente
(«Falta el paso a paso»). Aquí se corrigen los que ya existen. No cambia ningún texto.
"""
import hashlib
import json
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "a4c6e8f0b2d4"
down_revision: Union[str, Sequence[str], None] = "c3d4e5f6a7b8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _huella(enunciado: str, alternativas: list[dict]) -> str:
    base = {"enunciado": enunciado, "alternativas": alternativas}
    return hashlib.sha256(json.dumps(base, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def upgrade() -> None:
    conn = op.get_bind()
    filas = conn.execute(sa.text("select id, id_pregunta from analitica.explicaciones_pregunta where contenido_hash = 'admin'")).all()
    for id_exp, id_pregunta in filas:
        enunciado = conn.execute(sa.text("select enunciado from evaluacion.preguntas where id_pregunta = :p"), {"p": id_pregunta}).scalar()
        if enunciado is None:
            continue
        alts = conn.execute(sa.text(
            "select a.id_alternativa, a.texto, pa.es_correcta from evaluacion.pregunta_alternativa pa "
            "join evaluacion.alternativas a on a.id_alternativa = pa.id_alternativa where pa.id_pregunta = :p "
            "order by coalesce(pa.orden, 0), a.id_alternativa"), {"p": id_pregunta}).all()
        huella = _huella(enunciado, [dict(id_alternativa=i, texto=t, es_correcta=bool(c)) for i, t, c in alts])
        conn.execute(sa.text("update analitica.explicaciones_pregunta set contenido_hash = :h, fuente = 'Docente' where id = :i"),
                     {"h": huella, "i": id_exp})


def downgrade() -> None:
    pass  # no se puede (ni conviene) volver a la huella «admin»
