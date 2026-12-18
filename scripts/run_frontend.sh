#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FRONTEND_DIR="$ROOT_DIR/frontend"
PORT="${FRONTEND_PORT:-3000}"

cd "$FRONTEND_DIR"

if [ ! -d node_modules ]; then
  if [ -f pnpm-lock.yaml ] && command -v pnpm >/dev/null 2>&1; then
    echo "Cài dependencies frontend bằng pnpm..."
    pnpm install
  else
    echo "Cài dependencies frontend bằng npm..."
    pnpm install
  fi
fi

if [ ! -f .env.local ]; then
  cp .env.example .env.local
  echo "Đã tạo frontend/.env.local từ .env.example."
fi

echo "Frontend: http://localhost:$PORT"
exec ./node_modules/.bin/next dev --port "$PORT"
