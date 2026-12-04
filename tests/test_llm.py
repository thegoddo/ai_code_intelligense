from types import SimpleNamespace

import httpx2
import pytest
from google.genai import errors, types
from pydantic import BaseModel

from app import llm
from app.config import settings
from app.errors import AppError


def fake_gemini(monkeypatch, text=None, error=None):
    """Replace Gemini, so tests are free and work offline."""

    def generate_content(model, contents, config):
        if error:
            raise error
        return SimpleNamespace(text=text, function_calls=None)

    client = SimpleNamespace(models=SimpleNamespace(generate_content=generate_content))
    monkeypatch.setattr(llm, "get_client", lambda: client)


def test_generate_returns_the_text(monkeypatch):
    fake_gemini(monkeypatch, text="Hello!")

    assert llm.generate("Hi", find_text=str) == "Hello!"


def test_missing_key_is_explained(monkeypatch):
    monkeypatch.setattr(settings, "gemini_api_key", "")
    llm.get_client.cache_clear()

    with pytest.raises(AppError) as caught:
        llm.generate("Hi", find_text=str)

    assert caught.value.status == 500
    assert "GEMINI_API_KEY" in caught.value.message


@pytest.mark.parametrize(("gemini_status", "our_status"), [(429, 429), (503, 503), (400, 502)])
def test_gemini_errors_are_explained(monkeypatch, gemini_status, our_status):
    error = errors.APIError(gemini_status, {"error": {"message": "No"}})
    fake_gemini(monkeypatch, error=error)

    with pytest.raises(AppError) as caught:
        llm.generate("Hi", find_text=str)

    assert caught.value.status == our_status


def test_slow_gemini_is_explained(monkeypatch):
    fake_gemini(monkeypatch, error=httpx2.ReadTimeout("too slow"))

    with pytest.raises(AppError) as caught:
        llm.generate("Hi", find_text=str)

    assert caught.value.status == 504


def test_empty_answer_is_explained(monkeypatch):
    fake_gemini(monkeypatch, text=None)

    with pytest.raises(AppError) as caught:
        llm.generate("Hi", find_text=str)

    assert caught.value.status == 502


@pytest.mark.parametrize(("wanted", "allowed"), [(1, 1), (99, llm.MAX_LOOKUPS)])
def test_gemini_can_look_things_up_before_answering(monkeypatch, wanted, allowed):
    lookups = []

    def find_text(text):
        lookups.append(text)
        return "some code"

    def generate_content(model, contents, config):
        if not config.tools or len(lookups) == wanted:
            return SimpleNamespace(text="Done", function_calls=None)
        call = types.FunctionCall(id="1", name="find_text", args={"text": "add"})
        content = types.ModelContent([types.Part(function_call=call)])
        candidate = SimpleNamespace(content=content)
        return SimpleNamespace(text=None, function_calls=[call], candidates=[candidate])

    client = SimpleNamespace(models=SimpleNamespace(generate_content=generate_content))
    monkeypatch.setattr(llm, "get_client", lambda: client)

    assert llm.generate("Hi", find_text) == "Done"
    assert lookups == ["add"] * allowed


class Number(BaseModel):
    value: int


def test_answers_can_follow_a_schema(monkeypatch):
    fake_gemini(monkeypatch, text='{"value": 3}')

    assert llm.generate_as(Number, "Hi") == Number(value=3)


def test_answers_that_break_the_schema_are_explained(monkeypatch):
    fake_gemini(monkeypatch, text='{"value": ')

    with pytest.raises(AppError) as caught:
        llm.generate_as(Number, "Hi")

    assert caught.value.status == 502


def fake_embeddings(monkeypatch, failures=0, blend=False):
    """Replace Gemini's embeddings, and return a list that records each call."""
    calls = []

    def embed_content(model, contents, config):
        calls.append(contents)
        if len(calls) <= failures:
            raise errors.APIError(429, {"error": {"message": "Slow down"}})
        count = 1 if blend else len(contents)
        return SimpleNamespace(embeddings=[SimpleNamespace(values=[1.0])] * count)

    client = SimpleNamespace(models=SimpleNamespace(embed_content=embed_content))
    monkeypatch.setattr(llm, "get_client", lambda: client)
    return calls


def test_texts_are_embedded_in_batches(monkeypatch):
    calls = fake_embeddings(monkeypatch)
    progress = []

    vectors = llm.embed_documents(["x"] * 25, lambda done, total: progress.append((done, total)))

    assert len(vectors) == 25
    assert progress == [(20, 25), (25, 25)]
    assert [len(contents) for contents in calls] == [20, 5]


def test_embedding_waits_for_the_free_limit(monkeypatch):
    waits = []
    monkeypatch.setattr(llm.time, "sleep", waits.append)
    fake_embeddings(monkeypatch, failures=1)

    assert llm.embed_documents(["x"]) == [[1.0]]
    assert waits == [60]


def test_blended_embeddings_are_rejected(monkeypatch):
    fake_embeddings(monkeypatch, blend=True)

    with pytest.raises(AppError) as caught:
        llm.embed_documents(["x", "y"])

    assert caught.value.status == 502


def test_questions_are_marked_as_code_searches(monkeypatch):
    calls = fake_embeddings(monkeypatch)

    llm.embed_query("How?")

    assert calls[0][0].parts[0].text == "task: code retrieval | query: How?"
