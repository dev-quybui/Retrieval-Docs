# Backend — Private-Retrieval-Docs

Tài liệu tóm tắt riêng cho thư mục `backend/`. Đọc file này là đủ nắm cấu trúc, API, DB, pipeline RAG,
cấu hình, CLI và cách kiểm thử backend mà không cần đọc lại toàn bộ source.

- Tổng quan monorepo: [../SUMMARY.md](../SUMMARY.md)
- Tóm tắt frontend: [../frontend/SUMMARY.md](../frontend/SUMMARY.md)
- Hướng dẫn gốc: [../README.md](../README.md)

---

## 1. Vai trò & công nghệ

Backend là **FastAPI service** cho retrieval trên tài liệu PDF nội bộ (không dùng AI model):

- Upload PDF → extract 13 mục cố định → chunk theo section → **embedding thủ công (`HashingEmbedder`,
  không dùng AI model)** → lưu DB → retrieval cosine similarity (`numpy`) → stream citations +
  câu trả lời extractive dựng trực tiếp từ chunk qua SSE.
- Không có LLM/SLM: `/api/chat` chỉ retrieve và trả citations cùng câu trả lời extractive.
- DB mặc định: **PostgreSQL** (`postgresql+psycopg://postgres:postgres@localhost:5432/retrieval`);
  vẫn hỗ trợ SQLite nếu đổi `DATABASE_URL` (dùng trong tests).
- Python **>= 3.11**; package name `private-retrieval-docs`, version `0.1.0` (`app/__init__.py`).

| Thành phần | Thư viện / công cụ |
| --- | --- |
| Web API | FastAPI, Uvicorn, Pydantic v2, pydantic-settings |
| ORM / migration | SQLAlchemy 2.0, Alembic, psycopg (PostgreSQL) |
| PDF | pypdf |
| Vector / retrieval | numpy (cosine bằng dot product trên vector đã chuẩn hóa L2), JSON column |
| Test / lint | pytest, pytest-asyncio, ruff, mypy, httpx (dev, cho TestClient) |

---

## 2. Cây thư mục

```text
backend/
├── app/
│   ├── __init__.py                 # __version__ = "0.1.0"
│   ├── main.py                     # FastAPI app, lifespan, CORS, API key middleware, routers
│   ├── config.py                   # Settings (pydantic-settings) + get_settings()
│   ├── api/
│   │   ├── dependencies.py         # DbSession = Annotated[Session, Depends(get_db)]
│   │   └── routes/
│   │       ├── health.py           # GET /api/health
│   │       ├── documents.py        # upload / list / delete tài liệu
│   │       ├── chat.py             # POST /api/chat (SSE)
│   │       └── sessions.py         # sessions CRUD + messages
│   ├── core/
│   │   ├── pdf_extractor.py        # parse 13 section + metadata từng trang
│   │   ├── chunking.py             # TextChunk; chunk_text + chunk_document
│   │   ├── embedder.py             # Embedder protocol + HashingEmbedder
│   │   ├── retriever.py            # Retriever + RetrievedChunk (cosine top-k)
│   │   └── retrieval_pipeline.py   # Citation, RetrievalPipeline (retrieve → citations → answer extractive/structured)
│   ├── db/
│   │   ├── database.py             # engine, SessionLocal, Base, get_db, init_db
│   │   ├── models.py               # Document, Chunk, ChatSession, Message
│   │   └── migrations/
│   │       ├── env.py              # đọc DATABASE_URL từ Settings
│   │       └── versions/0001_initial.py
│   ├── schemas/
│   │   ├── chat.py                 # ChatRequest, CitationOut
│   │   ├── document.py             # DocumentOut
│   │   └── session.py              # SessionCreate, SessionOut, MessageOut
│   └── services/
│       ├── document_service.py     # upload/validate/lưu file, process_document, delete
│       └── chat_service.py         # session, lưu message, SSE stream
├── scripts/
│   └── ingest_pdf.py               # CLI ingest PDF trực tiếp vào DB
├── sample_docs/                    # 11 PDF mẫu (KD001..KD010 + Sales_Knowledge_Base.pdf)
├── tests/
│   ├── conftest.py
│   ├── test_api.py                 # 3 tests
│   ├── test_chunking.py            # 3 tests
│   ├── test_embedder.py            # 3 tests
│   ├── test_extractor.py           # 3 tests
│   ├── test_retriever.py           # 2 tests
│   └── fixtures/sample.pdf
├── pyproject.toml
├── alembic.ini
├── Dockerfile
├── .dockerignore
├── .env.example
├── .env                            # local, gitignored
└── data/                           # local runtime (uploads, sqlite nếu dùng), gitignored
```

