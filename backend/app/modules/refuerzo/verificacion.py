# app/modules/refuerzo/verificacion.py
# Validación y verificación de los ejercicios que genera la IA. Todo es puro (sin base de datos ni IA) y se prueba aparte.
#
# La IA puede equivocarse en matemática, así que no se le cree: cada ejercicio debe tener estructura correcta, una sola
# alternativa correcta, y —cuando la respuesta es numérica— el resultado de su `calculo` se recalcula aquí y debe
# coincidir con la alternativa marcada y con ninguna otra.
from __future__ import annotations

import ast
import math
import re
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any

from app.modules.ia.lenguaje import encontrar_jerga
from app.modules.ia.validator import extraer_numeros_normalizados
from app.modules.refuerzo.verificacion_simbolica import VerificacionInvalida, verificar_alternativas

LETRAS = "ABCD"
N_ALTERNATIVAS = 4
MAX_ENUNCIADO = 700
MAX_ALTERNATIVA = 120
MIN_PASOS, MAX_PASOS = 2, 8
MAX_PASO = 320
MAX_PALABRAS_PASO = 45
MAX_LARGO_EXPRESION = 200
MAX_NODOS_EXPRESION = 60
MAX_BITS_POTENCIA = 4096


class EjercicioInvalido(ValueError):
    """El ejercicio no sirve; el mensaje explica por qué y se le muestra a la IA en el reintento."""


# ============================================================================
# Evaluador seguro de expresiones aritméticas
# ============================================================================

class ExpresionInvalida(ValueError):
    pass


def _numero(valor) -> Fraction | float:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ExpresionInvalida("Solo se permiten números.")
    return Fraction(str(valor)) if isinstance(valor, float) else Fraction(valor)


def _potencia(base, exponente):
    if isinstance(base, float) or isinstance(exponente, float) or exponente.denominator != 1:
        raise ExpresionInvalida("Las potencias deben tener exponente entero.")
    e = int(exponente)
    if abs(e) > 100:
        raise ExpresionInvalida("Exponente demasiado grande.")
    if base == 0 and e < 0:
        raise ExpresionInvalida("División por cero.")
    # Evita que 10**10**100 cuelgue el servidor: se estima el tamaño del resultado antes de calcularlo.
    bits = max(abs(base.numerator).bit_length(), base.denominator.bit_length()) * abs(e)
    if bits > MAX_BITS_POTENCIA:
        raise ExpresionInvalida("Potencia demasiado grande.")
    return base ** e


def _evaluar(nodo: ast.AST, contador: list[int]):
    contador[0] += 1
    if contador[0] > MAX_NODOS_EXPRESION:
        raise ExpresionInvalida("Expresión demasiado larga.")
    if isinstance(nodo, ast.Expression):
        return _evaluar(nodo.body, contador)
    if isinstance(nodo, ast.Constant):
        return _numero(nodo.value)
    if isinstance(nodo, ast.UnaryOp) and isinstance(nodo.op, (ast.UAdd, ast.USub)):
        valor = _evaluar(nodo.operand, contador)
        return valor if isinstance(nodo.op, ast.UAdd) else -valor
    if isinstance(nodo, ast.BinOp) and isinstance(nodo.op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow)):
        a, b = _evaluar(nodo.left, contador), _evaluar(nodo.right, contador)
        if isinstance(nodo.op, ast.Pow):
            return _potencia(Fraction(a) if not isinstance(a, float) else a, Fraction(b) if not isinstance(b, float) else b)
        if isinstance(nodo.op, ast.Div) and b == 0:
            raise ExpresionInvalida("División por cero.")
        return {ast.Add: lambda: a + b, ast.Sub: lambda: a - b, ast.Mult: lambda: a * b, ast.Div: lambda: a / b}[type(nodo.op)]()
    if isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Name) and nodo.func.id == "sqrt" \
            and len(nodo.args) == 1 and not nodo.keywords:
        valor = _evaluar(nodo.args[0], contador)
        if valor < 0:
            raise ExpresionInvalida("Raíz de un número negativo.")
        return math.sqrt(valor)
    raise ExpresionInvalida("La expresión usa algo que no está permitido.")


