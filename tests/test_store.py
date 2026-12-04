import pytest

from app.chunker import Chunk
from app.config import settings
from app.errors import AppError
from app.llm import VECTOR_SIZE
from app.store import MemoryStore, PgStore, cosine_similarity

REPO = "test-only/a"
OTHER_REPO = "test-only/b"


@pytest.fixture(params=["memory", "postgres"])
def store(request):
    """Run each test twice: once in memory and once in the real database."""
    if request.param == "memory":
        yield MemoryStore()
        return

    store = PgStore(settings.database_url)
    try:
        store.has(REPO)
    except AppError:
        pytest.skip("The database isn't running.")
    yield store
    with store.connect() as connection:
        connection.execute("DELETE FROM chunks WHERE repo IN (%s, %s)", [REPO, OTHER_REPO])


def make_chunk(name):
    return Chunk(file="a.py", name=name, start_line=1, end_line=2, text=name)


def make_vector(x, y):
    return [x, y] + [0.0] * (VECTOR_SIZE - 2)


def test_similarity_compares_direction():
    assert cosine_similarity([1, 0], [2, 0]) == pytest.approx(1)
    assert cosine_similarity([1, 0], [0, 1]) == pytest.approx(0)


def test_search_returns_the_closest_chunks_from_one_repo(store):
    vectors = [make_vector(0, 1), make_vector(1, 0.1)]
    store.replace(REPO, [make_chunk("far"), make_chunk("near")], vectors)
    store.replace(OTHER_REPO, [make_chunk("other")], [make_vector(1, 0)])

    assert store.search(REPO, make_vector(1, 0)) == [make_chunk("near"), make_chunk("far")]
    assert store.search(REPO, make_vector(1, 0), k=1) == [make_chunk("near")]
    assert store.search(REPO, make_vector(1, 0), containing="FAR") == [make_chunk("far")]


def test_every_piece_of_a_function_is_found_by_its_name(store):
    piece = Chunk("a.py", "Signer.unsign", 9, 9, "age > max_age")
    store.replace(REPO, [piece], [make_vector(1, 0)])

    assert store.search(REPO, make_vector(1, 0), containing="unsign") == [piece]


def test_repos_and_their_files_are_listed(store):
    chunks = [make_chunk("x"), make_chunk("y")]
    store.replace(REPO, chunks, [make_vector(1, 0)] * 2)

    assert REPO in store.list_repos()
    assert store.list_files(REPO) == ["a.py"]


def test_replace_removes_old_chunks_and_ignores_case(store):
    store.replace(REPO, [make_chunk("old")], [make_vector(1, 0)])
    store.replace(REPO.upper(), [make_chunk("new")], [make_vector(1, 0)])

    assert store.has(REPO.title())
    assert store.search(REPO, make_vector(1, 0)) == [make_chunk("new")]


def test_load_returns_chunks_with_their_embeddings(store):
    store.replace(REPO, [make_chunk("a")], [make_vector(1, 0)])

    assert store.load(REPO) == [(make_chunk("a"), make_vector(1, 0))]


def test_stopped_database_is_explained():
    with pytest.raises(AppError) as caught:
        PgStore("postgresql://127.0.0.1:1/code").has(REPO)

    assert caught.value.status == 503
