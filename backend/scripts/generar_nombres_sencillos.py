"""Genera con IA el nombre y la explicación sencillos de los objetivos de aprendizaje y los muestra para revisarlos.

Uso (desde backend/):
    python scripts/generar_nombres_sencillos.py                 # todos los que faltan
    python scripts/generar_nombres_sencillos.py --actividad 7   # solo los de una actividad
    python scripts/generar_nombres_sencillos.py --forzar        # regenera aunque ya existan
    python scripts/generar_nombres_sencillos.py --solo-mostrar  # no llama a la IA, lista lo que hay

Para corregir uno a mano:
    UPDATE evaluacion.objetivos_aprendizaje SET nombre_sencillo = '...', explicacion_sencilla = '...' WHERE id_oa = N;
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select  # noqa: E402
from sqlalchemy.orm import selectinload  # noqa: E402

import app.db.base  # noqa: F401,E402  (registra todos los modelos)
from app.db.session import SessionLocal  # noqa: E402
from app.modules.evaluacion.models import ActividadPregunta, ObjetivoAprendizaje, PreguntaOA  # noqa: E402
from app.modules.ia.glosario import asegurar_nombres_sencillos  # noqa: E402
from app.modules.ia.llm_provider import get_llm_provider  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--actividad", type=int, help="limita a los objetivos de las preguntas de esa actividad")
    ap.add_argument("--forzar", action="store_true", help="regenera aunque ya tengan nombre")
    ap.add_argument("--solo-mostrar", action="store_true", help="no llama a la IA")
    args = ap.parse_args()

    db = SessionLocal()
    try:
        stmt = select(ObjetivoAprendizaje.id_oa)
        if args.actividad:
            stmt = (stmt.join(PreguntaOA, PreguntaOA.id_oa == ObjetivoAprendizaje.id_oa)
                    .join(ActividadPregunta, ActividadPregunta.id_pregunta == PreguntaOA.id_pregunta)
                    .where(ActividadPregunta.id_actividad == args.actividad))
        ids = sorted(set(db.scalars(stmt)))
        if not args.solo_mostrar:
            consumo = asegurar_nombres_sencillos(db, ids, get_llm_provider(), forzar=args.forzar)
            print(f"IA: {consumo.llamadas} llamada(s), {consumo.total_tokens} tokens, "
                  f"{consumo.creditos:.2f} créditos (USD {consumo.usd:.4f}){'' if consumo.exacto else ' [estimado]'}\n")
        for oa in db.scalars(select(ObjetivoAprendizaje).where(ObjetivoAprendizaje.id_oa.in_(ids))
                             .options(selectinload(ObjetivoAprendizaje.eje_rel)).order_by(ObjetivoAprendizaje.id_oa)):
            print(f"[{oa.id_oa}] {oa.codigo} · {oa.nivel}\n   oficial : {oa.descripcion}\n"
                  f"   nombre  : {oa.nombre_sencillo}\n   explica : {oa.explicacion_sencilla}\n")
    finally:
        db.close()


if __name__ == "__main__":
    main()
