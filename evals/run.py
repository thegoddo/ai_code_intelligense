"""Measure how often search finds the right code.

Run with: python -m evals.run
Add --langchain to test the LangChain version, or --reindex to index the repo again.
"""

import json
import sys
from collections.abc import Callable
from pathlib import Path

from app import langchain_rag, rag
from app.chunker import Chunk
from app.config import settings
from app.store import PgStore

REPO = "pallets/itsdangerous"
QUESTIONS_FILE = Path(__file__).with_name("questions.json")
DEPTH = 20


def find_rank(expected: dict[str, str], chunks: list[Chunk]) -> int | None:
    """Return the position of the right chunk, starting at 1, or None if it's missing."""
    for rank, chunk in enumerate(chunks, start=1):
        is_right_place = (chunk.file, chunk.name) == (expected["file"], expected["name"])
        if is_right_place and expected.get("text", "") in chunk.text:
            return rank
    return None


def choose_search(store: PgStore) -> Callable[[str], list[Chunk]]:
    if "--langchain" in sys.argv:
        retriever = langchain_rag.build_retriever(store.load(REPO), DEPTH)
        return lambda question: langchain_rag.to_chunks(retriever.invoke(question))
    return lambda question: rag.find_chunks(REPO, question, store, DEPTH)


def main() -> None:
    store = PgStore(settings.database_url)
    if "--reindex" in sys.argv or not store.has(REPO):
        rag.index_repo(f"https://github.com/{REPO}", store)

    search = choose_search(store)
    questions = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
    ranks = []
    for expected in questions:
        rank = find_rank(expected, search(expected["question"]))
        ranks.append(rank)
        print(f"{f'#{rank}' if rank else 'not found':10} {expected['question']}")

    for top in (5, 10, DEPTH):
        hits = sum(1 for rank in ranks if rank and rank <= top)
        print(f"In the top {top}: {hits}/{len(questions)}")


if __name__ == "__main__":
    main()
