.PHONY: dev up down build backend frontend test lint migrate ingest e2e

PYTHON ?= python3

# Chạy toàn bộ stack bằng Docker Compose
dev: up

up:
	docker compose up --build

down:
	docker compose down -v

build:
	docker compose build

# Chạy riêng từng service (tự tạo venv/.env nếu cần)
backend:
	./scripts/run_backend.sh

frontend:
	./scripts/run_frontend.sh

# Test backend (và frontend nếu đã cài node_modules)
test:
	cd backend && $(PYTHON) -m pytest
	cd frontend && pnpm test -- --run

migrate:
	cd backend && $(PYTHON) -m alembic upgrade head

ingest:
	cd backend && $(PYTHON) scripts/ingest_pdf.py $(FILE)

e2e:
	$(PYTHON) scripts/e2e_test.py
