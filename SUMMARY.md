# Private-Retrieval-Docs — Tổng quan project (root)

Tóm tắt toàn bộ repository để đọc lại/tra cứu nhanh mà không cần crawl source.

**Tài liệu chi tiết từng phần:**

| Phần | File tóm tắt | Nội dung |
| --- | --- | --- |
| Root | `SUMMARY.md` (file này) | Kiến trúc, quickstart, Docker, scripts, Makefile, env, quyết định chung |
| Backend | [`backend/SUMMARY.md`](backend/SUMMARY.md) | FastAPI routes, models, pipeline RAG, extractor/chunking/embedder, CLI, tests |
| Frontend | [`frontend/SUMMARY.md`](frontend/SUMMARY.md) | Next.js App Router, components, hooks (SSE), lib, types, styling, tests |

Ngoài ra: [`README.md`](README.md) là hướng dẫn sử dụng đầy đủ (tiếng Việt).

---

## 1. Project làm gì?

**Retrieval tài liệu PDF nội bộ** (retrieval-only, **không dùng AI model/LLM/SLM**) theo format
**Sales Knowledge Base** (13 mục cố định):

1. Upload PDF → lưu file, validate.
2. Extract bằng `pypdf` → title/metadata + 13 section cho từng trang; phát hiện PDF scan/lỗi.
3. Chunk theo section, có overlap; giữ `page_number`, `section`, `chunk_index`.
4. Embed chunk + query bằng **embedding thủ công** (`HashingEmbedder`: feature hashing unigram + bigram,
   blake2b, chuẩn hóa L2) — **không dùng embedding AI** (không OpenAI/Cohere/SentenceTransformers).
5. Retrieval bằng cosine similarity (`numpy`), lọc threshold, top-k.
6. Trả kết quả qua `/api/chat`: citations + câu trả lời **extractive** dựng trực tiếp từ chunk,
   stream token qua **SSE** (không gọi LLM/SLM hay API ngoài). Câu hỏi về **công thức/cách tính** được
   trả theo cấu trúc 3 nhóm: `table (bảng) - column (cột)`, `formula (công thức)`,
   `conditions (điều kiện)`.

Frontend hiển thị chat streaming markdown, citation card mở rộng, quản lý tài liệu (upload kéo-thả,
progress, status polling), quản lý cuộc trò chuyện, dark mode, responsive.

---

## 2. Kiến trúc

```text
┌──────────────┐   HTTP/SSE    ┌──────────────────────┐   SQLAlchemy   ┌──────────────────┐
│  Next.js 14  │ ────────────▶ │  FastAPI (Python 3.11)│ ─────────────▶ │ PostgreSQL       │
│  React Query │ ◀──────────── │  /api/*               │                │ (mặc định)       │
│  Zustand     │  token/event  │  retrieval_pipeline   │                │ chunks.embedding │
└──────────────┘               │  pdf_extractor        │                │ lưu JSON         │
                               │  chunking / embedder  │                └──────────────────┘
                               │  retriever (numpy)    │
                               │  retrieval_pipeline   │
                               └──────────────────────┘
```

- Frontend (`:3000`) gọi backend (`:8000`, base `/api`) qua `NEXT_PUBLIC_API_URL`.
- Backend nói chuyện PostgreSQL (`:5432`, db `retrieval`); mặc định
  `postgresql+psycopg://postgres:postgres@localhost:5432/retrieval`.
- Embedding lưu dạng JSON trong bảng `chunks`, tính cosine bằng numpy → chạy được cả PostgreSQL và
  SQLite, không cần pgvector.

| Tầng | Công nghệ |
| --- | --- |
| Backend | FastAPI, Uvicorn, Pydantic v2, pydantic-settings, SQLAlchemy 2.0, Alembic, psycopg, pypdf, numpy (httpx chỉ dùng dev cho TestClient) |
| Frontend | Next.js 14.2.35 (App Router), React 18, TypeScript, TanStack Query v5, Zustand, Tailwind CSS + typography, react-markdown + remark-gfm, lucide-react, sonner |
| DB | PostgreSQL 16 (Docker Compose), mặc định; SQLite chỉ là fallback dev/test |
| Test/lint | pytest (14 tests), ruff, mypy; Vitest + Testing Library (1 test), ESLint, tsc |
| Hạ tầng | Docker Compose (db/backend/frontend), Makefile, pre-commit, editorconfig |

