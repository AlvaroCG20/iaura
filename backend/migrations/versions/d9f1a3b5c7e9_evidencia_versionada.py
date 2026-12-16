"""Archivo de snapshots y explicaciones: migración aditiva."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB
revision = 'd9f1a3b5c7e9'
down_revision = 'c8e0f2a4b6d8'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('historial_snapshots', sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('id_sesion', sa.Integer(), nullable=False),
        sa.Column('id_snapshot_original', sa.Integer(), nullable=False),
        sa.Column('archivado_en', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('contenido', JSONB(), nullable=False), schema='analitica')
    op.create_index('ix_historial_snapshots_sesion', 'historial_snapshots', ['id_sesion'], schema='analitica')
    op.create_table('explicaciones_pregunta', sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('id_pregunta', sa.Integer(), sa.ForeignKey('evaluacion.preguntas.id_pregunta'), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False), sa.Column('contenido_hash', sa.String(64), nullable=False),
        sa.Column('procedimiento', sa.Text(), nullable=False), sa.Column('fuente', sa.Text(), nullable=False),
        sa.Column('validada_por', sa.Integer(), sa.ForeignKey('auth.usuarios.id_usuario')),
        sa.Column('validada_en', sa.DateTime(timezone=True)),
        sa.UniqueConstraint('id_pregunta', 'version'), schema='analitica')

def downgrade():
    raise RuntimeError('Rollback destructivo requiere respaldo y aprobación explícita.')
