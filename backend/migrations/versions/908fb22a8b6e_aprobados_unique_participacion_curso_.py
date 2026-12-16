"""aprobados: unique participaciones y curso_anio obligatorio en sesiones

Revision ID: 908fb22a8b6e
Revises:
Create Date: 2026-07-29 16:03:51.594694

Cambios aprobados por el cliente (ver conversación de diseño):
1. UNIQUE (id_sesion, id_usuario) en evaluacion.participaciones: evita
   asignar dos veces al mismo estudiante a la misma sesión.
2. evaluacion.sesiones.id_curso_anio pasa a NOT NULL: la evaluación
   siempre se realiza a nivel de curso, por lo que toda sesión debe
   estar ligada a un curso-año.

Esta migración se escribió a mano (no autogenerada) porque el modelo
SQLAlchemy del proyecto todavía no cubre todas las tablas existentes
(ejes temáticos, objetivos de aprendizaje, módulo de IA, etc. quedan
para etapas posteriores) y un autogenerate directo intentaría eliminar
esas tablas.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "908fb22a8b6e"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Evitar asignaciones duplicadas de un estudiante a una misma sesión.
    op.create_unique_constraint(
        "uq_participacion_sesion_usuario",
        "participaciones",
        ["id_sesion", "id_usuario"],
        schema="evaluacion",
    )

    # 2. Toda sesión debe estar ligada a un curso-año (evaluación a nivel curso).
    op.alter_column(
        "sesiones",
        "id_curso_anio",
        existing_type=sa.Integer(),
        nullable=False,
        schema="evaluacion",
    )


def downgrade() -> None:
    op.alter_column(
        "sesiones",
        "id_curso_anio",
        existing_type=sa.Integer(),
        nullable=True,
        schema="evaluacion",
    )
    op.drop_constraint(
        "uq_participacion_sesion_usuario",
        "participaciones",
        schema="evaluacion",
        type_="unique",
    )