def evaluar_expresion(expresion: str) -> Fraction | float:
    """Evalúa una expresión aritmética. Permite + − × ÷ ^ ** , paréntesis y sqrt(); nada más (ni nombres ni llamadas)."""
    if not isinstance(expresion, str) or not expresion.strip():
        raise ExpresionInvalida("Expresión vacía.")
    if len(expresion) > MAX_LARGO_EXPRESION:
        raise ExpresionInvalida("Expresión demasiado larga.")
    texto = expresion.strip().replace("^", "**").replace("×", "*").replace("÷", "/").replace("−", "-")
    try:
        arbol = ast.parse(texto, mode="eval")
    except SyntaxError as exc:
        raise ExpresionInvalida(f"Expresión mal escrita: {exc.msg}.") from exc
    return _evaluar(arbol, [0])


# ============================================================================
# Lectura numérica de una alternativa
# ============================================================================

_FRACCION = re.compile(r"^\\d?frac\{\s*(-?\d+(?:[.,]\d+)?)\s*\}\{\s*(\d+(?:[.,]\d+)?)\s*\}$")
_SIMPLE = re.compile(r"^(-?)(\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?)$")


def _limpiar_alternativa(texto: str) -> str:
    t = texto.replace(r"\$", "").replace("$", "").replace(r"\%", "").replace("%", "")
    t = t.replace("{,}", ",").replace(r"\,", "").replace(r"\ ", " ").replace(r"\!", "")
    t = re.sub(r"\\(?:mathrm|text)\{([^}]*)\}", r"\1", t)
    return t.strip()


def _a_fraccion(token: str) -> Fraction:
    """'1.234,5' (miles con punto, coma decimal) o '12,5' o '12.5' → Fraction."""
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", token):
        token = token.replace(".", "")
    return Fraction(token.replace(",", "."))


def numero_de_alternativa(texto: str) -> tuple[Fraction, int] | None:
    """(valor, decimales mostrados) si la alternativa es un número —con o sin signo de moneda, porcentaje o unidad—;
    None si es una expresión algebraica u otra cosa."""
    t = _limpiar_alternativa(texto or "")
    if not t:
        return None
    m = _FRACCION.match(t)
    if m:
        den = _a_fraccion(m.group(2))
        return (_a_fraccion(m.group(1)) / den, 0) if den != 0 else None
    # número seguido, como mucho, por palabras de unidad ("24 minutos")
    partes = t.split()
    if not partes:
        return None
    if any(re.search(r"[\\^_{}=+*/()]|sqrt", p) for p in partes):
        return None
    m = _SIMPLE.match(partes[0])
    if not m or not all(re.fullmatch(r"[A-Za-zÁÉÍÓÚáéíóúñÑ./]+", p) for p in partes[1:]):
        return None
    valor = _a_fraccion(m.group(2))
    decimales = len(m.group(2).split(",")[1]) if "," in m.group(2) else (len(m.group(2).split(".")[1]) if "." in m.group(2) and not re.fullmatch(r"\d{1,3}(?:\.\d{3})+", m.group(2)) else 0)
    return (-valor if m.group(1) else valor), decimales


def coincide(resultado: Fraction | float, alternativa: str) -> bool:
    """¿El resultado calculado es el número que muestra la alternativa (respetando el redondeo que ella muestra)?"""
    leido = numero_de_alternativa(alternativa)
    if leido is None:
        return False
    valor, decimales = leido
    r = float(resultado)
    return abs(r - float(valor)) <= 1e-9 * max(1.0, abs(r)) or abs(round(r, decimales) - float(valor)) <= 1e-9


# ============================================================================
# Formato compatible con math-text (KaTeX)
# ============================================================================

_SEGMENTO_MATEMATICO = re.compile(r"(?<!\\)\$\$(.+?)(?<!\\)\$\$|(?<!\\)\$(.+?)(?<!\\)\$", re.S)


