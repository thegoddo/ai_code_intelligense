from fastapi.testclient import TestClient

from app import github, llm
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


def test_add_a_repo_then_search_it(monkeypatch):
    monkeypatch.setattr(github, "download_repo", lambda repo: {"a.py": "x = 1", "b.md": "# Hi"})
    monkeypatch.setattr(llm, "embed_documents", lambda texts: [[1.0, 0.0], [0.0, 1.0]])
    monkeypatch.setattr(llm, "embed_query", lambda question: [0.0, 1.0])

    added = client.post("/repos", json={"url": "https://github.com/o/n"})
    found = client.post("/repos/o/n/search", json={"question": "Hi?"})

    assert added.json() == {"repo": "o/n", "files": 2, "chunks": 2}
    assert [chunk["file"] for chunk in found.json()] == ["b.md", "a.py"]


def test_app_errors_become_json(monkeypatch):
    def fail(prompt):
        raise AppError("Too busy", 429)

    monkeypatch.setattr(llm, "generate", fail)

    response = client.post("/ask", json={"question": "Hi"})

    assert response.status_code == 429
    assert response.json() == {"detail": "Too busy"}
