import os
import re
import sys
import json
import unicodedata
from datetime import datetime
from typing import Optional

import joblib
from fastapi import FastAPI
from pydantic import BaseModel, Field
from fastapi.middleware.cors import CORSMiddleware

# El .pkl guarda referencias a NLPPreprocessor (Keny), así que src/ debe ser importable
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.append(BASE_DIR)
from src.nlp.preprocess import NLPPreprocessor
from api.config import RUTA_MODELO, RUTA_METRICAS, ORIGENES_PERMITIDOS
from api.schemas import (ResenaEntrada, PrediccionRespuesta, EstadoRespuesta, MetricasRespuesta,
                         LoteEntrada, LoteRespuesta, Ejemplo)
from api.errores import registrar_manejadores
from api.registro import logger, registrar_peticiones
from api.ejemplos import EJEMPLOS
from agent.harness import Agente

ETIQUETAS = {0: 'Negativo', 1: 'Positivo'}

app = FastAPI(
    title="API de Sentimiento de Reseñas",
    description="Clasifica reseñas de productos, hoteles o restaurantes en Positivo o Negativo.",
    version="1.0.0"
)

# Errores en español y con el mismo formato: {"error": ..., "detalles": [...]}
registrar_manejadores(app)

# Cada petición queda anotada en el registro con su duración
registrar_peticiones(app)

