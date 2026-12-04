import pytest

from app.chunker import Chunk
from app.store import MemoryStore, cosine_similarity


def make_chunk(name):
    return Chunk(file="a.py", name=name, start_line=1, end_line=2, text=name)


def test_similarity_compares_direction():
    assert cosine_similarity([1, 0], [2, 0]) == pytest.approx(1)
    assert cosine_similarity([1, 0], [0, 1]) == pytest.approx(0)


def test_search_returns_the_closest_chunks_from_one_repo():
    store = MemoryStore()
    store.replace("o/n", [make_chunk("far"), make_chunk("near")], [[0, 1], [1, 0.1]])
    store.replace("o/other", [make_chunk("other")], [[1, 0]])

    assert [chunk.name for chunk in store.search("o/n", [1, 0])] == ["near", "far"]
    assert [chunk.name for chunk in store.search("o/n", [1, 0], k=1)] == ["near"]


def test_replace_removes_old_chunks_and_ignores_case():
    store = MemoryStore()
    store.replace("o/n", [make_chunk("old")], [[1, 0]])
    store.replace("O/N", [make_chunk("new")], [[1, 0]])

    assert store.has("O/n")
    assert [chunk.name for chunk in store.search("o/n", [1, 0])] == ["new"]
