import json
import requests
from app.config import settings

def extract_tlc(abstract: str) -> dict:
    """Ask the local Ollama model to extract structured TLC data."""
    if not abstract.strip():
        return {
            "theory": "No abstract was provided.",
            "limitations": "Cannot identify limitations from missing abstract text.",
            "conclusion": "Cannot identify a conclusion from missing abstract text.",
            "keywords": []
        }

    prompt = f"""
Read the academic abstract below. Return ONLY valid JSON with these keys:
theory, limitations, conclusion, keywords.
Use concise statements. Do not invent information. If an item is not stated,
say that it is not clearly specified. keywords must be an array of strings.

ABSTRACT:
{abstract[:12000]}
"""
    response = requests.post(
        f"{settings.OLLAMA_URL}/api/generate",
        json={
            "model": settings.OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.1}
        },
        timeout=180
    )
    response.raise_for_status()
    raw = response.json().get("response", "{}")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        # Keep ingestion alive even if the model returns malformed JSON.
        data = {
            "theory": "Extraction failed: the local model returned invalid JSON.",
            "limitations": "Extraction failed.",
            "conclusion": "Extraction failed.",
            "keywords": []
        }
    return {
        "theory": str(data.get("theory", "Not clearly specified.")),
        "limitations": str(data.get("limitations", "Not clearly specified.")),
        "conclusion": str(data.get("conclusion", "Not clearly specified.")),
        "keywords": data.get("keywords", []) if isinstance(data.get("keywords", []), list) else []
    }