---

## 3. Khởi động & vòng đời app (`app/main.py`)

- `settings = get_settings()` ở module level.
- **lifespan**:
  - Nếu `settings.auto_create_tables` → gọi `init_db()` (tạo bảng + thư mục DB SQLite nếu cần).
  - Tạo thư mục `settings.upload_dir` (`Path(...).mkdir(parents=True, exist_ok=True)`).
- FastAPI:
  - `title=settings.app_name`, `version=__version__`
  - `docs_url="/api/docs"`, `openapi_url="/api/openapi.json"`, `redoc_url=None`.
- **CORS**: `allow_origins=settings.cors_origins`, `allow_credentials=True`, `allow_methods=["*"]`,
  `allow_headers=["*"]`.
- **API key middleware** (bật khi `settings.api_key` khác rỗng):
  - Bỏ qua `OPTIONS` và các public path: `/`, `/api/health`, `/api/docs`, `/api/openapi.json`.
  - Các request còn lại phải có header `X-API-Key` khớp `settings.api_key`, nếu không trả `401`
    `{"detail": "Invalid API key"}`.
- **API router**: `APIRouter(prefix="/api")` gồm 4 router: `health`, `documents`, `chat`, `sessions`.
- `GET /` (không hiện trong schema) → redirect `307` sang `/api/docs`.
- Swagger UI: `http://localhost:8000/api/docs`.

---

## 4. Cấu hình (`app/config.py`)

`Settings(BaseSettings)` đọc từ biến môi trường hoặc file `.env` (`env_file=".env"`, `extra="ignore"`,
`env_file_encoding="utf-8"`). `get_settings()` được cache bằng `@lru_cache`.

| Field | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `app_name` | `"Private-Retrieval-Docs"` | Tên app (OpenAPI, health) |
| `api_prefix` | `"/api"` | Prefix mọi route |
| `database_url` | `postgresql+psycopg://postgres:postgres@localhost:5432/retrieval` | DB mặc định PostgreSQL |
| `upload_dir` | `"./data/uploads"` | Nơi lưu PDF upload |
| `max_upload_mb` | `20` | Giới hạn dung lượng upload |
| `cors_origins` | `["http://localhost:3000"]` | Danh sách origin được CORS |
| `embedding_dim` | `1024` | Số chiều vector hashing |
| `chunk_size` | `800` | Ký tự mỗi chunk |
| `chunk_overlap` | `100` | Overlap giữa các chunk |
| `top_k` | `3` | Số chunk retrieve mặc định |
| `similarity_threshold` | `0.05` | Ngưỡng cosine tối thiểu |
| `api_key` | `""` | Bật/tắt API key middleware |
| `auto_create_tables` | `True` | Tự tạo bảng khi khởi động |

Không có cấu hình LLM/SLM. `backend/.env.example` có đủ biến (PostgreSQL mặc định, ghi chú SQLite,
embedding/chunking/retrieval, API key, `AUTO_CREATE_TABLES`).

---

## 5. API routes

Base URL: `http://localhost:8000/api`. Không có auth mặc định (trừ khi bật `API_KEY`).

| Method | Endpoint | Status | Mô tả |
| --- | --- | --- | --- |
| GET | `/health` | 200 / 503 | Kiểm tra DB bằng `SELECT 1`; trả `status`, `app`, `version`, `documents`, `chunks`. Lỗi DB → 503 |
| POST | `/documents/upload` | 201 / 400 | Multipart field `file`; validate + lưu file; đẩy `process_document` vào `BackgroundTasks`; trả `DocumentOut` |
| GET | `/documents` | 200 | Danh sách tài liệu, sort `uploaded_at` giảm dần |
| DELETE | `/documents/{document_id}` | 204 / 404 | Xóa document (cascade chunks) + xóa file trên disk |
| POST | `/chat` | 200 | `ChatRequest` → `StreamingResponse` `text/event-stream` (SSE) |
| GET | `/sessions` | 200 | Danh sách session, sort `updated_at` giảm dần |
| POST | `/sessions` | 201 | Tạo session (`title` tùy chọn, mặc định `"Cuộc trò chuyện mới"`) |
| DELETE | `/sessions/{session_id}` | 204 / 404 | Xóa session (cascade messages) |
| GET | `/sessions/{session_id}/messages` | 200 / 404 | Messages của session, sort `created_at` tăng dần |

