"""nombre y explicación sencillos para cada objetivo de aprendizaje

Revision ID: c9e1a3b5d7f9
Revises: b8d0f2a4c6e8
Create Date: 2026-10-19 12:00:00

Los estudiantes no identifican el código ("OA 5") ni la redacción oficial del currículo. Cada objetivo recibe un nombre
corto y una explicación de una línea en lenguaje cotidiano, que se muestran a los estudiantes y se entregan a la IA en
lugar del texto oficial. Son opcionales: si faltan se generan una vez con IA y se pueden corregir a mano.
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "c9e1a3b5d7f9"
down_revision: Union[str, Sequence[str], None] = "b8d0f2a4c6e8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("objetivos_aprendizaje", sa.Column("nombre_sencillo", sa.String(80), nullable=True), schema="evaluacion")
    op.add_column("objetivos_aprendizaje", sa.Column("explicacion_sencilla", sa.String(300), nullable=True), schema="evaluacion")


def downgrade() -> None:
    op.drop_column("objetivos_aprendizaje", "explicacion_sencilla", schema="evaluacion")
    op.drop_column("objetivos_aprendizaje", "nombre_sencillo", schema="evaluacion")
