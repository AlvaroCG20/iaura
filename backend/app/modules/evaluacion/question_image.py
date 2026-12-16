# app/modules/evaluacion/question_image.py
"""Imagen PNG (810×460, fondo transparente, texto blanco) de cada pregunta para el juego.

Recibe el texto con su LaTeX original ($...$) y lo dibuja con el motor de fórmulas de matplotlib (mathtext):
fracciones apiladas, potencias, raíces y símbolos (≠, ×, ·, ±, ≤…) salen como fórmula y no como texto.
Si alguna fórmula no se puede dibujar, la pregunta se dibuja en texto plano (el mismo que viaja en el JSON).
"""
from __future__ import annotations

import re
from hashlib import sha256
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from app.modules.evaluacion.question_text import latex_to_plain_text

matplotlib.rcParams["mathtext.fontset"] = "dejavusans"

_BASE_DIR      = Path(__file__).resolve().parents[3]
_QUESTIONS_DIR = _BASE_DIR / "static" / "preguntas"
_RENDERER_VERSION = "v7"

_IMG_W_PX = 810
_IMG_H_PX = 460
_DPI      = 96

_FONT_SIZES     = [22, 20, 18, 16, 14, 12, 10, 9, 8]
_LINE_SPACING   = 1.6
_MARGIN_X_FRAC  = 0.05
_MARGIN_Y_FRAC  = 0.06
_FORMULA_PAD_PX = 10         # aire extra para las líneas que llevan fracciones o raíces

_USABLE_W_PX = _IMG_W_PX * (1 - 2 * _MARGIN_X_FRAC)
_USABLE_H_PX = _IMG_H_PX * (1 - 2 * _MARGIN_Y_FRAC)

_FONT_FAMILY = "DejaVu Sans"
_LABELS      = ["A", "B", "C", "D", "E", "F", "G", "H"]

_DOLLAR = "\x00D\x00"
_TOKEN  = re.compile(r"(?:\$[^$]*\$|\S)+")            # palabra; una fórmula $...$ nunca se parte aunque tenga espacios
_RELATION_MINUS = re.compile(r"(\\neq|\\ne|\\leq|\\le|\\geq|\\ge|=|<|>)\s*-")


def _math_span(m: re.Match) -> str:
    inner = m.group(1).strip()
    inner = _RELATION_MINUS.sub(r"\1 {-}", inner)              # «x ≠ −3»: el menos es de signo, no de resta
    inner = inner.replace("\\tfrac", "\\dfrac").replace("\\text{", "\\mathrm{").replace("\\textbf{", "\\mathbf{")
    inner = inner.replace("\\%", "%").replace("\\\\", " ")
    return f"${inner}$"


def _to_mathtext(value: str) -> str:
    """LaTeX del enunciado -> cadena que entiende matplotlib (texto con fórmulas entre $...$)."""
    text = (value or "").strip().replace("\\$", _DOLLAR)
    if text.count("$") % 2:
        text = text.replace("$", _DOLLAR)                      # un $ suelto es un signo de pesos, no una fórmula
    text = re.sub(r"\$([^$]*)\$", _math_span, text)
    text = text.replace("\\%", "%").replace("\\#", "#").replace("\\&", "&").replace("\\_", "_")
    return text.replace(_DOLLAR, "\\$")


def _make_measure_fig():
    fig = plt.figure(figsize=(_IMG_W_PX / _DPI, _IMG_H_PX / _DPI), dpi=_DPI)
    fig.patch.set_facecolor("none")
    return fig, fig.canvas.get_renderer()


class _Medidor:
    """Mide texto con fórmulas (con caché: una misma palabra se mide muchas veces al ajustar el tamaño)."""

    def __init__(self, fig, renderer):
        self.fig, self.renderer, self._cache = fig, renderer, {}

    def medir(self, text, fontsize, bold):
        clave = (text, fontsize, bold)
        if clave not in self._cache:
            t = self.fig.text(0, 0, text, fontsize=fontsize, fontweight="bold" if bold else "normal", fontfamily=_FONT_FAMILY)
            bb = t.get_window_extent(renderer=self.renderer)
            t.remove()
            self._cache[clave] = (bb.width, bb.height)
        return self._cache[clave]


def _wrap_line(medidor, text, fontsize, bold, max_width_px):
    words = _TOKEN.findall(text)
    if not words:
        return [""]
    lines, current = [], words[0]
    for word in words[1:]:
        candidate = current + " " + word
        if medidor.medir(candidate, fontsize, bold)[0] <= max_width_px:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def _line_height_px(fontsize):
    return fontsize * _LINE_SPACING * (_DPI / 72.0)


