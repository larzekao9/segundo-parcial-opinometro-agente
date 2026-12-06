"""Herramienta del agente: el modelo de sentimiento del 1er parcial."""
import os
import sys
import time

import joblib
from pydantic import BaseModel, field_validator

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(BASE_DIR)
from api.config import RUTA_MODELO  # noqa: E402
from api.schemas import validar_resena  # noqa: E402
from src.nlp.preprocess import NLPPreprocessor  # noqa: E402,F401  (el .pkl lo referencia)

ETIQUETAS = {0: "Negativo", 1: "Positivo"}
_modelo = None


class ToolExecutionError(Exception):
    """La herramienta no pudo ejecutarse (modelo ausente, excepción interna, fallo simulado)."""


class ClasificarEntrada(BaseModel):
    """Argumentos que el LLM propone para la herramienta; el harness los valida antes de ejecutar."""
    texto: str

    @field_validator("texto")
    @classmethod
    def _validar(cls, valor: str) -> str:
        valor = validar_resena(valor)
        if len(valor) > 2000:
            raise ValueError("La reseña no puede superar los 2000 caracteres.")
        return valor


def _cargar_modelo():
    global _modelo
    if _modelo is None:
        if not os.path.exists(RUTA_MODELO):
            raise ToolExecutionError(f"No existe el modelo en '{RUTA_MODELO}'.")
        _modelo = joblib.load(RUTA_MODELO)
    return _modelo


def clasificar_sentimiento(texto: str) -> dict:
    """Clasifica una reseña con el modelo real. Nunca responde en modo simulado."""
    if os.getenv("AGENTE_SIMULAR_FALLO") == "1":
        raise ToolExecutionError("Fallo simulado del servicio de predicción.")
    args = ClasificarEntrada(texto=texto)
    inicio = time.perf_counter()
    try:
        modelo = _cargar_modelo()
        proba = modelo.predict_proba([args.texto])[0]
        probabilidades = {ETIQUETAS[int(c)]: round(float(p), 4) for c, p in zip(modelo.classes_, proba)}
    except ToolExecutionError:
        raise
    except Exception as e:  # cualquier error interno del modelo
        raise ToolExecutionError(f"Error ejecutando el modelo: {e}") from e
    sentimiento = max(probabilidades, key=probabilidades.get)
    return {
        "sentimiento": sentimiento,
        "confianza": probabilidades[sentimiento],
        "probabilidades": probabilidades,
        "ms": round((time.perf_counter() - inicio) * 1000, 1),
    }
