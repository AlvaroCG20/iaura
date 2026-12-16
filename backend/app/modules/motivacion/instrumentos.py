"""Definición de los dos cuestionarios de motivación (una sola fuente de verdad: plantilla, puntajes y pantallas).

MMQ  = Mathematics Motivation Questionnaire (Fiorella et al., 2021): 19 ítems, 5 factores. Se aplica al inicio.
KIM  = Kurzskala Intrinsischer Motivation (Wilde et al., 2009), versión en español situacional: 12 ítems, 4 subescalas.
       Se aplica justo después de la actividad. El original usa 0–4; aquí 1–5 (solo un corrimiento de +1).
Escala de ambos: 1 = totalmente en desacuerdo … 5 = totalmente de acuerdo. Ninguno tiene ítems invertidos.
El puntaje de cada factor es la media de sus ítems. En «ansiedad ante pruebas» (MMQ) y «presión y tensión» (KIM)
más puntaje = MÁS ansiedad/presión (no se invierten).
"""
from dataclasses import dataclass

MMQ = "MMQ"
KIM = "KIM"
MIN_VALOR, MAX_VALOR = 1, 5


@dataclass(frozen=True)
class Factor:
    clave: str  # letra de la sección en el cuestionario («A»…)
    nombre: str
    items: tuple[str, ...]  # textos, en orden
    negativo: bool = False  # más puntaje = algo desfavorable (ansiedad, presión)

    def codigos(self) -> list[str]:
        return [f"{self.clave}{i}" for i in range(1, len(self.items) + 1)]


MMQ_FACTORES: tuple[Factor, ...] = (
    Factor("A", "Interés por la matemática", (
        "Disfruto aprender matemática",
        "Encuentro interesante aprender matemática",
        "Me gusta la matemática que me desafía")),
    Factor("B", "Formas de estudiar", (
        "Si tengo dificultades para aprender matemática, trato de entender por qué",
        "Pongo suficiente esfuerzo en aprender matemática",
        "Uso estrategias que aseguran que aprenda bien matemática",
        "Me preparo bien para las pruebas y evaluaciones de matemática")),
    Factor("C", "Confianza en tus habilidades", (
        "Confío en que me irá bien en los trabajos y proyectos de matemática",
        "Confío en que me irá bien en las pruebas de matemática",
        "Creo que puedo dominar los conocimientos y habilidades del curso de matemática",
        "Creo que puedo obtener una nota sobresaliente en el curso de matemática")),
    Factor("D", "Utilidad de la matemática", (
        "Pienso en cómo lo que aprendo en matemática me será útil",
        "Pienso en cómo usaré la matemática que aprendo",
        "Pienso en cómo aprender matemática puede ayudarme a conseguir un buen trabajo",
        "Pienso en cómo aprender matemática puede ayudar a mi carrera profesional")),
    Factor("E", "Sentimientos ante las pruebas (ansiedad)", (
        "Me pongo ansioso/a cuando llega el momento de hacer una prueba de matemática",
        "Estoy nervioso/a sobre cómo me irá en las pruebas de matemática",
        "Me preocupa reprobar las pruebas de matemática",
        "Me preocupa que los otros estudiantes sean mejores en matemática"), negativo=True),
)

KIM_FACTORES: tuple[Factor, ...] = (
    Factor("A", "Interés y disfrute", (
        "Disfruté mucho realizando esta actividad",
        "Esta actividad fue divertida de hacer",
        "Encontré la actividad muy interesante")),
    Factor("B", "Competencia percibida", (
        "Creo que fui bastante bueno/a en esta actividad",
        "Me sentí competente durante la actividad",
        "Estoy satisfecho/a con mi desempeño en esta actividad")),
    Factor("C", "Elección percibida", (
        "Tuve la oportunidad de decidir cómo hacer las cosas",
        "Pude controlar como avanzar en la actividad",
        "Pude proceder como yo quería en la actividad")),
    Factor("D", "Presión y tensión", (
        "Me sentí presionado/a durante la actividad",
        "Me sentí tenso/a mientras realizaba la actividad",
        "Tuve dudas de si lo haría bien en la actividad"), negativo=True),
)

FACTORES = {MMQ: MMQ_FACTORES, KIM: KIM_FACTORES}
NOMBRES = {MMQ: "Motivación hacia la matemática (MMQ)", KIM: "Motivación situacional (KIM)"}

def factores(instrumento: str) -> tuple[Factor, ...]:
    if instrumento not in FACTORES:
        raise ValueError(f"Instrumento desconocido: {instrumento}")
    return FACTORES[instrumento]


def codigos_items(instrumento: str) -> list[str]:
    return [c for f in factores(instrumento) for c in f.codigos()]
