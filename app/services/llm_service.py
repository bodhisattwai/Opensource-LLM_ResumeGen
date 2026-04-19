import requests
from app.core.config import settings

_GENERATE_URL = f"{settings.OLLAMA_BASE_URL}/api/generate"
_HEALTH_URL = f"{settings.OLLAMA_BASE_URL}/api/tags"


def call_llm(prompt: str, model: str | None = None, timeout: int = 120) -> str:
    payload = {
        "model": model or settings.OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
    }
    try:
        response = requests.post(_GENERATE_URL, json=payload, timeout=timeout)
        response.raise_for_status()
    except requests.exceptions.ConnectionError:
        raise RuntimeError(
            f"Ollama is not reachable at {settings.OLLAMA_BASE_URL}. "
            "Make sure it is running: `ollama serve`"
        )
    except requests.exceptions.Timeout:
        raise RuntimeError(f"Ollama request timed out after {timeout}s")
    except requests.exceptions.HTTPError as e:
        raise RuntimeError(f"Ollama returned an error: {e.response.status_code} {e.response.text}")

    return response.json()["response"]


def is_ollama_running() -> bool:
    try:
        return requests.get(_HEALTH_URL, timeout=3).ok
    except requests.exceptions.RequestException:
        return False
