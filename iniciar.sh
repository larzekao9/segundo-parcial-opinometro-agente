#!/usr/bin/env bash
# Levanta backend (8000) y frontend (5173) juntos. Ctrl+C detiene ambos.
cd "$(dirname "$0")"
trap 'kill 0 2>/dev/null' EXIT INT TERM
./scripts/backend.sh &
./scripts/frontend.sh &
sleep 2
command -v open >/dev/null && open "http://127.0.0.1:5173/#asistente"
wait
