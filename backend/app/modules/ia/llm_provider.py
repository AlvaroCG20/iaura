# app/modules/ia/llm_provider.py
# Proveedor LLM que utiliza la CLI oficial de GitHub Copilot con Claude Haiku 5.5.
from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
from abc import ABC, abstractmethod
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any, Iterator, Tuple

from app.core.config import settings

logger = logging.getLogger(__name__)

PROVEEDOR = "GitHub Copilot"
# Tarifa oficial de GitHub Copilot para Claude Haiku 5.5 (USD por millón de tokens, hasta 100 mil tokens de entrada):
# https://docs.github.com/en/copilot/reference/copilot-billing/models-and-pricing
# 1 crédito de IA = USD 0,01 y 1 crédito = 1.000.000.000 nano-AIU. Solo se usa para estimar cuando la CLI no informa el costo.
TARIFA_USD_POR_MILLON = {"input": 0.10, "cache_read": 0.01, "cache_write": 0.125, "output": 0.50}
USD_POR_CREDITO = 0.01
NANO_AIU_POR_CREDITO = 1_000_000_000


@dataclass
class ConsumoLLM:
    """Consumo real de una o varias llamadas. Los cuatro tipos de token son excluyentes: no se cuenta nada dos veces."""
    llamadas: int = 0
    input_tokens: int = 0        # entrada sin caché
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    output_tokens: int = 0
    nano_aiu: int = 0            # costo exacto informado por la CLI (o estimado con la tarifa si no lo informó)
    exacto: bool = True          # False si alguna llamada tuvo que estimarse

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.cache_read_tokens + self.cache_write_tokens + self.output_tokens

    @property
    def creditos(self) -> float:
        return self.nano_aiu / NANO_AIU_POR_CREDITO

    @property
    def usd(self) -> float:
        return self.creditos * USD_POR_CREDITO

    def sumar(self, otro: "ConsumoLLM") -> None:
        self.llamadas += otro.llamadas
        self.input_tokens += otro.input_tokens
        self.cache_read_tokens += otro.cache_read_tokens
        self.cache_write_tokens += otro.cache_write_tokens
        self.output_tokens += otro.output_tokens
        self.nano_aiu += otro.nano_aiu
        self.exacto = self.exacto and otro.exacto


def estimar_nano_aiu(input_tokens: int, cache_read: int, cache_write: int, output_tokens: int) -> int:
    """Costo según la tarifa oficial, para cuando la CLI no informa el consumo real."""
    t = TARIFA_USD_POR_MILLON
    usd = (input_tokens * t["input"] + cache_read * t["cache_read"] + cache_write * t["cache_write"] + output_tokens * t["output"]) / 1e6
    return round(usd / USD_POR_CREDITO * NANO_AIU_POR_CREDITO)


