"""Recuperación de fragmentos del manual (TF-IDF sobre secciones, con el preprocesador del 1er parcial)."""
import os
import re
from dataclasses import dataclass

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.nlp.preprocess import NLPPreprocessor

RUTA_MANUAL = os.path.join(os.path.dirname(__file__), "..", "data", "manual_atencion_huesped.md")


@dataclass
class Fragmento:
    titulo: str
    texto: str
    puntaje: float = 0.0


class Manual:
    def __init__(self, ruta: str = RUTA_MANUAL):
        with open(ruta, encoding="utf-8") as f:
            contenido = f.read()
        self.secciones = [
            Fragmento(titulo.strip(), cuerpo.strip())
            for titulo, cuerpo in re.findall(r"^## (.+?)\n(.*?)(?=^## |\Z)", contenido, flags=re.S | re.M)
        ]
        pre = NLPPreprocessor()
        self.vectorizador = TfidfVectorizer(preprocessor=pre.aplicar_stemming)
        self.matriz = self.vectorizador.fit_transform([f"{s.titulo} {s.titulo} {s.texto}" for s in self.secciones])

    def buscar(self, consulta: str, k: int = 2) -> list[Fragmento]:
        puntajes = cosine_similarity(self.vectorizador.transform([consulta]), self.matriz)[0]
        orden = puntajes.argsort()[::-1][:k]
        return [Fragmento(self.secciones[i].titulo, self.secciones[i].texto, round(float(puntajes[i]), 3))
                for i in orden]
