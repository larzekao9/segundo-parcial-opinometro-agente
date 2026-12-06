"""Patrón 7: Router y especialistas. El LLM clasifica la intención; el código valida la decisión."""
import json
from typing import Literal

from pydantic import BaseModel, ValidationError

from agent.llm import LLMError
from agent.prompts import ESQUEMA_ROUTER, ROUTER_SISTEMA


class DecisionRouter(BaseModel):
    intencion: Literal["ANALIZAR_RESENA", "CONSULTA_DOCUMENTAL", "ACLARACION", "FUERA_DE_ALCANCE"]
    resena: str = ""
    pregunta: str = ""
    motivo: str = ""


def enrutar(llm, mensaje: str) -> DecisionRouter:
    """Pide la decisión al LLM (JSON validado, un reintento) y aplica una compuerta determinista."""
    ultimo_error = None
    for _ in range(2):
        try:
            crudo = llm.chat(ROUTER_SISTEMA, mensaje, esquema=ESQUEMA_ROUTER)
            decision = DecisionRouter.model_validate(json.loads(crudo))
            break
        except (json.JSONDecodeError, ValidationError) as e:
            ultimo_error = e
    else:
        raise LLMError(f"El router no devolvió una decisión válida: {ultimo_error}")

    # Compuerta: no se puede analizar una reseña sin texto.
    if decision.intencion == "ANALIZAR_RESENA" and not decision.resena.strip():
        decision = DecisionRouter(
            intencion="ACLARACION",
            pregunta="¿Cuál es el texto de la reseña que quieres analizar?",
            motivo="Se pidió analizar una reseña pero no se entregó el texto.",
        )
    return decision