---

## 3. Cây thư mục

```text
.
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI entry, lifespan, CORS, API key middleware
│   │   ├── config.py               # Settings (pydantic-settings), PostgreSQL mặc định
│   │   ├── api/
│   │   │   ├── dependencies.py     # DbSession dependency
│   │   │   └── routes/{chat,documents,health,sessions}.py
│   │   ├── core/
│   │   │   ├── pdf_extractor.py    # 13 mục + metadata (pypdf)
│   │   │   ├── chunking.py         # chunk theo section + overlap
│   │   │   ├── embedder.py         # Embedder protocol + HashingEmbedder
│   │   │   ├── retriever.py        # cosine similarity (numpy)
│   │   │   └── retrieval_pipeline.py # Citation, RetrievalPipeline (retrieve → answer extractive)
│   │   ├── db/
│   │   │   ├── database.py         # engine, SessionLocal, Base, init_db
│   │   │   ├── models.py           # Document, Chunk, ChatSession, Message
│   │   │   └── migrations/         # Alembic env + 0001_initial
│   │   ├── schemas/{chat,document,session}.py
│   │   └── services/{chat_service,document_service}.py
│   ├── scripts/ingest_pdf.py       # CLI ingest PDF (không cần API)
│   ├── sample_docs/                # 11 PDF mẫu (KD001..KD010, Sales_Knowledge_Base.pdf)
│   ├── tests/                      # 14 pytest tests + fixtures/sample.pdf
│   ├── pyproject.toml, alembic.ini
│   ├── Dockerfile, .dockerignore, .env.example
│   └── .env                        # local, gitignored
├── frontend/
│   ├── src/
│   │   ├── app/                    # layout.tsx, page.tsx, providers.tsx, globals.css
│   │   ├── components/
│   │   │   ├── ChatApp.tsx, ThemeToggle.tsx
│   │   │   ├── chat/               # ChatWindow, MessageList, MessageBubble, ChatInput, CitationCard, TypingIndicator
│   │   │   ├── sidebar/            # Sidebar, ConversationList, DocumentManager
│   │   │   └── ui/                 # button, textarea, badge, skeleton
│   │   ├── hooks/                  # useChat (+ test), useDocuments, useSessions
│   │   ├── lib/                    # api, sse, store, utils
│   │   ├── types/index.ts
│   │   └── test/setup.ts
│   ├── package.json, package-lock.json, pnpm-lock.yaml, pnpm-workspace.yaml
│   ├── tsconfig.json, next.config.mjs, tailwind.config.ts, postcss.config.mjs
│   ├── vitest.config.ts, .eslintrc.json
│   ├── Dockerfile, .dockerignore, .env.example
│   └── .env.local                  # local, gitignored
├── scripts/
│   ├── run_backend.sh              # chạy riêng backend (tự tạo venv + cài deps + tạo .env)
│   ├── run_frontend.sh             # chạy riêng frontend (tự cài deps + tạo .env.local)
│   └── e2e_test.py                 # upload → hỏi → kiểm tra answer + citations
├── docker-compose.yml              # db (postgres:16-alpine) + backend + frontend
├── Makefile
├── README.md
├── .gitignore
├── .editorconfig
├── .pre-commit-config.yaml
├── LICENSE
├── SUMMARY.md                      # file này
└── venv/                           # venv local (gitignored)
```

---

## 4. Chạy nhanh

### 4.1 Toàn bộ stack bằng Docker Compose

Yêu cầu: Docker + Docker Compose v2.

```bash
docker compose up --build       # hoặc: make dev / make up
```

