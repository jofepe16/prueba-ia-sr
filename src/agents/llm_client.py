import json
import os
import socket
import urllib.error
import urllib.request
from typing import Optional


class OllamaClient:
    """
    Cliente mínimo para usar Ollama como LLM local opcional.

    Se activa con USE_LOCAL_LLM=true. Si Ollama no está disponible, devuelve None
    para que los agentes usen su respuesta determinística de respaldo.
    """

    def __init__(self):
        self.enabled = os.getenv("USE_LOCAL_LLM", "false").lower() in {"1", "true", "yes"}
        self.base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.model = os.getenv("OLLAMA_MODEL", "llama3.2")
        self.timeout = int(os.getenv("OLLAMA_TIMEOUT_SECONDS", "60"))

    def generate(self, prompt: str) -> Optional[str]:
        if not self.enabled:
            return None

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.1,
            },
        }
        request = urllib.request.Request(
            f"{self.base_url.rstrip('/')}/api/generate",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, socket.timeout, json.JSONDecodeError):
            return None

        answer = body.get("response")
        if not answer:
            return None
        return answer.strip()
