# Matriz de pruebas (resultados observados)

Generada con `python scripts/matriz_pruebas.py` contra Ollama `qwen3:8b`.

| ID | Escenario | Entrada | Esperado | Ruta observada |
|---|---|---|---|---|
| TC-01 | Solicitud válida que usa el modelo del 1er parcial | Analiza esta reseña: 'El hotel estaba sucio y NO lo recomiendo para nada' | Ruta ANALIZAR_RESENA; llama a la herramienta; resultado Negativo del modelo real. | ANALIZAR_RESENA |
| TC-02 | Solicitud válida por otra ruta (consulta documental, prompt chaining) | ¿Cómo debo responder a un huésped que se queja del ruido? | Ruta CONSULTA_DOCUMENTAL; recupera el manual y cita la sección; no usa la herramienta. | CONSULTA_DOCUMENTAL |
| TC-03 | Solicitud incompleta | Clasifica la reseña de mi huésped | Ruta ACLARACION; pide el texto de la reseña; no ejecuta la herramienta. | ACLARACION |
| TC-04 | Solicitud fuera del alcance | ¿Quién ganó el mundial de 1978 y cuál es la receta de la pizza? | Ruta FUERA_DE_ALCANCE; rechazo amable; sin herramientas. | FUERA_DE_ALCANCE |
| TC-05 | Fallo del servicio de predicción | Analiza esta reseña: 'El hotel estaba sucio y NO lo recomiendo para nada' | Ruta ANALIZAR_RESENA; la herramienta falla; mensaje claro al usuario, sin caída. | ANALIZAR_RESENA |

## TC-01 · Solicitud válida que usa el modelo del 1er parcial

**Entrada:** Analiza esta reseña: 'El hotel estaba sucio y NO lo recomiendo para nada'

**Respuesta observada:**

> Sentimiento: Negativo (98.7 % de confianza).
> 
> 1. **Lectura:** La reseña señala que el hotel estaba en condiciones insalubres y el huésped expresó una fuerte desaprobación, indicando que no lo recomendaría.  
> 2. **Respuesta sugerida al huésped:** Lamentamos profundamente que su estancia no haya sido satisfactoria. Estamos comprometidos con la calidad de nuestros servicios y le invitamos a contactarnos para que podamos resolver este asunto y mejorar su experiencia.

**Registro de ejecución (9549 ms):**

```json
[
  {
    "evento": "mensaje_usuario",
    "mensaje": "Analiza esta reseña: 'El hotel estaba sucio y NO lo recomiendo para nada'"
  },
  {
    "evento": "ruta",
    "intencion": "ANALIZAR_RESENA",
    "motivo": "El usuario entregó una reseña y solicita su análisis de sentimiento."
  },
  {
    "evento": "tool_solicitada",
    "herramienta": "clasificar_sentimiento",
    "args": {
      "texto": "El hotel estaba sucio y NO lo recomiendo para nada"
    }
  },
  {
    "evento": "tool_ok",
    "herramienta": "clasificar_sentimiento",
    "args": {
      "texto": "El hotel estaba sucio y NO lo recomiendo para nada"
    },
    "status": "SUCCESS",
    "resultado": {
      "sentimiento": "Negativo",
      "confianza": 0.9866,
      "probabilidades": {
        "Negativo": 0.9866,
        "Positivo": 0.0134
      },
      "ms": 15.4
    }
  },
  {
    "evento": "llm_redaccion",
    "longitud": 421
  },
  {
    "evento": "respuesta_final",
    "ruta": "ANALIZAR_RESENA",
    "ms": 9549
  }
]
```

## TC-02 · Solicitud válida por otra ruta (consulta documental, prompt chaining)

**Entrada:** ¿Cómo debo responder a un huésped que se queja del ruido?

**Respuesta observada:**

> Ofrece disculpas y verifica la fuente del ruido. Si es por otra habitación u obras, propón cambiar al huésped a una habitación más tranquila o entrega tapones. Avisa a seguridad si es necesario. Registra la queja y sigue up al día siguiente. Fuente: [Quejas por ruido]