def delimitadores_balanceados(texto: str) -> bool:
    """Los `$` sin escapar deben venir en pares; el dinero se escribe `\\$`."""
    sin_escapados = texto.replace(r"\$", "")
    return sin_escapados.replace("$$", "").count("$") % 2 == 0


def _sin_formulas(texto: str) -> str:
    return _SEGMENTO_MATEMATICO.sub(" ", texto)


def dinero_sin_escapar(texto: str) -> bool:
    """Heurística: dos montos como `$20 y $50` sin escapar se leerían como una fórmula con texto adentro."""
    for m in _SEGMENTO_MATEMATICO.finditer(texto):
        interior = m.group(1) or m.group(2) or ""
        interior = re.sub(r"\\(?:text|mathrm)\{[^}]*\}", " ", interior)
        interior = re.sub(r"\\[A-Za-z]+", " ", interior)
        # En una fórmula real casi no hay palabras (sin, cos y log tienen 3 letras): una de 4+ letras, o dos de 3+, es texto.
        palabras = re.findall(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]{3,}", interior)
        if len(palabras) >= 2 or any(len(w) >= 4 for w in palabras):
            return True
    return False


def _palabras(texto: str) -> int:
    return len(_sin_formulas(texto).split())


def numeros_de(texto: str) -> list[str]:
    return extraer_numeros_normalizados((texto or "").replace("{,}", ","))


def _normalizar_alternativa(texto: str) -> str:
    return re.sub(r"[\s$]|\\[,!; ]|\\\$", "", (texto or "").lower())


# ============================================================================
# «Mismo tipo de ejercicio»: comparación del esqueleto matemático
# ============================================================================

def _formulas(texto: str) -> list[str]:
    return [(m.group(1) or m.group(2) or "") for m in _SEGMENTO_MATEMATICO.finditer(texto or "")]


def tipo_de_alternativa(texto: str) -> str:
    """Forma de una alternativa: numero, punto, conjunto, funcion, ecuacion o expresion."""
    if numero_de_alternativa(texto) is not None:
        return "numero"
    interior = " ".join(_formulas(texto)) or _limpiar_alternativa(texto or "")
    if "\\{" in interior or re.search(r"\{[^{}]*,[^{}]*\}", interior):
        return "conjunto"
    if re.fullmatch(r"\s*\(\s*[^(),]+,\s*[^(),]+\s*\)\s*", re.sub(r"\\[ ,;!]", " ", interior)):
        return "punto"
    if re.search(r"[fgh]\s*\(\s*[a-z]\s*\)\s*=", interior):
        return "funcion"
    return "ecuacion" if "=" in interior else "expresion"


def _relaciones(mate: str) -> frozenset[str]:
    """Relaciones presentes en las fórmulas: ≠, ≤, ≥, = , <, >."""
    encontradas = set()
    for nombre, patron in (("neq", r"\\neq?\b"), ("leq", r"\\le(?:q)?\b"), ("geq", r"\\ge(?:q)?\b")):
        if re.search(patron, mate):
            encontradas.add(nombre)
    resto = re.sub(r"\\[A-Za-z]+", " ", mate)
    for simbolo, nombre in (("=", "eq"), ("<", "lt"), (">", "gt")):
        if simbolo in resto:
            encontradas.add(nombre)
    return frozenset(encontradas)


def esqueleto(enunciado: str) -> dict:
    """Rasgos del enunciado que definen el TIPO de ejercicio y no cambian cuando solo cambian números y contexto."""
    mate = " ".join(_formulas(enunciado))
    return dict(fraccion=bool(re.search(r"\\[dt]?frac", mate)), raiz="\\sqrt" in mate, potencia="^" in mate,
                relaciones=_relaciones(mate), formulas=len(_formulas(enunciado)))


