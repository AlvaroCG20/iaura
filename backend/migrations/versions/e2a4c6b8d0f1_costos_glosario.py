"""el glosario de nombres sencillos también registra su costo de IA

Revision ID: e2a4c6b8d0f1
Revises: d1f3b5c7e9a2
Create Date: 2026-10-19 20:00:00

Los nombres sencillos de los objetivos se generan solos al cerrarse una actividad o al abrir el formulario de refuerzo.
Esa llamada de IA queda registrada con el tipo 'glosario'.
"""
from typing import Sequence, Union
from alembic import op

revision: str = "e2a4c6b8d0f1"
down_revision: Union[str, Sequence[str], None] = "d1f3b5c7e9a2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint("ck_costos_tipo", "registro_costos_actividad", schema="ia", type_="check")
    op.create_check_constraint("ck_costos_tipo", "registro_costos_actividad",
                               "tipo IN ('contextualizacion', 'recomendaciones', 'refuerzo', 'glosario')", schema="ia")


def downgrade() -> None:
    op.execute("DELETE FROM ia.registro_costos_actividad WHERE tipo = 'glosario'")
    op.drop_constraint("ck_costos_tipo", "registro_costos_actividad", schema="ia", type_="check")
    op.create_check_constraint("ck_costos_tipo", "registro_costos_actividad",
                               "tipo IN ('contextualizacion', 'recomendaciones', 'refuerzo')", schema="ia")
