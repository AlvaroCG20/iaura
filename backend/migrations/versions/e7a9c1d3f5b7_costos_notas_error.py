"""costos de IA: tipo 'notas_error' (borrador de notas por alternativa)

Revision ID: e7a9c1d3f5b7
Revises: d6f8b0c2e4a6
Create Date: 2026-10-31 23:10:00
"""
from typing import Sequence, Union

from alembic import op

revision: str = "e7a9c1d3f5b7"
down_revision: Union[str, Sequence[str], None] = "d6f8b0c2e4a6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint("ck_costos_tipo", "registro_costos_actividad", schema="ia", type_="check")
    op.create_check_constraint("ck_costos_tipo", "registro_costos_actividad",
                               "tipo IN ('contextualizacion', 'recomendaciones', 'refuerzo', 'glosario', 'notas_error')", schema="ia")


def downgrade() -> None:
    op.execute("DELETE FROM ia.registro_costos_actividad WHERE tipo = 'notas_error'")
    op.drop_constraint("ck_costos_tipo", "registro_costos_actividad", schema="ia", type_="check")
    op.create_check_constraint("ck_costos_tipo", "registro_costos_actividad",
                               "tipo IN ('contextualizacion', 'recomendaciones', 'refuerzo', 'glosario')", schema="ia")
