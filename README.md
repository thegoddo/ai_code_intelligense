# AI Code Intelligence

Ask questions about a GitHub repo and get answers that point to the code.

I'm building this to learn how LLM apps work, one small step at a time. Finding
bugs and reviewing pull requests come later.

## Setup

Needs Python 3.12, and Docker or Podman. In PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
copy .env.example .env
```

Then put your Gemini API key in `.env`.

## Run

Start the database. If Docker or Podman is inside WSL, run this there and keep
the WSL window open:

```bash
docker compose up -d
```

Start the app in PowerShell, then open http://127.0.0.1:8000/docs

```powershell
fastapi dev app/main.py
```

## Measure search quality

```powershell
python -m evals.run
```

## Test

```powershell
python -m pytest
```
