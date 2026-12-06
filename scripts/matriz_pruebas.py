"""Ejecuta los 5 casos y escribe docs/matriz_pruebas.md con lo observado (evidencia para el informe)."""
import json
import os
import sys

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(BASE)
from agent.harness import Agente  # noqa: E402
from tests.casos import CASOS  # noqa: E402

agente = Agente()
filas = []
for c in CASOS:
    if c["simular_fallo"]:
        os.environ["AGENTE_SIMULAR_FALLO"] = "1"
    r = agente.responder(c["entrada"])
    os.environ.pop("AGENTE_SIMULAR_FALLO", None)
    traza = [{k: v for k, v in e.items() if k != "ts"} for e in r["traza"]]
    filas.append((c, r, traza))

with open(os.path.join(BASE, "docs", "matriz_pruebas.md"), "w", encoding="utf-8") as f:
    f.write("# Matriz de pruebas (resultados observados)\n\n"
            "Generada con `python scripts/matriz_pruebas.py` contra Ollama `qwen3:8b`.\n\n")
    f.write("| ID | Escenario | Entrada | Esperado | Ruta observada |\n|---|---|---|---|---|\n")
    for c, r, _ in filas:
        f.write(f"| {c['id']} | {c['escenario']} | {c['entrada']} | {c['esperado']} | {r['ruta']} |\n")
    for c, r, traza in filas:
        f.write(f"\n## {c['id']} · {c['escenario']}\n\n**Entrada:** {c['entrada']}\n\n"
                f"**Respuesta observada:**\n\n> " + r["respuesta"].replace("\n", "\n> ") + "\n\n"
                f"**Registro de ejecución ({r['ms']} ms):**\n\n```json\n"
                + json.dumps(traza, ensure_ascii=False, indent=2) + "\n```\n")
print("docs/matriz_pruebas.md escrito")
