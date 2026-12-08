# Opinómetro · Agente de gestión de reseñas (2do parcial)

Agente de IA para el parcial final de Tópicos y Programación Avanzada. Un gerente de hotel escribe en lenguaje natural y el agente decide si analiza una reseña con el modelo de sentimiento del 1er parcial, consulta el manual de atención al huésped, pide un dato que falta o rechaza la solicitud.

## Patrones de diseño agéntico

| Patrón | Dónde |
|---|---|
| **7 · Router y especialistas** | `agent/router.py`: el LLM clasifica la intención y el código deriva al flujo correspondiente |
| **1 · Tool use** | `agent/tool_use.py`: el LLM pide `clasificar_sentimiento` con argumentos; el código valida y ejecuta el modelo del 1er parcial |
| **4 · Prompt chaining** | `agent/chaining.py`: consulta (LLM) → recuperación en el manual → respuesta con cita (LLM), con compuerta de relevancia |

## Versión base

Este repositorio parte del proyecto del 1er parcial **Opinómetro**, tag `entrega-final` (commit `b168e0c`). El primer commit (`6eb0b40`) contiene esa versión sin cambios; los commits siguientes agregan el agente.

- Modelo reutilizado: Regresión Logística + TF-IDF + stemming (accuracy 0.935), expuesto como herramienta del agente.
- Código nuevo: carpeta `agent/`, ruta `POST /agent/chat`, panel «Asistente» en el frontend, `data/manual_atencion_huesped.md`, `tests/` y `scripts/`.

## Requisitos

- Python 3.12 y conexión la primera vez (dependencias y stop words de NLTK).
- [Ollama](https://ollama.com) en ejecución con el modelo `qwen3:8b`:

```bash
ollama pull qwen3:8b
```

## Instalación

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r api/requirements.txt
export NLTK_DATA="$PWD/.venv/nltk_data"
.venv/bin/python -c "import nltk,os; nltk.download('stopwords', download_dir=os.environ['NLTK_DATA'], raise_on_error=True)"
```

## Configuración (opcional, variables de entorno)

| Variable | Por defecto | Uso |
|---|---|---|
| `OLLAMA_URL` | `http://localhost:11434` | Servidor de Ollama |
| `OLLAMA_MODELO` | `qwen3:8b` | Modelo de lenguaje |
| `AGENTE_LOG` | vacío | Archivo donde también se guarda el registro JSON |
| `AGENTE_SIMULAR_FALLO` | vacío | `1` simula la caída del servicio de predicción (caso TC-05) |

## Ejecución

Todo junto: `./iniciar.sh` (Ctrl+C detiene ambos). O en dos terminales:

```bash
./scripts/backend.sh
```

```bash
./scripts/frontend.sh
```

`backend.sh` además calienta el modelo en Ollama para que la primera consulta no sea lenta. Equivale a `NLTK_DATA="$PWD/.venv/nltk_data" .venv/bin/python -m uvicorn api.main:app --port 8000` y `.venv/bin/python -m http.server 5173 --bind 127.0.0.1 --directory frontend`.

Abrir http://127.0.0.1:5173/#asistente. Documentación de la API: http://127.0.0.1:8000/docs.

También se puede llamar al agente sin la web:

```bash
curl -s -X POST localhost:8000/agent/chat -H 'Content-Type: application/json' \
  -d '{"mensaje":"¿Cómo debo responder a un huésped que se queja del ruido?"}'
```

La respuesta incluye `respuesta`, `ruta`, `traza` (cada paso con sus argumentos y resultados) y `ms`.

## Pruebas

Con Ollama en ejecución:

```bash
export NLTK_DATA="$PWD/.venv/nltk_data" && .venv/bin/python -m pytest tests api -q
```

- `tests/test_agent_scenarios.py` reproduce los 5 casos del enunciado (TC-01 a TC-05), el límite de pasos y la validación de entrada.
- `api/test_main.py` son las pruebas del 1er parcial.
- Para regenerar la evidencia con lo observado: `.venv/bin/python scripts/matriz_pruebas.py` (escribe `docs/matriz_pruebas.md`).

## Cómo funciona

```
Solicitud → ROUTER (LLM, JSON validado)
   ├─ ANALIZAR_RESENA     → TOOL USE: el LLM pide clasificar_sentimiento, el código valida y ejecuta → LLM redacta
   ├─ CONSULTA_DOCUMENTAL → LLM formula consulta → recuperación en el manual → LLM redacta y cita sección
   ├─ ACLARACION          → pide el dato que falta (no ejecuta herramientas)
   └─ FUERA_DE_ALCANCE    → rechazo
```

| Archivo | Rol |
|---|---|
| `agent/harness.py` | Bucle de control: valida entrada, limita pasos (`MAX_PASOS = 6`), coordina las rutas, captura errores, registra la traza |
| `agent/router.py` | Patrón Router y especialistas |
| `agent/chaining.py`, `agent/retriever.py` | Patrón Prompt chaining sobre el manual |
| `agent/tool_use.py` | Patrón Tool use: el LLM pide la herramienta con argumentos; el código valida (catálogo cerrado, Pydantic) y ejecuta |
| `agent/tools.py` | Herramienta del modelo del 1er parcial con validación Pydantic y `ToolExecutionError` |
| `agent/llm.py`, `agent/prompts.py` | Cliente de Ollama y prompts |
| `agent/registro.py` | Registro JSON (una línea por evento) |

Detalles de diseño, matriz de pruebas y declaración de uso de IA: [INFORME_TECNICO.md](INFORME_TECNICO.md).

## Limitaciones

- El clasificador es binario: no tiene clase neutral ni mide intensidad; puede fallar con reseñas mixtas.
- El agente depende de un modelo local pequeño: el enrutamiento puede equivocarse en casos ambiguos. Cada respuesta muestra su ruta y su traza para poder comprobarlo.
- Cada consulta tarda de 3 a 12 s según el equipo (varias llamadas al LLM local).
