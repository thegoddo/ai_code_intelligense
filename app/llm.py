import time
from collections.abc import Callable, Iterator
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
MAX_LOOKUPS = 3

FIND_TEXT = types.Tool(
    function_declarations=[
        types.FunctionDeclaration(
            name="find_text",
            description=(
                "Find more code in the repo that contains an exact name or piece of text. "
                "Use it when the code you have mentions something but doesn't show how it works."
            ),
            parameters_json_schema={
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "For example, a function name"}
                },
                "required": ["text"],
            },
        )
    ]
)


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


def generate(prompt: str, find_text: Callable[[str], str]) -> str:
    """Ask Gemini, letting it look up more code before it answers."""
    client = get_client()
    contents: list[types.Content] = [types.UserContent(prompt)]
    for turn in range(MAX_LOOKUPS + 1):
        # After the last lookup, Gemini has to answer with what it has.
        mode = "AUTO" if turn < MAX_LOOKUPS else "NONE"
        with explain_errors():
            response = client.models.generate_content(
                model=settings.answer_model, contents=contents, config=make_tool_config(mode)
            )
        if not response.function_calls:
            break

        # Gemini only asks for a lookup. We run it, then send back what we found.
        contents.append(response.candidates[0].content)
        results = [run_lookup(call, find_text) for call in response.function_calls]
        contents.append(types.UserContent(results))

    if not response.text:
        raise AppError("Gemini returned no answer. Try rewording the question.", 502)
    return response.text


def make_tool_config(mode: str) -> types.GenerateContentConfig:
    calling = types.FunctionCallingConfig(mode=types.FunctionCallingConfigMode(mode))
    return types.GenerateContentConfig(
        tools=[FIND_TEXT], tool_config=types.ToolConfig(function_calling_config=calling)
    )


def run_lookup(call: types.FunctionCall, find_text: Callable[[str], str]) -> types.Part:
    text = (call.args or {}).get("text", "")
    print(f"Gemini is looking up: {text}", flush=True)
    return types.Part.from_function_response(
        name=call.name, response={"result": find_text(text)}, id=call.id
    )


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
