import math

from app.chunker import Chunk


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compare directions: 1 means the same meaning, 0 means unrelated."""
    dot_product = sum(x * y for x, y in zip(a, b))
    return dot_product / (math.hypot(*a) * math.hypot(*b))


class MemoryStore:
    """Keeps chunks and their embeddings in memory, so a restart loses them."""

    def __init__(self) -> None:
        self.repos: dict[str, list[tuple[Chunk, list[float]]]] = {}

    def replace(self, repo: str, chunks: list[Chunk], vectors: list[list[float]]) -> None:
        self.repos[repo.lower()] = list(zip(chunks, vectors))

    def has(self, repo: str) -> bool:
        return repo.lower() in self.repos

    def search(self, repo: str, vector: list[float], k: int = 5) -> list[Chunk]:
        """Return the k chunks whose embeddings are closest to this one."""
        ranked = sorted(
            self.repos[repo.lower()],
            key=lambda item: cosine_similarity(item[1], vector),
            reverse=True,
        )
        return [chunk for chunk, _ in ranked[:k]]
