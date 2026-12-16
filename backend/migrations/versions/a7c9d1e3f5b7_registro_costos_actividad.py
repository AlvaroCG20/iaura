"""crear tabla ia.registro_costos_actividad para auditar tokens y costos de contextualizacion

Revision ID: a7c9d1e3f5b7
Revises: f6a8c0e2b4d6
Create Date: 2026-10-09 00:10:00

Crea la tabla ia.registro_costos_actividad que consolida:
- id_sesion, id_actividad, id_trabajo (opcional)
- modelo_usado
- total_llamadas_ia
- total_input_tokens, total_output_tokens, total_cached_tokens, total_tokens
- costo_estimado_usd, costo_estimado_ai_credits
- duracion_total_segundos
- metadata_consumo (JSON con desglose de cada llamada)
- fecha_registro
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "a7c9d1e3f5b7"
down_revision: Union[str, Sequence[str], None] = "f6a8c0e2b4d6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMA = "ia"


def upgrade() -> None:
    op.create_table(
        "registro_costos_actividad",
        sa.Column("id_registro_costo", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("id_sesion", sa.Integer(), nullable=False),
        sa.Column("id_actividad", sa.Integer(), nullable=False),
        sa.Column("id_trabajo", sa.BigInteger(), nullable=True),
        sa.Column("modelo_usado", sa.String(100), nullable=False),
        sa.Column("total_llamadas_ia", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_input_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_output_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_cached_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("costo_estimado_usd", sa.Numeric(10, 6), nullable=False, server_default="0.000000"),
        sa.Column("costo_estimado_ai_credits", sa.Numeric(10, 4), nullable=False, server_default="0.0000"),
        sa.Column("duracion_total_segundos", sa.Float(), nullable=True),
        sa.Column("metadata_consumo", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("fecha_registro", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["id_sesion"], ["evaluacion.sesiones.id_sesion"],
            name="fk_reg_costo_sesion", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["id_actividad"], ["evaluacion.actividades.id_actividad"],
            name="fk_reg_costo_actividad", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["id_trabajo"], [f"{SCHEMA}.trabajos_contextualizacion.id_trabajo"],
            name="fk_reg_costo_trabajo", ondelete="SET NULL"
        ),
        schema=SCHEMA,
    )
    op.create_index("idx_reg_costo_sesion_act", "registro_costos_actividad", ["id_sesion", "id_actividad"], schema=SCHEMA)


def downgrade() -> None:
    op.drop_table("registro_costos_actividad", schema=SCHEMA)