def comparar_con_original(nuevo: str, original: str, tipo_nuevo: str, tipo_original: str) -> str | None:
    """None si es el mismo tipo de ejercicio; si no, qué cambió (se le muestra a la IA para que lo corrija)."""
    a, b = esqueleto(original), esqueleto(nuevo)
    base = "No es el mismo tipo de ejercicio que la pregunta original: "
    for rasgo, nombre in (("fraccion", "fracciones"), ("raiz", "raíces"), ("potencia", "potencias")):
        if a[rasgo] != b[rasgo]:
            return base + (f"tu enunciado usa {nombre} y el original no." if b[rasgo] else f"el original usa {nombre} y tu enunciado no.") + " Conserva la misma forma de enunciado."
    if a["relaciones"] != b["relaciones"]:
        return base + "cambian las relaciones del enunciado (=, ≠, ≤…). Conserva la misma forma de enunciado."
    if abs(a["formulas"] - b["formulas"]) > 2:
        return base + "la cantidad de expresiones matemáticas del enunciado es muy distinta. Conserva la misma forma de enunciado."
    if tipo_nuevo != tipo_original:
        return base + f"las alternativas del original son de tipo «{tipo_original}» y las tuyas de tipo «{tipo_nuevo}»."
    return None


# ============================================================================
# Ejercicio completo
# ============================================================================

@dataclass
class EjercicioValidado:
    enunciado: str
    alternativas: list[dict]
    pasos: list[str]
    verificado_numericamente: bool = False
    advertencias: list[str] = field(default_factory=list)