### Schemas

- `ChatRequest`: `session_id: str | None`, `message: str` (1..4000), `top_k: int | None` (1..20).
- `CitationOut`: `index`, `chunk_id`, `document_id`, `filename`, `page_number`, `section`, `score`,
  `content`.
- `DocumentOut` (`from_attributes`): `id`, `filename`, `status`, `error_message`, `chunk_count`,
  `metadata` (map từ `doc_metadata`), `uploaded_at`.
- `SessionCreate`: `title: str | None` (max 255).
- `SessionOut`: `id`, `title`, `created_at`, `updated_at`.
- `MessageOut`: `id`, `session_id`, `role`, `content`, `citations: list[dict]`, `created_at`.

### SSE của `/api/chat`

Headers: `Cache-Control: no-cache`, `Connection: keep-alive`, `X-Accel-Buffering: no`;
`media_type="text/event-stream"`.

Chuỗi event:

| Event | Data |
| --- | --- |
| `session` | `{"session_id": "...", "title": "..."}` |
| `citations` | `[{"index", "chunk_id", "document_id", "filename", "page_number", "section", "score", "content"}, ...]` |
| `token` | `{"text": "..."}` (nhiều event, text extractive từ chunk) |
| `done` | `{"session_id": "...", "message_id": "..."}` |

Format mỗi event: `event: <name>\ndata: <json ensure_ascii=False>\n\n` (hàm `sse()` trong `chat_service`).

---

## 6. Database & models

### `app/db/database.py`

- `create_engine(settings.database_url, connect_args=..., pool_pre_ping=True)`; với SQLite thêm
  `check_same_thread=False`.
- `SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)`.
- `Base(DeclarativeBase)`.
- `get_db()` generator yield session, đóng trong `finally`.
- `init_db()`: import models, tạo thư mục cho SQLite path và `upload_dir`, gọi
  `Base.metadata.create_all(bind=engine)`.

### `app/db/models.py`

ID là `uuid.uuid4().hex` (32 ký tự), thời gian UTC (`datetime.now(UTC)`).

**`documents`**

| Cột | Kiểu | Ghi chú |
| --- | --- | --- |
| `id` | String(32) PK | |
| `filename` | String(255) | tên đã sanitize |
| `file_path` | String(512) | đường dẫn file lưu |
| `status` | String(32), index | `uploaded` → `extracting` → `embedding` → `ready` / `error` |
| `error_message` | Text nullable | |
| `chunk_count` | Integer, default 0 | |
| `doc_metadata` | JSON | metadata extract + `size_bytes` |
| `uploaded_at` | DateTime(tz) | |
| `chunks` | relationship | cascade `all, delete-orphan` |

**`chunks`**

| Cột | Kiểu | Ghi chú |
| --- | --- | --- |
| `id` | String(32) PK | |
| `document_id` | FK `documents.id` ON DELETE CASCADE, index | |
| `content` | Text | nội dung chunk |
| `embedding` | JSON | list float, lưu dạng JSON (không cần pgvector) |
| `chunk_index` | Integer | thứ tự trong document |
| `page_number` | Integer | trang gốc (1-based) |
| `section` | String(255) | 1 trong 13 header |
| `chunk_metadata` | JSON | hiện lưu `{"title": ...}` |
| `document` | relationship | |

**`sessions`**

| Cột | Kiểu |
| --- | --- |
| `id` | String(32) PK |
| `title` | String(255), default `"Cuộc trò chuyện mới"` |
| `created_at` | DateTime(tz) |
| `updated_at` | DateTime(tz), `onupdate=utcnow` |
| `messages` | relationship cascade `all, delete-orphan` |

**`messages`**

| Cột | Kiểu |
| --- | --- |
| `id` | String(32) PK |
| `session_id` | FK `sessions.id` ON DELETE CASCADE, index |
| `role` | String(16): `user` / `assistant` |
| `content` | Text |
| `citations` | JSON list |
| `created_at` | DateTime(tz) |
| `session` | relationship |

