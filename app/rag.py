from dataclasses import dataclass

from app import chunker, github, llm
from app.chunker import Chunk
from app.errors import AppError
from app.store import MemoryStore

MAX_CHUNKS = 500


@dataclass(frozen=True)
class IndexResult:
    repo: str
    files: int
    chunks: int


def index_repo(url: str, store: MemoryStore) -> IndexResult:
    """Download a repo, split it into chunks, and store an embedding of each one."""
    repo = github.parse_repo_url(url)
    files = github.download_repo(repo)
    chunks = chunker.chunk_files(files)
    if len(chunks) > MAX_CHUNKS:
        raise AppError(f"{repo} has {len(chunks)} chunks. The limit is {MAX_CHUNKS}.", 400)

    # Embed everything first, so that a failure leaves the old index in place.
    vectors = llm.embed_documents([format_document(chunk) for chunk in chunks])
    store.replace(repo, chunks, vectors)
    return IndexResult(repo=repo, files=len(files), chunks=len(chunks))


def format_document(chunk: Chunk) -> str:
    return f"title: {chunk.file} {chunk.name} | text: {chunk.text}"


def find_chunks(repo: str, question: str, store: MemoryStore) -> list[Chunk]:
    if not store.has(repo):
        raise AppError(f"{repo} isn't indexed yet. Add it with POST /repos first.", 404)
    return store.search(repo, llm.embed_query(question))
