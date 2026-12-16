"""Deja los OA de 1º Medio iguales a los publicados por el MINEDUC y borra los de 8º Básico y 2º Medio.

Fuente: https://www.curriculumnacional.cl/curriculum/7o-basico-2o-medio/matematica/1-medio?priorizacion=0
(texto en scripts/oa_oficiales_1m.json, copiado de la página con sus incisos).

Uso (desde backend/):
    python scripts/cargar_oa_oficiales_1m.py            # muestra qué haría y revierte
    python scripts/cargar_oa_oficiales_1m.py --aplicar  # lo hace

Qué hace, todo en una transacción:
  1. Reasigna lo que ya existe (preguntas, ejercicios de refuerzo) a los OA oficiales equivalentes (ver EQUIVALENCIAS).
  2. Actualiza el código, el texto y el eje de los OA de 1º Medio conservando sus id y los reemplaza por los 15 oficiales.
  3. Borra los OA y ejes de 8º Básico y 2º Medio, siempre que nada los use.
Después hay que rehacer los snapshots de analítica (scripts/recalcular_snapshots.py).
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import text  # noqa: E402

from app.db.session import SessionLocal  # noqa: E402

NIVEL = "1° Medio"
# id actual de cada tema -> código oficial. Los temas de fracciones algebraicas y de factorización no tienen un OA propio
# en 1º Medio: ambos son álgebra de expresiones y van al OA 3 (productos notables, reducción de expresiones algebraicas).
EQUIVALENCIAS_POR_CODIGO_ACTUAL = {"OA 4": "OA 3", "OA 5": "OA 3", "OA 6": "OA 4", "OA 7": "OA 5"}


def main(aplicar: bool) -> None:
    oficiales = json.loads((Path(__file__).parent / "oa_oficiales_1m.json").read_text(encoding="utf-8"))
    db = SessionLocal()
    try:
        actuales = db.execute(text("SELECT id_oa, codigo FROM evaluacion.objetivos_aprendizaje WHERE nivel = :n ORDER BY id_oa"), {"n": NIVEL}).all()
        id_por_codigo_actual = {c: i for i, c in actuales}
        ids_actuales = [i for i, _ in actuales]
        ya_cargado = len(ids_actuales) == len(oficiales)   # segunda pasada: solo falta borrar los otros niveles
        assert ya_cargado or len(ids_actuales) == 14, f"Se esperaban 14 OA de {NIVEL}, hay {len(ids_actuales)}"
        if ya_cargado:
            print("Los OA oficiales ya están cargados: solo se revisa el borrado de otros niveles.")

        if not ya_cargado:
            # 1) Reasignar lo que ya existe, usando los id actuales (que se conservan: el OA N pasa a ser el id de la posición N).
            id_nuevo_por_codigo = {o["codigo"]: ids_actuales[k] for k, o in enumerate(oficiales[:14])}
            remap = {id_por_codigo_actual[a]: id_nuevo_por_codigo[b] for a, b in EQUIVALENCIAS_POR_CODIGO_ACTUAL.items()}
            print("Reasignación id actual -> id oficial:", remap)
            usados = {r[0] for r in db.execute(text("SELECT DISTINCT id_oa FROM evaluacion.pregunta_oa"))} | \
                     {r[0] for r in db.execute(text("SELECT DISTINCT id_oa FROM refuerzo.ejercicios WHERE id_oa IS NOT NULL"))}
            sin_equivalencia = usados - set(remap)
            assert not sin_equivalencia, f"Hay OA en uso sin equivalencia definida: {sin_equivalencia}"
            for viejo, nuevo in sorted(remap.items()):   # en orden ascendente no hay choques: cada destino ya quedó libre
                for tabla in ("evaluacion.pregunta_oa", "refuerzo.ejercicios"):
                    db.execute(text(f"UPDATE {tabla} SET id_oa = :n WHERE id_oa = :v"), {"n": nuevo, "v": viejo})
            # Una pregunta no puede quedar con el mismo OA dos veces.
            db.execute(text("""DELETE FROM evaluacion.pregunta_oa a USING evaluacion.pregunta_oa b
                               WHERE a.ctid < b.ctid AND a.id_pregunta = b.id_pregunta AND a.id_oa = b.id_oa"""))

            # 2) Ejes de 1º Medio con el nombre oficial y los OA con su código, texto y eje oficiales.
            ejes = {r[1].lower(): r[0] for r in db.execute(text("SELECT id_eje, nombre FROM evaluacion.ejes_tematicos WHERE nivel = :n"), {"n": NIVEL})}
            for nombre_oficial in {o["eje"] for o in oficiales}:
                id_eje = ejes[nombre_oficial.lower()]
                db.execute(text("UPDATE evaluacion.ejes_tematicos SET nombre = :nom WHERE id_eje = :i"), {"nom": nombre_oficial, "i": id_eje})
            ejes = {nombre.lower(): i for i, nombre in db.execute(text("SELECT id_eje, nombre FROM evaluacion.ejes_tematicos WHERE nivel = :n"), {"n": NIVEL})}
            # Los nombres sencillos y explicaciones eran del texto anterior: se vacían para regenerarlos.
            for k, o in enumerate(oficiales):
                id_eje = ejes[o["eje"].lower()]
                if k < 14:
                    db.execute(text("""UPDATE evaluacion.objetivos_aprendizaje SET codigo = :c, descripcion = :d, id_eje = :e,
                                       nombre_sencillo = NULL, explicacion_sencilla = NULL WHERE id_oa = :i"""),
                               dict(c=o["codigo"], d=o["texto"], e=id_eje, i=ids_actuales[k]))
                else:
                    db.execute(text("""INSERT INTO evaluacion.objetivos_aprendizaje (codigo, descripcion, asignatura, nivel, id_eje)
                                       VALUES (:c, :d, 'Matemática', :n, :e)"""), dict(c=o["codigo"], d=o["texto"], n=NIVEL, e=id_eje))

        # 3) Borrar 8º Básico y 2º Medio, solo si nada los usa.
        otros_oa = [r[0] for r in db.execute(text("SELECT id_oa FROM evaluacion.objetivos_aprendizaje WHERE nivel <> :n"), {"n": NIVEL})]
        otros_ejes = [r[0] for r in db.execute(text("SELECT id_eje FROM evaluacion.ejes_tematicos WHERE nivel <> :n"), {"n": NIVEL})]
        # Lo que parte del catálogo (preguntas, refuerzo) no se toca: si algo lo usa, se aborta. Lo derivado de la analítica
        # (desempeños por OA y eje) se borra y se regenera con scripts/recalcular_snapshots.py: el cálculo normaliza cada eje
        # al de menor id con el mismo nombre, así que mientras existan los de 8º Básico los snapshots apuntan a ellos.
        for tabla, col, ids in (("evaluacion.pregunta_oa", "id_oa", otros_oa), ("refuerzo.ejercicios", "id_oa", otros_oa),
                                ("evaluacion.pregunta_eje", "id_eje", otros_ejes)):
            n = db.execute(text(f"SELECT count(*) FROM {tabla} WHERE {col} = ANY(:ids)"), {"ids": ids}).scalar()
            print(f"  {tabla}.{col}: {n} fila(s) usan OA/ejes de otros niveles")
            assert not n, f"{tabla} usa OA/ejes de otros niveles: reasígnalos antes de borrar"
        for tabla, col, ids in (("analitica.desempeno_estudiante_oa", "id_oa", otros_oa), ("analitica.desempeno_curso_oa", "id_oa", otros_oa),
                                ("analitica.desempeno_estudiante_eje", "id_eje", otros_ejes), ("analitica.desempeno_curso_eje", "id_eje", otros_ejes)):
            borradas = db.execute(text(f"DELETE FROM {tabla} WHERE {col} = ANY(:ids)"), {"ids": ids}).rowcount
            print(f"  {tabla}: {borradas} fila(s) derivadas borradas (se regeneran al recalcular)")
        if otros_oa or otros_ejes:
            db.execute(text("DELETE FROM evaluacion.objetivos_aprendizaje WHERE id_oa = ANY(:ids)"), {"ids": otros_oa})
            db.execute(text("DELETE FROM evaluacion.ejes_tematicos WHERE id_eje = ANY(:ids)"), {"ids": otros_ejes})
            print(f"  borrados {len(otros_oa)} OA y {len(otros_ejes)} ejes de otros niveles")

        if aplicar:
            db.commit(); print("APLICADO.")
        else:
            db.rollback(); print("Simulación: nada se guardó. Usa --aplicar.")
    except Exception:
        db.rollback(); raise
    finally:
        db.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--aplicar", action="store_true")
    main(ap.parse_args().aplicar)
