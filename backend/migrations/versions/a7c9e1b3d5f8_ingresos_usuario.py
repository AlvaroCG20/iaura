"""registro de ingresos (usuario, fecha, canal, dispositivo grueso)

Revision ID: a7c9e1b3d5f8
Revises: f6b8d0a2c4e7
Create Date: 2026-11-08 12:00:00

`auth.ingresos`: una fila por ingreso correcto, web o juego. Sin IP ni User-Agent completo (datos de menores).
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "a7c9e1b3d5f8"
down_revision: Union[str, Sequence[str], None] = "f6b8d0a2c4e7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "ingresos",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column("id_usuario", sa.Integer, sa.ForeignKey("auth.usuarios.id_usuario", ondelete="CASCADE"), nullable=False),
        sa.Column("fecha", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("canal", sa.String(10), nullable=False),
        sa.Column("dispositivo", sa.String(40), nullable=False),
        schema="auth",
    )
    op.create_index("ix_ingresos_id_usuario", "ingresos", ["id_usuario"], schema="auth")


def downgrade() -> None:
    op.drop_index("ix_ingresos_id_usuario", table_name="ingresos", schema="auth")
    op.drop_table("ingresos", schema="auth")
