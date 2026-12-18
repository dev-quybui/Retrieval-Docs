# Private-Retrieval-Docs

Retrieval tài liệu PDF nội bộ (retrieval-only, **không dùng AI model**): upload PDF, extract theo
format **Sales Knowledge Base (13 mục cố định)**, chunk theo section, **embedding thủ công**,
lưu DB, retrieval bằng cosine similarity và trả kết quả kèm **citation**
(file, trang, mục, điểm tương đồng).

> ⚠️ **Không dùng AI model** (không LLM/SLM, không OpenAI/Cohere/Sentence Transformers...).
> Embedding được tạo bằng feature hashing (`HashingEmbedder`, unigram + bigram, chuẩn hóa L2).
> `/api/chat` chỉ retrieve và stream citations + câu trả lời extractive dựng trực tiếp từ chunk.

## Kiến trúc

```text
┌──────────────┐   HTTP/SSE    ┌──────────────────────┐   SQLAlchemy   ┌──────────────────┐
│  Next.js 14  │ ────────────▶ │  FastAPI (Python 3.11)│ ─────────────▶ │ PostgreSQL       │
│  React Query │ ◀──────────── │  /api/*               │                │ (mặc định)       │
│  Zustand     │  token/event  │  retrieval_pipeline   │                │ chunks.embedding │
└──────────────┘               │  pdf_extractor        │                │ lưu JSON         │
                               │  chunking / embedder  │                └──────────────────┘
                               │  retriever (numpy)    │
                               └──────────────────────┘
```

Luồng xử lý:

1. **Upload PDF** → lưu file (sanitize tên, giới hạn dung lượng, kiểm tra magic `%PDF`).
2. **Extract** (`pypdf`) → tách Ô/metadata/13 section cho từng trang; phát hiện PDF scan/lỗi.
3. **Chunk** theo section, có overlap; lưu `page_number`, `section`, `chunk_index`.
4. **Embed** query/chunk bằng `HashingEmbedder` (không AI), lưu vector dạng JSON.
5. **Retrieve** top-k bằng cosine similarity (`numpy`), lọc theo threshold.
6. **Trả kết quả** citations + câu trả lời extractive dựng trực tiếp từ chunk (SSE). Câu hỏi về
   **công thức/cách tính** được trả theo cấu trúc 3 nhóm: `table (bảng) - column (cột)`,
   `formula (công thức)`, `conditions (điều kiện)`.

## Cấu trúc thư mục

```text
.
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI entry point, CORS, API key middleware
│   │   ├── config.py               # Settings (pydantic-settings)
│   │   ├── api/
│   │   │   ├── dependencies.py     # DbSession dependency
│   │   │   └── routes/{chat,documents,health,sessions}.py
│   │   ├── core/
│   │   │   ├── pdf_extractor.py    # Extract 13 mục + metadata
│   │   │   ├── chunking.py         # Chunk theo section + overlap
│   │   │   ├── embedder.py         # Embedder protocol + HashingEmbedder
│   │   │   ├── retriever.py        # Cosine similarity bằng numpy
│   │   │   └── retrieval_pipeline.py # Retrieve → citations + answer extractive
│   │   ├── db/
│   │   │   ├── database.py         # SQLAlchemy engine/session
│   │   │   ├── models.py           # Document, Chunk, ChatSession, Message
│   │   │   └── migrations/         # Alembic env + initial migration
│   │   ├── schemas/                # Pydantic request/response
│   │   └── services/
│   │       ├── document_service.py # Upload/extract/embed/delete
│   │       └── chat_service.py     # Session/message + SSE
│   ├── scripts/ingest_pdf.py       # CLI ingest PDF không cần API
│   ├── sample_docs/                # PDF mẫu
│   ├── tests/                      # pytest: extractor, chunking, embedder, retriever, API
│   ├── pyproject.toml
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── app/                    # Next.js App Router
│   │   ├── components/chat/        # ChatWindow, MessageList/Bubble, ChatInput, CitationCard...
│   │   ├── components/sidebar/     # ConversationList, DocumentManager
│   │   ├── components/ui/          # shadcn-style components tối giản
│   │   ├── hooks/                  # useChat (SSE), useDocuments, useSessions
│   │   ├── lib/                    # api client, SSE parser, store (Zustand), utils
│   │   └── types/                  # TypeScript types
│   ├── package.json
│   ├── Dockerfile
│   └── .env.example
├── scripts/
│   ├── e2e_test.py                 # Upload → hỏi → kiểm tra answer + citations
│   ├── run_backend.sh              # Chạy riêng backend (tự tạo venv)
│   └── run_frontend.sh             # Chạy riêng frontend (tự cài deps)
├── docker-compose.yml              # db (Postgres) + backend + frontend
├── Makefile
├── .editorconfig
├── .pre-commit-config.yaml
└── README.md
```

