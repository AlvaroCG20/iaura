# app/shared/utils.py
import re

# El número de estudiante reemplaza al RUT: es un número único que asigna el equipo del experimento.
LARGO_MAXIMO_NUMERO = 12
_PATRON_NUMERO = re.compile(rf"\d{{1,{LARGO_MAXIMO_NUMERO}}}")


def normalizar_numero_estudiante(numero: str) -> str:
    """Quita espacios al inicio y al final (el juego y la web pueden enviarlos al pegar el número)."""
    return (numero or "").strip()


def validate_numero_estudiante(numero: str) -> bool:
    """Un número de estudiante son solo dígitos (de 1 a 12), sin puntos, guiones ni letras."""
    return bool(_PATRON_NUMERO.fullmatch(normalizar_numero_estudiante(numero)))
