from types import SimpleNamespace

import httpx2
import pytest
from google.genai import errors

from app import llm
from app.config import settings
from app.errors import AppError


def fake_gemini(monkeypatch, text=None, error=None):
    """Replace Gemini, so tests are free and work offline."""

    def generate_content(model, contents):
        if error:
            raise error
        return SimpleNamespace(text=text)

    client = SimpleNamespace(models=SimpleNamespace(generate_content=generate_content))
    monkeypatch.setattr(llm, "get_client", lambda: client)


def test_generate_returns_the_text(monkeypatch):
    fake_gemini(monkeypatch, text="Hello!")

    assert llm.generate("Hi") == "Hello!"


def test_missing_key_is_explained(monkeypatch):
    monkeypatch.setattr(settings, "gemini_api_key", "")
    llm.get_client.cache_clear()

    with pytest.raises(AppError) as caught:
        llm.generate("Hi")

    assert caught.value.status == 500
    assert "GEMINI_API_KEY" in caught.value.message


@pytest.mark.parametrize(("gemini_status", "our_status"), [(429, 429), (400, 502)])
def test_gemini_errors_are_explained(monkeypatch, gemini_status, our_status):
    error = errors.APIError(gemini_status, {"error": {"message": "No"}})
    fake_gemini(monkeypatch, error=error)

    with pytest.raises(AppError) as caught:
        llm.generate("Hi")

    assert caught.value.status == our_status


def test_slow_gemini_is_explained(monkeypatch):
    fake_gemini(monkeypatch, error=httpx2.ReadTimeout("too slow"))

    with pytest.raises(AppError) as caught:
        llm.generate("Hi")

    assert caught.value.status == 504


def test_empty_answer_is_explained(monkeypatch):
    fake_gemini(monkeypatch, text=None)

    with pytest.raises(AppError) as caught:
        llm.generate("Hi")

    assert caught.value.status == 502