| Service | URL / Port | Ghi chú |
| --- | --- | --- |
| Frontend | http://localhost:3000 | Next.js production (`npm run build` → `npm start`) |
| Backend | http://localhost:8000 | FastAPI + Uvicorn |
| Swagger UI | http://localhost:8000/api/docs | OpenAPI tại `/api/openapi.json` |
| PostgreSQL | localhost:5432 | user/password `postgres`/`postgres`, db `retrieval` |

- Service `db`: `postgres:16-alpine`, volume `pgdata`, healthcheck `pg_isready`, network `retrieval-net`.
- Service `backend`:
  - `DATABASE_URL=postgresql+psycopg://postgres:postgres@db:5432/retrieval`
  - `UPLOAD_DIR=/app/data/uploads`, volume `uploads`
  - `CORS_ORIGINS=["http://localhost:3000"]`
  - env từ host: `API_KEY` (không còn biến LLM).
  - Chờ `db` healthy.
- Service `frontend`: build arg + env `NEXT_PUBLIC_API_URL=http://localhost:8000/api`, port 3000,
  depends_on backend.

Dừng stack (xóa volumes `pgdata` + `uploads`):

```bash
docker compose down -v          # hoặc: make down
```

### 4.2 Chạy riêng backend & frontend (không cần build cả stack)

Hai script độc lập trong `scripts/`:

```bash
# Bước 0 — chỉ cần PostgreSQL (DB mặc định)
docker compose up -d db

# Terminal 1 — backend
./scripts/run_backend.sh        # hoặc: make backend

# Terminal 2 — frontend
./scripts/run_frontend.sh       # hoặc: make frontend
```

**`scripts/run_backend.sh`**:

- Tìm Python 3.11+ (`PYTHON_BIN` nếu đặt; thử `python3.11`, `python3.12`, `python3.13`, `python3`).
- Tạo virtualenv tại `VENV_DIR` (mặc định `backend/.venv`) nếu chưa có.
- Cài `pip install -e ".[dev]"` lần đầu hoặc khi `pyproject.toml` mới hơn marker `.installed`.
- Copy `backend/.env.example` → `backend/.env` nếu chưa có.
- Chạy `uvicorn app.main:app --reload --host $BACKEND_HOST --port $BACKEND_PORT`
  (mặc định `0.0.0.0`, `8000`).

**`scripts/run_frontend.sh`**:

- Nếu chưa có `node_modules`: dùng `pnpm install` khi có `pnpm-lock.yaml` + `pnpm`, ngược lại `npm install`.
- Copy `frontend/.env.example` → `frontend/.env.local` nếu chưa có.
- Chạy `./node_modules/.bin/next dev --port $FRONTEND_PORT` (mặc định `3000`).

Biến môi trường hữu ích: `BACKEND_PORT`, `BACKEND_HOST`, `PYTHON_BIN`, `VENV_DIR`, `FRONTEND_PORT`.
Nếu đổi port, cập nhật `NEXT_PUBLIC_API_URL` trong `frontend/.env.local` (và `CORS_ORIGINS` backend nếu
đổi port frontend).

### 4.3 Chạy thủ công

**Backend** (yêu cầu Python 3.11+, PostgreSQL):

```bash
cd backend
python3.11 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env                 # DATABASE_URL mặc định PostgreSQL
uvicorn app.main:app --reload --port 8000
```

Bảng được tự tạo khi khởi động (`AUTO_CREATE_TABLES=true`). Muốn dùng Alembic:

```bash
export AUTO_CREATE_TABLES=false
alembic upgrade head
```

Muốn dùng SQLite cho dev nhanh: đặt `DATABASE_URL=sqlite:///./data/app.db` trong `backend/.env`.

**Frontend**:

```bash
cd frontend
pnpm install                          # hoặc npm install
cp .env.example .env.local            # NEXT_PUBLIC_API_URL=http://localhost:8000/api
pnpm run dev                          # hoặc npm run dev
```

### 4.4 E2E test

Cần stack (hoặc backend) đang chạy:

```bash
python scripts/e2e_test.py            # hoặc: make e2e
# đổi API: API_URL=http://localhost:8001/api python scripts/e2e_test.py
```

`scripts/e2e_test.py` (httpx):