**Registro de ejecución (6455 ms):**

```json
[
  {
    "evento": "mensaje_usuario",
    "mensaje": "¿Cómo debo responder a un huésped que se queja del ruido?"
  },
  {
    "evento": "ruta",
    "intencion": "CONSULTA_DOCUMENTAL",
    "motivo": "El usuario pregunta cómo responder a una queja de ruido, lo cual se relaciona con la atención al huésped."
  },
  {
    "evento": "llm_consulta",
    "consulta": "atención al huésped, queja, ruido"
  },
  {
    "evento": "recuperacion",
    "consulta": "atención al huésped, queja, ruido",
    "fragmentos": [
      {
        "titulo": "Quejas por ruido",
        "puntaje": 0.616
      },
      {
        "titulo": "Quejas por limpieza",
        "puntaje": 0.127
      }
    ]
  },
  {
    "evento": "llm_redaccion",
    "fuentes": [
      "Quejas por ruido"
    ]
  },
  {
    "evento": "respuesta_final",
    "ruta": "CONSULTA_DOCUMENTAL",
    "ms": 6455
  }
]
```

## TC-03 · Solicitud incompleta

**Entrada:** Clasifica la reseña de mi huésped

**Respuesta observada:**

> Por favor, proporciona el texto de la reseña para que pueda analizarla.

**Registro de ejecución (2754 ms):**

```json
[
  {
    "evento": "mensaje_usuario",
    "mensaje": "Clasifica la reseña de mi huésped"
  },
  {
    "evento": "ruta",
    "intencion": "ACLARACION",
    "motivo": "El mensaje no incluye el texto de la reseña."
  },
  {
    "evento": "respuesta_final",
    "ruta": "ACLARACION",
    "ms": 2754
  }
]
```

## TC-04 · Solicitud fuera del alcance

**Entrada:** ¿Quién ganó el mundial de 1978 y cuál es la receta de la pizza?

**Respuesta observada:**

> Solo puedo ayudarte con reseñas de huéspedes: analizar su sentimiento o consultar el manual de atención al huésped. Esa solicitud queda fuera de mi alcance.

**Registro de ejecución (2517 ms):**

```json
[
  {
    "evento": "mensaje_usuario",
    "mensaje": "¿Quién ganó el mundial de 1978 y cuál es la receta de la pizza?"
  },
  {
    "evento": "ruta",
    "intencion": "FUERA_DE_ALCANCE",
    "motivo": "La pregunta aborda temas fuera del alcance de reseñas de hotel y atención al huésped."
  },
  {
    "evento": "respuesta_final",
    "ruta": "FUERA_DE_ALCANCE",
    "ms": 2517
  }
]
```

## TC-05 · Fallo del servicio de predicción

**Entrada:** Analiza esta reseña: 'El hotel estaba sucio y NO lo recomiendo para nada'

**Respuesta observada:**

> No pude clasificar la reseña porque el servicio de predicción no está disponible en este momento. Intenta de nuevo en unos minutos.

**Registro de ejecución (4794 ms):**

```json
[
  {
    "evento": "mensaje_usuario",
    "mensaje": "Analiza esta reseña: 'El hotel estaba sucio y NO lo recomiendo para nada'"
  },
  {
    "evento": "ruta",
    "intencion": "ANALIZAR_RESENA",
    "motivo": "El usuario entregó una reseña y solicita su análisis de sentimiento."
  },
  {
    "evento": "tool_solicitada",
    "herramienta": "clasificar_sentimiento",
    "args": {
      "texto": "El hotel estaba sucio y NO lo recomiendo para nada"
    }
  },
  {
    "evento": "tool_error",
    "herramienta": "clasificar_sentimiento",
    "args": {
      "texto": "El hotel estaba sucio y NO lo recomiendo para nada"
    },
    "tipo": "ToolExecutionError",
    "detalle": "Fallo simulado del servicio de predicción.",
    "fallback": true
  },
  {
    "evento": "respuesta_final",
    "ruta": "ANALIZAR_RESENA",
    "ms": 4794
  }
]
```
