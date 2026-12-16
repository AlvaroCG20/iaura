"""las plantillas de contextualización pertenecen a una sala (id_sesion), no a toda la actividad

Revision ID: b3d5f7a9c1e2
Revises: a7c9e1b3d5f8
Create Date: 2026-11-14 18:00:00

Antes las plantillas se compartían entre todas las salas con la misma actividad: borrar o regenerar las de una sala
afectaba a las demás. Ahora cada plantilla lleva `id_sesion`. Las ya existentes pasan a la sala que las usa (la que tiene
asignaciones con ellas); si varias salas las usaban, cada una recibe su copia.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "b3d5f7a9c1e2"
down_revision: Union[str, Sequence[str], None] = "a7c9e1b3d5f8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("contextualizaciones", sa.Column("id_sesion", sa.Integer(), nullable=True), schema="ia")
    op.create_foreign_key("fk_contextualizaciones_sesion", "contextualizaciones", "sesiones",
                          ["id_sesion"], ["id_sesion"], source_schema="ia", referent_schema="evaluacion", ondelete="CASCADE")
    op.drop_index("idx_ctx_act_preg_cat_tipo", table_name="contextualizaciones", schema="ia")
    op.drop_index("uq_ctx_global_por_pregunta", table_name="contextualizaciones", schema="ia")

    bind = op.get_bind()
    # Sala (o salas) que usan cada plantilla, según sus asignaciones.
    usos = bind.execute(sa.text("""
        SELECT id_contextualizacion, array_agg(DISTINCT id_sesion ORDER BY id_sesion)
        FROM ia.asignaciones_contextualizacion WHERE id_contextualizacion IS NOT NULL GROUP BY 1""")).all()
    usadas = {i: list(s) for i, s in usos}
    # Plantillas sin asignaciones: van a la primera sala de su actividad que tenga trabajos de IA, o a la primera sala.
    for idc, ida in bind.execute(sa.text("SELECT id_contextualizacion, id_actividad FROM ia.contextualizaciones")).all():
        if idc in usadas:
            continue
        ses = bind.execute(sa.text("""
            SELECT s.id_sesion FROM evaluacion.sesiones s WHERE s.id_actividad = :a
            ORDER BY (EXISTS (SELECT 1 FROM ia.trabajos_contextualizacion t WHERE t.id_sesion = s.id_sesion)) DESC, s.id_sesion
            LIMIT 1"""), {"a": ida}).scalar()
        if ses:
            usadas[idc] = [ses]
    for idc, sesiones in usadas.items():
        bind.execute(sa.text("UPDATE ia.contextualizaciones SET id_sesion = :s WHERE id_contextualizacion = :c"),
                     {"s": sesiones[0], "c": idc})
        for extra in sesiones[1:]:
            nuevo = bind.execute(sa.text("""
                INSERT INTO ia.contextualizaciones (id_actividad, id_pregunta, id_categoria, tipo_detalle, pregunta_ctx, estado,
                    motivo_rechazo, es_contextualizable, modelo_usado, tokens_usados, meta_evaluacion, id_prompt_usado, id_sesion)
                SELECT id_actividad, id_pregunta, id_categoria, tipo_detalle, pregunta_ctx, estado, motivo_rechazo,
                    es_contextualizable, modelo_usado, tokens_usados, meta_evaluacion, id_prompt_usado, :s
                FROM ia.contextualizaciones WHERE id_contextualizacion = :c RETURNING id_contextualizacion"""),
                {"s": extra, "c": idc}).scalar()
            bind.execute(sa.text("""
                INSERT INTO ia.contextualizacion_alternativas (id_contextualizacion, id_alternativa, texto_ctx, orden)
                SELECT :n, id_alternativa, texto_ctx, orden FROM ia.contextualizacion_alternativas WHERE id_contextualizacion = :c"""),
                {"n": nuevo, "c": idc})
            bind.execute(sa.text("""UPDATE ia.asignaciones_contextualizacion SET id_contextualizacion = :n
                                    WHERE id_contextualizacion = :c AND id_sesion = :s"""), {"n": nuevo, "c": idc, "s": extra})

    op.create_index("idx_ctx_sesion_preg_cat_tipo", "contextualizaciones",
                    ["id_sesion", "id_actividad", "id_pregunta", "id_categoria", "tipo_detalle"], unique=True, schema="ia")
    op.create_index("uq_ctx_global_por_pregunta", "contextualizaciones", ["id_sesion", "id_actividad", "id_pregunta"],
                    unique=True, schema="ia", postgresql_where=sa.text("id_categoria IS NULL"))


def downgrade() -> None:
    op.drop_index("uq_ctx_global_por_pregunta", table_name="contextualizaciones", schema="ia")
    op.drop_index("idx_ctx_sesion_preg_cat_tipo", table_name="contextualizaciones", schema="ia")
    op.execute("""DELETE FROM ia.contextualizaciones a USING ia.contextualizaciones b
                  WHERE a.id_actividad = b.id_actividad AND a.id_pregunta = b.id_pregunta
                    AND a.id_categoria IS NOT DISTINCT FROM b.id_categoria AND a.tipo_detalle IS NOT DISTINCT FROM b.tipo_detalle
                    AND a.id_contextualizacion > b.id_contextualizacion""")
    op.create_index("idx_ctx_act_preg_cat_tipo", "contextualizaciones",
                    ["id_actividad", "id_pregunta", "id_categoria", "tipo_detalle"], unique=True, schema="ia")
    op.create_index("uq_ctx_global_por_pregunta", "contextualizaciones", ["id_actividad", "id_pregunta"],
                    unique=True, schema="ia", postgresql_where=sa.text("id_categoria IS NULL"))
    op.drop_constraint("fk_contextualizaciones_sesion", "contextualizaciones", schema="ia", type_="foreignkey")
    op.drop_column("contextualizaciones", "id_sesion", schema="ia")
