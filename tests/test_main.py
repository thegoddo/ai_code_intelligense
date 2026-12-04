from fastapi.testclient import TestClient

from app import llm
from app.errors import AppError
from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ask_returns_the_answer(monkeypatch):
    monkeypatch.setattr(llm, "generate", lambda prompt: f"You said: {prompt}")

    response = client.post("/ask", json={"question": "Hi"})

    assert response.status_code == 200
    assert response.json() == {"answer": "You said: Hi"}


def test_app_errors_become_json(monkeypatch):
    def fail(prompt):
        raise AppError("Too busy", 429)

    monkeypatch.setattr(llm, "generate", fail)

    response = client.post("/ask", json={"question": "Hi"})

    assert response.status_code == 429
    assert response.json() == {"detail": "Too busy"}
