#!/usr/bin/env bash
# Levanta la API (FastAPI) en el puerto 8000 y calienta Ollama si está disponible.
set -euo pipefail
cd "$(dirname "$0")/.."
export NLTK_DATA="$PWD/.venv/nltk_data"
MODELO="${OLLAMA_MODELO:-qwen3:8b}"
URL="${OLLAMA_URL:-http://localhost:11434}"

if [ ! -x .venv/bin/python ]; then
  echo "No existe .venv. Ver README (instalación)." >&2; exit 1
fi
if curl -sf "$URL/api/tags" >/dev/null; then
  echo "Ollama OK. Calentando $MODELO..."
  curl -s "$URL/api/generate" -d "{\"model\":\"$MODELO\",\"prompt\":\"hola\",\"stream\":false,\"keep_alive\":\"30m\",\"options\":{\"num_predict\":1}}" >/dev/null || true
else
  echo "AVISO: Ollama no responde en $URL (el agente no funcionará). Ejecuta: ollama serve" >&2
fi
exec .venv/bin/python -m uvicorn api.main:app --port 8000
