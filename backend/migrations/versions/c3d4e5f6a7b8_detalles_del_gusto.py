"""detalles de cada gusto del estudiante (favorito y lo que más le gusta hacer)

Revision ID: c3d4e5f6a7b8
Revises: b1a2c3d4e5f6
Create Date: 2026-11-02 20:00:00

El cuestionario de intereses pregunta, para cada gusto principal (el videojuego, la película, el deporte), por un
favorito dentro de él (personaje, equipo o elemento) y por lo que más le gusta hacer. Se guardan en `ia.perfil_detalles`,
junto al gusto principal que el estudiante eligió.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "c3d4e5f6a7b8"
down_revision: Union[str, Sequence[str], None] = "b1a2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("perfil_detalles", sa.Column("favorito", sa.String(150), nullable=True), schema="ia")
    op.add_column("perfil_detalles", sa.Column("preferencia", sa.String(200), nullable=True), schema="ia")


def downgrade() -> None:
    op.drop_column("perfil_detalles", "preferencia", schema="ia")
    op.drop_column("perfil_detalles", "favorito", schema="ia")
