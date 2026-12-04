"""Index repos in the background, and remember how far each one is."""

from typing import Literal

from pydantic import BaseModel

from app import rag
from app.errors import AppError
from app.store import Store


class RepoStatus(BaseModel):
    repo: str
    state: Literal["indexing", "ready", "failed"]
    done: int = 0
    total: int = 0
    error: str = ""


statuses: dict[str, RepoStatus] = {}


def is_running(repo: str) -> bool:
    return repo in statuses and statuses[repo].state == "indexing"


def start(repo: str) -> RepoStatus:
    statuses[repo] = RepoStatus(repo=repo, state="indexing")
    return statuses[repo]


def run(repo: str, store: Store) -> None:
    def report(done: int, total: int) -> None:
        statuses[repo] = RepoStatus(repo=repo, state="indexing", done=done, total=total)

    error = "Something went wrong while reading this repo. Try again."
    try:
        rag.index_repo(repo, store, report)
        error = ""
    except AppError as problem:
        error = problem.message
    finally:
        state = "failed" if error else "ready"
        statuses[repo] = RepoStatus(repo=repo, state=state, error=error)


def get_status(repo: str, store: Store) -> RepoStatus:
    if repo in statuses:
        return statuses[repo]
    rag.check_indexed(repo, store)
    return RepoStatus(repo=repo, state="ready")