1. `GET /api/health` → in health.
2. Upload `backend/sample_docs/KD001_Gross_Sales.pdf` qua `POST /api/documents/upload`.
3. Poll `GET /api/documents` tới khi status `ready` (timeout 60s; gặp `error` thì fail).
4. `POST /api/chat` với câu hỏi `"Công thức tính Gross Sales là gì?"`.
5. Parse SSE thủ công → ghép `token` thành answer, đếm `citations`, tìm `done`.
6. In answer + danh sách citation; fail nếu không có answer/citations/done.

---

## 5. Biến môi trường

### Backend (`backend/.env`, xem `backend/.env.example`)

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `DATABASE_URL` | `postgresql+psycopg://postgres:postgres@localhost:5432/retrieval` | Kết nối DB (compose đổi host thành `db`) |
| `UPLOAD_DIR` | `./data/uploads` | Thư mục lưu PDF upload (compose: `/app/data/uploads`) |
| `MAX_UPLOAD_MB` | `20` | Giới hạn upload |
| `CORS_ORIGINS` | `["http://localhost:3000"]` | JSON array origin cho CORS |
| `EMBEDDING_DIM` | `1024` | Số chiều vector hashing |
| `CHUNK_SIZE` | `800` | Ký tự/chunk |
| `CHUNK_OVERLAP` | `100` | Overlap |
| `TOP_K` | `5` | Số chunk retrieve |
| `SIMILARITY_THRESHOLD` | `0.05` | Ngưỡng cosine |
| `API_KEY` | rỗng | Nếu đặt, bật middleware `X-API-Key` (trừ health/docs/root) |
| `AUTO_CREATE_TABLES` | `true` | Tự tạo bảng khi startup; production nên `false` + Alembic |

> Backend retrieval-only: không còn field/biến cấu hình LLM (`LLM_*`), và `/api/health` không trả
> `llm_provider`.

### Frontend (`frontend/.env.local`, xem `frontend/.env.example`)

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000/api` (fallback trong code) | Base URL backend |
| `NEXT_PUBLIC_API_KEY` | rỗng | Gửi kèm `X-API-Key` nếu backend bật `API_KEY` (lộ trong bundle client) |

---

## 6. Makefile

```makefile
PYTHON ?= python3
```

| Target | Lệnh thực tế |
| --- | --- |
| `make dev` / `make up` | `docker compose up --build` |
| `make down` | `docker compose down -v` |
| `make build` | `docker compose build` |
| `make backend` | `./scripts/run_backend.sh` |
| `make frontend` | `./scripts/run_frontend.sh` |
| `make test` | `cd backend && $(PYTHON) -m pytest`; `cd frontend && pnpm test -- --run` |
| `make lint` | ruff check + format check (backend), mypy (backend), `npm run lint` (frontend) |
| `make migrate` | `cd backend && $(PYTHON) -m alembic upgrade head` |
| `make ingest FILE=...` | `cd backend && $(PYTHON) scripts/ingest_pdf.py $(FILE)` |
| `make e2e` | `$(PYTHON) scripts/e2e_test.py` |

---

## 7. Ingest PDF thủ công

```bash
# 1) CLI trực tiếp (không cần API)
cd backend
source .venv/bin/activate
python scripts/ingest_pdf.py sample_docs/KD001_Gross_Sales.pdf
python scripts/ingest_pdf.py sample_docs --recursive
# hoặc từ root: make ingest FILE=sample_docs/KD001_Gross_Sales.pdf

# 2) Qua API
curl -F "file=@backend/sample_docs/KD001_Gross_Sales.pdf" http://localhost:8000/api/documents/upload

# 3) Trong container (image đã gồm scripts/ + sample_docs/)
docker compose exec backend python scripts/ingest_pdf.py sample_docs/KD002_Sales_by_Store.pdf
```

---

## 8. API tóm tắt

Base `http://localhost:8000/api`; chi tiết request/response/SSE xem [`backend/SUMMARY.md`](backend/SUMMARY.md).