def validar_ejercicio(crudo: Any, *, enunciado_original: str, alternativas_original: list[str] | None = None,
                      pasos_modelo: int | None = None, exigir_verificacion: bool = False) -> EjercicioValidado:
    """Valida un ejercicio crudo de la IA frente al enunciado de la pregunta original en que se basa.

    El tema y la pregunta de origen los fija el sistema por ranura, no la IA. Lanza EjercicioInvalido con un mensaje
    que explica el problema (sirve para el reintento).
    """
    if not isinstance(crudo, dict):
        raise EjercicioInvalido("Un ejercicio no es un objeto.")
    enunciado, alternativas, pasos = crudo.get("enunciado"), crudo.get("alternativas"), crudo.get("pasos")
    letra, calculo = crudo.get("correcta"), crudo.get("calculo")
    calculo_simbolico, alternativas_sympy = crudo.get("calculo_simbolico"), crudo.get("alternativas_sympy")

    if not isinstance(enunciado, str) or not enunciado.strip() or len(enunciado.strip()) > MAX_ENUNCIADO:
        raise EjercicioInvalido(f"El enunciado está vacío o tiene más de {MAX_ENUNCIADO} caracteres.")
    enunciado = enunciado.strip()
    if not isinstance(alternativas, list) or len(alternativas) != N_ALTERNATIVAS or \
            not all(isinstance(a, str) and a.strip() and len(a.strip()) <= MAX_ALTERNATIVA for a in alternativas):
        raise EjercicioInvalido(f"Debe haber exactamente {N_ALTERNATIVAS} alternativas de texto (máximo {MAX_ALTERNATIVA} caracteres cada una).")
    alternativas = [a.strip() for a in alternativas]
    if len({_normalizar_alternativa(a) for a in alternativas}) != N_ALTERNATIVAS:
        raise EjercicioInvalido("Hay alternativas repetidas.")
    if not isinstance(letra, str) or letra.strip().upper() not in LETRAS:
        raise EjercicioInvalido(f"'correcta' debe ser una de las letras {', '.join(LETRAS)}.")
    indice = LETRAS.index(letra.strip().upper())
    if not isinstance(pasos, list) or not (MIN_PASOS <= len(pasos) <= MAX_PASOS) or \
            not all(isinstance(p, str) and p.strip() and len(p.strip()) <= MAX_PASO for p in pasos):
        raise EjercicioInvalido(f"La resolución debe tener entre {MIN_PASOS} y {MAX_PASOS} pasos de texto (máximo {MAX_PASO} caracteres cada uno).")
    pasos = [p.strip() for p in pasos]

    for nombre, texto in (("el enunciado", enunciado), *[(f"la alternativa {LETRAS[i]}", a) for i, a in enumerate(alternativas)],
                          *[(f"el paso {i + 1}", p) for i, p in enumerate(pasos)]):
        if not delimitadores_balanceados(texto):
            raise EjercicioInvalido(f"En {nombre} hay un «$» sin pareja. El dinero se escribe \\$ y las fórmulas van entre $…$.")
        if dinero_sin_escapar(texto):
            raise EjercicioInvalido(f"En {nombre} parece haber montos de dinero sin escapar (\\$) que se leerían como una fórmula.")

    jerga = encontrar_jerga(" ".join([enunciado, *pasos]))
    if jerga:
        raise EjercicioInvalido("Usa lenguaje técnico que el estudiante no conoce: " + ", ".join(jerga) + ".")
    for i, p in enumerate(pasos, start=1):
        if _palabras(p) > MAX_PALABRAS_PASO:
            raise EjercicioInvalido(f"El paso {i} es demasiado largo: divídelo en pasos más cortos.")

    if _normalizar_alternativa(enunciado) == _normalizar_alternativa(enunciado_original or ""):
        raise EjercicioInvalido("El enunciado es idéntico al de la pregunta original: debe ser un ejercicio nuevo.")
    nums_original = set(numeros_de(enunciado_original or ""))
    if nums_original and set(numeros_de(enunciado)) == nums_original:
        raise EjercicioInvalido("Usa exactamente los mismos números que la pregunta original: cambia los números.")

    # Mismo tipo de ejercicio que la pregunta original (y, si hay modelo de resolución, una cantidad parecida de pasos).
    if alternativas_original:
        motivo = comparar_con_original(enunciado, enunciado_original or "", tipo_de_alternativa(alternativas[indice]),
                                       tipo_de_alternativa(alternativas_original[0]))
        if motivo:
            raise EjercicioInvalido(motivo)
    if pasos_modelo and abs(len(pasos) - pasos_modelo) > 2:
        raise EjercicioInvalido(f"La resolución del modelo tiene {pasos_modelo} pasos y la tuya {len(pasos)}: sigue la misma estructura de pasos (±2).")

    verificado, advertencias = False, []
    correcta = alternativas[indice]
    if numero_de_alternativa(correcta) is not None:
        if not isinstance(calculo, str) or not calculo.strip():
            raise EjercicioInvalido("La respuesta es numérica: falta 'calculo', la expresión aritmética que da el resultado.")
        try:
            resultado = evaluar_expresion(calculo)
        except ExpresionInvalida as exc:
            raise EjercicioInvalido(f"'calculo' no se pudo evaluar: {exc}") from exc
        if not coincide(resultado, correcta):
            raise EjercicioInvalido(f"El cálculo da {float(resultado):g} pero la alternativa marcada como correcta es «{correcta}».")
        otras = [a for i, a in enumerate(alternativas) if i != indice and coincide(resultado, a)]
        if otras:
            raise EjercicioInvalido(f"Hay otra alternativa que también es correcta: «{otras[0]}».")
        ultimo = numeros_de(pasos[-1])
        esperado = numeros_de(correcta)
        if esperado and not set(esperado) & set(ultimo):
            raise EjercicioInvalido("El último paso debe concluir con el resultado de la alternativa correcta.")
        verificado = True
    elif calculo_simbolico is not None or alternativas_sympy is not None:
        try:
            verificar_alternativas(calculo_simbolico, alternativas_sympy, indice, N_ALTERNATIVAS)
        except VerificacionInvalida as exc:
            raise EjercicioInvalido(f"No se pudo verificar la respuesta algebraica: {exc}") from exc
        verificado = True
    elif exigir_verificacion:
        raise EjercicioInvalido("La respuesta no es numérica: falta 'calculo_simbolico' (cómo se calcula la respuesta con sympy) y "
                                "'alternativas_sympy' (las 4 alternativas escritas para verificarlas).")
    else:
        advertencias.append("La respuesta no es numérica: no se pudo recalcular.")

    return EjercicioValidado(
        enunciado=enunciado, alternativas=[dict(texto=a, es_correcta=(i == indice)) for i, a in enumerate(alternativas)],
        pasos=pasos, verificado_numericamente=verificado, advertencias=advertencias)
