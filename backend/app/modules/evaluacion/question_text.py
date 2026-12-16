# app/modules/evaluacion/question_text.py
import re
from pylatexenc.latex2text import LatexNodes2Text

_converter = LatexNodes2Text(math_mode="text", fill_text=False)
_PLACEHOLDER_DOLLAR, _PLACEHOLDER_PERCENT, _PLACEHOLDER_HASH, _PLACEHOLDER_AMP, _PLACEHOLDER_USCORE = "\x00D\x00", "\x00P\x00", "\x00H\x00", "\x00A\x00", "\x00U\x00"

def _protect_literals(text):
    text = text.replace(r"\$", _PLACEHOLDER_DOLLAR).replace(r"\%", _PLACEHOLDER_PERCENT).replace(r"\#", _PLACEHOLDER_HASH).replace(r"\&", _PLACEHOLDER_AMP).replace(r"\_", _PLACEHOLDER_USCORE)
    text = re.sub(r"(?<!\\)%", _PLACEHOLDER_PERCENT, text)
    if text.count("$") % 2 != 0:
        text = text.replace("$", _PLACEHOLDER_DOLLAR)
    return text

def _restore_literals(text):
    return text.replace(_PLACEHOLDER_DOLLAR, "$").replace(_PLACEHOLDER_PERCENT, "%").replace(_PLACEHOLDER_HASH, "#").replace(_PLACEHOLDER_AMP, "&").replace(_PLACEHOLDER_USCORE, "_")

def _clean_sqrt(text):
    def _replace(m):
        inner = m.group(1)
        return f"√{inner}" if re.fullmatch(r"[a-zA-Z0-9.,\-]+", inner) else f"√({inner})"
    return re.sub(r"√\(([^()]+)\)", _replace, text)

_FRAC = re.compile(r"\\d?frac(?![a-zA-Z])")
_NUM_SIMPLE = re.compile(r"-?[\w.,^]+")
_DEN_SIMPLE = re.compile(r"[0-9.,]+|[A-Za-z]")

def _grupo_llaves(text, i):
    """Contenido y posición siguiente del grupo {…} que empieza en i (ignora espacios previos); None si no hay."""
    while i < len(text) and text[i] == " ":
        i += 1
    if i >= len(text) or text[i] != "{":
        return None
    profundidad = 0
    for j in range(i, len(text)):
        if text[j] == "{":
            profundidad += 1
        elif text[j] == "}":
            profundidad -= 1
            if profundidad == 0:
                return text[i + 1:j], j + 1
    return None

def _aplanar_fracciones(text):
    """\\frac{a}{b} -> a/b, con paréntesis solo donde la barra sería ambigua: (x^2-9)/(x+3), 6x^2/(9x).
    El juego muestra texto plano, que no puede apilar el numerador sobre el denominador como la web."""
    m = _FRAC.search(text)
    if not m:
        return text
    num = _grupo_llaves(text, m.end())
    den = _grupo_llaves(text, num[1]) if num else None
    if not num or not den:
        return text
    a, b = _aplanar_fracciones(num[0]).strip(), _aplanar_fracciones(den[0]).strip()
    a = a if _NUM_SIMPLE.fullmatch(a) else f"({a})"
    b = b if _DEN_SIMPLE.fullmatch(b) else f"({b})"
    return _aplanar_fracciones(text[:m.start()] + f"{a}/{b}" + text[den[1]:])

def latex_to_plain_text(value):
    if not value: return ""
    try:
        result = _converter.latex_to_text(_protect_literals(_aplanar_fracciones(value.strip())))
        result = _restore_literals(result)
        result = _clean_sqrt(result)
        return re.sub(r" {2,}", " ", re.sub(r"\n{3,}", "\n\n", result)).strip()
    except Exception:
        return value.strip()
