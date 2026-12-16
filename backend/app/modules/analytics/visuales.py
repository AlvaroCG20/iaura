"""Gráficos por plantilla para las recomendaciones (etapa 3).

Reglas:
- La **plantilla se decide por OA** con una tabla fija; la IA no elige ni describe gráficos.
- Los datos se toman **del enunciado original** de la pregunta (las ecuaciones entre `$…$`) y se recalculan con sympy.
  Si algo no se puede leer, no es lineal, no coincide con la respuesta correcta o la pregunta fue contextualizada,
  no hay gráfico (`None`): es mejor no dibujar que dibujar algo dudoso.
- Plantillas: `plano_rectas` (OA 4 sistemas 2x2 y OA 5 relaciones lineales) y `area_factorizacion` (OA 3: trinomios x²+bx+c con raíces enteras positivas).
"""
from __future__ import annotations

import re
import unicodedata

import sympy
from sympy import Rational, Symbol

from app.modules.refuerzo.verificacion_simbolica import VerificacionInvalida, calcular

PLANTILLA_POR_OA = {"OA 3": "area_factorizacion", "OA 4": "plano_rectas", "OA 5": "plano_rectas"}

_X, _Y = Symbol("x"), Symbol("y")
_SEGMENTO = re.compile(r"(?<!\\)\$(.+?)(?<!\\)\$", re.S)
_FRACCION = re.compile(r"\\[dt]?frac\{([^{}]*)\}\{([^{}]*)\}")
_LADO_FUNCION = re.compile(r"^\s*[fgh]\s*\(\s*x\s*\)\s*=")
_NUMERO = re.compile(r"(?<![\w.])-?\d+(?:[.,]\d+)?(?:/\d+)?")
_NO_CONTINUA = re.compile(r"dominio|recorrido|\\\{|\\begin", re.I)


def plantilla_de(codigos_oa: list[str], niveles: list[str | None] | None = None) -> str | None:
    """Plantilla de gráfico según los OA de la pregunta. La tabla es de **1º Medio**: los códigos se repiten entre
    cursos, así que si se conoce el nivel de un OA y no es 1º, se ignora (sin nivel conocido se mantiene lo de antes)."""
    for i, codigo in enumerate(codigos_oa):
        nivel = niveles[i] if niveles and i < len(niveles) else None
        if nivel and not nivel.strip().startswith("1"):
            continue
        if codigo in PLANTILLA_POR_OA:
            return PLANTILLA_POR_OA[codigo]
    return None


