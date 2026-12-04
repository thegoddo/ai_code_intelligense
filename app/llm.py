import time
from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache

import httpx2
from google import genai
from google.genai import errors, types

from app.config import settings
from app.errors import AppError

TIMEOUT_MS = 30_000
VECTOR_SIZE = 768
BATCH_SIZE = 20
MAX_WAITS = 3


@lru_cache
def get_client() -> genai.Client:
    if not settings.gemini_api_key:
        raise AppError("GEMINI_API_KEY is missing. Add it to .env and restart the server.", 500)

    retry = types.HttpRetryOptions(attempts=2)
    return genai.Client(
        api_key=settings.gemini_api_key,
        http_options=types.HttpOptions(timeout=TIMEOUT_MS, retry_options=retry),
    )


@contextmanager
def explain_errors() -> Iterator[None]:
    """Turn Gemini's errors into messages we can show to the user."""
    try:
        yield
    except errors.APIError as error:
        if error.code == 429:
            raise AppError("Gemini's usage limit was reached. Wait a minute and try again.", 429)
        raise AppError(f"Gemini returned an error: {error.message}", 502)
    except httpx2.TransportError:
        raise AppError("Gemini didn't respond in time. Check your connection or try again.", 504)


def generate(prompt: str) -> str:
    client = get_client()
    with explain_errors():
        response = client.models.generate_content(model=settings.answer_model, contents=prompt)

    if not response.text:
        raise AppError("Gemini returned no answer. Try rewording the question.", 502)
    return response.text


def embed_query(question: str) -> list[float]:
    return embed([f"task: code retrieval | query: {question}"])[0]


def embed_documents(texts: list[str]) -> list[list[float]]:
    """Embed many texts in small batches, waiting when the free limit is reached."""
    vectors: list[list[float]] = []
    for start in range(0, len(texts), BATCH_SIZE):
        vectors += embed_patiently(texts[start : start + BATCH_SIZE])
        print(f"Embedded {len(vectors)} of {len(texts)} chunks", flush=True)
    return vectors


def embed_patiently(texts: list[str]) -> list[list[float]]:
    for _ in range(MAX_WAITS):
        try:
            return embed(texts)
        except AppError as error:
            if error.status != 429:
                raise
            print("Gemini's free limit was reached. Waiting a minute...", flush=True)
            time.sleep(60)
    return embed(texts)


def embed(texts: list[str]) -> list[list[float]]:
    # Each text needs its own Content. Gemini blends a plain list into a single embedding.
    contents = [types.Content(parts=[types.Part.from_text(text=text)]) for text in texts]
    client = get_client()
    with explain_errors():
        response = client.models.embed_content(
            model=settings.embedding_model,
            contents=contents,
            config=types.EmbedContentConfig(output_dimensionality=VECTOR_SIZE),
        )

    vectors = [embedding.values for embedding in response.embeddings or []]
    if len(vectors) != len(texts):
        raise AppError("Gemini returned the wrong number of embeddings.", 502)
    return vectors
