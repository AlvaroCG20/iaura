"""autor de la nota por alternativa

Revision ID: f8b0d2e4a6c8
Revises: e7a9c1d3f5b7
Create Date: 2026-10-31 23:50:00

Una actividad puede tener más de un docente: cada nota guarda quién la escribió para mostrarlo al estudiante.
Las notas que ya existían quedan sin autor (se muestran como «un docente»).
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "f8b0d2e4a6c8"
down_revision: Union[str, Sequence[str], None] = "e7a9c1d3f5b7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("pregunta_alternativa", sa.Column(
        "nota_error_autor", sa.Integer(), sa.ForeignKey("auth.usuarios.id_usuario", ondelete="SET NULL"), nullable=True), schema="evaluacion")


def downgrade() -> None:
    op.drop_column("pregunta_alternativa", "nota_error_autor", schema="evaluacion")