## Chạy nhanh bằng Docker

Yêu cầu: Docker + Docker Compose v2.

```bash
docker compose up --build
# hoặc: make up
```

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- Swagger UI: http://localhost:8000/api/docs
- PostgreSQL: localhost:5432 (`postgres` / `postgres`, db `retrieval`)

Không cần cấu hình LLM/API key cho phần trả lời (retrieval-only). Có thể đặt `API_KEY` nếu muốn
bật middleware `X-API-Key`.

Dừng stack:

```bash
docker compose down -v
# hoặc: make down
```

### E2E test với stack đang chạy

```bash
python scripts/e2e_test.py
# hoặc: make e2e
```

Script upload `backend/sample_docs/KD001_Gross_Sales.pdf`, chờ xử lý, gọi `/api/chat` và kiểm
tra có câu trả lời + citations.

## Chạy local (không Docker)

Yêu cầu: Python **3.11+**, Node.js **20+**, pnpm/pnpm, và **PostgreSQL** (DB mặc định).

### 1. Khởi động PostgreSQL

```bash
docker compose up -d db
```

- Host: `localhost:5432`, user/password: `postgres`/`postgres`, database: `retrieval`.
- Nếu dùng PostgreSQL cài sẵn trên máy, tạo database `retrieval` và cập nhật `DATABASE_URL` trong `backend/.env`.

### 2. Chạy riêng backend và frontend

Hai script dưới đây chạy độc lập (backend tự tạo `.venv` + cài dependencies lần đầu; frontend tự cài
`node_modules` nếu cần và tạo `.env.local` từ `.env.example`):

```bash
# Terminal 1 — Backend (mặc định dùng PostgreSQL)
./scripts/run_backend.sh
# hoặc: make backend

# Terminal 2 — Frontend
./scripts/run_frontend.sh
# hoặc: make frontend
```

URL mặc định:

- Backend: http://localhost:8000 (Swagger: http://localhost:8000/api/docs)
- Frontend: http://localhost:3000 (gọi API tại `NEXT_PUBLIC_API_URL`, mặc định `http://localhost:8000/api`)

Có thể đổi port bằng biến môi trường: `BACKEND_PORT=8001 ./scripts/run_backend.sh`,
`FRONTEND_PORT=3001 ./scripts/run_frontend.sh` (nhớ cập nhật `NEXT_PUBLIC_API_URL` tương ứng
trong `frontend/.env.local`).

> `run_backend.sh` dùng chung file `backend/.env` (tạo từ `.env.example` nếu chưa có). Mặc định
> `DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/retrieval`.

### Hoặc chạy thủ công

**Backend:**

```bash
cd backend
python3.11 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -e ".[dev]"
cp .env.example .env               # PostgreSQL là mặc định

uvicorn app.main:app --reload --port 8000
```

Swagger: http://localhost:8000/api/docs. Bảng được tự tạo khi khởi động (`AUTO_CREATE_TABLES=true`).

Có thể dùng Alembic thay vì auto create:

```bash
export AUTO_CREATE_TABLES=false
alembic upgrade head
```

Nếu muốn dùng SQLite cho dev nhanh, sửa `backend/.env`:

```env
DATABASE_URL=sqlite:///./data/app.db
```

**Frontend:**

```bash
cd frontend
pnpm install                       # hoặc npm install
cp .env.example .env.local         # NEXT_PUBLIC_API_URL=http://localhost:8000/api
pnpm run dev                       # hoặc npm run dev
```

Mở http://localhost:3000.

## Ingest PDF thủ công bằng CLI

Cách 1 — CLI trực tiếp (không cần chạy API):

```bash
cd backend
source .venv/bin/activate
python scripts/ingest_pdf.py sample_docs/KD001_Gross_Sales.pdf
python scripts/ingest_pdf.py sample_docs --recursive
# hoặc từ root: make ingest FILE=sample_docs/KD001_Gross_Sales.pdf
```

Cách 2 — qua API (curl):

```bash
curl -F "file=@backend/sample_docs/KD001_Gross_Sales.pdf" http://localhost:8000/api/documents/upload
```

Cách 3 — trên Docker (image đã gồm sample_docs + scripts):

```bash
docker compose exec backend python scripts/ingest_pdf.py sample_docs/KD002_Sales_by_Store.pdf
```

## API

Base URL: `http://localhost:8000/api` — tài liệu đầy đủ tại `/api/docs`.

