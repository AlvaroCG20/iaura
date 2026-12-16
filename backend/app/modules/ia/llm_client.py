# app/modules/ia/llm_client.py
# Compatibilidad hacia atrás: reenvía generar_contenido_json al LLMProvider configurado.
from __future__ import annotations

from typing import Any, Tuple
from app.modules.ia.llm_provider import get_llm_provider


def generar_contenido_json(prompt: str, system_instruction: str | None = None) -> Tuple[dict[str, Any], int]:
    provider = get_llm_provider()
    return provider.generar_json(prompt, system_instruction)
