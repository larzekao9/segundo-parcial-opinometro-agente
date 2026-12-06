"""Cliente del modelo de lenguaje (Ollama local). Se usa un LLM existente; no se entrena ninguno."""
import json
import os

import httpx

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODELO = os.getenv("OLLAMA_MODELO", "qwen3:8b")


class LLMError(Exception):
    """El modelo de lenguaje no respondió o devolvió algo inutilizable."""


class OllamaLLM:
    def __init__(self, modelo: str = OLLAMA_MODELO, url: str = OLLAMA_URL, timeout: float = 120.0):
        self.modelo, self.url, self.timeout = modelo, url, timeout

    def chat(self, sistema: str, usuario: str, esquema: dict | None = None) -> str:
        """Una llamada al LLM. Con `esquema`, la salida debe ser JSON que cumpla ese esquema."""
        cuerpo = {
            "model": self.modelo,
            "stream": False,
            "think": False,
            "keep_alive": "30m",
            "options": {"temperature": 0},
            "messages": [
                {"role": "system", "content": sistema},
                {"role": "user", "content": usuario},
            ],
        }
        if esquema:
            cuerpo["format"] = esquema
        try:
            r = httpx.post(f"{self.url}/api/chat", json=cuerpo, timeout=self.timeout)
            r.raise_for_status()
            return r.json()["message"]["content"].strip()
        except (httpx.HTTPError, KeyError, json.JSONDecodeError) as e:
            raise LLMError(f"Ollama no respondió correctamente: {e}") from e
