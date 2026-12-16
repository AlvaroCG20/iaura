"""permisos de administrador, permiso de IA y registro de auditoría

Revision ID: b1a2c3d4e5f6
Revises: a9c1e3b5d7f9
Create Date: 2026-11-02 10:00:00

- `auth.usuarios.es_admin`: puede entrar al panel de administración (solo docentes; lo valida el servidor).
- `auth.usuarios.puede_usar_ia`: permiso de IA guardado en la base (además de `IA_DOCENTE_ID` del entorno).
- `auth.auditoria_admin`: quién hizo qué desde el panel (cambios de clave, borrados, etc.).
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "b1a2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = "a9c1e3b5d7f9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("usuarios", sa.Column("es_admin", sa.Boolean(), nullable=False, server_default=sa.false()), schema="auth")
    op.add_column("usuarios", sa.Column("puede_usar_ia", sa.Boolean(), nullable=False, server_default=sa.false()), schema="auth")
    op.create_table(
        "auditoria_admin",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("id_usuario", sa.Integer(), sa.ForeignKey("auth.usuarios.id_usuario", ondelete="SET NULL"), nullable=True),
        sa.Column("accion", sa.String(60), nullable=False),
        sa.Column("objetivo", sa.String(200), nullable=True),
        sa.Column("detalle", postgresql.JSONB(), nullable=True),
        sa.Column("fecha", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        schema="auth",
    )
    op.create_index("ix_auditoria_admin_fecha", "auditoria_admin", ["fecha"], schema="auth")


def downgrade() -> None:
    op.drop_index("ix_auditoria_admin_fecha", table_name="auditoria_admin", schema="auth")
    op.drop_table("auditoria_admin", schema="auth")
    op.drop_column("usuarios", "puede_usar_ia", schema="auth")
    op.drop_column("usuarios", "es_admin", schema="auth")
