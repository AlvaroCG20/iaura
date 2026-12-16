"""quién invoca cada trabajo y cada costo de IA

Revision ID: f3b5d7e9a1c3
Revises: e2a4c6b8d0f1
Create Date: 2026-10-19 22:00:00

Hasta ahora solo el refuerzo quedaba ligado a una persona (y de forma indirecta). Se agrega `id_usuario` a los costos
y a los trabajos de contextualización y de recomendaciones, y `origen` a los costos (para los nombres sencillos, que los
dispara el cierre de una actividad o el formulario de refuerzo y no una sola persona).

Los registros anteriores se completan así: los refuerzos, con el estudiante dueño de la actividad; la contextualización
y las recomendaciones, con el usuario 2, porque hasta ahora era el único autorizado a invocarlos.
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "f3b5d7e9a1c3"
down_revision: Union[str, Sequence[str], None] = "e2a4c6b8d0f1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABLAS = (
    ("registro_costos_actividad", "fk_costos_usuario", "idx_costos_usuario"),
    ("trabajos_recomendaciones", "fk_trabajo_reco_usuario", "idx_trabajo_reco_usuario"),
    ("trabajos_contextualizacion", "fk_trabajo_ctx_usuario", "idx_trabajo_ctx_usuario"),
)
SOLO_EL_2 = "id_usuario IS NULL AND EXISTS (SELECT 1 FROM auth.usuarios u WHERE u.id_usuario = 2)"


def upgrade() -> None:
    for tabla, fk, indice in TABLAS:
        op.add_column(tabla, sa.Column("id_usuario", sa.Integer(), nullable=True), schema="ia")
        op.create_foreign_key(fk, tabla, "usuarios", ["id_usuario"], ["id_usuario"], source_schema="ia",
                              referent_schema="auth", ondelete="SET NULL")
        op.create_index(indice, tabla, ["id_usuario"], schema="ia")
    op.add_column("registro_costos_actividad", sa.Column("origen", sa.String(40), nullable=True), schema="ia")

    op.execute("""UPDATE ia.registro_costos_actividad c SET id_usuario = a.id_usuario
                  FROM refuerzo.actividades a WHERE c.tipo = 'refuerzo' AND c.id_actividad_refuerzo = a.id""")
    op.execute(f"UPDATE ia.registro_costos_actividad SET id_usuario = 2 WHERE tipo IN ('contextualizacion', 'recomendaciones') AND {SOLO_EL_2}")
    op.execute(f"UPDATE ia.trabajos_recomendaciones SET id_usuario = 2 WHERE {SOLO_EL_2}")
    op.execute(f"UPDATE ia.trabajos_contextualizacion SET id_usuario = 2 WHERE {SOLO_EL_2}")


def downgrade() -> None:
    op.drop_column("registro_costos_actividad", "origen", schema="ia")
    for tabla, fk, indice in reversed(TABLAS):
        op.drop_index(indice, table_name=tabla, schema="ia")
        op.drop_constraint(fk, tabla, schema="ia", type_="foreignkey")
        op.drop_column(tabla, "id_usuario", schema="ia")
