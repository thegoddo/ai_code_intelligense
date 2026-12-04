from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app import llm, rag
from app.chunker import Chunk
from app.errors import AppError
from app.store import MemoryStore

app = FastAPI(title="AI Code Intelligence")
store = MemoryStore()


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    answer: str


class RepoRequest(BaseModel):
    url: str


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
def add_repo(request: RepoRequest) -> rag.IndexResult:
    return rag.index_repo(request.url, store)


@app.post("/repos/{owner}/{name}/search")
def search(owner: str, name: str, request: AskRequest) -> list[Chunk]:
    return rag.find_chunks(f"{owner}/{name}", request.question, store)