### Alembic

- `alembic.ini`: `script_location = app/db/migrations`, URL mặc định PostgreSQL.
- `app/db/migrations/env.py`: ghi đè `sqlalchemy.url` bằng `get_settings().database_url`, import models,
  `target_metadata = Base.metadata`; hỗ trợ offline/online.
- Migration `0001` (initial): tạo 4 bảng `documents`, `sessions`, `chunks`, `messages` + index
  `ix_documents_status`, `ix_chunks_document_id`, `ix_messages_session_id`, đầy đủ FK/enum-free string.
- Chạy: `alembic upgrade head` (từ `backend/`) hoặc `make migrate`; nếu dùng Alembic thì nên đặt
  `AUTO_CREATE_TABLES=false`.

---

## 7. Core modules (`app/core/`)

### 7.1 `pdf_extractor.py` — Extract theo format Sales Knowledge Base

`HEADERS` gồm đúng 13 mục cố định:

1. `1. Định nghĩa`
2. `2. Tên gọi tương đương`
3. `3. Công thức`
4. `4. Bảng nguồn`
5. `5. Trường dữ liệu`
6. `6. Quan hệ bảng`
7. `7. Điều kiện tính toán`
8. `8. Phương pháp tổng hợp`
9. `9. Granularity và đơn vị`
10. `10. Quy tắc bổ sung`
11. `11. Phụ thuộc`
12. `12. Câu hỏi kiểm thử`
13. `13. Kết quả truy xuất kỳ vọng`

Dataclasses:

- `PageContent(page_number, title, metadata: dict[str,str], sections: dict[str,str])`.
- `ExtractedDocument(pages: list[PageContent], metadata: dict[str,str])`; property `sections` gộp nội dung
  các trang theo header (nối bằng `\n\n`).

Exceptions: `PDFExtractionError`, `ScannedPDFError(PDFExtractionError)`.

`parse_page_text(page_text, page_number, headers=None)`:

- Loại "page furniture" qua `_is_page_furniture`: dòng rỗng, dòng `"•"`, dòng bắt đầu bằng
  `SALES KNOWLEDGE BASE` (case-insensitive), dòng chỉ gồm số/khoảng trắng/dấu `/` (số trang).
- Dòng đầu tiên trước section là tiêu đề (`title`); các dòng preamble sau đó parse `key: value` vào
  `metadata` (split `": "` lần đầu).
- Các dòng sau header thuộc section tương ứng; join bằng newline và strip.

`extract_pdf(path, headers=None)`:

- Kiểm tra file tồn tại (`FileNotFoundError`).
- Mở bằng `PdfReader`; lỗi → `PDFExtractionError`.
- Nếu encrypted thì thử `decrypt("")`; fail → `PDFExtractionError("PDF được bảo vệ bằng mật khẩu")`.
- Không có trang → lỗi.
- Extract text từng trang (`page.extract_text()`), lỗi trang nào báo trang đó.
- Nếu tất cả trang không có title/section text → `ScannedPDFError` (PDF scan không có text layer).
- Metadata cuối = metadata trang đầu + `page_count`.

### 7.2 `chunking.py`

- `TextChunk(content, page_number, section, chunk_index)`.
- `chunk_text(text, chunk_size=800, overlap=100)`:
  - Validate `chunk_size > 0`, `0 <= overlap < chunk_size`.
  - Normalize whitespace (`" ".join(text.split())`); rỗng → `[]`; ngắn hơn `chunk_size` → một chunk.
  - Cắt cửa sổ trượt `start..end`, ưu tiên cắt ở dấu cách cuối cùng (`rfind(" ")`) nếu có thể.
  - Bước tiếp theo `start = max(end - overlap, start + 1)`.
- `chunk_document(document, chunk_size, overlap)`:
  - Duyệt từng trang → từng header theo thứ tự `HEADERS` → `chunk_text` nội dung section.
  - Gán `page_number`, `section`, `chunk_index` tăng dần toàn document (tránh rò rỉ chunk rỗng vì
    `chunk_text` bỏ qua chuỗi rỗng).

### 7.3 `embedder.py` — Embedding thủ công (không AI)

