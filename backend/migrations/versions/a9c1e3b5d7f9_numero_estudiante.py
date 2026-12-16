"""número de estudiante en lugar del RUT

Revision ID: a9c1e3b5d7f9
Revises: f8b0d2e4a6c8
Create Date: 2026-11-01 10:00:00

El experimento es con niños: no se usa el RUT, sino un número único que asigna el equipo del estudio.
- `auth.usuarios.rut_usuario` pasa a llamarse `numero_estudiante`.
- Los valores que ya existían tenían forma de RUT («12345678-5» o «12.345.678-5»): se les quitan puntos, espacios y
  guion con dígito verificador, y quedan solo los dígitos («12345678»). Los valores antiguos se guardan en
  `backend/backups/rut_antiguos_<fecha>.json` (fuera de git) por si hay que consultarlos.
- Se agrega un índice único (el inicio de sesión busca a la persona por este número).
- `reportes.historial.incluye_rut` pasa a `incluye_numero`.
"""
import json
from datetime import datetime
from pathlib import Path
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "a9c1e3b5d7f9"
down_revision: Union[str, Sequence[str], None] = "f8b0d2e4a6c8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _solo_digitos(valor: str) -> str:
    limpio = valor.replace(".", "").replace(" ", "").strip()
    return limpio.rsplit("-", 1)[0] if "-" in limpio else limpio


def upgrade() -> None:
    conexion = op.get_bind()
    filas = conexion.execute(sa.text("SELECT id_usuario, rut_usuario FROM auth.usuarios ORDER BY id_usuario")).all()

    carpeta = Path(__file__).resolve().parents[2] / "backups"
    carpeta.mkdir(exist_ok=True)
    destino = carpeta / f"rut_antiguos_{datetime.now():%Y%m%d_%H%M%S}.json"
    destino.write_text(json.dumps({str(i): r for i, r in filas}, ensure_ascii=False, indent=1), encoding="utf-8")

    nuevos = {i: _solo_digitos(r) for i, r in filas}
    repetidos = {v for v in nuevos.values() if list(nuevos.values()).count(v) > 1}
    if repetidos:
        raise RuntimeError(f"Dos personas quedarían con el mismo número de estudiante: {sorted(repetidos)}")
    for i, nuevo in nuevos.items():
        conexion.execute(sa.text("UPDATE auth.usuarios SET rut_usuario = :n WHERE id_usuario = :i"), {"n": nuevo, "i": i})

    op.alter_column("usuarios", "rut_usuario", new_column_name="numero_estudiante", schema="auth")
    op.create_index("ux_usuarios_numero_estudiante", "usuarios", ["numero_estudiante"], unique=True, schema="auth")
    op.alter_column("historial", "incluye_rut", new_column_name="incluye_numero", schema="reportes")


def downgrade() -> None:
    op.alter_column("historial", "incluye_numero", new_column_name="incluye_rut", schema="reportes")
    op.drop_index("ux_usuarios_numero_estudiante", table_name="usuarios", schema="auth")
    op.alter_column("usuarios", "numero_estudiante", new_column_name="rut_usuario", schema="auth")
