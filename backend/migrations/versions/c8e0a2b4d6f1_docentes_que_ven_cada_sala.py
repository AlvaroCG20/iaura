"""docentes que pueden ver cada sala

Revision ID: c8e0a2b4d6f1
Revises: b3d5f7a9c1e2
Create Date: 2026-11-19 10:00:00

Hasta ahora toda sala la veían todos los docentes asignados a su curso. La nueva tabla guarda, cuando el administrador lo
pide, la lista de docentes que sí la ven. Sin filas para una sala, nada cambia (la ven todos los docentes del curso).
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "c8e0a2b4d6f1"
down_revision: Union[str, Sequence[str], None] = "b3d5f7a9c1e2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "sesiones_docentes",
        sa.Column("id_sesion", sa.Integer(), sa.ForeignKey("evaluacion.sesiones.id_sesion", ondelete="CASCADE"), primary_key=True),
        sa.Column("id_usuario", sa.Integer(), sa.ForeignKey("auth.usuarios.id_usuario", ondelete="CASCADE"), primary_key=True),
        schema="evaluacion",
    )


def downgrade() -> None:
    op.drop_table("sesiones_docentes", schema="evaluacion")