- `Embedder(Protocol)`: thuộc tính `dim`, method `embed(text) -> list[float]`,
  `embed_batch(texts) -> list[list[float]]`.
- `HashingEmbedder(dim=1024)`:
  - Tokenize bằng `re.compile(r"\w+", re.UNICODE)` sau khi lowercase.
  - Feature: unigram weight `1.0`; bigram kề nhau (ghép bằng dấu cách) weight `0.5`.
  - Hash mỗi feature bằng `hashlib.blake2b(feature.encode(), digest_size=8)` → int little-endian →
    index `hash % dim`; cộng weight vào vector `float32`.
  - Chuẩn hóa **L2** nếu norm > 0; trả `vector.tolist()`.
  - Deterministic, không cần lưu vocabulary, không phụ thuộc model AI.
  - Validate `dim > 0` (raise `ValueError`).

### 7.4 `retriever.py`

- `RetrievedChunk(chunk_id, document_id, filename, content, page_number, section, chunk_index, score)`.
- `Retriever.document_chunks(document_id)`: lấy toàn bộ `Chunk` của một document, sort theo
  `chunk_index` (dùng để dựng câu trả lời có cấu trúc).
- `Retriever(db, embedder).search(query, top_k=5, threshold=0.05, document_ids=None)`:
  - Query `Chunk` join `Document` với điều kiện `Document.status == "ready"`; nếu `document_ids` thì
    filter thêm `Chunk.document_id.in_(...)`.
  - Embed query bằng `embedder`; với mỗi chunk lấy vector JSON, bỏ qua nếu shape khác query.
  - Score = `dot(query_vector, chunk_vector)` (tương đương cosine vì 2 vector đã chuẩn hóa L2).
  - Lọc `score >= threshold`, sort giảm dần, trả top `top_k`.
  - **Lưu ý**: load toàn bộ chunk vào RAM mỗi lần query (phù hợp quy mô nhỏ); chưa dùng ANN/pgvector.

### 7.5 `retrieval_pipeline.py` — Retrieval + câu trả lời extractive/structured (không AI model)

- Hằng số section: `FORMULA_SECTION="3. Công thức"`, `TABLE_SECTION="4. Bảng nguồn"`,
  `COLUMN_SECTION="5. Trường dữ liệu"`, `CONDITIONS_SECTION="7. Điều kiện tính toán"`.
- `Citation(index, chunk_id, document_id, filename, page_number, section, score, content)`.
- `_normalize(text)` / `_merge_parts(parts)`: chuẩn hóa whitespace và ghép các chunk cùng section
  (xử lý phần overlap giữa chunk trước/sau để không lặp nội dung).
- `_is_formula_question(question)`: nhận diện câu hỏi công thức/cách tính bằng keyword
  (`công thức`, `cách tính`, `tính toán`, `tính`, `formula`, `calculation`, `compute`).
- `_extractive_answer(chunks)`: fallback chung — câu mở đầu + tối đa 3 chunk đầu (mỗi chunk rút gọn 400
  ký tự, normalize whitespace) kèm `[i]`; rỗng → "Tôi không tìm thấy thông tin liên quan trong tài liệu.".
- `_format_structured_answer(sections)`: trả text/Markdown đúng 3 nhóm:

  ```text
  Công thức như sau:

  + **table (bảng) - column (cột)**
    - Bảng: <nội dung 4. Bảng nguồn>
    - Cột: <nội dung 5. Trường dữ liệu>
  + **formula (công thức)**
    - <nội dung 3. Công thức>
  + **conditions (điều kiện)**
    - <nội dung 7. Điều kiện tính toán>
  ```

  Section nào thiếu sẽ ghi rõ "Không tìm thấy ... trong tài liệu.".
