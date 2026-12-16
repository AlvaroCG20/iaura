"""esquema ia: soporte completo para contextualizacion adaptativa

Revision ID: e5f7b9d1f3a5
Revises: d4f6a8c0e2b4
Create Date: 2026-10-08 21:00:00

Mejoras al esquema ia:
- Amplía ia.detalles_interes con articulo, genero y descripcion.
- Amplía ia.contextualizaciones con id_actividad, tipo_detalle, estado, motivo_rechazo,
  es_contextualizable, modelo_usado, tokens_usados, meta_evaluacion y fecha_actualizacion.
- Crea ia.contextualizacion_alternativas (plantilla de alternativas por pregunta/categoria/tipo_detalle).
- Crea ia.asignaciones_contextualizacion (vinculación determinista por sesión, alumno y pregunta).
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "e5f7b9d1f3a5"
down_revision: Union[str, Sequence[str], None] = "d4f6a8c0e2b4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMA = "ia"


def upgrade() -> None:
    # 1. Ampliar ia.detalles_interes
    op.add_column("detalles_interes", sa.Column("articulo", sa.String(20), nullable=True), schema=SCHEMA)
    op.add_column("detalles_interes", sa.Column("genero", sa.String(10), nullable=True), schema=SCHEMA)
    op.add_column("detalles_interes", sa.Column("descripcion", sa.Text(), nullable=True), schema=SCHEMA)

    # 2. Ampliar ia.contextualizaciones
    op.add_column("contextualizaciones", sa.Column("id_actividad", sa.Integer(), nullable=True), schema=SCHEMA)
    op.add_column("contextualizaciones", sa.Column("tipo_detalle", sa.String(50), nullable=True), schema=SCHEMA)
    op.add_column("contextualizaciones", sa.Column("estado", sa.String(30), server_default="generada", nullable=False), schema=SCHEMA)
    op.add_column("contextualizaciones", sa.Column("motivo_rechazo", sa.Text(), nullable=True), schema=SCHEMA)
    op.add_column("contextualizaciones", sa.Column("es_contextualizable", sa.Boolean(), server_default="true", nullable=False), schema=SCHEMA)
    op.add_column("contextualizaciones", sa.Column("modelo_usado", sa.String(100), nullable=True), schema=SCHEMA)
    op.add_column("contextualizaciones", sa.Column("tokens_usados", sa.Integer(), nullable=True), schema=SCHEMA)
    op.add_column("contextualizaciones", sa.Column("meta_evaluacion", postgresql.JSONB(astext_type=sa.Text()), nullable=True), schema=SCHEMA)
    op.add_column("contextualizaciones", sa.Column("fecha_actualizacion", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True), schema=SCHEMA)

    op.create_foreign_key(
        "fk_contextualizaciones_actividad",
        "contextualizaciones", "actividades",
        ["id_actividad"], ["id_actividad"],
        source_schema=SCHEMA, referent_schema="evaluacion",
        ondelete="CASCADE",
    )

    # Constraint única para evitar duplicados del triplete (actividad, pregunta, categoria, tipo_detalle)
    op.create_index(
        "idx_ctx_act_preg_cat_tipo",
        "contextualizaciones",
        ["id_actividad", "id_pregunta", "id_categoria", "tipo_detalle"],
        unique=True,
        schema=SCHEMA,
    )

    # 3. Crear ia.contextualizacion_alternativas
    op.create_table(
        "contextualizacion_alternativas",
        sa.Column("id_ctx_alt", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("id_contextualizacion", sa.Integer(), nullable=False),
        sa.Column("id_alternativa", sa.Integer(), nullable=False),
        sa.Column("texto_ctx", sa.Text(), nullable=False),
        sa.Column("orden", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["id_contextualizacion"], [f"{SCHEMA}.contextualizaciones.id_contextualizacion"],
            name="fk_ctx_alt_contextualizacion", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["id_alternativa"], ["evaluacion.alternativas.id_alternativa"],
            name="fk_ctx_alt_alternativa", ondelete="CASCADE"
        ),
        schema=SCHEMA,
    )
    op.create_index(
        "idx_ctx_alt_ctx_alt",
        "contextualizacion_alternativas",
        ["id_contextualizacion", "id_alternativa"],
        unique=True,
        schema=SCHEMA,
    )

    # 4. Crear ia.asignaciones_contextualizacion
    op.create_table(
        "asignaciones_contextualizacion",
        sa.Column("id_asignacion", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("id_sesion", sa.Integer(), nullable=False),
        sa.Column("id_usuario", sa.Integer(), nullable=False),
        sa.Column("id_pregunta", sa.Integer(), nullable=False),
        sa.Column("id_contextualizacion", sa.Integer(), nullable=True),
        sa.Column("id_categoria", sa.Integer(), nullable=True),
        sa.Column("id_detalle", sa.Integer(), nullable=True),
        sa.Column("fue_contextualizada", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("enunciado_renderizado", sa.Text(), nullable=False),
        sa.Column("alternativas_renderizadas", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("fecha_creacion", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["id_sesion"], ["evaluacion.sesiones.id_sesion"],
            name="fk_asig_ctx_sesion", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["id_usuario"], ["auth.usuarios.id_usuario"],
            name="fk_asig_ctx_usuario", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["id_pregunta"], ["evaluacion.preguntas.id_pregunta"],
            name="fk_asig_ctx_pregunta", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["id_contextualizacion"], [f"{SCHEMA}.contextualizaciones.id_contextualizacion"],
            name="fk_asig_ctx_contextualizacion", ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["id_categoria"], [f"{SCHEMA}.categorias_interes.id_categoria"],
            name="fk_asig_ctx_categoria", ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["id_detalle"], [f"{SCHEMA}.detalles_interes.id_detalle"],
            name="fk_asig_ctx_detalle", ondelete="SET NULL"
        ),
        sa.UniqueConstraint("id_sesion", "id_usuario", "id_pregunta", name="uq_asig_sesion_usr_preg"),
        schema=SCHEMA,
    )
    op.create_index("idx_asig_ctx_sesion_usr", "asignaciones_contextualizacion", ["id_sesion", "id_usuario"], schema=SCHEMA)


def downgrade() -> None:
    op.drop_table("asignaciones_contextualizacion", schema=SCHEMA)
    op.drop_table("contextualizacion_alternativas", schema=SCHEMA)
    op.drop_index("idx_ctx_act_preg_cat_tipo", table_name="contextualizaciones", schema=SCHEMA)
    op.drop_constraint("fk_contextualizaciones_actividad", "contextualizaciones", schema=SCHEMA, type_="foreignkey")
    op.drop_column("contextualizaciones", "fecha_actualizacion", schema=SCHEMA)
    op.drop_column("contextualizaciones", "meta_evaluacion", schema=SCHEMA)
    op.drop_column("contextualizaciones", "tokens_usados", schema=SCHEMA)
    op.drop_column("contextualizaciones", "modelo_usado", schema=SCHEMA)
    op.drop_column("contextualizaciones", "es_contextualizable", schema=SCHEMA)
    op.drop_column("contextualizaciones", "motivo_rechazo", schema=SCHEMA)
    op.drop_column("contextualizaciones", "estado", schema=SCHEMA)
    op.drop_column("contextualizaciones", "tipo_detalle", schema=SCHEMA)
    op.drop_column("contextualizaciones", "id_actividad", schema=SCHEMA)
    op.drop_column("detalles_interes", "descripcion", schema=SCHEMA)
    op.drop_column("detalles_interes", "genero", schema=SCHEMA)
    op.drop_column("detalles_interes", "articulo", schema=SCHEMA)
