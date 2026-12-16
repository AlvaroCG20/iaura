"""recomendaciones con IA por sesión y su trabajo en segundo plano

Revision ID: a7c9e1b3d5f7
Revises: f2b4d6e8a0c2
Create Date: 2026-10-18 12:00:00

- ia.trabajos_recomendaciones: progreso de la generación (estado, total, procesados, fallidos).
- ia.recomendaciones_ia: una fila por (sesión, estudiante); id_usuario NULL = recomendaciones del curso.
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "a7c9e1b3d5f7"
down_revision: Union[str, Sequence[str], None] = "f2b4d6e8a0c2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMA = "ia"


def upgrade() -> None:
    op.create_table(
        "trabajos_recomendaciones",
        sa.Column("id_trabajo", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("id_sesion", sa.Integer(), nullable=False),
        sa.Column("estado", sa.String(30), nullable=False, server_default="en_progreso"),
        sa.Column("mensaje", sa.String(255), nullable=True),
        sa.Column("total", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("procesados", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("fallidos", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("tiempo_inicio", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("tiempo_fin", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_detalle", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["id_sesion"], ["evaluacion.sesiones.id_sesion"],
                                name="fk_trabajo_reco_sesion", ondelete="CASCADE"),
        schema=SCHEMA,
    )
    op.create_index("idx_trabajos_reco_sesion", "trabajos_recomendaciones", ["id_sesion"], schema=SCHEMA)

    op.create_table(
        "recomendaciones_ia",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("id_sesion", sa.Integer(), nullable=False),
        sa.Column("id_usuario", sa.Integer(), nullable=True),
        sa.Column("contenido", postgresql.JSONB(), nullable=False),
        sa.Column("modelo", sa.String(100), nullable=True),
        sa.Column("tokens_usados", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("estado", sa.String(20), nullable=False, server_default="generada"),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("generado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("id_trabajo", sa.BigInteger(), nullable=True),
        sa.ForeignKeyConstraint(["id_sesion"], ["evaluacion.sesiones.id_sesion"],
                                name="fk_reco_ia_sesion", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["id_usuario"], ["auth.usuarios.id_usuario"],
                                name="fk_reco_ia_usuario", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["id_trabajo"], ["ia.trabajos_recomendaciones.id_trabajo"],
                                name="fk_reco_ia_trabajo", ondelete="SET NULL"),
        sa.CheckConstraint("estado IN ('generada', 'fallida')", name="ck_reco_ia_estado"),
        schema=SCHEMA,
    )
    op.execute("CREATE UNIQUE INDEX uq_reco_ia_sesion_usuario ON ia.recomendaciones_ia (id_sesion, coalesce(id_usuario, 0))")


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ia.uq_reco_ia_sesion_usuario")
    op.drop_table("recomendaciones_ia", schema=SCHEMA)
    op.drop_index("idx_trabajos_reco_sesion", table_name="trabajos_recomendaciones", schema=SCHEMA)
    op.drop_table("trabajos_recomendaciones", schema=SCHEMA)
