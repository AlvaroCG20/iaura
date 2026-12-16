"""Estructura fija del cuestionario de intereses: 5 categorías y, en cada una, tres respuestas.

1. El gusto principal (el deporte, el género de música, el videojuego, la película o serie, el anime o manga).
2. Un favorito dentro de ese gusto (equipo o deportista, cantante o grupo, personaje…).
3. Una preferencia (lo que más le gusta hacer o de ese gusto: jugar en equipo, su canción favorita…).

Las categorías son siempre estas 5; lo que varía son los gustos y los detalles. Los textos de las respuestas los escribe el docente
sin artículos ni pronombres («Fortnite», «Buggy», «jugar en equipo»): el artículo del gusto principal lo pone el sistema.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CategoriaCuestionario:
    nombre: str                 # igual al nombre de la categoría en la base
    pregunta_gusto: str         # encabezado de la columna 1 (también la pregunta del cuestionario)
    pregunta_favorito: str
    pregunta_preferencia: str
    tipo_gusto: str             # `tipo_detalle` con que se crea un gusto nuevo (las plantillas de IA se agrupan por tipo)
    articulo_gusto: str         # artículo con que se crea un gusto nuevo: «el juego Fortnite»
    genero_gusto: str
    favorito_significa: str     # para el prompt de la IA: qué es el favorito en esta categoría
    preferencia_significa: str
    sin_favorito: str           # frase genérica cuando el estudiante no contestó (debe servir tras una preposición)
    sin_preferencia: str


CATEGORIAS: tuple[CategoriaCuestionario, ...] = (
    CategoriaCuestionario(
        "Deportes", "Deporte favorito", "Equipo o deportista favorito", "Lo que más te gusta de ese deporte",
        "deporte", "el deporte", "M",
        "el equipo o deportista favorito", "lo que más le gusta de ese deporte (ej: jugar en equipo, la velocidad)",
        "su equipo o deportista favorito", "lo que más le gusta de ese deporte"),
    CategoriaCuestionario(
        "Música", "Tipo de música que te gusta", "Cantante o grupo favorito", "Canción o álbum favorito",
        "genero_musica", "el género", "M",
        "el cantante o grupo favorito", "la canción o el álbum favorito (un título)",
        "su cantante o grupo favorito", "su canción favorita"),
    CategoriaCuestionario(
        "Videojuegos", "Videojuego favorito", "Personaje, equipo o elemento favorito de ese videojuego", "Lo que más te gusta hacer en ese videojuego",
        "juego", "el juego", "M",
        "el personaje, equipo o elemento favorito de ese videojuego", "lo que más le gusta hacer dentro del videojuego (ej: construir, jugar en equipo)",
        "su personaje favorito", "lo que más le gusta hacer"),
    CategoriaCuestionario(
        "Cine y Series", "Película o serie favorita", "Personaje favorito de esa película o serie", "Tipo de películas o series que más te gustan",
        "obra", "la historia de", "F",
        "el personaje favorito de esa película o serie", "el tipo de películas o series que más le gusta (ej: comedia, acción)",
        "su personaje favorito", "su tipo de películas favorito"),
    CategoriaCuestionario(
        "Manga y Anime", "Anime o manga favorito", "Personaje favorito de ese anime o manga", "Lo que más te gusta de ese anime o manga",
        "anime", "la historia de", "F",
        "el personaje favorito de ese anime o manga", "lo que más le gusta de ese anime o manga (ej: las peleas, la amistad)",
        "su personaje favorito", "lo que más le gusta de esa historia"),
)

POR_NOMBRE = {c.nombre: c for c in CATEGORIAS}

TEXTO_SIN_FAVORITO = "su favorito"
TEXTO_SIN_PREFERENCIA = "lo que más le gusta hacer"


def frases_sin_dato(nombre_categoria: str | None) -> tuple[str, str]:
    """Frases genéricas (favorito, preferencia) para reemplazar los marcadores cuando falta el dato de esa categoría."""
    c = POR_NOMBRE.get((nombre_categoria or "").strip())
    return (c.sin_favorito, c.sin_preferencia) if c else (TEXTO_SIN_FAVORITO, TEXTO_SIN_PREFERENCIA)
