"""Patrón 4: Prompt chaining. Consulta (LLM) -> recuperación del manual -> redacción con cita (LLM)."""
from agent.prompts import CONSULTA_BUSQUEDA_SISTEMA, REDACTAR_DOCUMENTAL_SISTEMA

UMBRAL_RELEVANCIA = 0.15
SIN_RESPUESTA = "El manual de atención al huésped no cubre esa consulta, así que prefiero no inventar una respuesta."


def consulta_documental(llm, manual, pregunta: str, anotar) -> dict:
    """`anotar(tipo, **datos)` registra cada eslabón en la traza y cuenta contra el límite de pasos."""
    # Eslabón 1: el LLM formula la consulta de búsqueda.
    consulta = llm.chat(CONSULTA_BUSQUEDA_SISTEMA, pregunta).strip().strip('"')
    anotar("llm_consulta", consulta=consulta)

    # Eslabón 2: recuperación determinista.
    fragmentos = [f for f in manual.buscar(consulta, k=2) if f.puntaje >= UMBRAL_RELEVANCIA]
    anotar("recuperacion", consulta=consulta,
           fragmentos=[{"titulo": f.titulo, "puntaje": f.puntaje} for f in manual.buscar(consulta, k=2)])

    # Compuerta: sin fragmentos relevantes no se llama al LLM para redactar.
    if not fragmentos:
        anotar("compuerta", resultado="sin_fragmentos_relevantes")
        return {"respuesta": SIN_RESPUESTA, "fuentes": []}

    # Eslabón 3: el LLM redacta usando solo esos fragmentos y cita la sección.
    contexto = "\n\n".join(f"[{f.titulo}]\n{f.texto}" for f in fragmentos)
    respuesta = llm.chat(REDACTAR_DOCUMENTAL_SISTEMA, f"Pregunta: {pregunta}\n\nFragmentos del manual:\n{contexto}")
    anotar("llm_redaccion", fuentes=[f.titulo for f in fragmentos])
    return {"respuesta": respuesta, "fuentes": [f.titulo for f in fragmentos]}
