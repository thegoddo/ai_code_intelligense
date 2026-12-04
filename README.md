# AI Code Intelligence

A FastAPI backend that answers questions about a GitHub repo, finds likely bugs in
its files and reviews its pull requests.

**Built with:** FastAPI, Gemini, PostgreSQL + pgvector, Tree-sitter, LangChain, Docker

## How it works

1. **Index:** download a public repo, split the code by function with Tree-sitter, and
   store an embedding of each piece in PostgreSQL.
2. **Ask:** find the pieces closest to the question and send them to Gemini. If that
   isn't enough, Gemini can look up more code before it answers (tool calling).
3. **Review:** ask Gemini for likely bugs as structured JSON, then have a second call try
   to prove each one wrong. Only the bugs that survive are returned.

## API

| Endpoint | Body | What it does |
|---|---|---|
| `POST /repos` | `{"url": "https://github.com/pallets/itsdangerous"}` | Index a repo. Do this first |
| `POST /repos/{owner}/{name}/ask` | `{"question": "..."}` | Answer a question, with sources |
| `POST /repos/{owner}/{name}/bugs` | `{"file": "src/itsdangerous/signer.py"}` | Find likely bugs in a file |
| `POST /repos/{owner}/{name}/pulls/{number}/review` | – | Review a pull request |

## Run

You need Docker or Podman, and a [Gemini API key](https://aistudio.google.com/apikey).
Copy `.env.example` to `.env`, add your key, then run:

```bash
docker compose up -d --build
```

Open http://127.0.0.1:8000/docs to try it.

## Develop

Needs Python 3.12. This runs only the database in Docker:

```bash
docker compose up -d db
```

Then, in PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
fastapi dev app/main.py
```

Run the tests with `python -m pytest`. They don't call Gemini or GitHub.

## Evaluation

| What | Result |
|---|---|
| Right code in the top 10 search results | 10 of 11 questions |
| Planted bugs found | 7 of 7, with no false alarms |

These are small test sets. See [evals/results.md](evals/results.md) for the details.

## Limits

- Public repos only, up to 500 pieces of code (a small repo).
- Reviews are returned by the API, not posted to GitHub.
- There are no user accounts, so don't put it on the internet as it is.