- `RetrievalPipeline(db, embedder, top_k=5, threshold=0.05)`:
  - `retrieve(question, top_k=None)` → `Retriever.search`.
  - `citations(chunks)` → list `Citation` (score làm tròn 4 chữ số).
  - `_document_sections(document_id)`: lấy toàn bộ chunk của document (`Retriever.document_chunks`),
    gom theo `section`, merge overlap → `dict[section, content]`.
  - `_structured_answer(question, chunks)`: trả `None` nếu không phải câu hỏi công thức; duyệt các
    document theo thứ tự score giảm dần, chọn document đầu tiên có ít nhất một trong 4 section trên
    rồi trả `_format_structured_answer(sections)`.
  - `async stream(question, top_k=None)`:
    1. Retrieve; yield event `{"event": "citations", "data": [asdict(c)...]}` (kể cả rỗng).
    2. `answer = self._structured_answer(question, chunks) or _extractive_answer(chunks)`.
    3. Tách `answer` theo khoảng trắng bằng `re.split(r"(\s+)", answer)` và yield từng phần dưới dạng
       `{"event": "token", "data": {"text": token}}` (giữ newline để frontend render Markdown).
       Không gọi LLM/SLM hay HTTP ra ngoài.

---

## 8. Services

### 8.1 `document_service.py`

- `DocumentUploadError(ValueError)`.
- `_safe_filename(name)`: lấy basename, thay ký tự ngoài `[A-Za-z0-9._-]` bằng `_`, strip `._`, đảm bảo
  đuôi `.pdf`, cắt 120 ký tự.
- `create_document(db, upload)` (async):
  - Đọc toàn bộ file; rỗng → lỗi; vượt `max_upload_mb` → lỗi; không bắt đầu bằng magic `%PDF` → lỗi.
  - Tạo `document_id`; ghi file vào `{upload_dir}/{document_id}_{filename}`.
  - Tạo `Document(status="uploaded", doc_metadata={"size_bytes": len(content)})`, commit.
- `process_document(document_id)` (chạy background task, tự mở `SessionLocal` riêng):
  1. Set `status="extracting"`, clear `error_message`, commit.
  2. `extract_pdf(file_path)`.
  3. Set `status="embedding"`, commit.
  4. `chunk_document(extracted, chunk_size, chunk_overlap)`.
  5. `HashingEmbedder(settings.embedding_dim).embed_batch(...)`.
  6. Xóa chunk cũ của document (nếu có), thêm `Chunk` mới với `content`, `embedding`, `chunk_index`,
     `page_number`, `section`, `chunk_metadata={"title": ...}`.
  7. Cập nhật `chunk_count`, `doc_metadata = extracted.metadata`, `status="ready"`, commit.
  - Exception bất kỳ: rollback, set `status="error"`, `error_message=str(exc)[:1000]`, commit.
  - Luôn `db.close()` trong `finally`.
- `list_documents(db)`: sort `uploaded_at` desc.
- `delete_document(db, document_id)`: nếu có, `Path(file_path).unlink(missing_ok=True)`, xóa DB row
  (cascade chunks), commit; trả bool.

### 8.2 `chat_service.py`

- `sse(event, data) -> str`.
- `_get_or_create_session(db, session_id, first_message)`:
  - Nếu có `session_id` và tồn tại → dùng; nếu không → tạo `ChatSession` mới với title = 60 ký tự đầu
    của message (hoặc `"Cuộc trò chuyện mới"`), commit.
- `async stream_chat(db, request)` (async generator string SSE):
  1. Lấy/tạo session.
  2. Nếu session chưa có message nào → đặt `session.title = request.message.strip()[:60] or session.title`.
  3. Thêm `Message(role="user", content=request.message)`, cập nhật `session.updated_at`, commit.
  4. Yield event `session` (`session_id`, `title`).
  5. Tạo `RetrievalPipeline` với `HashingEmbedder(settings.embedding_dim)`,
     `top_k=settings.top_k`, `threshold=settings.similarity_threshold`.
  6. Duyệt `pipeline.stream(request.message, request.top_k)`:
     - event `citations` → lưu list để gắn vào message assistant.
     - event `token` → cộng dồn `answer_parts`.
     - yield lại event dạng SSE.
  7. Tạo `Message(role="assistant", content=answer.strip(), citations=citations)`, cập nhật
     `session.updated_at`, commit, refresh.
  8. Yield event `done` (`session_id`, `message_id`).

Lưu ý: `stream_chat` tự commit trong lúc stream và dùng chung `db` session của request dependency.

---

## 9. CLI ingest (`scripts/ingest_pdf.py`)

Dùng khi không muốn chạy API. Script thêm `backend/` vào `sys.path`, gọi `init_db()`.

