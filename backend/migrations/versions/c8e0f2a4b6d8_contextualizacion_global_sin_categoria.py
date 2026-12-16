"""contextualizacion global sin categoria

Revision ID: c8e0f2a4b6d8
Revises: a7c9d1e3f5b7
Create Date: 2026-10-10 11:30:00
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c8e0f2a4b6d8"
down_revision: Union[str, Sequence[str], None] = "a7c9d1e3f5b7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column("contextualizaciones", "id_categoria", nullable=True, schema="ia")

    # Conserva un único diagnóstico abstracto por pregunta y elimina sus copias por categoría.
    op.execute(
        """
        WITH ranked AS (
            SELECT id_contextualizacion,
                   first_value(id_contextualizacion) OVER (
                       PARTITION BY id_actividad, id_pregunta
                       ORDER BY id_contextualizacion
                   ) AS id_conservado,
                   row_number() OVER (
                       PARTITION BY id_actividad, id_pregunta
                       ORDER BY id_contextualizacion
                   ) AS posicion
            FROM ia.contextualizaciones
            WHERE es_contextualizable = false
        )
        UPDATE ia.asignaciones_contextualizacion AS asignacion
        SET id_contextualizacion = ranked.id_conservado
        FROM ranked
        WHERE ranked.posicion > 1
          AND asignacion.id_contextualizacion = ranked.id_contextualizacion
        """
    )
    op.execute(
        """
        WITH ranked AS (
            SELECT id_contextualizacion,
                   row_number() OVER (
                       PARTITION BY id_actividad, id_pregunta
                       ORDER BY id_contextualizacion
                   ) AS posicion
            FROM ia.contextualizaciones
            WHERE es_contextualizable = false
        )
        DELETE FROM ia.contextualizaciones AS contextualizacion
        USING ranked
        WHERE ranked.posicion > 1
          AND contextualizacion.id_contextualizacion = ranked.id_contextualizacion
        """
    )
    op.execute(
        """
        UPDATE ia.contextualizaciones
        SET id_categoria = NULL,
            tipo_detalle = NULL,
            estado = 'fallida',
            motivo_rechazo = COALESCE(
                motivo_rechazo,
                'Pregunta abstracta o simbólica: la IA recomienda conservar el enunciado original.'
            )
        WHERE es_contextualizable = false
        """
    )

    op.create_check_constraint(
        "ck_ctx_global_sin_tipo_detalle",
        "contextualizaciones",
        "id_categoria IS NOT NULL OR tipo_detalle IS NULL",
        schema="ia",
    )
    op.create_index(
        "uq_ctx_global_por_pregunta",
        "contextualizaciones",
        ["id_actividad", "id_pregunta"],
        unique=True,
        schema="ia",
        postgresql_where=sa.text("id_categoria IS NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_ctx_global_por_pregunta", table_name="contextualizaciones", schema="ia")
    op.drop_constraint(
        "ck_ctx_global_sin_tipo_detalle",
        "contextualizaciones",
        schema="ia",
        type_="check",
    )
    op.execute("DELETE FROM ia.contextualizaciones WHERE id_categoria IS NULL")
    op.alter_column("contextualizaciones", "id_categoria", nullable=False, schema="ia")
