"""las valoraciones de «¿Te ayudó?» se guardan por generación y con una copia del ítem

Revision ID: d6f8b0c2e4a6
Revises: c5e7a9b1d3f5
Create Date: 2026-10-31 22:30:00

Al regenerar las recomendaciones se reutiliza la misma fila y el contenido cambia: el ítem N pasa a ser otro. Por eso
cada valoración guarda de qué generación es (`generacion`) y una copia del ítem valorado (`item`). Así nunca se pierde
una respuesta, no se confunde con la de una recomendación nueva y se puede interpretar después.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "d6f8b0c2e4a6"
down_revision: Union[str, Sequence[str], None] = "c5e7a9b1d3f5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("valoraciones_recomendacion", sa.Column("generacion", sa.DateTime(timezone=True), nullable=True), schema="ia")
    op.add_column("valoraciones_recomendacion", sa.Column("item", postgresql.JSONB(), nullable=True), schema="ia")
    op.execute("""
        UPDATE ia.valoraciones_recomendacion v
           SET generacion = r.generado_en, item = r.contenido -> 'items' -> v.indice_item
          FROM ia.recomendaciones_ia r WHERE r.id = v.id_recomendacion
    """)
    op.alter_column("valoraciones_recomendacion", "generacion", nullable=False, schema="ia")
    op.drop_constraint("uq_valoracion_reco_item_usuario", "valoraciones_recomendacion", schema="ia", type_="unique")
    op.create_unique_constraint("uq_valoracion_reco_gen_item_usuario", "valoraciones_recomendacion",
                                ["id_recomendacion", "generacion", "indice_item", "id_usuario"], schema="ia")


def downgrade() -> None:
    op.drop_constraint("uq_valoracion_reco_gen_item_usuario", "valoraciones_recomendacion", schema="ia", type_="unique")
    op.create_unique_constraint("uq_valoracion_reco_item_usuario", "valoraciones_recomendacion",
                                ["id_recomendacion", "indice_item", "id_usuario"], schema="ia")
    op.drop_column("valoraciones_recomendacion", "item", schema="ia")
    op.drop_column("valoraciones_recomendacion", "generacion", schema="ia")
