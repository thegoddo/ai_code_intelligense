import pytest

from app import github, llm, rag
from app.errors import AppError
from app.store import MemoryStore

URL = "https://github.com/o/n"


def fake_repo(monkeypatch, files):
    monkeypatch.setattr(github, "download_repo", lambda repo: files)
    monkeypatch.setattr(llm, "embed_documents", lambda texts: [[1.0, 0.0] for _ in texts])
    monkeypatch.setattr(llm, "embed_query", lambda question: [1.0, 0.0])


def fail(*args):
    raise AppError("Too busy", 429)


def test_failed_reindexing_keeps_the_old_chunks(monkeypatch):
    store = MemoryStore()
    fake_repo(monkeypatch, {"a.py": "x = 1"})
    rag.index_repo(URL, store)

    monkeypatch.setattr(llm, "embed_documents", fail)
    with pytest.raises(AppError):
        rag.index_repo(URL, store)

    assert [chunk.text for chunk in rag.find_chunks("o/n", "x?", store)] == ["x = 1"]


def test_large_repos_are_refused_before_embedding(monkeypatch):
    fake_repo(monkeypatch, {f"{number}.py": "x = 1" for number in range(501)})
    monkeypatch.setattr(llm, "embed_documents", fail)

    with pytest.raises(AppError) as caught:
        rag.index_repo(URL, MemoryStore())

    assert caught.value.status == 400


def test_searching_an_unknown_repo_is_explained():
    with pytest.raises(AppError) as caught:
        rag.find_chunks("o/n", "x?", MemoryStore())

    assert caught.value.status == 404
