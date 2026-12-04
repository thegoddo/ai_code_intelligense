from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app import chunker, github, llm
from app.errors import AppError

app = FastAPI(title="AI Code Intelligence")


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    answer: str


class RepoRequest(BaseModel):
    url: str


class RepoResponse(BaseModel):
    repo: str
    files: int
    chunks: int


@app.exception_handler(AppError)
def handle_app_error(request: Request, error: AppError) -> JSONResponse:
    return JSONResponse(status_code=error.status, content={"detail": error.message})


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/ask")
def ask(request: AskRequest) -> AskResponse:
    return AskResponse(answer=llm.generate(request.question))


@app.post("/repos")
def add_repo(request: RepoRequest) -> RepoResponse:
    repo = github.parse_repo_url(request.url)
    files = github.download_repo(repo)
    chunks = chunker.chunk_files(files)
    return RepoResponse(repo=repo, files=len(files), chunks=len(chunks))
