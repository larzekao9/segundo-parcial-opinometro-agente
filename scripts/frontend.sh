#!/usr/bin/env bash
# Sirve el frontend estático en http://127.0.0.1:5173 (sin caché, para ver siempre la última versión)
set -euo pipefail
cd "$(dirname "$0")/.."
echo "Frontend en http://127.0.0.1:5173 (la API debe estar en el puerto 8000)"
exec .venv/bin/python -c '
import http.server, functools
class H(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()
http.server.test(HandlerClass=functools.partial(H, directory="frontend"), port=5173, bind="127.0.0.1")
'
