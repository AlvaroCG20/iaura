"""normalizar evaluacion.objetivos_aprendizaje con FK id_eje

Revision ID: c3e5a7b9d1f3
Revises: b2d4f6a8c0e2
Create Date: 2026-10-07 15:30:00

1. Agrega la columna id_eje en evaluacion.objetivos_aprendizaje.
2. Puebla id_eje cruzando (eje = ejes_tematicos.nombre AND nivel = ejes_tematicos.nivel).
3. Establece la FK id_eje -> evaluacion.ejes_tematicos(id_eje).
4. Hace id_eje NOT NULL.
5. Elimina la columna de texto redundante 'eje'.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "c3e5a7b9d1f3"
down_revision: Union[str, Sequence[str], None] = "b2d4f6a8c0e2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMA = "evaluacion"
TABLE = "objetivos_aprendizaje"


def upgrade() -> None:
    # 1. Agregar columna id_eje nullable
    op.add_column(TABLE, sa.Column("id_eje", sa.Integer(), nullable=True), schema=SCHEMA)

    # 2. Poblar id_eje a partir de la relacion existente con ejes_tematicos
    op.execute("""
        UPDATE evaluacion.objetivos_aprendizaje oa
        SET id_eje = e.id_eje
        FROM evaluacion.ejes_tematicos e
        WHERE e.nombre = oa.eje AND e.nivel = oa.nivel
    """)

    # 3. Marcar id_eje como NOT NULL
    op.alter_column(TABLE, "id_eje", nullable=False, schema=SCHEMA)

    # 4. Crear foreign key hacia evaluacion.ejes_tematicos(id_eje)
    op.create_foreign_key(
        "fk_objetivos_aprendizaje_id_eje",
        TABLE,
        "ejes_tematicos",
        ["id_eje"],
        ["id_eje"],
        source_schema=SCHEMA,
        referent_schema=SCHEMA,
        ondelete="RESTRICT",
    )

    # 5. Eliminar la columna de texto libre 'eje'
    op.drop_column(TABLE, "eje", schema=SCHEMA)


def downgrade() -> None:
    # 1. Recrear columna eje como texto
    op.add_column(TABLE, sa.Column("eje", sa.String(100), nullable=True), schema=SCHEMA)

    # 2. Repoblar eje con el nombre del eje
    op.execute("""
        UPDATE evaluacion.objetivos_aprendizaje oa
        SET eje = e.nombre
        FROM evaluacion.ejes_tematicos e
        WHERE e.id_eje = oa.id_eje
    """)

    # 3. Eliminar foreign key y columna id_eje
    op.drop_constraint("fk_objetivos_aprendizaje_id_eje", TABLE, schema=SCHEMA, type_="foreignkey")
    op.drop_column(TABLE, "id_eje", schema=SCHEMA)
