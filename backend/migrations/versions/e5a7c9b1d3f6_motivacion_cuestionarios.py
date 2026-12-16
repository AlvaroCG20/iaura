"""respuestas de los cuestionarios de motivación (MMQ y KIM)

Revision ID: e5a7c9b1d3f6
Revises: a4c6e8f0b2d4
Create Date: 2026-11-07 18:00:00

Tabla `motivacion.aplicaciones`: una fila por estudiante, instrumento y (en el KIM) sala. Los ítems van en JSONB.
Solo la lee el panel de administración. No guarda nombres.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "e5a7c9b1d3f6"
down_revision: Union[str, Sequence[str], None] = "a4c6e8f0b2d4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS motivacion")
    op.create_table(
        "aplicaciones",
        sa.Column("id_aplicacion", sa.Integer, primary_key=True),
        sa.Column("id_usuario", sa.Integer, sa.ForeignKey("auth.usuarios.id_usuario"), nullable=False),
        sa.Column("instrumento", sa.String(10), nullable=False),
        sa.Column("id_sesion", sa.Integer, sa.ForeignKey("evaluacion.sesiones.id_sesion"), nullable=True),
        sa.Column("items", postgresql.JSONB, nullable=False),
        sa.Column("importado_por", sa.Integer, sa.ForeignKey("auth.usuarios.id_usuario", ondelete="SET NULL"), nullable=True),
        sa.Column("importado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("instrumento in ('MMQ','KIM')", name="ck_motivacion_instrumento"),
        schema="motivacion",
    )
    op.create_index("ix_motivacion_aplicaciones_usuario", "aplicaciones", ["id_usuario"], schema="motivacion")
    op.execute("CREATE UNIQUE INDEX uq_motivacion_aplicacion ON motivacion.aplicaciones "
               "(id_usuario, instrumento, COALESCE(id_sesion, 0))")


def downgrade() -> None:
    op.drop_table("aplicaciones", schema="motivacion")
