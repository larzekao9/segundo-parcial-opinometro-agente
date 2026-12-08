"""Patrón 1: Tool use. El LLM pide una herramienta con argumentos; el código la valida y la ejecuta."""
import json
from typing import Literal

from pydantic import BaseModel, ValidationError

from agent.llm import LLMError
from agent.prompts import ESQUEMA_LLAMADA_HERRAMIENTA, TOOL_USE_SISTEMA
from agent.tools import ClasificarEntrada, clasificar_sentimiento


class SolicitudInvalida(Exception):
    """El LLM pidió una herramienta inexistente o con argumentos que no cumplen el esquema."""


class LlamadaHerramienta(BaseModel):
    herramienta: Literal["clasificar_sentimiento"]
    argumentos: dict


# Catálogo permitido: nombre -> (esquema de argumentos, función). El LLM solo puede elegir de aquí.
HERRAMIENTAS = {"clasificar_sentimiento": (ClasificarEntrada, clasificar_sentimiento)}


def solicitar_llamada(llm, mensaje: str) -> LlamadaHerramienta:
    """Le muestra el catálogo al LLM y valida su petición (un reintento si el JSON es inválido)."""
    for _ in range(2):
        crudo = llm.chat(TOOL_USE_SISTEMA, mensaje, esquema=ESQUEMA_LLAMADA_HERRAMIENTA)
        try:
            return LlamadaHerramienta.model_validate(json.loads(crudo))
        except (json.JSONDecodeError, ValidationError):
            continue
    raise SolicitudInvalida("El LLM no devolvió una petición de herramienta válida.")


def ejecutar(llamada: LlamadaHerramienta) -> dict:
    """El código, no el LLM, valida los argumentos y ejecuta. Lanza ValidationError o ToolExecutionError."""
    modelo_args, funcion = HERRAMIENTAS[llamada.herramienta]
    args = modelo_args(**llamada.argumentos)
    return funcion(args.texto)
