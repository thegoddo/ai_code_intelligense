import pytest

from app import github, llm, rag
from app.chunker import Chunk
from app.errors import AppError
from app.store import MemoryStore

REPO = "o/n"


def fake_repo(monkeypatch, files):
    monkeypatch.setattr(github, "download_repo", lambda repo: files)
    monkeypatch.setattr(llm, "embed_documents", lambda texts, report: [[1.0, 0.0] for _ in texts])
    monkeypatch.setattr(llm, "embed_query", lambda question: [1.0, 0.0])


def fail(*args):
    raise AppError("Too busy", 429)


def test_failed_reindexing_keeps_the_old_chunks(monkeypatch):
    store = MemoryStore()
    fake_repo(monkeypatch, {"a.py": "x = 1"})
    rag.index_repo(REPO, store)

    fake_repo(monkeypatch, {"a.py": "x = 2"})
    monkeypatch.setattr(llm, "embed_documents", fail)
    with pytest.raises(AppError):
        rag.index_repo(REPO, store)

    assert [chunk.text for chunk in rag.find_chunks("o/n", "x?", store)] == ["x = 1"]


def test_reindexing_only_embeds_what_changed(monkeypatch):
    store = MemoryStore()
    fake_repo(monkeypatch, {"a.py": "x = 1", "b.py": "y = 1"})
    rag.index_repo(REPO, store)

    embedded = []
    fake_repo(monkeypatch, {"a.py": "x = 1", "b.py": "y = 2"})

    def embed_documents(texts, report):
        embedded.extend(texts)
        return [[1.0, 0.0] for _ in texts]

    monkeypatch.setattr(llm, "embed_documents", embed_documents)
    rag.index_repo(REPO, store)

    assert embedded == ["title: b.py <top level> | text: y = 2"]


def test_large_repos_are_refused_before_embedding(monkeypatch):
    fake_repo(monkeypatch, {f"{number}.py": "x = 1" for number in range(501)})
    monkeypatch.setattr(llm, "embed_documents", fail)

    with pytest.raises(AppError) as caught:
        rag.index_repo(REPO, MemoryStore())

    assert caught.value.status == 400


def test_searching_an_unknown_repo_is_explained():
    with pytest.raises(AppError) as caught:
        rag.find_chunks("o/n", "x?", MemoryStore())

    assert caught.value.status == 404


def test_code_that_gemini_looks_up_is_added_to_the_sources(monkeypatch):
    store = MemoryStore()
    fake_repo(monkeypatch, {"a.py": "x = 1", "b.py": "y = 2"})
    monkeypatch.setattr(rag, "TOP_K", 1)
    monkeypatch.setattr(llm, "generate", lambda prompt, find_text: find_text("Y ="))
    rag.index_repo(REPO, store)

    result = rag.answer("o/n", "What is y?", store)

    assert "y = 2" in result.answer
    assert [source.file for source in result.sources] == ["a.py", "b.py"]


def test_prompt_contains_the_question_and_the_code():
    chunk = Chunk(file="a.py", name="x", start_line=3, end_line=4, text="x = {1}")

    prompt = rag.build_prompt("What is x?", [chunk])

    assert "What is x?" in prompt
    assert "a.py:3-4" in prompt
    assert "x = {1}" in prompt
