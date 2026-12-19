# Qwen3 embeddings for Retrieval-Docs

Target [main at b4bc1ee](https://github.com/dev-quybui/Retrieval-Docs/tree/b4bc1ee52d33cec35b608a18db40456e48c027e6). Reviewed [README](README.md), [root summary](SUMMARY.md), [backend summary](backend/SUMMARY.md) and [frontend summary](frontend/SUMMARY.md). This change replaces feature hashing in the Docker deployment. Answers remain extractive. Qwen encodes text locally, and the existing chat UI still consumes SSE.

## 1. Install the four files

From a checkout of the target revision, replace backend/Dockerfile, frontend/Dockerfile and docker-compose.yml and place this guide in the root. Use Docker Compose v2 with BuildKit and Linux containers. Commands below use Bash from the repository root.

Sentence Transformers runs in the FastAPI process. For ten PDFs, this reuses the existing Python Embedder interface, PostgreSQL JSON storage and NumPy search without an inference server or another port. One Uvicorn worker shares one lazy encoder. A lock serializes encoding to limit memory use. Synchronous search can briefly block other requests, so benchmark before increasing concurrency.

The backend Dockerfile installs CPU torch==2.7.1, transformers==4.53.3 and sentence-transformers==5.0.0, then installs the existing pyproject with pip and runs pip check. Its heredoc creates app/core/qwen.py **inside the image**. A guarded build step replaces the imports and constructor calls in app/services/document_service.py and chat_service.py. It fails if either integration point has moved. The CLI delegates to process_document and gets the same adapter. Running the original checkout outside Docker or mounting the original source over /app bypasses this integration.

The frontend uses Node 22 (within the documented Node 20+ range), pnpm 10.12.4, pnpm-lock.yaml, frozen installation, pnpm run build and pnpm start. Do not regenerate the npm lockfile. The Next.js browser API URL is baked in at build time.

## 2. Configure and rebuild

Stop any previous stack using ports 3000, 8000 and 5432 from its original Compose project first. Preserve its volumes. The new default project name retrieval-qwen isolates data from the original stack. Check for an existing COMPOSE_PROJECT_NAME override or a previous retrieval-qwen deployment before starting.

```bash
# First initialization only. Save this generated value in a password manager
# and export the same value for later runs against this volume.
export POSTGRES_PASSWORD="$(openssl rand -hex 24)"
docker compose config --quiet
docker compose build backend frontend
docker compose up -d --wait
docker compose ps
curl -fsS http://localhost:8000/api/health
```

Use a URL-safe password because Compose interpolates it into the psycopg URL. Changing the variable does not rotate an initialized database password. PostgreSQL 16 starts first, FastAPI waits for pg_isready, and Next.js waits for API health. Health checks cover the services. The first encode downloads the model separately. Keep internet access to Hugging Face for the initial load. The cache survives container replacement.

| Setting | Default and effect |
|---|---|
| EMBEDDING_MODEL | Qwen/Qwen3-Embedding-0.6B |
| EMBEDDING_REVISION | 97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3, pinned Hugging Face revision. Change together with model ID |
| EMBEDDING_DIM | 1024. Choose 32 through 1024. Truncate first, then normalize |
| EMBEDDING_DEVICE | cpu. CUDA requires the GPU changes below |
| HF_HOME_CONTAINER | /cache/huggingface, mapped to HF_HOME and the model_cache volume. Use an absolute container path |
| TOP_K | 3 chunks by default, overridable with top_k per request from 1 through 20 |
| SIMILARITY_THRESHOLD | 0.05 inherited from hashing. Calibrate using relevant and unrelated questions before evaluation |
| NEXT_PUBLIC_API_URL | http://localhost:8000/api. Rebuild frontend after changes. CORS permits http://localhost:3000 |
| API_KEY | Empty for local loopback use. If enabled, supply X-API-Key to protected endpoints. The browser needs an authenticated proxy for secret credentials. Never bake secrets into NEXT_PUBLIC variables |

PostgreSQL stores data in pgdata. Uploaded files live in uploads at /app/data/uploads. AUTO_CREATE_TABLES is enabled for an empty database. No schema change is required. Swagger is at http://localhost:8000/api/docs and the UI at http://localhost:3000.

## 3. Test the encoder and populate a clean index

The [Qwen model card](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) describes multilingual retrieval, up to 32,768 tokens, and query instructions. The adapter sets left padding and keeps the existing 800-character chunks with 100-character overlap. Documents pass unprefixed to embed_batch. The single-text embed method is reserved for queries and adds the following prefix exactly once.

```text
Instruct: Retrieve sales knowledge passages that answer the user's analytics question.
Query:Cách tính doanh số?
```

Run a real model check before ingesting PDFs. This process exits after warming the disk cache. The API loads its own in-memory copy on first use.

```bash
docker compose exec -T backend python - <<'PY'
import os
import numpy as np
from app.core.qwen import QwenEmbedder
e = QwenEmbedder(int(os.environ["EMBEDDING_DIM"]))
docs = ["Gross sales are the sum of valid sales lines.", "The office closes on Sundays."]
v = np.asarray(e.embed_batch(docs))
q = np.asarray(e.embed("How do I calculate gross sales?"))
assert v.shape == (2, e.dim) and q.shape == (e.dim,)
assert np.allclose(np.linalg.norm(v, axis=1), 1) and np.isclose(np.linalg.norm(q), 1)
scores = v @ q
for i in np.argsort(-scores):
    print(round(float(scores[i]), 4), docs[i])
assert scores[0] > scores[1], "Unexpected ranking"
PY
```

**Keep the index homogeneous.** The original hashing setup can also produce 1024 dimensions. Equal lengths cannot establish compatibility. Never connect this deployment to the old hash index. For a model, revision, dimension or document preprocessing change, use a fresh Compose project with a distinct name, stop the previous stack, then ingest the original PDFs again. Preserve the old database and uploads for rollback. History stays with the old database. Do not run make down or docker compose down -v when retaining data.

On an empty stack, ingest the approved sample set once. Alternatively upload selected PDFs from the UI and wait for ready with a positive chunk count.

```bash
docker compose exec backend python scripts/ingest_pdf.py sample_docs --recursive
curl -fsS http://localhost:8000/api/documents
```

## 4. Verify ranked search through chat

The document service embeds sections into chunks.embedding as JSON float arrays. Retriever reads ready chunks, embeds the question, computes NumPy dot products of unit vectors (cosine), applies the threshold and sorts descending. The pipeline streams citations and extractive text. The frontend useChat hook receives the existing session, citations, token and done events. There is no separate HTTP embedding endpoint.

```bash
curl -fsSN http://localhost:8000/api/chat \
  -H 'Content-Type: application/json' \
  -d '{"message":"Công thức tính Gross Sales là gì?","top_k":3}'
```

Illustrative SSE excerpt with shortened IDs and example score. Actual scores depend on the corpus.

```text
event: citations
data: [{"index":1,"chunk_id":"c1","document_id":"d1","filename":"KD001_Gross_Sales.pdf","page_number":1,"section":"3. Công thức","score":0.78,"content":"SUM(sale_order_line.price_subtotal)"}]

event: token
data: {"text":"Công"}

event: done
data: {"session_id":"s1","message_id":"m1"}
```

For an exact **document** ranking over all matching chunks, run this inside the backend. The HTTP top_k counts chunks and may include several from one PDF. This check keeps the best chunk per document before limiting results.

```bash
docker compose exec -T backend python - <<'PY'
from app.config import get_settings
from app.core.qwen import QwenEmbedder
from app.core.retriever import Retriever
from app.db.database import SessionLocal
from app.db.models import Chunk
s = get_settings()
with SessionLocal() as db:
    n = db.query(Chunk).count()
    assert n, "Ingest a PDF first"
    hits = Retriever(db, QwenEmbedder(s.embedding_dim)).search(
        "Công thức tính Gross Sales là gì?", top_k=n, threshold=s.similarity_threshold)
    best = {}
    for hit in hits:
        best.setdefault(hit.document_id, hit)
    assert best, "No eligible hits"
    for rank, hit in enumerate(list(best.values())[:3], 1):
        print(rank, hit.filename, hit.page_number, round(hit.score, 4), hit.content[:100])
PY
```

## 5. GPU option and troubleshooting

- **CUDA**. On an NVIDIA Docker host with compatible drivers and Container Toolkit, add `gpus: all` under backend using Compose 2.30+ and export EMBEDDING_DEVICE=cuda and TORCH_INDEX_URL=https://download.pytorch.org/whl/cu126. Rebuild backend and recreate it. Check torch.cuda.is_available() inside the container. CPU remains the default.
- **FlashAttention 2**. Optional for compatible GPUs only. Install a flash-attn build matching CUDA, PyTorch and Python in the backend image and pass `model_kwargs={"attn_implementation":"flash_attention_2","torch_dtype":torch.float16}` to SentenceTransformer after importing torch. Keep left padding. This optional path is outside the supplied CPU build.
- **KeyError: 'qwen3'**. Transformers older than 4.51.0 lacks Qwen3 support. Check installed versions with `docker compose exec backend pip show transformers sentence-transformers torch`. Rebuild with `docker compose build --no-cache backend` and run `docker compose up -d --wait`.
- **Slow first request or download error**. Run the encoder test, check free disk and RAM, revision access and cache permissions. Inspect `docker compose logs --tail=100 backend`. Reduce batch_size in the adapter for constrained memory.
- **Empty or irrelevant hits**. Check document status, positive chunk counts, section headings, consistent model and dimensions, and threshold. The existing retriever skips mismatched vector lengths. Benchmark the query instruction on the project's own test questions before claiming a gain.
- **Browser cannot connect**. Use localhost:3000, verify the browser-facing API URL and check whether API_KEY was enabled. The Compose service name backend only resolves inside Docker.
- **Rollback**. Run `docker compose down` without volume removal. Restore the previous three Docker files and restart the previous Compose project with its original settings and data.
