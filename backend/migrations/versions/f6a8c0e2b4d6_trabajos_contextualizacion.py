"""crear tabla ia.trabajos_contextualizacion para progreso en segundo plano

Revision ID: f6a8c0e2b4d6
Revises: e5f7b9d1f3a5
Create Date: 2026-10-08 23:00:00

Crea la tabla ia.trabajos_contextualizacion para el seguimiento granular de la generación asíncrona:
- total_preguntas, preguntas_procesadas
- total_plantillas_esperadas, plantillas_listas, plantillas_fallidas
- estado ('en_progreso', 'completado', 'error', 'cancelado')
- etapa ('analizando_intereses', 'generando_plantillas', 'asignando_alumnos', 'finalizado')
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "f6a8c0e2b4d6"
down_revision: Union[str, Sequence[str], None] = "e5f7b9d1f3a5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMA = "ia"


def upgrade() -> None:
    op.create_table(
        "trabajos_contextualizacion",
        sa.Column("id_trabajo", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("id_sesion", sa.Integer(), nullable=False),
        sa.Column("id_actividad", sa.Integer(), nullable=False),
        sa.Column("estado", sa.String(30), nullable=False, server_default="en_progreso"),
        sa.Column("etapa", sa.String(50), nullable=False, server_default="analizando_intereses"),
        sa.Column("mensaje", sa.String(255), nullable=True),
        sa.Column("total_preguntas", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("preguntas_procesadas", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("pregunta_actual_num", sa.Integer(), nullable=True),
        sa.Column("total_plantillas_esperadas", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("plantillas_listas", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("plantillas_fallidas", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("asignaciones_creadas", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("tiempo_inicio", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("tiempo_fin", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_detalle", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(
            ["id_sesion"], ["evaluacion.sesiones.id_sesion"],
            name="fk_trabajo_ctx_sesion", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["id_actividad"], ["evaluacion.actividades.id_actividad"],
            name="fk_trabajo_ctx_actividad", ondelete="CASCADE"
        ),
        schema=SCHEMA,
    )
    op.create_index("idx_trabajos_ctx_sesion", "trabajos_contextualizacion", ["id_sesion"], schema=SCHEMA)


def downgrade() -> None:
    op.drop_table("trabajos_contextualizacion", schema=SCHEMA)
