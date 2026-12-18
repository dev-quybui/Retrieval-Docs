#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
VENV_DIR="${VENV_DIR:-$BACKEND_DIR/.venv}"
HOST="${BACKEND_HOST:-0.0.0.0}"
PORT="${BACKEND_PORT:-8000}"

cd "$BACKEND_DIR"

if [ ! -d "$VENV_DIR" ]; then
  PYTHON_BIN="${PYTHON_BIN:-}"
  if [ -z "$PYTHON_BIN" ]; then
    for candidate in python3.11 python3.12 python3.13 python3; do
      if command -v "$candidate" >/dev/null 2>&1 \
        && "$candidate" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
        PYTHON_BIN="$candidate"
        break
      fi
    done
  fi

  if [ -z "$PYTHON_BIN" ]; then
    echo "Không tìm thấy Python 3.11+. Cài Python 3.11+ hoặc dùng 'docker compose up'." >&2
    exit 1
  fi

  echo "Tạo virtualenv tại $VENV_DIR bằng $PYTHON_BIN..."
  "$PYTHON_BIN" -m venv "$VENV_DIR"
fi

# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

if [ ! -f "$VENV_DIR/.installed" ] || [ "$BACKEND_DIR/pyproject.toml" -nt "$VENV_DIR/.installed" ]; then
  echo "Cài dependencies backend..."
  python -m pip install -e ".[dev]"
  touch "$VENV_DIR/.installed"
fi

if [ ! -f .env ]; then
  cp .env.example .env
  echo "Đã tạo backend/.env từ .env.example (PostgreSQL mặc định)."
fi

echo "Backend: http://localhost:$PORT  |  Swagger: http://localhost:$PORT/api/docs"
exec uvicorn app.main:app --reload --host "$HOST" --port "$PORT"
