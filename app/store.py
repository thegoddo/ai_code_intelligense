import json
import math

import psycopg

from app.chunker import Chunk
from app.errors import AppError
from app.llm import VECTOR_SIZE

SCHEMA = f"""
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS chunks (
    repo text NOT NULL,
    file text NOT NULL,
    name text NOT NULL,
    start_line integer NOT NULL,
    end_line integer NOT NULL,
    text text NOT NULL,
    embedding vector({VECTOR_SIZE}) NOT NULL
);
"""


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

    def list_repos(self) -> list[str]:
        return sorted(self.repos)

    def list_files(self, repo: str) -> list[str]:
        return sorted({chunk.file for chunk, _ in self.load(repo)})

    def search(
        self, repo: str, vector: list[float], k: int = 5, containing: str = ""
    ) -> list[Chunk]:
        """Return the k chunks closest to this embedding, if their name or text contains this."""
        ranked = sorted(
            self.repos[repo.lower()],
            key=lambda item: cosine_similarity(item[1], vector),
            reverse=True,
        )
        wanted = containing.lower()
        matches = [c for c, _ in ranked if wanted in f"{c.name} {c.text}".lower()]
        return matches[:k]

    def load(self, repo: str) -> list[tuple[Chunk, list[float]]]:
        """Return every chunk in a repo with its embedding."""
        return list(self.repos.get(repo.lower(), []))


class PgStore:
    """Keeps chunks and their embeddings in PostgreSQL, so they survive a restart."""

    def __init__(self, database_url: str) -> None:
        self.database_url = database_url

    def connect(self) -> psycopg.Connection:
        try:
            connection = psycopg.connect(self.database_url, connect_timeout=5)
        except psycopg.OperationalError:
            raise AppError("The database isn't running. Start it with: docker compose up -d", 503)
        connection.execute(SCHEMA)
        return connection

    def replace(self, repo: str, chunks: list[Chunk], vectors: list[list[float]]) -> None:
        repo = repo.lower()
        rows = [
            (repo, c.file, c.name, c.start_line, c.end_line, c.text, str(vector))
            for c, vector in zip(chunks, vectors)
        ]
        # Both steps succeed or fail together, so a failure keeps the old chunks.
        with self.connect() as connection:
            connection.execute("DELETE FROM chunks WHERE repo = %s", [repo])
            connection.cursor().executemany(
                "INSERT INTO chunks VALUES (%s, %s, %s, %s, %s, %s, %s::vector)", rows
            )

    def has(self, repo: str) -> bool:
        with self.connect() as connection:
            rows = connection.execute("SELECT 1 FROM chunks WHERE repo = %s", [repo.lower()])
            return rows.fetchone() is not None

    def list_repos(self) -> list[str]:
        with self.connect() as connection:
            rows = connection.execute("SELECT DISTINCT repo FROM chunks ORDER BY repo")
            return [repo for (repo,) in rows]

    def list_files(self, repo: str) -> list[str]:
        with self.connect() as connection:
            rows = connection.execute(
                'SELECT DISTINCT file COLLATE "C" FROM chunks WHERE repo = %s ORDER BY 1',
                [repo.lower()],
            )
            return [file for (file,) in rows]

    def search(
        self, repo: str, vector: list[float], k: int = 5, containing: str = ""
    ) -> list[Chunk]:
        """Return the k chunks closest to this embedding, if their name or text contains this."""
        with self.connect() as connection:
            rows = connection.execute(
                """
                SELECT file, name, start_line, end_line, text FROM chunks
                WHERE repo = %s AND strpos(lower(name || ' ' || text), lower(%s)) > 0
                ORDER BY embedding <=> %s::vector LIMIT %s
                """,
                [repo.lower(), containing, str(vector), k],
            )
            return [Chunk(*row) for row in rows]

    def load(self, repo: str) -> list[tuple[Chunk, list[float]]]:
        """Return every chunk in a repo with its embedding."""
        with self.connect() as connection:
            rows = connection.execute(
                """
                SELECT file, name, start_line, end_line, text, embedding::text FROM chunks
                WHERE repo = %s
                """,
                [repo.lower()],
            )
            return [(Chunk(*row[:5]), json.loads(row[5])) for row in rows]


Store = MemoryStore | PgStore
