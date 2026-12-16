"""Duración de cada evento de telemetría (apertura de pregunta o intento de respuesta).

Aditiva y sin riesgo: la columna admite NULL porque los eventos ya guardados no tienen este dato
(el contrato nuevo del juego la exige en cada evento, pero el historial no se inventa).
"""
from alembic import op
import sqlalchemy as sa

revision = 'f2b4d6e8a0c2'
down_revision = 'e1a3c5d7f9b1'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('intentos_pregunta', sa.Column('duracion_segundos', sa.Float(), nullable=True), schema='evaluacion')
    op.create_check_constraint('ck_intentos_duracion_no_negativa', 'intentos_pregunta',
                               'duracion_segundos IS NULL OR duracion_segundos >= 0', schema='evaluacion')


def downgrade():
    op.drop_constraint('ck_intentos_duracion_no_negativa', 'intentos_pregunta', schema='evaluacion', type_='check')
    op.drop_column('intentos_pregunta', 'duracion_segundos', schema='evaluacion')
