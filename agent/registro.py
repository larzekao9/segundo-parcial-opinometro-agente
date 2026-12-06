"""Registro de trazabilidad del agente: una línea JSON por evento."""
import json
import logging
import os
import time

_logger = logging.getLogger("agente")
if not _logger.handlers:
    _logger.setLevel(logging.INFO)
    _consola = logging.StreamHandler()
    _consola.setFormatter(logging.Formatter("%(message)s"))
    _logger.addHandler(_consola)
    _archivo = os.getenv("AGENTE_LOG", "")
    if _archivo:
        _h = logging.FileHandler(_archivo, encoding="utf-8")
        _h.setFormatter(logging.Formatter("%(message)s"))
        _logger.addHandler(_h)
    _logger.propagate = False


def evento(nombre: str, **datos) -> dict:
    """Escribe un evento en el log y lo devuelve para incluirlo en la traza."""
    registro = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "evento": nombre, **datos}
    _logger.info(json.dumps(registro, ensure_ascii=False))
    return registro
