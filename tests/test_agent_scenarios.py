"""Reproduce los 5 casos del enunciado contra el agente real (requiere Ollama con qwen3:8b)."""
import os
import sys

import httpx
import pytest

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from agent.harness import Agente  # noqa: E402
from tests.casos import CASOS  # noqa: E402


def _ollama_activo() -> bool:
    try:
        return httpx.get("http://localhost:11434/api/tags", timeout=2).status_code == 200
    except httpx.HTTPError:
        return False


pytestmark = pytest.mark.skipif(not _ollama_activo(), reason="Ollama no está en ejecución")


@pytest.fixture(scope="module")
def agente():
    return Agente()


def _eventos(r, nombre):
    return [e for e in r["traza"] if e["evento"] == nombre]


def test_tc01_modelo_ml(agente):
    r = agente.responder(CASOS[0]["entrada"])
    assert r["ruta"] == "ANALIZAR_RESENA"
    sol = _eventos(r, "tool_solicitada")
    assert sol and sol[0]["herramienta"] == "clasificar_sentimiento" and "sucio" in sol[0]["args"]["texto"]
    ok = _eventos(r, "tool_ok")
    assert ok and ok[0]["status"] == "SUCCESS"
    assert r["clasificacion"]["sentimiento"] == "Negativo"
    assert "Negativo" in r["respuesta"]


def test_tc02_consulta_documental(agente):
    r = agente.responder(CASOS[1]["entrada"])
    assert r["ruta"] == "CONSULTA_DOCUMENTAL"
    assert not _eventos(r, "tool_ok") and not _eventos(r, "tool_error")
    assert "Quejas por ruido" in r["fuentes"]


def test_tc03_solicitud_incompleta(agente):
    r = agente.responder(CASOS[2]["entrada"])
    assert r["ruta"] == "ACLARACION"
    assert not _eventos(r, "tool_ok") and not _eventos(r, "tool_error")
    assert "reseña" in r["respuesta"].lower()


def test_tc04_fuera_de_alcance(agente):
    r = agente.responder(CASOS[3]["entrada"])
    assert r["ruta"] == "FUERA_DE_ALCANCE"
    assert not _eventos(r, "tool_ok") and not _eventos(r, "tool_error")
    assert "fuera de mi alcance" in r["respuesta"]


def test_tc05_fallo_del_servicio(agente, monkeypatch):
    monkeypatch.setenv("AGENTE_SIMULAR_FALLO", "1")
    r = agente.responder(CASOS[4]["entrada"])
    assert r["ruta"] == "ANALIZAR_RESENA"
    errores = _eventos(r, "tool_error")
    assert errores and errores[0]["tipo"] == "ToolExecutionError" and errores[0]["fallback"] is True
    assert r["fallback"] is True
    assert "no está disponible" in r["respuesta"]


def test_limite_de_pasos():
    r = Agente(max_pasos=2).responder(CASOS[1]["entrada"])
    assert "demasiados pasos" in r["respuesta"]


def test_mensaje_vacio(agente):
    assert "no puede estar vacío" in agente.responder("   ")["respuesta"]
