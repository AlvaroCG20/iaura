"""actividades de refuerzo generadas con IA por el propio estudiante

Revision ID: d1f3b5c7e9a2
Revises: c9e1a3b5d7f9
Create Date: 2026-10-19 16:00:00

Schema nuevo `refuerzo`, aislado de `evaluacion` y `analitica`: sus datos no afectan logro, prioridad ni analítica,
porque no cuelgan de `participaciones` ni de `sesiones` (solo las referencian como origen, con SET NULL).
- refuerzo.actividades: una actividad de refuerzo de un estudiante, con su configuración, estado y resultado.
- refuerzo.ejercicios: los ejercicios generados, con sus alternativas, la resolución paso a paso y la respuesta marcada.
También amplía el registro de costos de IA con el tipo 'refuerzo'.
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "d1f3b5c7e9a2"
down_revision: Union[str, Sequence[str], None] = "c9e1a3b5d7f9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMA = "refuerzo"
ESTADOS = "('generando', 'lista', 'en_curso', 'finalizada', 'error')"


def upgrade() -> None:
    op.execute(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}")

    op.create_table(
        "actividades",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("id_usuario", sa.Integer(), nullable=False),
        sa.Column("id_participacion_origen", sa.Integer(), nullable=True),
        sa.Column("id_sesion_origen", sa.Integer(), nullable=True),
        sa.Column("id_actividad_origen", sa.Integer(), nullable=True),
        sa.Column("nombre", sa.String(200), nullable=False),
        sa.Column("config", postgresql.JSONB(), nullable=False),
        sa.Column("nivel_estudiante", sa.String(50), nullable=True),
        sa.Column("estado", sa.String(20), nullable=False, server_default="generando"),
        sa.Column("tiempo_limite_seg", sa.Integer(), nullable=True),
        sa.Column("creada_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("iniciada_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expira_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finalizada_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("puntaje", sa.Integer(), nullable=True),
        sa.Column("total", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("tiempo_usado_seg", sa.Float(), nullable=True),
        sa.Column("modelo", sa.String(100), nullable=True),
        sa.Column("tokens_usados", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["id_usuario"], ["auth.usuarios.id_usuario"], name="fk_refuerzo_usuario", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["id_participacion_origen"], ["evaluacion.participaciones.id_participacion"],
                                name="fk_refuerzo_participacion", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["id_sesion_origen"], ["evaluacion.sesiones.id_sesion"], name="fk_refuerzo_sesion", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["id_actividad_origen"], ["evaluacion.actividades.id_actividad"],
                                name="fk_refuerzo_actividad", ondelete="SET NULL"),
        sa.CheckConstraint(f"estado IN {ESTADOS}", name="ck_refuerzo_estado"),
        schema=SCHEMA,
    )
    op.create_index("idx_refuerzo_usuario", "actividades", ["id_usuario"], schema=SCHEMA)
    op.create_index("idx_refuerzo_sesion_origen", "actividades", ["id_sesion_origen"], schema=SCHEMA)

    op.create_table(
        "ejercicios",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("id_actividad", sa.BigInteger(), nullable=False),
        sa.Column("numero", sa.Integer(), nullable=False),
        sa.Column("id_pregunta_origen", sa.Integer(), nullable=True),
        sa.Column("id_oa", sa.Integer(), nullable=True),
        sa.Column("tema", sa.String(120), nullable=True),
        sa.Column("enunciado", sa.Text(), nullable=False),
        sa.Column("alternativas", postgresql.JSONB(), nullable=False),
        sa.Column("pasos", postgresql.JSONB(), nullable=False),
        sa.Column("verificado_numericamente", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("respuesta_marcada", sa.Integer(), nullable=True),
        sa.Column("respondida_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("es_correcta", sa.Boolean(), nullable=True),
        sa.ForeignKeyConstraint(["id_actividad"], ["refuerzo.actividades.id"], name="fk_ejercicio_actividad", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["id_pregunta_origen"], ["evaluacion.preguntas.id_pregunta"],
                                name="fk_ejercicio_pregunta", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["id_oa"], ["evaluacion.objetivos_aprendizaje.id_oa"], name="fk_ejercicio_oa", ondelete="SET NULL"),
        sa.UniqueConstraint("id_actividad", "numero", name="uq_ejercicio_numero"),
        schema=SCHEMA,
    )

    # Registro de costos de IA: nuevo tipo y vínculo con la actividad de refuerzo.
    op.add_column("registro_costos_actividad", sa.Column("id_actividad_refuerzo", sa.BigInteger(), nullable=True), schema="ia")
    op.create_foreign_key("fk_costos_refuerzo", "registro_costos_actividad", "actividades", ["id_actividad_refuerzo"], ["id"],
                          source_schema="ia", referent_schema=SCHEMA, ondelete="SET NULL")
    op.drop_constraint("ck_costos_tipo", "registro_costos_actividad", schema="ia", type_="check")
    op.create_check_constraint("ck_costos_tipo", "registro_costos_actividad",
                               "tipo IN ('contextualizacion', 'recomendaciones', 'refuerzo')", schema="ia")


def downgrade() -> None:
    op.execute("DELETE FROM ia.registro_costos_actividad WHERE tipo = 'refuerzo'")
    op.drop_constraint("ck_costos_tipo", "registro_costos_actividad", schema="ia", type_="check")
    op.create_check_constraint("ck_costos_tipo", "registro_costos_actividad",
                               "tipo IN ('contextualizacion', 'recomendaciones')", schema="ia")
    op.drop_constraint("fk_costos_refuerzo", "registro_costos_actividad", schema="ia", type_="foreignkey")
    op.drop_column("registro_costos_actividad", "id_actividad_refuerzo", schema="ia")
    op.drop_table("ejercicios", schema=SCHEMA)
    op.drop_index("idx_refuerzo_sesion_origen", table_name="actividades", schema=SCHEMA)
    op.drop_index("idx_refuerzo_usuario", table_name="actividades", schema=SCHEMA)
    op.drop_table("actividades", schema=SCHEMA)
    op.execute(f"DROP SCHEMA IF EXISTS {SCHEMA}")
