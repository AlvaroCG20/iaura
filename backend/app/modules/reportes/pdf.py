"""Renderiza un `Reporte` como PDF (ReportLab). Usa DejaVu Sans, que viene con matplotlib, para que tildes, ñ y símbolos
matemáticos (², −, ≠…) se vean bien sin depender de las fuentes del sistema."""
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import KeepTogether, ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.modules.reportes.modelo import Reporte, Seccion, Tabla

TINTA = colors.HexColor("#1f2937")
TENUE = colors.HexColor("#6b7280")
PRIMARIO = colors.HexColor("#3730a3")
BORDE = colors.HexColor("#d1d5db")
FONDO_ENCABEZADO = colors.HexColor("#eef2ff")
FONDO_ZEBRA = colors.HexColor("#f9fafb")
NIVELES = {  # texto de la celda -> (fondo, tinta)
    "Logrado": (colors.HexColor("#dcfce7"), colors.HexColor("#14532d")),
    "Necesita refuerzo": (colors.HexColor("#fef3c7"), colors.HexColor("#78350f")),
    "Por reforzar": (colors.HexColor("#fee2e2"), colors.HexColor("#7f1d1d")),
    "Correcta": (colors.HexColor("#dcfce7"), colors.HexColor("#14532d")),
    "Incorrecta": (colors.HexColor("#fee2e2"), colors.HexColor("#7f1d1d")),
}


@lru_cache(maxsize=1)
def _fuentes() -> tuple[str, str]:
    carpeta = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
    pdfmetrics.registerFont(TTFont("DejaVu", str(carpeta / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("DejaVu-Bold", str(carpeta / "DejaVuSans-Bold.ttf")))
    pdfmetrics.registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold")
    return "DejaVu", "DejaVu-Bold"


def _estilos():
    normal, negrita = _fuentes()
    return dict(
        titulo=ParagraphStyle("titulo", fontName=negrita, fontSize=20, leading=24, textColor=PRIMARIO, spaceAfter=2),
        subtitulo=ParagraphStyle("subtitulo", fontName=normal, fontSize=11, leading=15, textColor=TENUE, spaceAfter=8),
        h1=ParagraphStyle("h1", fontName=negrita, fontSize=13.5, leading=17, textColor=PRIMARIO, spaceBefore=14, spaceAfter=5),
        h2=ParagraphStyle("h2", fontName=negrita, fontSize=10.5, leading=14, textColor=TINTA, spaceBefore=8, spaceAfter=3),
        texto=ParagraphStyle("texto", fontName=normal, fontSize=9.5, leading=13.5, textColor=TINTA, spaceAfter=4),
        celda=ParagraphStyle("celda", fontName=normal, fontSize=8.2, leading=10.6, textColor=TINTA),
        celda_der=ParagraphStyle("celda_der", fontName=normal, fontSize=8.2, leading=10.6, textColor=TINTA, alignment=TA_RIGHT),
        cabecera=ParagraphStyle("cabecera", fontName=negrita, fontSize=8, leading=10.4, textColor=PRIMARIO),
        cabecera_der=ParagraphStyle("cabecera_der", fontName=negrita, fontSize=8, leading=10.4, textColor=PRIMARIO, alignment=TA_RIGHT),
        meta_k=ParagraphStyle("meta_k", fontName=negrita, fontSize=8.5, leading=11.5, textColor=TENUE),
        meta_v=ParagraphStyle("meta_v", fontName=normal, fontSize=9, leading=12, textColor=TINTA),
        kpi_v=ParagraphStyle("kpi_v", fontName=negrita, fontSize=15, leading=18, textColor=PRIMARIO),
        kpi_k=ParagraphStyle("kpi_k", fontName=normal, fontSize=7.8, leading=10, textColor=TENUE),
    )


def _p(texto, estilo) -> Paragraph:
    return Paragraph(escape("" if texto is None else str(texto)).replace("\n", "<br/>"), estilo)


def _tabla(t: Tabla, ancho: float, e) -> list:
    n = len(t.columnas)
    pesos = t.pesos or [1.0] * n
    anchos = [ancho * p / sum(pesos) for p in pesos]
    filas = [[_p(c, e["cabecera_der"] if i in t.numericas else e["cabecera"]) for i, c in enumerate(t.columnas)]]
    estilo = [
        ("BACKGROUND", (0, 0), (-1, 0), FONDO_ENCABEZADO), ("LINEBELOW", (0, 0), (-1, 0), 0.8, PRIMARIO),
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 3.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.2),
        ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4), ("LINEBELOW", (0, 1), (-1, -1), 0.3, BORDE),
    ]
    for r, fila in enumerate(t.filas, start=1):
        celdas = []
        if r % 2 == 0:   # la zebra va primero: los colores de nivel se aplican después y no los pisa
            estilo.append(("BACKGROUND", (0, r), (-1, r), FONDO_ZEBRA))
        for c, valor in enumerate(fila):
            visible = f"{valor:.1f}".replace(".", ",") if isinstance(valor, float) else valor   # coma decimal, como en el resto del sistema
            celdas.append(_p("—" if valor is None or valor == "" else visible, e["celda_der"] if c in t.numericas else e["celda"]))
            if isinstance(valor, str) and valor in NIVELES:
                estilo.append(("BACKGROUND", (c, r), (c, r), NIVELES[valor][0]))
        filas.append(celdas)
    tabla = Table(filas, colWidths=anchos, repeatRows=1)
    tabla.setStyle(TableStyle(estilo))
    salida: list = []
    if t.titulo:
        salida.append(_p(t.titulo, e["h2"]))
    salida.append(tabla)
    salida.append(Spacer(1, 6))
    return salida


