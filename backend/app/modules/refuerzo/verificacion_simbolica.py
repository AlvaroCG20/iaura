# app/modules/refuerzo/verificacion_simbolica.py
# Verificación independiente de respuestas ALGEBRAICAS (fracciones algebraicas, factorizaciones, sistemas, funciones…).
#
# Igual que con la aritmética, no se le cree a la IA: ella escribe CÓMO se calcula la respuesta ("calculo_simbolico") y
# cómo se ve cada alternativa en notación verificable ("alternativas_sympy"); aquí se ejecuta ese cálculo con sympy y
# se comprueba que da exactamente la alternativa marcada como correcta y ninguna otra.
#
# La entrada viene de una IA, así que se trata como no confiable: lista blanca de caracteres y de nombres, sin
# builtins, tope de tamaño y de operaciones, y el cálculo corre en un hilo con tiempo límite.
from __future__ import annotations

import re
import threading
from typing import Any

import sympy
from sympy import Abs, Eq, FiniteSet, Float, Integer, Rational, Symbol, Tuple, sqrt
from sympy.parsing.sympy_parser import convert_xor, parse_expr, standard_transformations

MAX_LARGO = 220
MAX_OPERACIONES = 120
MAX_EXPONENTE = 20          # un hilo de sympy no se puede cancelar: se evita lo que puede colgarlo
MAX_DIGITOS = 9
TIEMPO_LIMITE_SEG = 4.0

