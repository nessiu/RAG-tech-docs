import os

import requests

from app.config import CORPUS_TOPIC  # noqa: F401 — triggers .env loading

OLLAMA_API_KEY = os.getenv("OLLAMA_API_KEY")

def _api_base(host: str) -> str:
    """Normalize an Ollama host to its API base URL.

    Accepts the forms Ollama users commonly set (``localhost:11434``,
    ``http://localhost:11434``, ``https://ollama.com/api``) and always returns
    a URL ending in ``/api``, so requests go to e.g. ``.../api/generate``.
    """
    host = host.strip().rstrip("/")
    if "://" not in host:
        host = f"http://{host}"
    if not host.endswith("/api"):
        host = f"{host}/api"
    return host


OLLAMA_HOST = _api_base(
    os.getenv(
        "OLLAMA_HOST",
        "https://ollama.com" if OLLAMA_API_KEY else "http://localhost:11434",
    )
)
MODEL_NAME = os.getenv("OLLAMA_MODEL", "gpt-oss:120b-cloud" if OLLAMA_API_KEY else "llama3.2")


def generate_answer(question: str, context_chunks: list[dict]) -> str:
    context_text = "\n\n".join(
        f"[{i + 1}] (Source: {chunk['metadata']['source']}, "
        f"Section: {chunk['metadata']['section']})\n{chunk['content']}"
        for i, chunk in enumerate(context_chunks)
    )

    prompt = (
        f"You are a technical assistant answering questions about "
        f"{CORPUS_TOPIC} based ONLY on the documentation excerpts "
        f"provided below.\n\n"
        "Rules:\n"
        "- Answer using the provided context.\n"
        "- If the context does not contain the answer, say you don't know.\n"
        "- Cite sources as [1], [2], ... referring to the numbered excerpts.\n"
        "- Keep the answer concise.\n\n"
        f"Context:\n{context_text}\n\n"
        f"Question: {question}\n\n"
        "Answer:"
    )

    response = requests.post(
        f"{OLLAMA_HOST}/generate",
        headers=(
            {"Authorization": f"Bearer {OLLAMA_API_KEY}"}
            if OLLAMA_API_KEY
            else None
        ),
        json={
            "model": MODEL_NAME,
            "prompt": prompt,
            "stream": False,
        },
        timeout=120,
    )
    response.raise_for_status()

    return response.json()["response"].strip()