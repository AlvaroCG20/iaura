"""historial de reportes del docente

Revision ID: b4d6f8a0c2e4
Revises: f3b5d7e9a1c3
Create Date: 2026-10-27 12:00:00

Esquema nuevo `reportes`. Solo guarda qué reporte se generó, quién y cuándo (sin el contenido).
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "b4d6f8a0c2e4"
down_revision: Union[str, Sequence[str], None] = "f3b5d7e9a1c3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS reportes")
    op.create_table(
        "historial",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("id_docente", sa.Integer(), sa.ForeignKey("auth.usuarios.id_usuario", ondelete="CASCADE"), nullable=False),
        sa.Column("tipo", sa.String(30), nullable=False),
        sa.Column("formato", sa.String(10), nullable=False),
        sa.Column("alcance", postgresql.JSONB(), nullable=False),
        sa.Column("titulo", sa.String(200), nullable=False),
        sa.Column("incluye_rut", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        schema="reportes",
    )
    op.create_index("idx_reportes_historial_docente", "historial", ["id_docente", "creado_en"], schema="reportes")


def downgrade() -> None:
    op.drop_index("idx_reportes_historial_docente", table_name="historial", schema="reportes")
    op.drop_table("historial", schema="reportes")
    op.execute("DROP SCHEMA IF EXISTS reportes")
