# AI Code Intelligence

Ask questions about a GitHub repo and get answers that point to the code.

I'm building this to learn how LLM apps work, one small step at a time. Finding
bugs and reviewing pull requests come later.

## Setup

Needs Python 3.12. In PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Run

```powershell
fastapi dev app/main.py
```

Then open http://127.0.0.1:8000/docs

## Test

```powershell
python -m pytest
```
