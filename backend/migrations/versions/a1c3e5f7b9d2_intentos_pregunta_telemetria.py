"""intentos_pregunta: columnas de telemetria usadas por el endpoint finalizar

Revision ID: a1c3e5f7b9d2
Revises: 908fb22a8b6e
Create Date: 2026-10-07 12:00:00

El modelo IntentosPregunta usa ocurrio_al_segundo, intento_nro_global,
intento_nro_por_pregunta y fecha_registro, pero la tabla real no las
tenia, por lo que POST /participaciones/{id}/finalizar fallaba con
UndefinedColumn.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "a1c3e5f7b9d2"
down_revision: Union[str, Sequence[str], None] = "908fb22a8b6e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMA = "evaluacion"
TABLE = "intentos_pregunta"


def upgrade() -> None:
    op.add_column(TABLE, sa.Column("ocurrio_al_segundo", sa.Float(), nullable=True), schema=SCHEMA)
    op.add_column(TABLE, sa.Column("intento_nro_global", sa.Integer(), nullable=True), schema=SCHEMA)
    op.add_column(TABLE, sa.Column("intento_nro_por_pregunta", sa.Integer(), nullable=True), schema=SCHEMA)
    op.add_column(
        TABLE,
        sa.Column("fecha_registro", sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()"), nullable=True),
        schema=SCHEMA,
    )


def downgrade() -> None:
    for col in ("fecha_registro", "intento_nro_por_pregunta", "intento_nro_global", "ocurrio_al_segundo"):
        op.drop_column(TABLE, col, schema=SCHEMA)