```bash
cd backend
source .venv/bin/activate
python scripts/ingest_pdf.py sample_docs/KD001_Gross_Sales.pdf
python scripts/ingest_pdf.py sample_docs --recursive
python scripts/ingest_pdf.py sample_docs/*.pdf
# từ root: make ingest FILE=sample_docs/KD001_Gross_Sales.pdf
```

- `collect_pdfs(targets, recursive)`: nhận file `.pdf` hoặc thư mục (glob `*.pdf` hoặc `**/*.pdf`).
- `ingest(path)`:
  - Tạo `Document(status="uploaded", file_path=path.resolve(), doc_metadata={"source": "cli"})`.
  - Gọi `process_document(document_id)`.
  - In `[filename] OK - N chunks` hoặc `[filename] LỖI - ...`.
- Trong Docker image, `scripts/` và `sample_docs/` đã được COPY:
  `docker compose exec backend python scripts/ingest_pdf.py sample_docs/KD002_Sales_by_Store.pdf`.

---

## 10. Tests (`tests/`)

Tổng **14 tests**. `conftest.py` thiết lập môi trường trước khi import app:

- `DATABASE_URL=sqlite:///<tmp>/test.db`
- `UPLOAD_DIR=<tmp>/uploads`
- `AUTO_CREATE_TABLES=false`
- `SIMILARITY_THRESHOLD=0.0`

Fixtures:

- `reset_db` (autouse): `Base.metadata.drop_all` + `create_all` trước mỗi test.
- `db`: session SQLAlchemy, đóng sau test.
- `client`: `TestClient(app)` (lifespan chạy, không auto create vì đã set false).

| File | Số test | Nội dung kiểm tra |
| --- | --- | --- |
| `test_extractor.py` | 3 | Extract fixture `sample.pdf` (1 trang, title chứa `KD001`, section `1. Định nghĩa`, `SUM(sale_order_line.price_subtotal)` trong `3. Công thức`, đủ 13 header); file không tồn tại → `FileNotFoundError`; file không phải PDF → `PDFExtractionError` |
| `test_chunking.py` | 3 | `chunk_text` tôn trọng `chunk_size`, có overlap, giữ đầu/cuối; text rỗng → `[]`; `chunk_document` giữ `page_number`, `section`, `chunk_index` liên tục |
| `test_embedder.py` | 3 | Vector normalized + deterministic; text liên quan cosine cao hơn text không liên quan; `embed_batch` trả đúng số vector và số chiều |
| `test_retriever.py` | 2 | Trả chunk đúng nhất với câu hỏi Gross Sales (status ready); DB rỗng → `[]` |
| `test_api.py` | 3 | `/api/health` OK; session CRUD (tạo/list/messages/delete); upload fixture → poll tới `ready` → chat SSE có token, citations, done; câu hỏi "Công thức tính Gross Sales là gì?" có "Công thức như sau:", 3 nhóm table/formula/conditions, bảng, cột, `SUM(sale_order_line.price_subtotal)` |

Chạy:

```bash
cd backend
source .venv/bin/activate
python -m pytest              # 14 passed
ruff check .                  # lint
ruff format --check .         # format
mypy app tests                # typecheck; disallow_untyped_defs=true
```

Từ root: `make test`, `make lint` (Makefile dùng `PYTHON ?= python3`).

---

## 11. Dependencies & tooling (`pyproject.toml`)

Runtime: `fastapi>=0.115.0`, `uvicorn[standard]>=0.30.0`, `pydantic>=2.8.0`,
`pydantic-settings>=2.4.0`, `sqlalchemy>=2.0.30`, `alembic>=1.13.0`, `pypdf>=4.3.0`,
`numpy>=1.26.0`, `python-multipart>=0.0.9`, `psycopg[binary]>=3.2.0`.

Dev extra `[dev]`: `pytest>=8.2.0`, `pytest-asyncio>=0.23.0`, `ruff>=0.6.0`, `mypy>=1.11.0`,
`httpx>=0.27.0` (dùng bởi `TestClient`).

Cấu hình:

- `[tool.pytest.ini_options]`: `testpaths=["tests"]`, `addopts="-q"`,
  `filterwarnings=["ignore::DeprecationWarning"]`.
- `[tool.ruff]`: line-length 100, target py311; lint select `E, F, I, UP, B`.
- `[tool.mypy]`: python 3.11, `ignore_missing_imports=true`, `disallow_untyped_defs=true`,
  `warn_unused_ignores=true`, exclude `app/db/migrations`.
