import pytest
from fastapi.testclient import TestClient

from app import github, llm, main
from app.store import MemoryStore

client = TestClient(main.app)


@pytest.fixture(autouse=True)
def use_memory_store(monkeypatch):
    monkeypatch.setattr(main, "store", MemoryStore())


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_add_a_repo_then_ask_about_it(monkeypatch):
    monkeypatch.setattr(github, "download_repo", lambda repo: {"a.py": "x = 1"})
    monkeypatch.setattr(llm, "embed_documents", lambda texts: [[1.0, 0.0] for _ in texts])
    monkeypatch.setattr(llm, "embed_query", lambda question: [1.0, 0.0])
    monkeypatch.setattr(llm, "generate", lambda prompt, find_text: "x is 1")

    added = client.post("/repos", json={"url": "https://github.com/o/n"})
    asked = client.post("/repos/o/n/ask", json={"question": "What is x?"})

    assert added.json() == {"repo": "o/n", "files": 1, "chunks": 1}
    assert asked.json() == {
        "answer": "x is 1",
        "sources": [{"file": "a.py", "start_line": 1, "end_line": 1}],
    }


def test_blank_questions_are_rejected():
    response = client.post("/repos/o/unknown/ask", json={"question": "   "})

    assert response.status_code == 422


def test_app_errors_become_json():
    response = client.post("/repos/o/unknown/ask", json={"question": "What is x?"})

    assert response.status_code == 404
    assert "isn't indexed" in response.json()["detail"]