def _sin_acentos(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")


def _a_sympy(latex: str, igualdad: bool = True) -> str | None:
    """LaTeX sencillo → texto que sympy puede leer. None si hay algo que no se entiende."""
    s = latex.strip()
    for basura in ("\\left", "\\right", "\\,", "\\;", "\\!", "\\ ", "\\quad"):
        s = s.replace(basura, " ")
    s = s.replace("\\cdot", "*").replace("\\times", "*")
    for _ in range(3):
        s = _FRACCION.sub(lambda m: f"(({m.group(1)})/({m.group(2)}))", s)
    s = s.replace("{", "(").replace("}", ")")
    s = _LADO_FUNCION.sub("y =", s)
    if "\\" in s or (s.count("=") != 1 if igualdad else "=" in s) or "," in s or re.search(r"[A-Za-z]", re.sub(r"[xy]", "", s)):
        return None
    s = re.sub(r"(?<=\d)\s*(?=[xy(])", "*", s)
    s = re.sub(r"(?<=[xy)])\s*(?=[\d(xy])", "*", s)
    return s


def _recta(latex: str) -> dict | None:
    """{'a','b','c'} (Rational) de `a·x + b·y = c`, verificada como expresión lineal por sympy."""
    texto = _a_sympy(latex)
    if texto is None:
        return None
    izquierda, derecha = texto.split("=")
    try:
        expresion = calcular(f"expand(({izquierda})-({derecha}))")
        polinomio = sympy.Poly(expresion, _X, _Y)
    except (VerificacionInvalida, sympy.PolynomialError):
        return None
    if polinomio.total_degree() != 1:
        return None
    a, b, c0 = (polinomio.coeff_monomial(m) for m in (_X, _Y, 1))
    if not all(isinstance(v, (sympy.Integer, sympy.Rational)) for v in (a, b, c0)) or (a == 0 and b == 0):
        return None
    return dict(a=Rational(a), b=Rational(b), c=Rational(-c0), ecuacion=latex.strip())


def _numeros(texto: str | None) -> list[Rational]:
    valores = []
    for crudo in _NUMERO.findall((texto or "").replace("\\", " ").replace("−", "-")):
        try:
            valores.append(Rational(crudo.replace(",", ".")))
        except (ValueError, TypeError, ZeroDivisionError):
            continue
    return valores


def _texto(valor: Rational) -> str:
    return str(valor.p) if valor.q == 1 else f"{valor.p}/{valor.q}"


def _numero_json(valor: Rational) -> float | int:
    return int(valor) if valor.q == 1 else float(valor)


def _relacion(r1: dict, r2: dict) -> tuple[str, tuple[Rational, Rational] | None]:
    det = r1["a"] * r2["b"] - r2["a"] * r1["b"]
    if det != 0:
        punto = ((r1["c"] * r2["b"] - r2["c"] * r1["b"]) / det, (r1["a"] * r2["c"] - r2["a"] * r1["c"]) / det)
        return "se_cortan", punto
    misma = r1["a"] * r2["c"] == r2["a"] * r1["c"] and r1["b"] * r2["c"] == r2["b"] * r1["c"]
    return ("coinciden" if misma else "paralelas"), None


def _intersecta_con_sympy(r1: dict, r2: dict, punto: tuple[Rational, Rational]) -> bool:
    """Segunda opinión: resuelve el sistema con sympy y comprueba que da el mismo punto."""
    def ecuacion(r: dict) -> str:
        return f"Eq(({_texto(r['a'])})*x+({_texto(r['b'])})*y,({_texto(r['c'])}))"
    try:
        resultado = calcular(f"solve([{ecuacion(r1)},{ecuacion(r2)}],[x,y])")
    except VerificacionInvalida:
        return False
    return isinstance(resultado, sympy.Tuple) and len(resultado) == 2 and resultado[0] == punto[0] and resultado[1] == punto[1]


def _concuerda_con_la_respuesta(relacion: str, punto, rectas: list[dict], enunciado: str, correcta: str | None) -> bool:
    """La respuesta correcta de la pregunta debe decir lo mismo que el gráfico; si no se puede comparar, se acepta."""
    if not correcta:
        return True
    palabras = _sin_acentos(correcta)
    numeros = _numeros(correcta)
    if relacion == "se_cortan":
        if "infinit" in palabras or "ninguna" in palabras or "paralel" in palabras:
            return False
        if len(numeros) >= 2:
            return numeros[0] == punto[0] and numeros[1] == punto[1]
        return not numeros or numeros[0] in punto
    if relacion == "paralelas":
        return "infinit" not in palabras
    if relacion == "coinciden":
        return "ninguna" not in palabras and "unica" not in palabras
    if len(rectas) == 1 and rectas[0]["b"] != 0 and re.search(r"pendiente|intercepto", _sin_acentos(enunciado)):
        pendiente, intercepto = -rectas[0]["a"] / rectas[0]["b"], rectas[0]["c"] / rectas[0]["b"]
        return not numeros or (pendiente in numeros and intercepto in numeros)
    return True


def _descripcion(relacion: str | None, rectas: list[dict], punto) -> str:
    if len(rectas) == 1:
        r = rectas[0]
        if r["b"] == 0:
            return f"Recta vertical en x = {_texto(r['c'] / r['a'])}."
        pendiente, intercepto = -r["a"] / r["b"], r["c"] / r["b"]
        return f"Recta con pendiente {_texto(pendiente)} que corta al eje Y en {_texto(intercepto)}."
    if relacion == "se_cortan":
        return f"Las dos rectas se cortan en el punto ({_texto(punto[0])}, {_texto(punto[1])})."
    if relacion == "paralelas":
        return "Las dos rectas son paralelas: nunca se cortan."
    return "Las dos ecuaciones representan la misma recta."


def _expresion(latex: str):
    """Expresión algebraica en x (sympy, expandida) o None."""
    texto = _a_sympy(latex, igualdad=False)
    if texto is None:
        return None
    try:
        return calcular(f"expand({texto})")
    except VerificacionInvalida:
        return None


def _area_factorizacion(enunciado: str, correcta: str | None) -> dict | None:
    """Modelo de área de `x² + bx + c = (x + p)(x + q)` con p, q enteros positivos; solo si la respuesta correcta lo confirma."""
    if "factoriz" not in _sin_acentos(enunciado):
        return None
    segmentos = [s for s in _SEGMENTO.findall(enunciado) if "=" not in s]
    expresion = _expresion(segmentos[0]) if len(segmentos) == 1 else None
    if expresion is None:
        return None
    try:
        polinomio = sympy.Poly(expresion, _X)
    except sympy.PolynomialError:
        return None
    if polinomio.degree() != 2 or polinomio.LC() != 1:
        return None
    b, c = polinomio.coeff_monomial(_X), polinomio.coeff_monomial(1)
    if not (isinstance(b, sympy.Integer) and isinstance(c, sympy.Integer)) or b <= 0 or c <= 0:
        return None
    raiz = sympy.integer_nthroot(int(b * b - 4 * c), 2) if b * b - 4 * c >= 0 else (0, False)
    if not raiz[1]:
        return None
    p, q = (int(b) - raiz[0]) // 2, (int(b) + raiz[0]) // 2
    if p < 1 or sympy.expand((_X + p) * (_X + q) - expresion) != 0:
        return None
    # La alternativa correcta debe ser esa misma factorización (si no se puede leer, no se asegura nada).
    alternativa = _SEGMENTO.findall(correcta or "")
    otra = _expresion(alternativa[0]) if len(alternativa) == 1 else None
    if otra is None or sympy.expand(otra - expresion) != 0:
        return None
    return dict(plantilla="area_factorizacion", p=p, q=q, expresion=segmentos[0].strip(),
                descripcion=f"Un rectángulo de lados (x + {p}) y (x + {q}) se divide en x², {q}x, {p}x y {p * q}; juntas suman x² + {p + q}x + {p * q}.")


def _geometria(v: dict | None):
    if v is not None and v["plantilla"] == "area_factorizacion":
        return (v["p"], v["q"])
    return None if v is None else ([(r["a"], r["b"], r["c"]) for r in v["rectas"]], v["punto"], v["relacion"])


def visual_de_pregunta(enunciado: str, codigos_oa: list[str], correcta: str | None, enunciado_asignado: str | None = None,
                       niveles_oa: list[str | None] | None = None) -> dict | None:
    """Datos del gráfico de una pregunta, o None si no corresponde o no se pudo verificar.

    `enunciado` es el original y `correcta` el texto de la alternativa correcta. Si al estudiante se le entregó una versión
    contextualizada (`enunciado_asignado`), solo hay gráfico cuando esa versión conserva **exactamente las mismas
    ecuaciones**; si el relato cambió los datos o ya no se pueden leer, no se dibuja nada.
    """
    base = _visual_del_enunciado(enunciado, codigos_oa, correcta, niveles_oa)
    if base is None or not enunciado_asignado or enunciado_asignado == enunciado:
        return base
    asignado = _visual_del_enunciado(enunciado_asignado, codigos_oa, None, niveles_oa)
    return base if _geometria(asignado) == _geometria(base) else None


def _visual_del_enunciado(enunciado: str, codigos_oa: list[str], correcta: str | None, niveles_oa: list[str | None] | None = None) -> dict | None:
    plantilla = plantilla_de(codigos_oa, niveles_oa)
    if plantilla == "area_factorizacion":
        return _area_factorizacion(enunciado or "", correcta)
    if plantilla != "plano_rectas" or _NO_CONTINUA.search(enunciado or ""):
        return None
    rectas = []
    for segmento in _SEGMENTO.findall(enunciado or ""):
        if "=" not in segmento:
            continue
        recta = _recta(segmento)
        if recta is None:
            return None
        rectas.append(recta)
    if len(rectas) not in (1, 2):
        return None
    relacion, punto = (None, None) if len(rectas) == 1 else _relacion(*rectas)
    if punto is not None and not _intersecta_con_sympy(rectas[0], rectas[1], punto):
        return None
    if not _concuerda_con_la_respuesta(relacion, punto, rectas, enunciado, correcta):
        return None
    return dict(
        plantilla="plano_rectas",
        rectas=[dict(a=_numero_json(r["a"]), b=_numero_json(r["b"]), c=_numero_json(r["c"]), ecuacion=r["ecuacion"]) for r in rectas],
        punto=None if punto is None else dict(x=_numero_json(punto[0]), y=_numero_json(punto[1])),
        relacion=relacion,
        descripcion=_descripcion(relacion, rectas, punto),
    )
