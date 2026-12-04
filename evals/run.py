"""Measure how often search finds the right code.

Run with: python -m evals.run
Or, for the LangChain version: python -m evals.run --langchain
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


def is_hit(expected: dict[str, str], chunks: list[Chunk]) -> bool:
    place = (expected["file"], expected["name"])
    return place in [(chunk.file, chunk.name) for chunk in chunks]


def choose_search(store: PgStore) -> Callable[[str], list[Chunk]]:
    if "--langchain" in sys.argv:
        retriever = langchain_rag.build_retriever(store.load(REPO))
        return lambda question: langchain_rag.to_chunks(retriever.invoke(question))
    return lambda question: rag.find_chunks(REPO, question, store)


def main() -> None:
    store = PgStore(settings.database_url)
    if not store.has(REPO):
        rag.index_repo(f"https://github.com/{REPO}", store)

    search = choose_search(store)
    questions = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
    hits = 0
    for expected in questions:
        chunks = search(expected["question"])
        if is_hit(expected, chunks):
            hits += 1
            print(f"HIT   {expected['question']}")
        else:
            print(f"MISS  {expected['question']}")
            print(f"      wanted: {expected['name']}")
            print(f"      found:  {', '.join(chunk.name for chunk in chunks)}")
    print(f"Score: {hits}/{len(questions)}")


if __name__ == "__main__":
    main()
