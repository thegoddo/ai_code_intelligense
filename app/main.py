from typing import Annotated

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, StringConstraints

from app import rag
from app.config import settings
from app.errors import AppError
from app.store import PgStore

app = FastAPI(title="AI Code Intelligence")
store = PgStore(settings.database_url)


class AskRequest(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class RepoRequest(BaseModel):
    url: str


@app.exception_handler(AppError)
def handle_app_error(request: Request, error: AppError) -> JSONResponse:
    return JSONResponse(status_code=error.status, content={"detail": error.message})


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/repos")
def add_repo(request: RepoRequest) -> rag.IndexResult:
    return rag.index_repo(request.url, store)


@app.post("/repos/{owner}/{name}/ask")
def ask(owner: str, name: str, request: AskRequest) -> rag.Answer:
    return rag.answer(f"{owner}/{name}", request.question, store)
