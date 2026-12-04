from typing import Annotated

from fastapi import BackgroundTasks, Depends, FastAPI, Path, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, StringConstraints

from app import github, jobs, rag, review
from app.config import settings
from app.errors import AppError
from app.store import PgStore, Store

app = FastAPI(
    title="AI Code Intelligence",
    description="Ask questions about a GitHub repo, find bugs in it and review pull requests.",
)

# Browsers block a page from calling another address unless that address allows it.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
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
    return f"{owner}/{name}".lower()


# FastAPI runs these functions for each request, and passes the results to the endpoint.
StoreDep = Annotated[Store, Depends(get_store)]
RepoDep = Annotated[str, Depends(get_repo)]


@app.exception_handler(AppError)
def handle_app_error(request: Request, error: AppError) -> JSONResponse:
    return JSONResponse(status_code=error.status, content={"detail": error.message})


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/repos")
def list_repos(store: StoreDep) -> list[str]:
    """List the repos that are ready."""
    return store.list_repos()


@app.post("/repos", status_code=202)
def add_repo(request: RepoRequest, tasks: BackgroundTasks, store: StoreDep) -> jobs.RepoStatus:
    """Start indexing a public GitHub repo. Do this first."""
    repo = github.parse_repo_url(request.url)
    if jobs.is_running(repo):
        return jobs.statuses[repo]
    tasks.add_task(jobs.run, repo, store)  # Runs after the response is sent.
    return jobs.start(repo)


@app.get("/repos/{owner}/{name}")
def get_status(repo: RepoDep, store: StoreDep) -> jobs.RepoStatus:
    """Check whether a repo is ready, and how far its indexing is."""
    return jobs.get_status(repo, store)


@app.get("/repos/{owner}/{name}/files")
def list_files(repo: RepoDep, store: StoreDep) -> list[str]:
    """List the files in a repo."""
    rag.check_indexed(repo, store)
    return store.list_files(repo)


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
