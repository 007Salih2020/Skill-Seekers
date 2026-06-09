#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

STREAMLIT_PORT="${1:-${STREAMLIT_PORT:-8501}}"
API_PORT="${API_PORT:-8000}"

clear_caches() {
  find "$ROOT_DIR" -type d -name "__pycache__" -prune -exec rm -rf {} +
  rm -rf "$ROOT_DIR/.pytest_cache" "$ROOT_DIR/.ruff_cache"
  rm -rf "$HOME/.streamlit/cache" "$HOME/.cache/streamlit"
}

kill_port() {
  local port="$1"
  if command -v lsof >/dev/null 2>&1; then
    local pids
    pids="$(lsof -ti tcp:"$port" || true)"
    if [[ -n "$pids" ]]; then
      kill -9 $pids >/dev/null 2>&1 || true
    fi
  fi
}

bootstrap_env() {
  if [[ ! -d "$ROOT_DIR/.venv" && "${RUNNING_IN_DOCKER:-0}" != "1" ]]; then
    python3 -m venv "$ROOT_DIR/.venv"
  fi

  if [[ -d "$ROOT_DIR/.venv" ]]; then
    # shellcheck disable=SC1091
    source "$ROOT_DIR/.venv/bin/activate"
  fi

  if ! python -c "import fastapi, streamlit, faiss" >/dev/null 2>&1; then
    python -m pip install -r requirements.txt
  fi
}

main() {
  export PYTHONPATH="$ROOT_DIR:${PYTHONPATH:-}"

  clear_caches
  kill_port "$STREAMLIT_PORT"
  kill_port "$API_PORT"
  bootstrap_env

  python scripts/bootstrap_demo.py

  uvicorn app.main:app --host 0.0.0.0 --port "$API_PORT" &
  API_PID=$!
  trap 'kill "$API_PID" >/dev/null 2>&1 || true' EXIT

  exec streamlit run ui.py --server.address localhost --server.port "$STREAMLIT_PORT"
}

main "$@"