# Permite que el Frontend (Integrante 4) llame a la API desde el navegador.
# Se agrega al final a propósito: así queda como la capa más externa y sus cabeceras
# también viajan en las respuestas de error (si no, un 500 el navegador lo muestra como "CORS").
app.add_middleware(
    CORSMiddleware,
    allow_origins=ORIGENES_PERMITIDOS,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

preprocesador = NLPPreprocessor()
HORA_INICIO = datetime.now()


def cargar_modelo(ruta: str):
    """Carga el pipeline entrenado. Si todavía no existe, la API trabaja en modo simulado."""
    if not os.path.exists(ruta):
        logger.warning(f"No se encontró el modelo en '{ruta}'. La API responde en modo simulado.")
        return None
    modelo = joblib.load(ruta)
    logger.info(f"Modelo cargado desde '{ruta}'")
    return modelo


modelo = cargar_modelo(RUTA_MODELO)


def pasos_nlp(texto: str) -> dict:
    """Reproduce paso a paso la limpieza de Keny para que el Frontend la muestre en pantalla."""
    # Paso 1: minúsculas, sin URLs, sin tildes, sin signos ni números
    normalizado = texto.lower()
    etapas_normalizacion = [{"nombre": "Minúsculas", "texto": normalizado}]
    normalizado = re.sub(r'https?://\S+|www\.\S+', '', normalizado)
    etapas_normalizacion.append({"nombre": "Retirar URLs", "texto": normalizado})
    normalizado = "".join(c for c in unicodedata.normalize('NFD', normalizado) if unicodedata.category(c) != 'Mn')
    etapas_normalizacion.append({"nombre": "Quitar tildes", "texto": normalizado})
    normalizado = re.sub(r'[^a-z\s]', '', normalizado)
    etapas_normalizacion.append({"nombre": "Retirar signos, números y emojis", "texto": normalizado})
    normalizado = " ".join(normalizado.split())
    etapas_normalizacion.append({"nombre": "Ordenar espacios", "texto": normalizado})

    # Paso 2: tokens
    tokens = normalizado.split()

    # Paso 3: stop words eliminadas (las negaciones se conservan)
    sin_stopwords = [w for w in tokens if w not in preprocesador.stop_words]
    eliminadas = [w for w in tokens if w in preprocesador.stop_words]
    negaciones = [w for w in sin_stopwords if w in {'no', 'ni', 'tampoco', 'nunca', 'jamas', 'nada'}]

    # Paso 4: stemming (la técnica que ganó en el GridSearchCV)
    raices = [preprocesador.stemmer.stem(w) for w in sin_stopwords]

    # Lematización con el diccionario de lemas comunes de Keny (las demás palabras quedan igual)
    lemas = [preprocesador.lemas_comunes.get(w, w) for w in sin_stopwords]

    return {
        "texto_original": texto,
        "paso1_normalizado": normalizado,
        "normalizacion_etapas": etapas_normalizacion,
        "paso2_tokens": tokens,
        "paso3_sin_stopwords": sin_stopwords,
        "paso3_stopwords_eliminadas": eliminadas,
        "paso3_negaciones_conservadas": negaciones,
        "paso4_stemming": raices,
        "paso4_lemas": lemas,
    }


@app.get("/status", response_model=EstadoRespuesta)
def status():
    """Indica si el servidor está vivo y si el modelo real está cargado."""
    return {
        "estado": "ok",
        "modelo_cargado": modelo is not None,
        "modo": "real" if modelo is not None else "simulado",
        "activo_desde": HORA_INICIO.isoformat(timespec='seconds'),
    }


@app.get("/metrics", response_model=MetricasRespuesta)
def metrics():
    """Devuelve la precisión del modelo calculada por el Integrante 2 en el conjunto de prueba."""
    if not os.path.exists(RUTA_METRICAS):
        return {
            "modo": "simulado",
            "modelo": "Regresión Logística + TF-IDF",
            "accuracy": 0.90,
            "mensaje": "Métricas de prueba: todavía no existe metricas.json."
        }
    with open(RUTA_METRICAS, encoding='utf-8') as f:
        metricas = json.load(f)
    metricas["modo"] = "real"
    return metricas


@app.get("/ejemplos", response_model=list[Ejemplo])
def ejemplos(categoria: Optional[str] = None):
    """Reseñas de demostración. Se puede filtrar por categoría: hotel, restaurante o producto."""
    if categoria:
        return [e for e in EJEMPLOS if e["categoria"] == categoria.lower()]
    return EJEMPLOS


def clasificar(texto: str) -> dict:
    """Calcula el sentimiento de una reseña y arma la respuesta con el paso a paso del NLP."""
    pasos = pasos_nlp(texto)

    if modelo is None:
        # Respuesta fija mientras no exista pipeline_modelo.pkl
        probabilidades = {"Negativo": 0.10, "Positivo": 0.90}
    else:
        # El pipeline recibe el texto crudo: él mismo aplica la limpieza y el TF-IDF
        proba = modelo.predict_proba([texto])[0]
        clases = modelo.classes_
        probabilidades = {ETIQUETAS[int(c)]: round(float(p), 4) for c, p in zip(clases, proba)}

    sentimiento = max(probabilidades, key=probabilidades.get)
    probabilidad = probabilidades[sentimiento]
    logger.info(f"Predicción: {sentimiento} {probabilidad:.1%} | \"{texto[:60]}\"")

    return {
        # Campos planos pensados para el Frontend (Angela): todo el proceso en un solo nivel
        "sentimiento_predicho": sentimiento,
        "confianza": probabilidad,
        "normalizado": pasos["paso1_normalizado"],
        "tokens": pasos["paso2_tokens"],
        "sin_stopwords": pasos["paso3_sin_stopwords"],
        "lemas": pasos["paso4_lemas"],
        "raices": pasos["paso4_stemming"],
        # Campos originales (se mantienen para no romper lo que ya consume el Frontend)
        "sentimiento": sentimiento,
        "probabilidad": probabilidad,
        "porcentaje": f"{probabilidad * 100:.1f}%",
        "probabilidades": probabilidades,
        "modo": "real" if modelo is not None else "simulado",
        "pasos": {**pasos, "paso5_resultado": f"{sentimiento} - {probabilidad * 100:.1f}% de probabilidad"},
    }


@app.post("/predict", response_model=PrediccionRespuesta)
def predict(resena: ResenaEntrada):
    """Recibe la reseña, calcula la probabilidad de cada clase y devuelve el veredicto."""
    return clasificar(resena.texto)


@app.post("/predict/lote", response_model=LoteRespuesta)
def predict_lote(lote: LoteEntrada):
    """Clasifica varias reseñas en una sola petición y resume cuántas son positivas y negativas."""
    resultados = [clasificar(texto) for texto in lote.textos]
    positivos = sum(1 for r in resultados if r["sentimiento"] == "Positivo")
    return {
        "total": len(resultados),
        "positivos": positivos,
        "negativos": len(resultados) - positivos,
        "resultados": resultados,
    }


# ---------- Agente (2do parcial) ----------
class ChatEntrada(BaseModel):
    mensaje: str = Field(..., max_length=3000, examples=["¿Cómo respondo a una queja por ruido?"])


_agente = None


def obtener_agente() -> Agente:
    """El agente se crea al primer uso (carga el manual y se conecta a Ollama bajo demanda)."""
    global _agente
    if _agente is None:
        _agente = Agente()
    return _agente


@app.post("/agent/chat")
def agent_chat(entrada: ChatEntrada):
    """Recibe un mensaje en lenguaje natural; el agente decide la ruta y responde con su traza."""
    return obtener_agente().responder(entrada.mensaje)
