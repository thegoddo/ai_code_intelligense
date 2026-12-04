from typing import Annotated

from fastapi import Depends, FastAPI, Path, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, StringConstraints

from app import rag, review
from app.config import settings
from app.errors import AppError
from app.store import PgStore, Store

app = FastAPI(
    title="AI Code Intelligence",
    description="Ask questions about a GitHub repo, find bugs in it and review pull requests.",
)

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class RepoRequest(BaseModel):
    url: Text


class AskRequest(BaseModel):
    question: Text


class BugsRequest(BaseModel):
    file: Text


def get_store() -> Store:
    return PgStore(settings.database_url)


def get_repo(owner: str, name: str) -> str:
    return f"{owner}/{name}"


# FastAPI runs these functions for each request, and passes the results to the endpoint.
StoreDep = Annotated[Store, Depends(get_store)]
RepoDep = Annotated[str, Depends(get_repo)]


@app.exception_handler(AppError)
def handle_app_error(request: Request, error: AppError) -> JSONResponse:
    return JSONResponse(status_code=error.status, content={"detail": error.message})


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/repos")
def add_repo(request: RepoRequest, store: StoreDep) -> rag.IndexResult:
    """Download a public GitHub repo and index it. Do this first."""
    return rag.index_repo(request.url, store)


@app.post("/repos/{owner}/{name}/ask")
def ask(repo: RepoDep, request: AskRequest, store: StoreDep) -> rag.Answer:
    """Answer a question about the code."""
    return rag.answer(repo, request.question, store)


@app.post("/repos/{owner}/{name}/bugs")
def find_bugs(repo: RepoDep, request: BugsRequest, store: StoreDep) -> review.Findings:
    """Find likely bugs in one file."""
    return review.find_bugs(repo, request.file, store)


@app.post("/repos/{owner}/{name}/pulls/{number}/review")
def review_pull(
    repo: RepoDep, number: Annotated[int, Path(ge=1)], store: StoreDep
) -> review.Findings:
    """Find likely bugs in the changes of a pull request."""
    return review.review_pull(repo, number, store)