_FUNCIONES = {
    "simplify": sympy.simplify, "factor": sympy.factor, "expand": sympy.expand, "cancel": sympy.cancel,
    "together": sympy.together, "apart": sympy.apart, "solve": sympy.solve, "Eq": Eq, "sqrt": sqrt, "Abs": Abs,
    "Rational": Rational, "Tuple": Tuple, "FiniteSet": FiniteSet,
}
_SIMBOLOS = {c: Symbol(c) for c in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"}
_NOMBRES_PERMITIDOS = set(_FUNCIONES) | set(_SIMBOLOS)
_CARACTERES = re.compile(r"[A-Za-z0-9+\-*/^().,{}\[\]\s=]*")
_TRANSFORMACIONES = standard_transformations + (convert_xor,)
_GLOBALES = {"__builtins__": {}, "Integer": Integer, "Float": Float, "Rational": Rational, "Symbol": Symbol,
             "Tuple": Tuple, "FiniteSet": FiniteSet}


class VerificacionInvalida(ValueError):
    """La expresión no se pudo leer, calcular o no es segura. El mensaje se le muestra a la IA en el reintento."""


def _revisar_texto(texto: Any, nombre: str) -> str:
    if not isinstance(texto, str) or not texto.strip():
        raise VerificacionInvalida(f"{nombre} está vacío.")
    texto = texto.strip()
    if len(texto) > MAX_LARGO:
        raise VerificacionInvalida(f"{nombre} es demasiado largo (máximo {MAX_LARGO} caracteres).")
    if not _CARACTERES.fullmatch(texto) or "__" in texto or re.search(r"\.[A-Za-z_]", texto):
        raise VerificacionInvalida(f"{nombre} usa caracteres no permitidos: solo números, letras sueltas, + - * / ** ( ) y funciones permitidas.")
    if any(int(e) > MAX_EXPONENTE for e in re.findall(r"\*\*\s*\(?\s*(\d+)", texto)) or any(len(n) > MAX_DIGITOS for n in re.findall(r"\d+", texto)):
        raise VerificacionInvalida(f"{nombre} usa exponentes mayores que {MAX_EXPONENTE} o números demasiado grandes: usa valores sencillos.")
    desconocidos = {n for n in re.findall(r"[A-Za-z_][A-Za-z_0-9]*", texto) if n not in _NOMBRES_PERMITIDOS}
    if desconocidos:
        raise VerificacionInvalida(f"{nombre} usa nombres no permitidos: {', '.join(sorted(desconocidos))}. "
                                   f"Las variables son letras sueltas (x, y…) y las funciones: {', '.join(sorted(_FUNCIONES))}.")
    return texto


def _leer(texto: str, nombre: str):
    """Lee Y ejecuta la expresión (un `solve(...)` se ejecuta al leerlo): debe llamarse dentro de `_con_tiempo_limite`."""
    texto = _revisar_texto(texto, nombre)
    try:
        valor = parse_expr(texto, local_dict=dict(_FUNCIONES, **_SIMBOLOS), global_dict=_GLOBALES, transformations=_TRANSFORMACIONES)
    except Exception as exc:  # noqa: BLE001 - cualquier error de lectura es un rechazo con motivo
        raise VerificacionInvalida(f"{nombre} no se pudo leer como expresión matemática ({type(exc).__name__}). Usa * para multiplicar y ** para potencias.") from exc
    if isinstance(valor, set):
        valor = FiniteSet(*valor)
    if isinstance(valor, sympy.Basic) and sympy.count_ops(valor) > MAX_OPERACIONES:
        raise VerificacionInvalida(f"{nombre} es demasiado complejo.")
    return _normalizar(valor)


def _normalizar(valor):
    """Lleva el resultado de un cálculo a algo comparable: expresión, Tuple (puntos y soluciones) o FiniteSet (conjuntos)."""
    if isinstance(valor, dict):                       # solve([...], [x, y]) → {x: 2, y: 4}
        return Tuple(*[_normalizar(valor[k]) for k in sorted(valor, key=str)])
    if isinstance(valor, (list, tuple)):
        if valor and all(isinstance(v, (tuple, sympy.Tuple)) for v in valor) and len(valor) == 1:
            return _normalizar(tuple(valor[0]))        # solve devuelve [(2, 4)]
        return FiniteSet(*[_normalizar(v) for v in valor]) if isinstance(valor, list) else Tuple(*[_normalizar(v) for v in valor])
    if isinstance(valor, sympy.Tuple):
        return Tuple(*[_normalizar(v) for v in valor])
    if isinstance(valor, FiniteSet):
        return FiniteSet(*[_normalizar(v) for v in valor])
    return sympy.simplify(sympy.sympify(valor))


def _con_tiempo_limite(funcion, *args):
    resultado: dict = {}

    def trabajo():
        try:
            resultado["valor"] = funcion(*args)
        except Exception as exc:  # noqa: BLE001
            resultado["error"] = exc

    hilo = threading.Thread(target=trabajo, daemon=True)
    hilo.start()
    hilo.join(TIEMPO_LIMITE_SEG)
    if hilo.is_alive():
        raise VerificacionInvalida("El cálculo es demasiado pesado o no termina: usa una expresión más simple.")
    if "error" in resultado:
        exc = resultado["error"]
        if isinstance(exc, VerificacionInvalida):
            raise exc
        raise VerificacionInvalida(f"El cálculo no se pudo realizar ({type(exc).__name__}).") from exc
    return resultado["valor"]


def _iguales(a, b) -> bool:
    """¿Son matemáticamente iguales? Para expresiones: a − b se simplifica a cero; para puntos y conjuntos, elemento a elemento."""
    if isinstance(a, (Tuple, FiniteSet)) or isinstance(b, (Tuple, FiniteSet)):
        if type(a) is not type(b) or len(a) != len(b):
            return False
        if isinstance(a, Tuple):
            return all(_iguales(x, y) for x, y in zip(a, b))
        return all(any(_iguales(x, y) for y in b) for x in a)
    try:
        return bool(sympy.simplify(a - b) == 0)
    except Exception:  # noqa: BLE001
        return False


def calcular(expresion: str):
    """Ejecuta el `calculo_simbolico` de la IA y devuelve su resultado normalizado."""
    return _con_tiempo_limite(_leer, expresion, "'calculo_simbolico'")


def verificar_alternativas(calculo_simbolico: Any, alternativas_sympy: Any, indice_correcta: int, total: int = 4) -> None:
    """Comprueba que el cálculo da la alternativa marcada y ninguna otra. Lanza VerificacionInvalida con el motivo."""
    if not isinstance(alternativas_sympy, list) or len(alternativas_sympy) != total:
        raise VerificacionInvalida(f"'alternativas_sympy' debe ser una lista con {total} elementos, uno por alternativa (null si no se puede escribir).")
    resultado = calcular(calculo_simbolico)
    leidas: list[Any] = []
    for i, texto in enumerate(alternativas_sympy):
        letra = "ABCD"[i]
        if texto is None:
            if i == indice_correcta:
                raise VerificacionInvalida(f"La alternativa correcta ({letra}) debe poder escribirse en 'alternativas_sympy'.")
            leidas.append(None)
            continue
        leidas.append(_con_tiempo_limite(_leer, texto, f"'alternativas_sympy' de la alternativa {letra}"))
    if not _iguales(resultado, leidas[indice_correcta]):
        raise VerificacionInvalida(f"El cálculo da {resultado} pero la alternativa marcada como correcta ({'ABCD'[indice_correcta]}) es {leidas[indice_correcta]}.")
    for i, otra in enumerate(leidas):
        if i != indice_correcta and otra is not None and _iguales(resultado, otra):
            raise VerificacionInvalida(f"La alternativa {'ABCD'[i]} también es correcta (equivale a la respuesta): cámbiala por un error típico.")