- Build backend setuptools, package find `app*`.

Cài đặt local:

```bash
cd backend
python3.11 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

---

## 12. Docker

`backend/Dockerfile` (python:3.11-slim):

- Copy `pyproject.toml`, `alembic.ini`, `app/`, `scripts/`, `sample_docs/`.
- `pip install --no-cache-dir .`; tạo `/app/data/uploads`; expose 8000.
- CMD `uvicorn app.main:app --host 0.0.0.0 --port 8000` (không `--reload`).
- `.dockerignore` loại tests, data, venv, cache, `.env`... (giữ `sample_docs` + `scripts` để ingest
  trong container được).
- Trong `docker-compose.yml`, service `backend` set `DATABASE_URL` trỏ tới service `db`, volume
  `uploads:/app/data/uploads`, phụ thuộc `db` healthy, và nhận `API_KEY` từ env host
  (không còn biến LLM).

---

## 13. Lệnh nhanh

```bash
# Từ root
docker compose up --build            # db + backend + frontend
docker compose up -d db              # chỉ PostgreSQL cho chạy local
./scripts/run_backend.sh             # hoặc make backend (tự tạo .venv, cài deps, tạo .env)
python scripts/e2e_test.py           # hoặc make e2e (cần stack/API đang chạy)
make migrate                         # alembic upgrade head
make ingest FILE=sample_docs/KD001_Gross_Sales.pdf
make test && make lint

# Trong backend
python -m pytest
alembic upgrade head
alembic current
uvicorn app.main:app --reload --port 8000
python scripts/ingest_pdf.py sample_docs/KD001_Gross_Sales.pdf
```

Port mặc định: **8000**; Swagger **`/api/docs`**; health **`/api/health`**.
`run_backend.sh` hỗ trợ biến: `BACKEND_PORT` (8000), `BACKEND_HOST` (`0.0.0.0`), `PYTHON_BIN`,
`VENV_DIR` (mặc định `backend/.venv`), tự copy `.env.example` → `.env` nếu chưa có.

---

## 14. Quyết định thiết kế & giới hạn đáng nhớ

- **Không dùng embedding AI**: `HashingEmbedder` (blake2b feature hashing, unigram + bigram, L2). Có
  `Embedder` protocol để thay bằng TF-IDF/BM25 hoặc embedder khác.
- **Embedding lưu JSON** trong `chunks.embedding`, cosine bằng numpy; chạy được cả PostgreSQL và SQLite,
  không cần pgvector. Đổi lại, retrieval quét toàn bộ chunk trong RAM — chưa tối ưu cho dữ liệu lớn.
- **Retrieval-only, không AI model**: đã bỏ hoàn toàn `llm.py` (`MockLLM`/`OllamaLLM`/`OpenAILLM`),
  field LLM trong `config.py`, `LLM_*` trong `.env(.example)`/`docker-compose.yml`. `/api/chat`
  retrieve rồi trả citations + câu trả lời extractive (không gọi LLM/SLM hay HTTP ra ngoài).
- **Câu hỏi công thức/cách tính** trả câu trả lời có cấu trúc 3 nhóm (`table/column`, `formula`,
  `conditions`) lấy từ toàn bộ section của document khớp nhất; câu hỏi khác dùng extractive fallback
  (tối đa 3 chunk đầu).
- **Xử lý PDF nền** bằng FastAPI `BackgroundTasks` + cột `status`, không cần Celery/Redis. Frontend poll
  `GET /api/documents` để cập nhật trạng thái.
- **Không auth mặc định**; API key middleware tùy chọn (`X-API-Key`).
- **Upload an toàn cơ bản**: sanitize tên, giới hạn MB, kiểm tra `%PDF`, lưu tên có `document_id` prefix.
- **PDF scan không có text layer** bị phát hiện và báo lỗi (`ScannedPDFError`), chưa có OCR.
- **Delete document** xóa cả row (cascade chunks) và file; delete session xóa cascade messages.
- **Chat** tự tạo session nếu không truyền `session_id`, đặt title theo message đầu tiên (60 ký tự),
  lưu cả message user và assistant kèm citations.
- **Health** trả `status`, `app`, `version`, `documents`, `chunks` (không còn `llm_provider`).
