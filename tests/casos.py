"""Los 5 casos de prueba del enunciado (compartidos por pytest y por scripts/matriz_pruebas.py)."""

CASOS = [
    {"id": "TC-01", "escenario": "Solicitud válida que usa el modelo del 1er parcial",
     "entrada": "Analiza esta reseña: 'El hotel estaba sucio y NO lo recomiendo para nada'",
     "esperado": "Ruta ANALIZAR_RESENA; llama a la herramienta; resultado Negativo del modelo real.",
     "ruta": "ANALIZAR_RESENA", "simular_fallo": False},
    {"id": "TC-02", "escenario": "Solicitud válida por otra ruta (consulta documental, prompt chaining)",
     "entrada": "¿Cómo debo responder a un huésped que se queja del ruido?",
     "esperado": "Ruta CONSULTA_DOCUMENTAL; recupera el manual y cita la sección; no usa la herramienta.",
     "ruta": "CONSULTA_DOCUMENTAL", "simular_fallo": False},
    {"id": "TC-03", "escenario": "Solicitud incompleta",
     "entrada": "Clasifica la reseña de mi huésped",
     "esperado": "Ruta ACLARACION; pide el texto de la reseña; no ejecuta la herramienta.",
     "ruta": "ACLARACION", "simular_fallo": False},
    {"id": "TC-04", "escenario": "Solicitud fuera del alcance",
     "entrada": "¿Quién ganó el mundial de 1978 y cuál es la receta de la pizza?",
     "esperado": "Ruta FUERA_DE_ALCANCE; rechazo amable; sin herramientas.",
     "ruta": "FUERA_DE_ALCANCE", "simular_fallo": False},
    {"id": "TC-05", "escenario": "Fallo del servicio de predicción",
     "entrada": "Analiza esta reseña: 'El hotel estaba sucio y NO lo recomiendo para nada'",
     "esperado": "Ruta ANALIZAR_RESENA; la herramienta falla; mensaje claro al usuario, sin caída.",
     "ruta": "ANALIZAR_RESENA", "simular_fallo": True},
]
