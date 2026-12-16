"""limpiar columnas redundantes en intentos_pregunta

Revision ID: b2d4f6a8c0e2
Revises: a1c3e5f7b9d2
Create Date: 2026-10-07 14:00:00

Elimina las columnas legacy no utilizadas de evaluacion.intentos_pregunta:
- id_alternativa_sel (duplicada de id_alternativa_seleccionada)
- respuesta_texto (no se usa)
- numero_intento (reemplazada por intento_nro_por_pregunta)
- tiempo_respuesta_ms (reemplazada por ocurrio_al_segundo)
- timestamp_respuesta (duplicada de fecha_registro)
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "b2d4f6a8c0e2"
down_revision: Union[str, Sequence[str], None] = "a1c3e5f7b9d2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMA = "evaluacion"
TABLE = "intentos_pregunta"


def upgrade() -> None:
    op.drop_constraint("intentos_pregunta_id_alternativa_sel_fkey", TABLE, schema=SCHEMA, type_="foreignkey")
    op.drop_column(TABLE, "id_alternativa_sel", schema=SCHEMA)
    op.drop_column(TABLE, "respuesta_texto", schema=SCHEMA)
    op.drop_column(TABLE, "numero_intento", schema=SCHEMA)
    op.drop_column(TABLE, "tiempo_respuesta_ms", schema=SCHEMA)
    op.drop_column(TABLE, "timestamp_respuesta", schema=SCHEMA)


def downgrade() -> None:
    op.add_column(TABLE, sa.Column("timestamp_respuesta", sa.TIMESTAMP(), server_default=sa.text("CURRENT_TIMESTAMP")), schema=SCHEMA)
    op.add_column(TABLE, sa.Column("tiempo_respuesta_ms", sa.Integer(), nullable=True), schema=SCHEMA)
    op.add_column(TABLE, sa.Column("numero_intento", sa.Integer(), server_default=sa.text("1")), schema=SCHEMA)
    op.add_column(TABLE, sa.Column("respuesta_texto", sa.Text(), nullable=True), schema=SCHEMA)
    op.add_column(TABLE, sa.Column("id_alternativa_sel", sa.Integer(), nullable=True), schema=SCHEMA)
    op.create_foreign_key(
        "intentos_pregunta_id_alternativa_sel_fkey",
        TABLE,
        "alternativas",
        ["id_alternativa_sel"],
        ["id_alternativa"],
        source_schema=SCHEMA,
        referent_schema=SCHEMA,
    )
