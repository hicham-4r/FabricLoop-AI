import requests


OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "llama3:8b"   # change this if your pulled model name is different


def generate_recommendation(defect_type: str, score: int, decision: str) -> str:
    prompt = f"""
Tu es un assistant d'inspection textile.

Type de défaut: {defect_type}
Score de sévérité: {score}/100
Décision: {decision}

Donne une recommandation courte, professionnelle et claire en français.
Une seule phrase.
"""

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL_NAME,
            "prompt": prompt,
            "stream": False
        },
        timeout=120
    )

    response.raise_for_status()
    data = response.json()
    return data["response"].strip()