| Method | Endpoint | Mô tả |
| --- | --- | --- |
| GET | `/health` | App/DB status, số documents/chunks |
| POST | `/documents/upload` | Upload PDF multipart `file` (201), xử lý nền |
| GET | `/documents` | Danh sách tài liệu + status (`uploaded/extracting/embedding/ready/error`) |
| DELETE | `/documents/{id}` | Xóa tài liệu + chunks + file |
| POST | `/chat` | Retrieval-only SSE: events `session`, `citations`, `token`, `done` |
| GET | `/sessions` | Danh sách cuộc trò chuyện |
| POST | `/sessions` | Tạo cuộc trò chuyện |
| DELETE | `/sessions/{id}` | Xóa cuộc trò chuyện + messages |
| GET | `/sessions/{id}/messages` | Lịch sử messages kèm citations |

Ví dụ chat:

```bash
curl -N -X POST http://localhost:8000/api/chat \
  -H 'Content-Type: application/json' \
  -d '{"message":"Công thức tính Gross Sales là gì?"}'
```

### Định dạng câu trả lời cho câu hỏi công thức

Khi câu hỏi chứa keyword công thức/cách tính (`công thức`, `cách tính`, `tính toán`, `tính`, `formula`,
`calculation`, `compute`), backend lấy toàn bộ section của document khớp nhất và trả:

```text
Công thức như sau:

+ **table (bảng) - column (cột)**
  - Bảng: sale_order, sale_order_line, order_line_campaign_mapping_rel, campaign_campaign.
  - Cột: sale_order.id, sale_order.state, sale_order_line.id, ...
+ **formula (công thức)**
  - SUM(sale_order_line.price_subtotal)
+ **conditions (điều kiện)**
  - Chỉ lấy sale_order.state = 'sale'. ...
```

Nội dung lấy từ các section `4. Bảng nguồn`, `5. Trường dữ liệu`, `3. Công thức`,
`7. Điều kiện tính toán`. Câu hỏi khác dùng câu trả lời extractive thông thường (tối đa 3 chunk đầu).
Frontend render Markdown nên các bullet trên hiển thị dạng danh sách.

Bảo mật cơ bản: sanitize tên file (`[A-Za-z0-9._-]`), giới hạn `MAX_UPLOAD_MB`, kiểm tra magic `%PDF`,
CORS theo cấu hình, API key middleware tùy chọn (`X-API-Key`).

---

## 9. Testing & chất lượng code

```bash
# Backend (14 tests)
cd backend
source .venv/bin/activate
python -m pytest                      # test_extractor(3), test_chunking(3), test_embedder(3),
                                      # test_retriever(2), test_api(3)
ruff check . && ruff format --check .
mypy app tests

# Frontend (1 test)
cd frontend
pnpm test -- --run                    # Vitest: useChat streaming hook
pnpm run typecheck                    # tsc --noEmit
pnpm run lint                         # next lint
pnpm run build                        # next build

# Từ root
make test
make lint
```

- Backend test dùng SQLite tạm, không cần PostgreSQL/Docker/LLM.
- Frontend test mock `fetch` + SSE `ReadableStream` (jsdom).
- Đã từng verify (theo lịch sử): 14 pytest pass, ruff/mypy sạch; Vitest pass, typecheck/lint/build pass;
  Docker Compose build/up + E2E `scripts/e2e_test.py` OK.
- Migration: `make migrate` hoặc `cd backend && alembic upgrade head`; kiểm tra `alembic current`
  (`0001 (head)`).
- Pre-commit (`.pre-commit-config.yaml`): ruff + ruff-format cho `backend/`, mypy local system cho
  `backend/app|tests`, prettier cho `frontend/src/`.

---

## 10. Quyết định thiết kế chính

