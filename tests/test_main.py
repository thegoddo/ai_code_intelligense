import pytest
from fastapi.testclient import TestClient

from app import github, jobs, llm, main, review
from app.errors import AppError
from app.store import MemoryStore

client = TestClient(main.app)


@pytest.fixture(autouse=True)
def use_memory_store():
    store = MemoryStore()
    main.app.dependency_overrides[main.get_store] = lambda: store
    yield
    main.app.dependency_overrides.clear()
    jobs.statuses.clear()


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_add_a_repo_then_ask_about_it(monkeypatch):
    monkeypatch.setattr(github, "download_repo", lambda repo: {"a.py": "x = 1"})
    monkeypatch.setattr(llm, "embed_documents", lambda texts, report: [[1.0, 0.0] for _ in texts])
    monkeypatch.setattr(llm, "embed_query", lambda question: [1.0, 0.0])
    monkeypatch.setattr(llm, "generate", lambda prompt, find_text: "x is 1")

    added = client.post("/repos", json={"url": "https://github.com/o/n"})
    asked = client.post("/repos/o/n/ask", json={"question": "What is x?"})

    assert added.status_code == 202
    assert added.json()["state"] == "indexing"
    assert client.get("/repos/o/n").json()["state"] == "ready"
    assert client.get("/repos").json() == ["o/n"]
    assert client.get("/repos/o/n/files").json() == ["a.py"]
    assert asked.json() == {
        "answer": "x is 1",
        "sources": [{"file": "a.py", "start_line": 1, "end_line": 1, "text": "x = 1"}],
    }


def test_failed_indexing_is_explained(monkeypatch):
    def fail(repo):
        raise AppError("o/n wasn't found.", 404)

    monkeypatch.setattr(github, "download_repo", fail)

    assert client.post("/repos", json={"url": "https://github.com/o/n"}).status_code == 202
    status = client.get("/repos/O/N").json()
    assert (status["state"], status["error"]) == ("failed", "o/n wasn't found.")


def test_a_repo_is_not_indexed_twice_at_once(monkeypatch):
    running = jobs.RepoStatus(repo="o/n", state="indexing", done=20, total=90)
    monkeypatch.setitem(jobs.statuses, "o/n", running)
    monkeypatch.setattr(github, "download_repo", lambda repo: pytest.fail("Started again"))

    added = client.post("/repos", json={"url": "https://github.com/o/n"})

    assert added.json()["done"] == 20


def test_unknown_repos_have_no_status():
    assert client.get("/repos/o/unknown").status_code == 404


def test_the_frontend_may_call_the_api():
    response = client.get("/health", headers={"Origin": "http://localhost:3000"})

    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_blank_questions_are_rejected():
    response = client.post("/repos/o/unknown/ask", json={"question": "   "})

    assert response.status_code == 422


def test_app_errors_become_json():
    response = client.post("/repos/o/unknown/ask", json={"question": "What is x?"})

    assert response.status_code == 404
    assert "isn't indexed" in response.json()["detail"]


def test_bugs_and_pull_requests_have_endpoints(monkeypatch):
    finding = {"file": "a.py", "line": 1, "title": "Crash", "explanation": "Why", "fix": "How"}
    line = {"file": "a.py", "number": 1, "kind": "same", "text": "x = 1"}
    result = review.Review(findings=[finding], lines=[line])
    calls = []
    for name in ("find_bugs", "review_pull"):
        monkeypatch.setattr(
            review, name, lambda repo, target, store: calls.append((repo, target)) or result
        )

    bugs = client.post("/repos/o/n/bugs", json={"file": "a.py"})
    pull = client.post("/repos/o/n/pulls/5/review")

    assert bugs.json() == pull.json() == {"findings": [finding], "lines": [line]}
    assert calls == [("o/n", "a.py"), ("o/n", 5)]


def test_pull_request_numbers_must_be_positive():
    assert client.post("/repos/o/n/pulls/0/review").status_code == 422