| Method | Endpoint | Mô tả |
| --- | --- | --- |
| GET | `/api/health` | Trạng thái app, DB, số documents/chunks |
| POST | `/api/documents/upload` | Upload PDF (multipart `file`), xử lý nền |
| GET | `/api/documents` | Danh sách tài liệu + status (`uploaded/extracting/embedding/ready/error`) |
| DELETE | `/api/documents/{id}` | Xóa tài liệu, chunks và file |
| POST | `/api/chat` | Chat SSE (retrieval-only): events `session`, `citations`, `token`, `done` |
| GET | `/api/sessions` | Danh sách cuộc trò chuyện |
| POST | `/api/sessions` | Tạo cuộc trò chuyện (`{ "Ô"?: string }`) |
| DELETE | `/api/sessions/{id}` | Xóa cuộc trò chuyện + messages |
| GET | `/api/sessions/{id}/messages` | Lịch sử messages kèm citations |

Ví dụ chat:

```bash
curl -N -X POST http://localhost:8000/api/chat \
  -H 'Content-Type: application/json' \
  -d '{"message":"Công thức tính Gross Sales là gì?"}'
```

SSE response:

```text
event: session
data: {"session_id":"...","Ô":"..."}

event: citations
data: [{"index":1,"filename":"KD001_Gross_Sales.pdf","page_number":1,...}]

event: token
data: {"text":"Dựa trên tài liệu"}

event: done
data: {"session_id":"...","message_id":"..."}
```

### Định dạng câu trả lời công thức

Với câu hỏi về công thức/cách tính (keyword `công thức`, `cách tính`, `tính toán`, `tính`, `formula`,
`calculation`, `compute`), backend lấy toàn bộ section của document khớp nhất và trả theo cấu trúc:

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

Nguồn: các section `3. Công thức`, `4. Bảng nguồn`, `5. Trường dữ liệu`,
`7. Điều kiện tính toán`. Câu hỏi khác dùng câu trả lời extractive (tối đa 3 chunk đầu).

### Bảo mật / cấu hình

- `API_KEY` (backend) + `NEXT_PUBLIC_API_KEY` (frontend): nếu đặt, mọi request (trừ health/docs)
  phải gửi header `X-API-Key`. Mặc định tắt.
- Giới hạn upload `MAX_UPLOAD_MB` (mặc định 20), chỉ nhận `.pdf`, kiểm tra magic bytes `%PDF`.
- Tên file được sanitize (`[A-Za-z0-9._-]`), lưu trong `UPLOAD_DIR`.
- CORS chỉ cho phép `CORS_ORIGINS` cấu hình (mặc định `http://localhost:3000`).
- Xem đầy đủ biến trong `backend/.env.example` và `frontend/.env.example`.

### Vector storage

Vector embedding được lưu dạng **JSON** (`chunks.embedding`) và tính cosine similarity bằng
`numpy`. Cách này chạy với cả SQLite và PostgreSQL, không cần extension pgvector. Nếu muốn tối ưu
quy mô lớn, có thể thay `Retriever`/cột `embedding` bằng pgvector.

### Thay embedder

- **Embedder**: implement `Embedder` protocol trong `app/core/embedder.py` (`dim`, `embed`,
  `embed_batch`) rồi thay `HashingEmbedder` trong `retrieval_pipeline`/`document_service`.
- Backend hiện không tích hợp LLM/SLM; `/api/chat` chỉ retrieve và trả câu trả lời extractive (câu hỏi
  công thức/cách tính có cấu trúc 3 nhóm `table/column`, `formula`, `conditions`).

## Testing & chất lượng code

```bash
# Backend
cd backend
pytest                         # 14 tests
ruff check . && ruff format --check .
mypy app tests
# hoặc từ root: make test / make lint

# Frontend
cd frontend
pnpm test -- --run              # Vitest: useChat streaming hook
pnpm run typecheck
pnpm run lint
pnpm run build
```

Chạy migration:

```bash
make migrate
# tương đương: cd backend && alembic upgrade head
```

## Makefile targets

| Target | Ý nghĩa |
| --- | --- |
| `make dev` / `make up` | Chạy stack bằng Docker Compose |
| `make backend` | Chạy riêng backend (`scripts/run_backend.sh`) |
| `make frontend` | Chạy riêng frontend (`scripts/run_frontend.sh`) |
| `make down` | Dừng stack và xóa volumes |
| `make build` | Build images |
| `make test` | pytest backend + vitest frontend |
| `make lint` | ruff + mypy + eslint |
| `make migrate` | Alembic upgrade head |
| `make ingest FILE=...` | Ingest PDF qua CLI |
| `make e2e` | Chạy script E2E với stack đang chạy |

## Roadmap

- [ ] Thêm BM25/hybrid retrieval và đánh giá retrieval (precision@k, MRR)
- [ ] pgvector cho dataset lớn
- [ ] Auth JWT, phân quyền tài liệu theo user
- [ ] Regenerate / feedback 👍👎 cho câu trả lời
- [ ] OCR cho PDF scan
- [ ] Hỗ trợ DOCX/Markdown và nhiều format tài liệu hơn
- [ ] Chunk theo token-aware và reranking bằng custom scorer
