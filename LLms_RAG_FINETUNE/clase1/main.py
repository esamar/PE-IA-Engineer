
import os
import json
import time

from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

# OpenAI:
# API_URL = "https://api.openai.com/v1/chat/completions"

# Google Gemini:
API_URL = "https://generativelanguage.googleapis.com/v1beta/models"

SYSTEM_PROMPT = """Eres un asistente especializado en inteligencia artificial. Responde en español y de manera concisa."""

PROVIDERS = {
    "google": {
        "url": API_URL,
        "model": os.getenv("LLM_MODEL", "gemini-3.5-flash-lite"),
        "options": {},
    }

    # OpenAI:
    # "openai": {
    #     "url": "https://api.openai.com/v1/chat/completions",
    #     "model": os.getenv("LLM_MODEL", "gpt-4o-mini"),
    #     "options": {},
    # }
}


def ask_llm(question, api_key, provider="google",
            model=None, system=SYSTEM_PROMPT):

    # Validaciones básicas
    if provider not in PROVIDERS:
        raise ValueError(f"Proveedor no soportado: {provider}")

    api_key = api_key or os.getenv("LLM_API_KEY")
    if not api_key:
        raise ValueError("API Key no proporcionada")

    if not question:
        raise ValueError("La pregunta está vacía")

    config = PROVIDERS[provider]
    selected_model = model or config["model"]

    # Payload de Gemini
    payload = {
        "systemInstruction": {
            "parts": [{"text": system}]
        },
        "contents": [
            {
                "role": "user",
                "parts": [{"text": question}]
            }
        ],
        **config["options"],
    }

    # Payload original de OpenAI:
    # payload = {
    #     "model": selected_model,
    #     "messages": [
    #         {"role": "system", "content": system},
    #         {"role": "user", "content": question}
    #     ],
    #     "stream": False,
    #     **config["options"],
    # }

    request = Request(
        # Google Gemini:
        f"{config['url']}/{selected_model}:generateContent",

        # OpenAI:
        # config["url"],

        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",

            # Google Gemini:
            "x-goog-api-key": api_key,

            # OpenAI:
            # "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )

    start = time.perf_counter()

    try:
        with urlopen(request, timeout=60) as response:
            data = json.loads(response.read().decode("utf-8"))

        latency = time.perf_counter() - start

    except HTTPError as e:
        error = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Error HTTP {e.code}: {error}")

    except URLError as e:
        raise RuntimeError(f"Error de conexión: {e.reason}")

    except TimeoutError:
        raise RuntimeError("Tiempo de espera agotado")

    # Procesar respuesta de Gemini
    candidates = data.get("candidates", [])

    if not candidates:
        raise RuntimeError("Gemini no devolvió ninguna respuesta")

    choice = candidates[0]
    usage = data.get("usageMetadata") or {}

    text = "".join(
        part.get("text", "")
        for part in choice["content"]["parts"]
    )

    # Procesamiento original de OpenAI:
    # choice = data["choices"][0]
    # usage = data.get("usage") or {}
    # text = choice["message"].get("content")

    metrics = {
        "provider": provider,
        "model": data.get("modelVersion", selected_model),
        "latency_seconds": round(latency, 3),

        # Google Gemini:
        "input_tokens": usage.get("promptTokenCount"),
        "output_tokens": usage.get("candidatesTokenCount"),
        "total_tokens": usage.get("totalTokenCount"),
        "finish_reason": choice.get("finishReason"),

        # OpenAI:
        # "input_tokens": usage.get("prompt_tokens"),
        # "output_tokens": usage.get("completion_tokens"),
        # "total_tokens": usage.get("total_tokens"),
        # "finish_reason": choice.get("finish_reason"),
    }

    return text, metrics


if __name__ == "__main__":

    question = input("Pregunta: ")

    try:
        answer, metrics = ask_llm(question, api_key=None)

        print("\nRespuesta:")
        print(answer)

        print("\nMétricas:")
        for key, value in metrics.items():
            print(f"{key}: {value}")

    except (ValueError, RuntimeError, KeyError, IndexError) as e:
        print(f"\nError: {e}")
