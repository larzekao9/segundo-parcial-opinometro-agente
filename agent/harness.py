"""Harness: bucle de control del agente. Valida entradas, acota pasos, ejecuta herramientas y registra todo."""
import time

from pydantic import ValidationError

from agent import registro
from agent.chaining import consulta_documental
from agent.llm import LLMError, OllamaLLM
from agent.prompts import RECHAZO_FUERA_DE_ALCANCE, REDACTAR_RESPUESTA_SISTEMA
from agent.retriever import Manual
from agent.router import enrutar
from agent.tools import ToolExecutionError, clasificar_sentimiento

MAX_PASOS = 6
MAX_CARACTERES_MENSAJE = 3000


class LimitePasosExcedido(Exception):
    pass


class Traza:
    """Lista de eventos de una consulta. Cada evento cuenta como paso contra el límite."""

    def __init__(self, max_pasos: int):
        self.max_pasos, self.eventos, self.pasos = max_pasos, [], 0

    def anotar(self, nombre: str, /, **datos):
        self.pasos += 1
        if self.pasos > self.max_pasos:
            raise LimitePasosExcedido(f"Se superó el máximo de {self.max_pasos} pasos.")
        self.eventos.append(registro.evento(nombre, **datos))


class Agente:
    def __init__(self, llm=None, manual=None, max_pasos: int = MAX_PASOS):
        self.llm = llm or OllamaLLM()
        self.manual = manual or Manual()
        self.max_pasos = max_pasos

    def responder(self, mensaje: str) -> dict:
        inicio = time.perf_counter()
        traza = Traza(self.max_pasos)
        ruta, respuesta, extra = "ERROR", "", {}
        try:
            mensaje = (mensaje or "").strip()
            if not mensaje:
                raise ValueError("El mensaje no puede estar vacío.")
            if len(mensaje) > MAX_CARACTERES_MENSAJE:
                raise ValueError(f"El mensaje no puede superar los {MAX_CARACTERES_MENSAJE} caracteres.")
            traza.anotar("mensaje_usuario", mensaje=mensaje[:200])

            decision = enrutar(self.llm, mensaje)
            ruta = decision.intencion
            traza.anotar("ruta", intencion=ruta, motivo=decision.motivo)

            if ruta == "ANALIZAR_RESENA":
                respuesta, extra = self._analizar(decision.resena, traza)
            elif ruta == "CONSULTA_DOCUMENTAL":
                resultado = consulta_documental(self.llm, self.manual, mensaje, traza.anotar)
                respuesta, extra = resultado["respuesta"], {"fuentes": resultado["fuentes"]}
            elif ruta == "ACLARACION":
                respuesta = decision.pregunta or "¿Puedes darme más detalles de lo que necesitas?"
            else:  # FUERA_DE_ALCANCE
                respuesta = RECHAZO_FUERA_DE_ALCANCE
        except ValueError as e:
            respuesta = f"No pude procesar tu mensaje: {e}"
        except LimitePasosExcedido as e:
            registro.evento("error", tipo="LimitePasosExcedido", detalle=str(e))
            respuesta = "La consulta requirió demasiados pasos y la detuve por seguridad. Intenta reformularla."
        except LLMError as e:
            registro.evento("error", tipo="LLMError", detalle=str(e))
            respuesta = ("No pude contactar al modelo de lenguaje en este momento. "
                         "Verifica que Ollama esté en ejecución e intenta de nuevo.")

        ms = round((time.perf_counter() - inicio) * 1000)
        traza.eventos.append(registro.evento("respuesta_final", ruta=ruta, ms=ms))
        return {"respuesta": respuesta, "ruta": ruta, "traza": traza.eventos, "ms": ms, **extra}

    def _analizar(self, resena: str, traza: Traza) -> tuple[str, dict]:
        """Tool use: el LLM extrajo la reseña; el harness valida y ejecuta la herramienta."""
        try:
            resultado = clasificar_sentimiento(resena)
        except (ToolExecutionError, ValidationError) as e:
            detalle = e.errors()[0]["msg"] if isinstance(e, ValidationError) else str(e)
            traza.anotar("tool_error", herramienta="clasificar_sentimiento",
                         args={"texto": resena[:200]}, tipo=type(e).__name__, detalle=detalle, fallback=True)
            return ("No pude clasificar la reseña porque el servicio de predicción no está disponible "
                    "en este momento. Intenta de nuevo en unos minutos."), {"fallback": True}
        traza.anotar("tool_ok", herramienta="clasificar_sentimiento", args={"texto": resena[:200]},
                     status="SUCCESS", resultado=resultado)
        encabezado = f"Sentimiento: {resultado['sentimiento']} ({resultado['confianza'] * 100:.1f} % de confianza)."
        redaccion = self.llm.chat(
            REDACTAR_RESPUESTA_SISTEMA,
            f"Reseña: {resena}\nResultado del modelo: {resultado['sentimiento']} ({resultado['confianza']:.1%})",
        )
        traza.anotar("llm_redaccion", longitud=len(redaccion))
        return f"{encabezado}\n\n{redaccion}", {"clasificacion": resultado}
