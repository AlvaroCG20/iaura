"""nota por distractor y valoración de recomendaciones

Revision ID: c5e7a9b1d3f5
Revises: b4d6f8a0c2e4
Create Date: 2026-10-31 18:00:00

- `evaluacion.pregunta_alternativa.nota_error`: nota del docente sobre qué suele confundir quien elige esa alternativa.
- `ia.valoraciones_recomendacion`: «¿Te ayudó?» del estudiante (sí/no, sin texto libre), una por persona y recomendación.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "c5e7a9b1d3f5"
down_revision: Union[str, Sequence[str], None] = "b4d6f8a0c2e4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("pregunta_alternativa", sa.Column("nota_error", sa.Text(), nullable=True), schema="evaluacion")
    op.create_table(
        "valoraciones_recomendacion",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("id_recomendacion", sa.BigInteger(), sa.ForeignKey("ia.recomendaciones_ia.id", ondelete="CASCADE"), nullable=False),
        sa.Column("indice_item", sa.Integer(), nullable=False),
        sa.Column("id_usuario", sa.Integer(), sa.ForeignKey("auth.usuarios.id_usuario", ondelete="CASCADE"), nullable=False),
        sa.Column("util", sa.Boolean(), nullable=False),
        sa.Column("creada_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("id_recomendacion", "indice_item", "id_usuario", name="uq_valoracion_reco_item_usuario"),
        schema="ia",
    )


def downgrade() -> None:
    op.drop_table("valoraciones_recomendacion", schema="ia")
    op.drop_column("pregunta_alternativa", "nota_error", schema="evaluacion")
