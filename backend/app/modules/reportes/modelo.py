"""Modelo común de un reporte: lo arman los constructores y lo dibujan los renderizadores (PDF y Excel).

Un solo modelo para los dos formatos evita que el PDF y el Excel muestren cifras distintas, y agregar un reporte nuevo
es solo escribir un constructor.
"""
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Tabla:
    columnas: list[str]
    filas: list[list]
    titulo: str | None = None
    #: columnas numéricas (se alinean a la derecha)
    numericas: set[int] = field(default_factory=set)
    #: peso relativo del ancho de cada columna en el PDF (por defecto, parejas)
    pesos: list[float] | None = None


@dataclass
class Seccion:
    titulo: str
    parrafos: list[str] = field(default_factory=list)
    #: cifras destacadas: (etiqueta, valor)
    destacados: list[tuple[str, str]] = field(default_factory=list)
    tablas: list[Tabla] = field(default_factory=list)
    #: listas con viñetas
    lista: list[str] = field(default_factory=list)
    solo_excel: bool = False   # p. ej. la matriz estudiante × pregunta: útil para analizar, demasiado ancha para imprimir
    solo_pdf: bool = False


@dataclass
class Reporte:
    titulo: str
    subtitulo: str
    #: pares (etiqueta, valor) del encabezado: curso, docente, fechas…
    meta: list[tuple[str, str]]
    secciones: list[Seccion]
    nombre_archivo: str
    generado_en: datetime
    contiene_datos_personales: bool = True
    #: orientación del PDF; las planillas anchas se imprimen en horizontal
    horizontal: bool = False
