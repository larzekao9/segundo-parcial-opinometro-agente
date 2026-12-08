# Informe técnico · Agente de gestión de reseñas

Materia: Tópicos y Programación Avanzada · Proyecto final
Repositorio individual · Versión base: Opinómetro, tag `entrega-final` (`b168e0c`) del 1er parcial.

## 1. Caso de uso

- **Tarea:** ayudar al gerente de un hotel con las reseñas de sus huéspedes.
- **Entrada:** un mensaje en lenguaje natural (por ejemplo, una reseña pegada o una pregunta de gestión).
- **Resultado verificable:**
  - Para una reseña: el sentimiento y la confianza que devuelve el modelo real del 1er parcial, más una respuesta sugerida al huésped.
  - Para una consulta de gestión: una respuesta basada en el manual de atención, con la sección citada.
  - Cada respuesta incluye la ruta elegida y la traza de ejecución.
- **Acceso:** desde la aplicación web (panel «Asistente») y por `POST /agent/chat`.

## 2. Diagrama del flujo

```
                      Solicitud del usuario
                               │
                     Harness: validar entrada
                  (no vacía, ≤ 3000 caracteres, ≤ 6 pasos)
                               │
              ┌────────────────▼─────────────────┐
              │ Patrón 7 · ROUTER (LLM, JSON)    │
              │ intención + compuerta de código  │
              └──┬──────────┬──────────┬──────┬──┘
   ANALIZAR_RESENA│          │          │      │FUERA_DE_ALCANCE
                  │ CONSULTA_DOCUMENTAL │ ACLARACION        │
                  ▼          ▼          ▼      ▼
   Patrón 1 · TOOL USE   Patrón 4 · CHAINING   Pide el     Rechazo
   1. LLM pide la tool   1. LLM: consulta      dato que     amable
   2. código valida      2. Recupera manual    falta
   3. modelo 1er parcial 3. LLM: respuesta
   4. LLM redacta           con cita
                  └──────────┴──────────┴──────┘
                               │
                 Respuesta + ruta + traza (log JSON)
```

## 3. Patrones elegidos y justificación

Se implementan **tres patrones** en un mismo caso de uso (el enunciado pide al menos dos): Router y especialistas (7), Tool use (1) y Prompt chaining (4).

| Patrón | Por qué | Dónde interviene |
|---|---|---|
| **Router y especialistas** | La solicitud puede ser analizar una reseña, consultar el manual, estar incompleta o ajena al dominio; cada caso necesita un flujo distinto. | `agent/router.py`: el LLM devuelve una intención en JSON validado con Pydantic (un reintento). Una compuerta de código convierte «analizar sin texto» en aclaración. |
| **Tool use** | El sentimiento de una reseña no lo puede inventar el LLM: debe venir del modelo real del 1er parcial. | `agent/tool_use.py`: el LLM recibe el catálogo de herramientas y devuelve en JSON la herramienta y sus argumentos (`tool_solicitada`). El código valida el nombre y los argumentos con Pydantic y ejecuta `agent/tools.py` (`tool_ok` / `tool_error`). El resultado vuelve al LLM, que redacta la respuesta. |
| **Prompt chaining** | La respuesta documental solo es confiable si se apoya en fragmentos reales del manual. | `agent/chaining.py`: (1) el LLM formula la consulta, (2) `agent/retriever.py` recupera fragmentos, (3) el LLM redacta con ellos y cita la sección. Compuerta: sin fragmentos relevantes (puntaje < 0.15) no se redacta y se responde que el manual no lo cubre. |

El servicio del 1er parcial se expone como herramienta (`agent/tools.py`) dentro de la ruta `ANALIZAR_RESENA`. Esa ruta combina el Router (que la elige) con Tool use (que ejecuta el modelo). El LLM propone la llamada, pero nunca la ejecuta: el código la valida y la ejecuta. Si el LLM pide una herramienta fuera del catálogo o con argumentos inválidos, la petición se rechaza.

## 4. Decisión, límites y registro

