from functools import lru_cache

import httpx2
from google import genai
from google.genai import errors, types

from app.config import settings
from app.errors import AppError

TIMEOUT_MS = 30_000


@lru_cache
def get_client() -> genai.Client:
    if not settings.gemini_api_key:
        raise AppError("GEMINI_API_KEY is missing. Add it to .env and restart the server.", 500)

    retry = types.HttpRetryOptions(attempts=2)
    return genai.Client(
        api_key=settings.gemini_api_key,
        http_options=types.HttpOptions(timeout=TIMEOUT_MS, retry_options=retry),
    )


def generate(prompt: str) -> str:
    client = get_client()
    try:
        response = client.models.generate_content(model=settings.answer_model, contents=prompt)
    except errors.APIError as error:
        if error.code == 429:
            raise AppError("Gemini's usage limit was reached. Wait a minute and try again.", 429)
        raise AppError(f"Gemini returned an error: {error.message}", 502)
    except httpx2.TransportError:
        raise AppError("Gemini didn't respond in time. Check your connection or try again.", 504)

    if not response.text:
        raise AppError("Gemini returned no answer. Try rewording the question.", 502)
    return response.text
