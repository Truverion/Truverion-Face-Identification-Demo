#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

usage() {
  cat <<'EOF'
Usage:
  ./run_all.sh -s    Start Streamlit only
  ./run_all.sh -f    Start FastAPI only
  ./run_all.sh       Start both Streamlit and FastAPI
  ./run_all.sh -h    Show this help

Environment variables:
  STREAMLIT_PORT     Streamlit port (default: 8501)
  API_PORT           FastAPI port (default: 8000)
EOF
}

MODE="${1:-both}"
if [[ $# -gt 1 ]]; then
  usage
  exit 2
fi

case "$MODE" in
  -s|--streamlit)
    MODE="streamlit"
    ;;
  -f|--fastapi)
    MODE="fastapi"
    ;;
  both)
    ;;
  -h|--help)
    usage
    exit 0
    ;;
  *)
    echo "Error: unknown option '$MODE'"
    usage
    exit 2
    ;;
esac

export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"
. "$ROOT/native_env.sh"

case "$MODE" in
  streamlit)
    if [[ ! -x .venv/bin/streamlit ]]; then
      echo "Streamlit is not installed in .venv. Run ./install.sh first."
      exit 1
    fi
    echo "Starting Truverion Face Search UI on port ${STREAMLIT_PORT:-8501}..."
    exec .venv/bin/streamlit run streamlit/app.py \
      --server.address 127.0.0.1 \
      --server.port "${STREAMLIT_PORT:-8501}"
    ;;
  fastapi)
    if [[ ! -x .venv/bin/uvicorn ]]; then
      echo "FastAPI/Uvicorn is not installed in .venv. Run ./install.sh first."
      exit 1
    fi
    echo "Starting Truverion FastAPI on port ${API_PORT:-8000}..."
    exec .venv/bin/uvicorn api.app:app \
      --host 127.0.0.1 \
      --port "${API_PORT:-8000}"
    ;;
  both)
    if [[ ! -x .venv/bin/streamlit || ! -x .venv/bin/uvicorn ]]; then
      echo "Required dependencies are missing from .venv. Run ./install.sh first."
      exit 1
    fi

    echo "Starting Truverion FastAPI on port ${API_PORT:-8000}..."
    .venv/bin/uvicorn api.app:app \
      --host 127.0.0.1 \
      --port "${API_PORT:-8000}" &
    API_PID=$!

    cleanup() {
      kill "$API_PID" 2>/dev/null || true
      wait "$API_PID" 2>/dev/null || true
    }
    trap cleanup EXIT INT TERM

    echo "Starting Truverion Face Search UI on port ${STREAMLIT_PORT:-8501}..."
    .venv/bin/streamlit run streamlit/app.py \
      --server.address 127.0.0.1 \
      --server.port "${STREAMLIT_PORT:-8501}"
    ;;
esac