def _destacados(items: list[tuple[str, str]], ancho: float, e) -> Table:
    n = len(items)
    celdas = [[[_p(v, e["kpi_v"]), _p(k, e["kpi_k"])] for k, v in items]]
    t = Table(celdas, colWidths=[ancho / n] * n)
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, BORDE), ("INNERGRID", (0, 0), (-1, -1), 0.6, BORDE),
                           ("BACKGROUND", (0, 0), (-1, -1), colors.white), ("TOPPADDING", (0, 0), (-1, -1), 7),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 7), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    return t


def _seccion(s: Seccion, ancho: float, e) -> list:
    flujo: list = [_p(s.titulo, e["h1"])]
    for i in range(0, len(s.destacados), 5):
        flujo += [_destacados(s.destacados[i:i + 5], ancho, e), Spacer(1, 6)]
    flujo += [_p(par, e["texto"]) for par in s.parrafos]
    if s.lista:
        flujo.append(ListFlowable([ListItem(_p(x, e["texto"]), leftIndent=12) for x in s.lista], bulletType="bullet", bulletFontSize=7, leftIndent=12))
    for t in s.tablas:
        flujo += _tabla(t, ancho, e)
    return flujo


def renderizar_pdf(r: Reporte) -> bytes:
    normal, _ = _fuentes()
    e = _estilos()
    pagina = landscape(A4) if r.horizontal else A4
    margen = 16 * mm
    ancho = pagina[0] - 2 * margen
    buf = BytesIO()

    def pie(canvas, doc):
        canvas.saveState()
        canvas.setFont(normal, 7.5)
        canvas.setFillColor(TENUE)
        canvas.drawString(margen, 9 * mm, f"IAura · {r.titulo} · generado el {r.generado_en:%d-%m-%Y %H:%M}")
        canvas.drawRightString(pagina[0] - margen, 9 * mm, f"Página {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(buf, pagesize=pagina, leftMargin=margen, rightMargin=margen, topMargin=14 * mm, bottomMargin=16 * mm,
                            title=r.titulo, author="IAura")
    flujo: list = [_p(r.titulo, e["titulo"]), _p(r.subtitulo, e["subtitulo"])]
    if r.meta:
        filas = [[_p(k, e["meta_k"]), _p(v, e["meta_v"])] for k, v in r.meta]
        meta = Table(filas, colWidths=[ancho * 0.24, ancho * 0.76])
        meta.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.3, BORDE), ("TOPPADDING", (0, 0), (-1, -1), 2.5),
                                  ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        flujo.append(meta)
    for s in r.secciones:
        if not s.solo_excel:
            bloque = _seccion(s, ancho, e)
            flujo += [KeepTogether(bloque[:2]), *bloque[2:]] if len(bloque) > 2 else bloque
    doc.build(flujo, onFirstPage=pie, onLaterPages=pie)
    return buf.getvalue()
