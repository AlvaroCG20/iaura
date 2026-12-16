"""costos de IA reales: tipo de trabajo, proveedor, caché y créditos exactos

Revision ID: b8d0f2a4c6e8
Revises: a7c9e1b3d5f7
Create Date: 2026-10-19 10:00:00

Corrige el registro de consumo de IA (ia.registro_costos_actividad):
- Se agregan: tipo de trabajo, trabajo de recomendaciones, proveedor, escritura de caché, nano-AIU exactos
  y la marca `estimacion_inexacta`.
- Las filas existentes se calcularon con una fórmula que contaba la caché dos veces, repartía la entrada y la salida 70/30
  por regla y aplicaba una tarifa mezclada fija. No se pueden recalcular (no se guardó el desglose), así que se marcan
  como estimación inexacta sin alterar sus valores.
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "b8d0f2a4c6e8"
down_revision: Union[str, Sequence[str], None] = "a7c9e1b3d5f7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMA = "ia"
TABLA = "registro_costos_actividad"


def upgrade() -> None:
    op.add_column(TABLA, sa.Column("tipo", sa.String(30), nullable=False, server_default="contextualizacion"), schema=SCHEMA)
    op.add_column(TABLA, sa.Column("id_trabajo_recomendaciones", sa.BigInteger(), nullable=True), schema=SCHEMA)
    op.add_column(TABLA, sa.Column("proveedor", sa.String(40), nullable=True), schema=SCHEMA)
    op.add_column(TABLA, sa.Column("total_cache_write_tokens", sa.Integer(), nullable=False, server_default="0"), schema=SCHEMA)
    op.add_column(TABLA, sa.Column("nano_aiu", sa.BigInteger(), nullable=True), schema=SCHEMA)
    op.add_column(TABLA, sa.Column("estimacion_inexacta", sa.Boolean(), nullable=False, server_default=sa.false()), schema=SCHEMA)
    op.create_foreign_key("fk_costos_trabajo_reco", TABLA, "trabajos_recomendaciones", ["id_trabajo_recomendaciones"],
                          ["id_trabajo"], source_schema=SCHEMA, referent_schema=SCHEMA, ondelete="SET NULL")
    op.create_check_constraint("ck_costos_tipo", TABLA, "tipo IN ('contextualizacion', 'recomendaciones')", schema=SCHEMA)
    op.execute(f"UPDATE {SCHEMA}.{TABLA} SET estimacion_inexacta = true, proveedor = 'GitHub Copilot'")


def downgrade() -> None:
    op.drop_constraint("ck_costos_tipo", TABLA, schema=SCHEMA, type_="check")
    op.drop_constraint("fk_costos_trabajo_reco", TABLA, schema=SCHEMA, type_="foreignkey")
    for columna in ("estimacion_inexacta", "nano_aiu", "total_cache_write_tokens", "proveedor", "id_trabajo_recomendaciones", "tipo"):
        op.drop_column(TABLA, columna, schema=SCHEMA)