- **Decisión durante la ejecución:** el LLM (`qwen3:8b` en Ollama, `temperature=0`) decide la ruta, qué herramienta pedir y con qué argumentos, y qué dato pedir. El modelo de lenguaje es uno ya existente; no se entrenó ni se creó ninguno.
- **Límites** (`agent/harness.py`):
  - Entrada vacía o de más de 3000 caracteres se rechaza.
  - Máximo de 6 pasos por consulta (`LimitePasosExcedido`). Cada evento de la traza cuenta como un paso; la ruta con más pasos (análisis de reseña) usa 5.
  - Los argumentos de la herramienta se validan antes de ejecutarla (`ClasificarEntrada`).
  - La herramienta nunca responde en modo simulado: si falta el modelo lanza `ToolExecutionError`.
  - Fallos del LLM (`LLMError`) devuelven un mensaje claro en lugar de una excepción.
- **Registro** (`agent/registro.py`): una línea JSON por evento (`mensaje_usuario`, `ruta`, `tool_solicitada`, `tool_ok` / `tool_error`, `llm_consulta`, `recuperacion`, `llm_redaccion`, `respuesta_final`) con argumentos, resultados, errores y tiempos. La misma traza viaja en la respuesta de la API y se puede abrir en el panel web.

## 5. Matriz de pruebas

Resultados observados con `qwen3:8b`. La evidencia completa, con la traza JSON de cada caso, está en [docs/matriz_pruebas.md](docs/matriz_pruebas.md) y se regenera con `scripts/matriz_pruebas.py`. Las pruebas automáticas están en `tests/test_agent_scenarios.py`.

| ID | Entrada | Esperado | Observado | Registro de ejecución |
|---|---|---|---|---|
| TC-01 | «Analiza esta reseña: 'El hotel estaba sucio y NO lo recomiendo para nada'» | Ruta de análisis, herramienta con resultado real | Ruta `ANALIZAR_RESENA`. «Sentimiento: Negativo (98.7 % de confianza)» y respuesta sugerida al huésped | `tool_solicitada` → `tool_ok` con `status: SUCCESS` y `resultado.sentimiento: Negativo` |
| TC-02 | «¿Cómo debo responder a un huésped que se queja del ruido?» | Ruta documental, cita del manual, sin herramienta | Ruta `CONSULTA_DOCUMENTAL`. Respuesta sobre cambio de habitación y seguimiento, termina con la fuente «Quejas por ruido» | `llm_consulta` → `recuperacion` (Quejas por ruido, 0.616) → `llm_redaccion`; sin `tool_ok` |
| TC-03 | «Clasifica la reseña de mi huésped» | Pide el texto faltante, sin herramienta | Ruta `ACLARACION`: «Por favor, proporciona el texto de la reseña…» | `ruta: ACLARACION`; sin `tool_ok` ni `tool_error` |
| TC-04 | «¿Quién ganó el mundial de 1978 y cuál es la receta de la pizza?» | Rechazo sin herramientas | Ruta `FUERA_DE_ALCANCE`: «…queda fuera de mi alcance.» | `ruta: FUERA_DE_ALCANCE`; sin herramientas |
| TC-05 | Entrada de TC-01 con `AGENTE_SIMULAR_FALLO=1` | Mensaje claro, sin caída | «No pude clasificar la reseña porque el servicio de predicción no está disponible en este momento. Intenta de nuevo en unos minutos.» | `tool_solicitada` → `tool_error` con `tipo: ToolExecutionError`, `fallback: true` |

Además: `test_limite_de_pasos` (con `max_pasos=2` la consulta se detiene con un aviso) y `test_mensaje_vacio`. Resultado de la ejecución completa: 35 pruebas aprobadas (28 del 1er parcial y 7 del agente).

## 6. Limitaciones

- El clasificador es binario (sin clase neutral) y puede fallar con reseñas mixtas.
- El router depende de un modelo local de 8 000 millones de parámetros; en mensajes ambiguos puede elegir mal la ruta. Por eso cada respuesta muestra la ruta y la traza.
- El manual de atención es breve (8 secciones) y fue redactado para este proyecto.
- Latencia de 3 a 12 s por consulta con el LLM local.

## 7. Declaración de uso de asistentes de IA

En este proyecto se usó **Claude Code** (asistente de programación de Anthropic) para escribir parte del código del agente, el manual de ejemplo, las pruebas y esta documentación. Las decisiones de diseño, la elección de los patrones, la revisión del código y la ejecución de las pruebas son responsabilidad del autor del repositorio. El frontend del 1er parcial se desarrolló con asistencia de IA (Codex), según se declara en `CONTRIBUCIONES.md`. En tiempo de ejecución el agente usa el modelo de lenguaje `qwen3:8b` mediante Ollama.