def consumo_desde_uso(uso: dict | None, texto_prompt: str = "", texto_salida: str = "") -> ConsumoLLM:
    """Interpreta el archivo de uso de la CLI. `inputTokens` ya incluye la caché, por eso se usa el desglose de `tokenDetails`."""
    uso = uso or {}
    detalle = uso.get("tokenDetails") or {}
    if detalle:
        def cuenta(clave: str) -> int:
            return int((detalle.get(clave) or {}).get("tokenCount", 0) or 0)
        entrada, lectura, escritura, salida = cuenta("input"), cuenta("cache_read"), cuenta("cache_write"), cuenta("output")
    elif uso.get("lastCallInputTokens") or uso.get("lastCallOutputTokens"):
        # Sin desglose: la entrada total (con su caché) se informa como entrada sin caché y el costo queda como estimado.
        entrada, lectura, escritura, salida = int(uso.get("lastCallInputTokens") or 0), 0, 0, int(uso.get("lastCallOutputTokens") or 0)
    else:
        # Sin archivo de uso: estimación gruesa por largo del texto.
        entrada, lectura, escritura, salida = max(1, len(texto_prompt) // 4), 0, 0, len(texto_salida) // 4
        return ConsumoLLM(1, entrada, lectura, escritura, salida, estimar_nano_aiu(entrada, lectura, escritura, salida), exacto=False)
    nano = int(round(uso.get("totalNanoAiu", 0) or 0))
    exacto = bool(detalle) and nano > 0 and uso.get("aiCreditsStatus", "complete") == "complete"
    if not exacto:
        nano = estimar_nano_aiu(entrada, lectura, escritura, salida)
    return ConsumoLLM(1, entrada, lectura, escritura, salida, nano, exacto)


# Acumulador por contexto: un trabajo en segundo plano lo activa y cada llamada del proveedor suma ahí su consumo.
_acumulador: ContextVar[ConsumoLLM | None] = ContextVar("acumulador_consumo_llm", default=None)


@contextmanager
def medir_consumo() -> Iterator[ConsumoLLM]:
    """Suma el consumo de todas las llamadas hechas dentro del bloque, en este mismo hilo."""
    consumo = ConsumoLLM()
    token = _acumulador.set(consumo)
    try:
        yield consumo
    finally:
        _acumulador.reset(token)


def _registrar(consumo: ConsumoLLM) -> None:
    acumulado = _acumulador.get()
    if acumulado is not None:
        acumulado.sumar(consumo)


class LLMProvider(ABC):
    @abstractmethod
    def generar_json(self, prompt: str, system_instruction: str | None = None) -> Tuple[dict[str, Any], int]:
        pass

    def generar_json_con_consumo(self, prompt: str, system_instruction: str | None = None) -> Tuple[dict[str, Any], ConsumoLLM]:
        """Igual que `generar_json`, pero devuelve el consumo desglosado. Los proveedores sin medición lo estiman."""
        data, tokens = self.generar_json(prompt, system_instruction)
        consumo = ConsumoLLM(1, tokens or 0, 0, 0, 0, estimar_nano_aiu(tokens or 0, 0, 0, 0), exacto=False)
        _registrar(consumo)
        return data, consumo


class CopilotCLIProvider(LLMProvider):
    """
    Invoca `copilot -p ... --model claude-haiku-5.5` en modo no interactivo.
    Funciona tanto en Windows como en Linux/Docker utilizando COPILOT_GITHUB_TOKEN.
    """

    def __init__(self) -> None:
        self.model_name = settings.COPILOT_MODEL or "claude-haiku-5.5"
        self.token = settings.COPILOT_GITHUB_TOKEN

    def generar_json(self, prompt: str, system_instruction: str | None = None) -> Tuple[dict[str, Any], int]:
        data, consumo = self.generar_json_con_consumo(prompt, system_instruction)
        return data, consumo.total_tokens

    def generar_json_con_consumo(self, prompt: str, system_instruction: str | None = None) -> Tuple[dict[str, Any], ConsumoLLM]:
        full_prompt = prompt
        if system_instruction:
            full_prompt = f"INSTRUCCIÓN DEL SISTEMA:\n{system_instruction}\n\n{prompt}"

        full_prompt += (
            "\n\nIMPORTANTE: Responde ÚNICAMENTE con el objeto JSON solicitado, sin explicaciones ni markdown."
        )

        env = dict(os.environ)
        if self.token:
            env["COPILOT_GITHUB_TOKEN"] = self.token

        copilot_bin = shutil.which("copilot") or shutil.which("copilot.cmd") or "copilot"

        # Archivo temporal para volcar estadísticas reales de uso de Copilot CLI
        import tempfile
        from pathlib import Path
        usage_file = Path(tempfile.gettempdir()) / f"copilot_usage_{os.getpid()}_{id(prompt)}.json"

        # En Windows, para evitar problemas de escape con strings multilínea de gran tamaño,
        # escribir el prompt en un archivo temporal UTF-8 y pasarlo por stdin a la CLI
        prompt_temp_file = Path(tempfile.gettempdir()) / f"copilot_prompt_{os.getpid()}_{id(prompt)}.txt"
        prompt_temp_file.write_text(full_prompt, encoding="utf-8")

        # Construir comando CLI leyendo el prompt directamente desde stdin
        cmd = [
            copilot_bin,
            "--model",
            self.model_name,
            "--silent",
            "--allow-all-tools",
            "--no-ask-user",
            "--usage-output-file",
            str(usage_file),
        ]

        try:
            with open(prompt_temp_file, "r", encoding="utf-8") as f_in:
                res = subprocess.run(
                    cmd,
                    stdin=f_in,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    env=env,
                    shell=True if os.name == "nt" else False,
                    timeout=180,
                )
            stdout = res.stdout.strip()
            stderr = res.stderr.strip()
        finally:
            try:
                prompt_temp_file.unlink(missing_ok=True)
            except Exception:
                pass


        try:
            if res.returncode != 0:
                logger.error("Error ejecutando copilot CLI (code %d): %s", res.returncode, stderr)
                raise RuntimeError(f"Copilot CLI falló (código {res.returncode}): {stderr or stdout}")


            if not stdout:
                logger.error("Copilot CLI retornó stdout vacío. Stderr: %s", stderr)
                raise RuntimeError(f"Copilot CLI retornó salida vacía. Stderr: {stderr}")

            data = self._limpiar_y_parsear_json(stdout)


            # Telemetría real que informa la CLI: tokens por tipo y costo exacto en nano-AIU.
            uso = None
            if usage_file.exists():
                try:
                    uso = json.loads(usage_file.read_text(encoding="utf-8"))
                except Exception as ue:
                    logger.warning("No se pudo parsear usage_output_file: %s", ue)
                finally:
                    try:
                        usage_file.unlink(missing_ok=True)
                    except Exception:
                        pass

            consumo = consumo_desde_uso(uso, full_prompt, stdout)
            _registrar(consumo)
            return data, consumo


        except Exception as e:
            logger.error("Excepción al invocar Copilot CLI: %s", e)
            raise

    def _limpiar_y_parsear_json(self, raw_text: str) -> dict[str, Any]:
        clean = raw_text.strip()
        if clean.startswith("```json"):
            clean = clean[7:]
        elif clean.startswith("```"):
            clean = clean[3:]
        if clean.endswith("```"):
            clean = clean[:-3]
        clean = clean.strip()

        start = clean.find("{")
        end = clean.rfind("}")
        if start != -1 and end != -1 and end > start:
            clean = clean[start : end + 1]

        try:
            return json.loads(clean)
        except Exception:
            logger.error("JSON inválido recibido de Copilot CLI:\n%s", clean[:400])
            raise



class MockLLMProvider(LLMProvider):
    def generar_json(self, prompt: str, system_instruction: str | None = None) -> Tuple[dict[str, Any], int]:
        if "evaluador pedagógico" in (prompt + str(system_instruction)).lower():
            return {"es_coherente": True, "puntaje_coherencia": 5, "observacion": "Aprobado Mock"}, 50

        if "plantilla" in prompt.lower():
            return {
                "es_contextualizable": True,
                "variantes": [
                    {
                        "id_categoria": 1,
                        "tipo_detalle": "equipo",
                        "enunciado_plantilla": "En una competencia de {CATEGORIA}, {ART_INTERES} {INTERES} anotó 15 puntos.",
                        "alternativas_plantilla": [],
                        "explicacion_adaptacion": "Mock adaptado",
                    }
                ],
            }, 100

        return {"status": "ok"}, 20


_provider_instance: LLMProvider | None = None


def get_llm_provider() -> LLMProvider:
    global _provider_instance
    if _provider_instance is None:
        if os.getenv("TESTING_MOCK_LLM") == "1":
            _provider_instance = MockLLMProvider()
        else:
            _provider_instance = CopilotCLIProvider()
    return _provider_instance


def set_llm_provider(provider: LLMProvider) -> None:
    global _provider_instance
    _provider_instance = provider
