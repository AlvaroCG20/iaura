"""escala de notas y ajustes manuales por actividad

Revision ID: f6b8d0a2c4e7
Revises: e5a7c9b1d3f6
Create Date: 2026-11-07 20:00:00

`evaluacion.calificaciones_escala`: una fila por sala con su exigencia y notas. `evaluacion.calificaciones_ajuste`: nota
puesta a mano por el docente a un estudiante. No tocan el logro ni la analítica.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "f6b8d0a2c4e7"
down_revision: Union[str, Sequence[str], None] = "e5a7c9b1d3f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "calificaciones_escala",
        sa.Column("id_sesion", sa.Integer, sa.ForeignKey("evaluacion.sesiones.id_sesion", ondelete="CASCADE"), primary_key=True),
        sa.Column("exigencia", sa.Float, nullable=False),
        sa.Column("nota_min", sa.Float, nullable=False),
        sa.Column("nota_aprob", sa.Float, nullable=False),
        sa.Column("nota_max", sa.Float, nullable=False),
        sa.Column("decimales", sa.SmallInteger, nullable=False),
        sa.Column("actualizado_por", sa.Integer, sa.ForeignKey("auth.usuarios.id_usuario", ondelete="SET NULL"), nullable=True),
        sa.Column("actualizado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("exigencia >= 1 AND exigencia <= 99", name="ck_calif_exigencia"),
        sa.CheckConstraint("nota_min >= 1 AND nota_min < nota_aprob AND nota_aprob < nota_max AND nota_max <= 7", name="ck_calif_notas"),
        schema="evaluacion",
    )
    op.create_table(
        "calificaciones_ajuste",
        sa.Column("id_ajuste", sa.Integer, primary_key=True),
        sa.Column("id_sesion", sa.Integer, sa.ForeignKey("evaluacion.sesiones.id_sesion", ondelete="CASCADE"), nullable=False),
        sa.Column("id_usuario", sa.Integer, sa.ForeignKey("auth.usuarios.id_usuario"), nullable=False),
        sa.Column("nota", sa.Float, nullable=False),
        sa.Column("motivo", sa.String(200), nullable=False),
        sa.Column("ajustado_por", sa.Integer, sa.ForeignKey("auth.usuarios.id_usuario", ondelete="SET NULL"), nullable=True),
        sa.Column("ajustado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("id_sesion", "id_usuario", name="uq_calificacion_ajuste"),
        schema="evaluacion",
    )


def downgrade() -> None:
    op.drop_table("calificaciones_ajuste", schema="evaluacion")
    op.drop_table("calificaciones_escala", schema="evaluacion")
