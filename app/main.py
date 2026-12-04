from fastapi import FastAPI

app = FastAPI(title="AI Code Intelligence")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
