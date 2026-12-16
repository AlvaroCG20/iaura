"""Renderiza un `Reporte` como libro de Excel (openpyxl): una hoja por sección, con encabezado, filtros y colores por nivel."""
import re
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from app.modules.reportes.modelo import Reporte, Seccion

PRIMARIO = "3730A3"
RELLENO_ENCABEZADO = PatternFill("solid", fgColor="EEF2FF")
RELLENOS = {"Logrado": "DCFCE7", "Necesita refuerzo": "FEF3C7", "Por reforzar": "FEE2E2", "Correcta": "DCFCE7", "Incorrecta": "FEE2E2"}
LINEA = Border(bottom=Side(style="thin", color="D1D5DB"))
MAX_ANCHO = 60


def _nombre_hoja(titulo: str, usados: set[str]) -> str:
    base = re.sub(r"[\[\]:*?/\\]", " ", titulo).strip()[:31] or "Hoja"
    nombre, n = base, 2
    while nombre.lower() in usados:
        sufijo = f" ({n})"
        nombre, n = base[:31 - len(sufijo)] + sufijo, n + 1
    usados.add(nombre.lower())
    return nombre


def _escribir_seccion(ws, s: Seccion) -> None:
    fila = 1
    ws.cell(fila, 1, s.titulo).font = Font(bold=True, size=14, color=PRIMARIO)
    fila += 2
    for par in s.parrafos:
        celda = ws.cell(fila, 1, par)
        celda.alignment = Alignment(wrap_text=True, vertical="top")
        ws.merge_cells(start_row=fila, start_column=1, end_row=fila, end_column=8)
        ws.row_dimensions[fila].height = max(15, 15 * (len(par) // 110 + 1))
        fila += 1
    for texto in s.lista:
        ws.cell(fila, 1, f"• {texto}")
        fila += 1
    if s.destacados:
        fila += 1
        for k, v in s.destacados:
            ws.cell(fila, 1, k).font = Font(color="6B7280")
            ws.cell(fila, 2, v).font = Font(bold=True)
            fila += 1
    primera_cabecera = None
    for t in s.tablas:
        fila += 1
        if t.titulo:
            ws.cell(fila, 1, t.titulo).font = Font(bold=True, size=11)
            fila += 1
        for c, nombre in enumerate(t.columnas, start=1):
            celda = ws.cell(fila, c, nombre)
            celda.font = Font(bold=True, color=PRIMARIO)
            celda.fill = RELLENO_ENCABEZADO
            celda.alignment = Alignment(wrap_text=True, vertical="center", horizontal="right" if (c - 1) in t.numericas else "left")
        cabecera = fila
        if primera_cabecera is None:
            primera_cabecera = (cabecera, len(t.columnas), cabecera + len(t.filas))
        for datos in t.filas:
            fila += 1
            for c, valor in enumerate(datos, start=1):
                celda = ws.cell(fila, c, valor)
                celda.border = LINEA
                celda.alignment = Alignment(wrap_text=True, vertical="top", horizontal="right" if (c - 1) in t.numericas else "left")
                if isinstance(valor, str) and valor in RELLENOS:
                    celda.fill = PatternFill("solid", fgColor=RELLENOS[valor])
        fila += 1
    # Una hoja con una sola tabla se puede filtrar y su encabezado queda fijo al desplazarse.
    if len(s.tablas) == 1 and primera_cabecera and primera_cabecera[0] <= 8:   # tabla arriba de la hoja; con cifras destacadas antes no tiene sentido fijarla
        cab, n, ultima = primera_cabecera
        ws.freeze_panes = ws.cell(cab + 1, 1)
        if ultima > cab:
            ws.auto_filter.ref = f"A{cab}:{get_column_letter(n)}{ultima}"
    for c in range(1, ws.max_column + 1):
        mayor = max((len(str(ws.cell(f, c).value)) for f in range(1, ws.max_row + 1)
                     if ws.cell(f, c).value is not None and f not in {1}), default=8)
        ws.column_dimensions[get_column_letter(c)].width = min(max(10, mayor + 2), MAX_ANCHO)


def renderizar_excel(r: Reporte) -> bytes:
    wb = Workbook()
    portada = wb.active
    usados: set[str] = set()
    portada.title = _nombre_hoja("Portada", usados)
    portada.cell(1, 1, r.titulo).font = Font(bold=True, size=16, color=PRIMARIO)
    portada.cell(2, 1, r.subtitulo).font = Font(color="6B7280")
    fila = 4
    for k, v in r.meta:
        portada.cell(fila, 1, k).font = Font(bold=True, color="6B7280")
        portada.cell(fila, 2, v)
        fila += 1
    portada.cell(fila + 1, 1, f"Generado el {r.generado_en:%d-%m-%Y %H:%M} · IAura").font = Font(italic=True, color="6B7280")
    portada.column_dimensions["A"].width = 28
    portada.column_dimensions["B"].width = 70
    for s in r.secciones:
        if s.solo_pdf:
            continue
        ws = wb.create_sheet(_nombre_hoja(s.titulo, usados))
        _escribir_seccion(ws, s)
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