| Hạng mục | Quyết định |
| --- | --- |
| Embedding | **Không dùng AI model**: `HashingEmbedder` (unigram weight 1.0 + bigram weight 0.5, blake2b 8 byte → mod `EMBEDDING_DIM`, chuẩn hóa L2). Có `Embedder` protocol để thay bằng TF-IDF/BM25/khác |
| Vector storage | `chunks.embedding` lưu **JSON**; cosine = dot product numpy. Chạy với PostgreSQL & SQLite, không cần pgvector. Đánh đổi: quét toàn bộ chunk trong RAM mỗi query |
| Trả lời | **Không dùng LLM/SLM**: `RetrievalPipeline` trả citations + câu trả lời extractive dựng từ tối đa 3 chunk đầu; câu hỏi công thức/cách tính trả cấu trúc 3 nhóm `table (bảng) - column (cột)`, `formula (công thức)`, `conditions (điều kiện)` từ toàn bộ section của document khớp nhất. Stream token qua SSE |
| Xử lý PDF nền | FastAPI `BackgroundTasks` + trạng thái document; frontend poll 1.5s. Không thêm Celery/Redis |
| PDF extraction | Format cố định 13 mục (`HEADERS`); loại page furniture; metadata `key: value`; báo `ScannedPDFError` nếu không có text layer (chưa OCR) |
| Chunking | Theo từng section của từng trang, overlap ký tự, ưu tiên cắt tại khoảng trắng |
| Frontend UI | shadcn-style component tối giản tự viết (`components/ui`) thay vì kéo Radix/CLI; Tailwind dark mode class |
| Frontend SSE | `fetch` stream + parser tự viết (`lib/sse.ts`); upload dùng XHR để có progress |
| State | React Query cho server state (documents, sessions); Zustand cho UI state (theme, sidebar); messages chat là state cục bộ trong `useChat` |
| Auth | API key middleware tùy chọn (`API_KEY` / `X-API-Key`), mặc định tắt; chưa có JWT/user |
| DB mặc định | PostgreSQL (theo yêu cầu), chạy qua Docker Compose hoặc local; SQLite chỉ là tùy chọn dev nhanh/test |
| Chạy riêng service | `scripts/run_backend.sh`, `scripts/run_frontend.sh` tự bootstrap venv/deps/env; Makefile thêm `make backend` / `make frontend` |
| Prototype cũ | Đã xóa `main.py`, `utils.py`, `m.sh`, `Dockerfile`, `requirements.txt` ở root; logic extract chuyển vào `backend/app/core/pdf_extractor.py`, PDF mẫu vào `backend/sample_docs/` |

### Cấu trúc DB (chi tiết: backend summary)

- `documents`: id (uuid hex 32), filename, file_path, status, error_message, chunk_count,
  doc_metadata (JSON), uploaded_at.
- `chunks`: id, document_id (FK cascade), content, embedding (JSON), chunk_index, page_number, section,
  chunk_metadata (JSON).
- `sessions` (ChatSession): id, title, created_at, updated_at.
- `messages`: id, session_id (FK cascade), role, content, citations (JSON), created_at.

---

## 11. Roadmap

- [ ] BM25/hybrid retrieval + đánh giá retrieval (precision@k, MRR)
- [ ] pgvector cho dataset lớn
- [ ] Auth JWT, phân quyền tài liệu theo user
- [ ] Regenerate / feedback 👍👎 cho câu trả lời
- [ ] OCR cho PDF scan
- [ ] Hỗ trợ DOCX/Markdown và nhiều format tài liệu hơn
- [ ] Chunk theo token-aware và reranking bằng custom scorer

---

## 12. Ghi chú vận hành / trạng thái

- Không có service nào cần chạy thường trực; Docker stack đã được `docker compose down -v` sau lần
  kiểm tra gần nhất. PostgreSQL local cần `docker compose up -d db` trước khi chạy backend không Docker.
- Port mặc định: frontend `3000`, backend `8000`, PostgreSQL `5432`.
- `backend/.env` và `frontend/.env.local` là file local (gitignored); `.env.example` được commit.
- Frontend có cả `package-lock.json` (Docker dùng `npm ci`) và `pnpm-lock.yaml` (script ưu tiên pnpm);
  `Makefile` `test`/`lint` dùng `pnpm test` / `npm run lint`.
- Kiểm tra trạng thái config: backend retrieval-only không còn LLM config; xem
  [`backend/SUMMARY.md`](backend/SUMMARY.md).
