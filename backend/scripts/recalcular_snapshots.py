"""Rehace el snapshot de analítica de las sesiones indicadas (o de todas las que ya tienen uno).

Uso (desde backend/):
    python -m scripts.recalcular_snapshots            # todas las sesiones con snapshot
    python -m scripts.recalcular_snapshots 1 5 6      # solo esas sesiones

El snapshot anterior queda archivado en analitica.historial_snapshots antes de reemplazarse.
"""
import sys

from sqlalchemy import text

from app.db.session import SessionLocal
from app.modules.analytics import service as an_service


def main(ids: list[int]) -> None:
    db = SessionLocal()
    try:
        if not ids:
            ids = [fila[0] for fila in db.execute(text("SELECT id_sesion FROM analitica.snapshots_sesion ORDER BY id_sesion"))]
        for id_sesion in ids:
            snapshot = an_service.recalcular_snapshot_sesion(db, id_sesion, forzar=True)
            db.commit()
            print(f"Sesión {id_sesion}: snapshot {snapshot.id_snapshot} recalculado.")
        print(f"Listo: {len(ids)} sesión(es).")
    finally:
        db.close()


if __name__ == "__main__":
    main([int(arg) for arg in sys.argv[1:]])