def _alto(medidor, text, fontsize, bold):
    """Alto de la línea: el normal, o más si lleva una fracción o raíz que lo necesite."""
    base = _line_height_px(fontsize)
    if "$" not in text:
        return base
    return max(base, medidor.medir(text, fontsize, bold)[1] + _FORMULA_PAD_PX)


def _build_lines(medidor, enunciado, alternativas, fontsize, max_width_px):
    """Líneas como (texto, negrita, sangría_px, alto_px)."""
    result = []
    for line in _wrap_line(medidor, enunciado or "Sin enunciado", fontsize, True, max_width_px):
        result.append((line, True, 0.0, _alto(medidor, line, fontsize, True)))
    if alternativas:
        result.append(("", False, 0.0, _line_height_px(fontsize)))
    for i, alt in enumerate(alternativas):
        prefix = f"{_LABELS[i] if i < len(_LABELS) else i + 1})  "
        prefix_w = medidor.medir(prefix + "x", fontsize, False)[0] - medidor.medir("x", fontsize, False)[0]
        for j, part in enumerate(_wrap_line(medidor, alt or "", fontsize, False, max_width_px - prefix_w)):
            line = f"{prefix}{part}" if j == 0 else part
            result.append((line, False, 0.0 if j == 0 else prefix_w, _alto(medidor, line, fontsize, False)))
    return result


def _choose_fontsize(enunciado, alternativas):
    fig, renderer = _make_measure_fig()
    try:
        medidor = _Medidor(fig, renderer)
        for fs in _FONT_SIZES:
            lines = _build_lines(medidor, enunciado, alternativas, fs, _USABLE_W_PX)
            if sum(l[3] for l in lines) <= _USABLE_H_PX:
                return fs, lines
        fs = _FONT_SIZES[-1]
        return fs, _build_lines(medidor, enunciado, alternativas, fs, _USABLE_W_PX)
    finally:
        plt.close(fig)


def _draw_png(enunciado, alternativas, output_path):
    fontsize, lines = _choose_fontsize(enunciado, alternativas)
    total_h_px = sum(l[3] for l in lines)
    y_px = _IMG_H_PX * _MARGIN_Y_FRAC + max(0, (_USABLE_H_PX - total_h_px) / 2)
    fig = plt.figure(figsize=(_IMG_W_PX / _DPI, _IMG_H_PX / _DPI), dpi=_DPI)
    fig.patch.set_facecolor("none")
    try:
        for text, bold, indent_px, height_px in lines:
            if text:
                con_formula = "$" in text and height_px > _line_height_px(fontsize)
                arriba = y_px + (_FORMULA_PAD_PX / 2 if con_formula else 0)      # la fórmula alta queda centrada en su espacio
                fig.text(_MARGIN_X_FRAC + indent_px / _IMG_W_PX, (_IMG_H_PX - arriba) / _IMG_H_PX, text, ha="left", va="top",
                         fontsize=fontsize, fontweight="bold" if bold else "normal", color="white", fontfamily=_FONT_FAMILY)
            y_px += height_px
        fig.savefig(output_path, format="png", dpi=_DPI, bbox_inches=None, facecolor="none", transparent=True)
    finally:
        plt.close(fig)


def _render_png(enunciado, alternativas, output_path):
    try:
        _draw_png(_to_mathtext(enunciado), [_to_mathtext(a) for a in alternativas], output_path)
    except Exception:
        # Una fórmula que matplotlib no entiende no debe dejar al estudiante sin pregunta: se dibuja en texto plano.
        plain = lambda s: latex_to_plain_text(s).replace("$", "\\$")
        _draw_png(plain(enunciado), [plain(a) for a in alternativas], output_path)


def get_or_create_question_image_url(id_pregunta, enunciado, alternativas=None):
    """`enunciado` y `alternativas` con su LaTeX original ($...$)."""
    normalized, normalized_alts = (enunciado or "").strip(), [a.strip() for a in (alternativas or [])]
    payload = f"{_RENDERER_VERSION}:{id_pregunta}:{normalized}|{'|'.join(normalized_alts)}"
    filename = f"pregunta_{id_pregunta}_{sha256(payload.encode('utf-8')).hexdigest()[:16]}.png"
    _QUESTIONS_DIR.mkdir(parents=True, exist_ok=True)
    output_path = _QUESTIONS_DIR / filename
    if not output_path.exists():
        _render_png(normalized, normalized_alts, output_path)
    return f"/static/preguntas/{filename}"
