#!/usr/bin/env bash
# Run AI Code Intelligence.
#
#   ./run.sh up      everything in Docker: http://localhost:3000
#   ./run.sh dev     database in Docker, backend and frontend on this computer
#   ./run.sh setup   install the Python and frontend dependencies
#   ./run.sh test    backend and frontend tests
#   ./run.sh logs    follow the Docker logs
#   ./run.sh down    stop the Docker containers
set -euo pipefail
cd "$(dirname "$0")"

die() { echo "error: $*" >&2; exit 1; }

compose() {
  local tool
  for tool in docker podman; do
    if command -v "$tool" >/dev/null; then "$tool" compose "$@"; return; fi
  done
  die "Docker or Podman is needed, and neither is on the PATH."
}

check_env() {
  if [[ ! -f .env ]]; then
    cp .env.example .env
    die "Created .env from .env.example. Add your GEMINI_API_KEY to it, then run this again."
  fi
  grep -Eq '^GEMINI_API_KEY=[^[:space:]]' .env ||
    die "GEMINI_API_KEY is empty in .env. Get a key at https://aistudio.google.com/apikey"
}

# The venv keeps its programs in bin/ on Linux and macOS, Scripts/ on Windows.
venv_bin() {
  if [[ -d .venv/Scripts ]]; then echo .venv/Scripts; else echo .venv/bin; fi
}

setup() {
  if [[ ! -d .venv ]]; then
    echo "Creating .venv with Python 3.12"
    if command -v python3.12 >/dev/null; then python3.12 -m venv .venv
    elif command -v py >/dev/null; then py -3.12 -m venv .venv
    else die "Python 3.12 is needed."
    fi
  fi
  "$(venv_bin)/python" -m pip install -q -r requirements.txt
  [[ -d web/node_modules ]] || (cd web && bun install)
}

dev() {
  check_env
  setup
  compose up -d db
  local bin
  bin="$(venv_bin)"
  # Stop both servers when this script ends (Ctrl+C or either one exits).
  trap 'kill 0' EXIT
  "$bin/fastapi" dev app/main.py &
  (cd web && bun run dev) &
  echo "App: http://localhost:3000   API: http://127.0.0.1:8000/docs   (Ctrl+C stops both)"
  wait -n
}

run_tests() {
  setup
  local failed=0
  "$(venv_bin)/python" -m pytest || failed=1
  (cd web && bun test) || failed=1
  [[ $failed -eq 0 ]] || die "Tests failed."
}

case "${1:-help}" in
  up)
    check_env
    compose up -d --build
    echo "App: http://localhost:3000   API: http://127.0.0.1:8000/docs"
    ;;
  dev) dev ;;
  setup) setup ;;
  test) run_tests ;;
  logs) compose logs -f ;;
  down) compose down ;;
  help | -h | --help) sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//' ;;
  *) die "unknown command '$1'. Try: ./run.sh help" ;;
esac
