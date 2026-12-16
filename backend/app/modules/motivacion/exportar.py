"""Excel con los datos y resultados de motivación, para revisarlos en SPSS, JASP o R. Sin nombres.

Por defecto cada estudiante sale con un código (E001, E002…) y no con su número; el número real es opcional.
"""
import io

from openpyxl import Workbook
from openpyxl.styles import Font
from sqlalchemy.orm import Session

from app.modules.motivacion import resultados as res
from app.modules.motivacion.instrumentos import KIM, MMQ, codigos_items, factores


def _hoja(wb: Workbook, titulo: str, encabezado: list[str], filas: list[list]):
    ws = wb.create_sheet(titulo)
    ws.append(encabezado)
    for c in ws[1]:
        c.font = Font(bold=True)
    for f in filas:
        ws.append(f)
    for i, col in enumerate(ws.columns, start=1):
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = min(40, max(10, max(len(str(c.value or "")) for c in col) + 2))
    return ws


def _r(v, n=3):
    return None if v is None else round(v, n)


def libro(db: Session, salas_papel: list[int], salas_juego: list[int], con_numero: bool = False) -> bytes:
    datos = res.reunir(db, salas_papel, salas_juego)
    analisis = res.analizar(db, salas_papel, salas_juego)
    orden = sorted((d for d in datos.values() if d["grupo"]), key=lambda d: (d["grupo"], d["numero"] or ""))
    cod = {id(d): (d["numero"] if con_numero else f"E{i:03d}") for i, d in enumerate(orden, start=1)}

    wb = Workbook()
    wb.remove(wb.active)

    enc = ["Estudiante", "Grupo"] + [f"MMQ {f.nombre}" for f in factores(MMQ)] + [f"KIM {f.nombre}" for f in factores(KIM)] + ["Logro (%)"]
    filas = []
    for d in orden:
        filas.append([cod[id(d)], d["grupo"]]
                     + [_r(d["mmq"][f.clave]) if d["mmq"] else None for f in factores(MMQ)]
                     + [_r(d["kim"][f.clave]) if d["kim"] else None for f in factores(KIM)]
                     + [_r(d["logro"], 1)])
    _hoja(wb, "Puntajes", enc, filas)

    items = ["Estudiante", "Grupo"] + [f"MMQ_{c}" for c in codigos_items(MMQ)] + [f"KIM_{c}" for c in codigos_items(KIM)]
    filas = []
    for d in orden:
        filas.append([cod[id(d)], d["grupo"]]
                     + [(d["items_mmq"] or {}).get(c) for c in codigos_items(MMQ)]
                     + [(d["items_kim"] or {}).get(c) for c in codigos_items(KIM)])
    _hoja(wb, "Items", items, filas)

    filas = [[i, f["factor"], f["k"], f["n"], _r(f["alfa"]), f["calificacion"]]
             for i, lista in analisis["fiabilidad"].items() for f in lista]
    _hoja(wb, "Fiabilidad", ["Instrumento", "Factor", "Ítems", "n", "Alfa de Cronbach", "Lectura"], filas)

    filas = [[d["instrumento"], d["factor"], d["grupo"], d["n"], _r(d["media"]), _r(d["de"]), _r(d["mediana"]),
              _r(d["pct_4_5"], 1)] for d in analisis["descriptivos"]]
    _hoja(wb, "Descriptivos", ["Instrumento", "Factor", "Grupo", "n", "Media", "DE", "Mediana", "% con 4 o 5"], filas)

    filas = []
    for instr, lista in analisis["comparaciones"].items():
        for c in lista:
            filas.append([instr, c["factor"], c["n_a"], c["n_b"], _r(c["media_a"]), _r(c["media_b"]), _r(c["diferencia"]),
                          _r(c["t"]), c["gl"], _r(c["p"], 4), _r(c["d"]), c["interpretacion"]])
    _hoja(wb, "Papel vs Juego", ["Instrumento", "Factor", "n Papel", "n Juego", "Media Papel", "Media Juego", "Diferencia (Papel − Juego)",
                                 "t de Student", "gl", "p", "d de Cohen", "Lectura"], filas)

    _hoja(wb, "Notas", ["Notas"], [[n] for n in analisis["notas"]])
    salida = io.BytesIO()
    wb.save(salida)
    return salida.getvalue()
