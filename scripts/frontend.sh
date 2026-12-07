#!/usr/bin/env bash
# Sirve el frontend estático en http://127.0.0.1:5173
set -euo pipefail
cd "$(dirname "$0")/.."
echo "Frontend en http://127.0.0.1:5173 (la API debe estar en el puerto 8000)"
exec .venv/bin/python -m http.server 5173 --bind 127.0.0.1 --directory frontend
