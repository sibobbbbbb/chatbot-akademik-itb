# Academic RAG (Retrieval-Augmented Generation) Engine

A high-performance AI engine for querying academic documents using **Hybrid Search (Vector + Lexical)**, **Re-ranking**, and **LLM Inference** — supporting both on-premise local models and cloud providers (Gemini, OpenRouter).

## Architecture Overview

```
┌──────────────────────────────────────────────────────────────────────┐
│                     FastAPI Web Server (Port 8001)                   │
├──────────────────────────────────────────────────────────────────────┤
│  POST /api/upload              → Upload file → ChromaDB + BM25       │
│  POST /api/documents/index     → Index from shared volume path       │
│  DELETE /api/documents/{id}    → Remove document embeddings          │
│  POST /api/chat                → Streaming SSE response              │
│  POST /api/chat-sync           → Synchronous response (for testing)  │
│  GET  /health                  → Component health check              │
│  GET  /info                    → System info + doc count             │
└──────────────────────────────────────────────────────────────────────┘
           │
           ├─→ [Data Ingestion Pipeline]
           │   ├─ PDF / Excel / CSV Parser
           │   ├─ StructureAwareChunker (Bab/Pasal/Ayat-aware, 250 tok, 50 overlap)
           │   ├─ ChromaDB (Persistent Vector DB)
           │   └─ BM25 Index (Lexical Search, pickle)
           │
           ├─→ [Hybrid Retrieval Engine]
           │   ├─ Vector Search  — ChromaDB + paraphrase-multilingual-MiniLM-L12-v2
           │   ├─ Lexical Search — BM25Okapi
           │   └─ Reciprocal Rank Fusion (RRF)
           │
           ├─→ [Re-Ranking Module]
           │   └─ Cross-Encoder: mmarco-mMiniLMv2-L12-H384-v1 (multilingual)
           │
           └─→ [LLM Generation Engine]
               ├─ Local (Transformers / GGUF — 4-bit quantized)
               ├─ OpenRouter (Qwen, Mistral, etc.)
               └─ Google Gemini
```

## Project Structure

```
ai-engine/
├── main.py                      # FastAPI server entry point
├── ingest_local.py              # CLI script for bulk local ingestion
├── evaluate_ragas.py            # RAGAS evaluation runner
├── requirements.txt             # Runtime dependencies
├── requirements-eval.txt        # Evaluation-only dependencies
├── .env                         # Local environment variables (not committed)
├── app/
│   ├── config.py                # Centralized settings + env var loading
│   ├── utils.py                 # Logging, timing decorators, trace saving
│   └── services/
│       ├── data_ingestion.py    # DocumentParser, StructureAwareChunker, DataIndexer
│       ├── hybrid_retriever.py  # HybridRetriever (ChromaDB + BM25 + RRF)
│       ├── re_ranker.py         # ReRanker (Cross-Encoder)
│       └── llm_engine.py        # LLMEngine (local / OpenRouter / Gemini)
├── chroma_db/                   # ChromaDB persistent storage (auto-created)
├── indices/                     # BM25 index pickle files (auto-created)
├── uploads/                     # Uploaded documents staging area (auto-created)
├── traces/                      # Query execution traces (auto-created, one JSON per query)
└── model/                       # Local LLM model files (place here manually)
```

## Requirements

| Component | Requirement |
|---|---|
| Python | 3.10+ |
| GPU | Optional — ≤ 24 GB VRAM with 4-bit quantization |
| Storage | ~50 GB for local model + databases |
| Framework | FastAPI + Uvicorn |
| Vector DB | ChromaDB (persistent, local) |
| Embedding | `paraphrase-multilingual-MiniLM-L12-v2` |
| Re-ranker | `mmarco-mMiniLMv2-L12-H384-v1` (multilingual cross-encoder) |
| LLM | Transformers + bitsandbytes (4-bit) **or** OpenRouter/Gemini API |

## Quick Start

### 1. Install Dependencies

```bash
cd ai-engine
pip install -r requirements.txt
```

### 2. Configure the LLM Provider

Create a `.env` file in `ai-engine/` with the appropriate variables.

#### Option A — Google Gemini (recommended for cloud)

```env
LLM_PROVIDER=gemini
GOOGLE_API_KEY=your-google-api-key
GEMINI_MODEL=gemini-1.5-flash
```

#### Option B — OpenRouter (Qwen, Mistral, etc.)

```env
LLM_PROVIDER=openrouter
OPENROUTER_API_KEY=sk-or-your-key-here
OPENROUTER_MODEL=qwen/qwen-2.5-7b-instruct
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
```

#### Option C — Local Model (fully on-premise)

```env
LLM_PROVIDER=local
```

Then place your model directory or `.gguf` file inside `ai-engine/model/`.

Supported local formats:
- **Transformers** — any HuggingFace model folder with `config.json` + weights (e.g. `Mistral-7B-Instruct-v0.2`)
- **GGUF** — place a single `.gguf` file in `model/` to use the `ctransformers` backend

### 3. Start the Server

```bash
python main.py
```

Or with uvicorn directly:

```bash
uvicorn main:app --reload --port 8001
```

### 4. Explore the API

Visit: **http://localhost:8001/docs** (Swagger UI)

## API Reference

### `GET /health`

Returns component availability and initialization status.

```json
{
  "status": "healthy",
  "mode": "full",
  "components": {
    "indexer": "ready",
    "retriever": "ready",
    "reranker": "ready",
    "llm": "ready",
    "llm_provider": "gemini",
    "llm_backend": "gemini"
  }
}
```

### `GET /info`

Returns system metadata and total indexed document count.

```json
{
  "name": "Academic RAG Engine",
  "version": "1.0.0",
  "mode": "full",
  "documents": 1240,
  "features": ["hybrid_search", "re_ranking", "streaming", "gemini_llm"],
  "llm_provider": "gemini"
}
```

### `POST /api/upload`

Upload a document file (PDF, Excel, CSV). The server parses, chunks, and indexes it immediately.

**Request:** `multipart/form-data`, field name `file`.

**Response:**

```json
{
  "status": "success",
  "filename": "peraturan-akademik-2024.pdf",
  "chunks_created": 128,
  "total_documents": 1368
}
```

### `POST /api/documents/index`

Index a document that already exists at a path on a shared volume. Used by the Saga Pattern in the backend service to trigger indexing after a document is stored.

**Request body:**

```json
{
  "document_id": "uuid-from-backend",
  "file_path": "/app/uploads/peraturan-akademik-2024.pdf",
  "document_name": "Peraturan Akademik ITB 2024",
  "document_version": "2024",
  "year": 2024,
  "category": "peraturan"
}
```

**Response:**

```json
{
  "status": "success",
  "document_id": "uuid-from-backend",
  "chunks_created": 128
}
```

### `DELETE /api/documents/{document_id}`

Remove all embeddings for a document from ChromaDB and BM25 by its `document_id`.

**Response:**

```json
{
  "status": "success",
  "document_id": "uuid-from-backend",
  "chunks_deleted": 128
}
```

### `POST /api/chat` — Streaming (SSE)

Chat with Server-Sent Events token streaming.

**Request body:**

```json
{
  "query": "Berapa SKS maksimum yang dapat diambil per semester?",
  "top_k": 15,
  "temperature": 0.7
}
```

**SSE event stream:**

```
data: {"type": "sources", "content": [{...}]}

data: {"type": "token", "content": "Berdasarkan"}

data: {"type": "token", "content": " Peraturan"}

...

data: {"type": "done"}
```

Each `sources` object contains rich provenance metadata:

```json
{
  "document_id": "uuid-from-backend",
  "document_name": "Peraturan Akademik ITB 2024 (BAB III, Pasal 5, Ayat (2))",
  "document_version": "2024",
  "chunk_index": 42,
  "snippet": "Beban studi maksimum mahasiswa program sarjana...",
  "previous_snippet": "...teks dari chunk sebelumnya...",
  "next_snippet": "...teks dari chunk berikutnya...",
  "similarity_score": 0.921
}
```

`similarity_score` is a sigmoid-normalized rerank logit (range 0–1).

### `POST /api/chat-sync`

Synchronous (non-streaming) variant for testing and evaluation. Same request schema as `/api/chat`.

**Response:**

```json
{
  "query": "Berapa SKS maksimum yang dapat diambil?",
  "response": "Beban studi maksimum adalah 24 SKS per semester...",
  "sources": [{...}],
  "contexts": ["raw chunk text 1", "raw chunk text 2"]
}
```

## Module Overview

### `app/config.py`

Single source of truth for all settings. Reads from `.env` files; safe to override any value.

Key variables:

```python
LLM_PROVIDER        = "gemini"  # "local" | "openrouter" | "gemini"
EMBEDDING_MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"
RERANKER_MODEL_NAME  = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
CHUNK_SIZE          = 250       # tokens per chunk
CHUNK_OVERLAP       = 50        # overlap between chunks
TOP_K_VECTOR        = 100       # candidates from vector search
TOP_K_LEXICAL       = 100       # candidates from BM25 search
TOP_K_RERANKED      = 15        # final context documents sent to LLM
MAX_NEW_TOKENS      = 2048
TEMPERATURE         = 0.7
API_PORT            = 8001
```

### `app/services/data_ingestion.py`

- **`DocumentParser`** — extracts text from PDF, Excel, and CSV files. For PDFs, uses `pdfplumber` with printed page-number extraction from headers/footers.
- **`StructureAwareChunker`** — structure-aware chunking that preserves `Bab` / `Pasal` / `Ayat` metadata. Prevents academic hierarchies from being split across chunk boundaries.
- **`DataIndexer`** — indexes chunks into ChromaDB and serializes the BM25 index. Supports per-document `document_id` for Saga-compatible delete-by-id.

### `app/services/hybrid_retriever.py`

**`HybridRetriever`** — combines dense and sparse search with Reciprocal Rank Fusion (RRF):

1. Vector search via ChromaDB (`paraphrase-multilingual-MiniLM-L12-v2`)
2. Lexical search via BM25Okapi
3. RRF fusion of both ranked lists
4. `get_surrounding_context(source, chunk_index)` — returns adjacent chunks for provenance display in the UI

### `app/services/re_ranker.py`

**`ReRanker`** — uses a multilingual cross-encoder (`mmarco-mMiniLMv2-L12-H384-v1`) to score each candidate (query, chunk) pair. Raw logits are returned; the API layer applies sigmoid to produce a 0–1 similarity score.

The multilingual model handles Indonesian text significantly better than the English-only `ms-marco-MiniLM-L-6-v2`.

### `app/services/llm_engine.py`

**`LLMEngine`** — unified interface for all providers:

| Provider | Backend | Notes |
|---|---|---|
| `local` | Transformers (4-bit) or GGUF (ctransformers) | Fully on-premise |
| `openrouter` | HTTP REST | Any model on OpenRouter |
| `gemini` | `google-generativeai` SDK | Gemini 1.5 Flash/Pro |

Exposes `generate_stream()` (token iterator) and `generate()` (full string).

### `app/utils.py`

- `setup_logging(name)` — structured logger
- `log_execution_time` — decorator that logs wall-clock time
- `save_trace(query, retrieved_docs, reranked_docs, context, response)` — saves a JSON file to `traces/` for post-hoc debugging

### `ingest_local.py`

CLI script for bulk ingestion without running the HTTP server. Reads all PDFs from the `uploads/` directory and indexes them directly.

```bash
python ingest_local.py
```

Useful for initial data loading or re-indexing after configuration changes.

## Configuration Reference

All settings can be overridden via environment variables or `ai-engine/.env`.

| Variable | Default | Description |
|---|---|---|
| `LLM_PROVIDER` | `local` | `local` \| `openrouter` \| `gemini` |
| `OPENROUTER_API_KEY` | — | Required for OpenRouter |
| `OPENROUTER_MODEL` | `qwen/qwen-2.5-7b-instruct` | Model slug on OpenRouter |
| `OPENROUTER_BASE_URL` | `https://openrouter.ai/api/v1` | API base URL |
| `GOOGLE_API_KEY` | — | Required for Gemini |
| `GEMINI_MODEL` | `gemini-1.5-flash` | Gemini model name |
| `SHARED_UPLOADS_DIR` | `/app/uploads` | Shared volume path for Saga indexing |

## Performance Tuning

### Memory

- Enable 4-bit quantization: `LOAD_IN_4BIT = True` in `config.py`
- For GGUF models, memory usage is controlled by the quantization level of the file itself (`Q4_K_M`, `Q5_K_M`, etc.)
- Reduce `CHUNK_SIZE` if ChromaDB indexing runs out of memory

### Speed

- Use cloud providers (`gemini`, `openrouter`) to skip local GPU inference
- Reduce `TOP_K_VECTOR` / `TOP_K_LEXICAL` to speed up retrieval (at the cost of recall)
- Use `DEVICE = "cuda"` to force GPU; `"cpu"` to force CPU

### Accuracy

- Increase `TOP_K_RERANKED` to pass more context to the LLM (up to its context window)
- Tune `SYSTEM_PROMPT` in `config.py` for domain-specific behavior
- Switch to a larger embedding or reranker model for higher precision

## Security & Privacy

- **Local mode** keeps all data on-premise — no external API calls
- Cloud providers (`openrouter`, `gemini`) receive the user query and retrieved chunk text
- CORS is open (`"*"`) by default; restrict `CORS_ORIGINS` for production deployments

## Monitoring & Debugging

### Execution Traces

Every query automatically saves a JSON trace to `traces/`:

```
traces/trace_20260507_143012_Berapa_SKS_maksimum.json
```

Each trace documents the full pipeline:

| Field | Contents |
|---|---|
| `retrieval_stage` | All chunks from vector + BM25 search with individual scores |
| `reranking_stage` | Top chunks after cross-encoder reranking with logit scores |
| `llm_stage` | The assembled context, full prompt, and LLM response |

See [traces/README.md](traces/README.md) for a guide on interpreting scores and diagnosing retrieval failures.

### Logs

```bash
# Real-time server logs
tail -f logs/rag_engine.log

# Check document count
curl http://localhost:8001/info
```

## RAGAS Evaluation

The engine ships with a RAGAS evaluation script to measure retrieval and generation quality.

### Setup

```bash
pip install -r requirements-eval.txt
```

### Prepare Ground Truth

Create `ai-engine/ground_truth.csv` with these columns:

| Pertanyaan (Kueri Uji) | Kunci Jawaban (Ground Truth) |
|---|---|
| Berapa SKS maksimum per semester? | Beban studi maksimum adalah 24 SKS... |

English column names (`question`, `ground_truth`) are also accepted.

### Run Evaluation

```bash
python evaluate_ragas.py
```

The script:
1. Loads questions from `ground_truth.csv`
2. Calls `/api/chat-sync` for each question to collect answers and retrieved contexts
3. Runs four RAGAS metrics using the configured LLM as the evaluator judge:
   - **Faithfulness** — does the answer stay faithful to the retrieved context?
   - **Answer Relevancy** — is the answer relevant to the question?
   - **Context Precision** — are the retrieved chunks precise?
   - **Context Recall** — does the retrieved context cover the ground truth?
4. Saves per-question scores to `evaluation_results_final.csv`

The evaluator LLM uses the same `LLM_PROVIDER` / API key configured in `.env`.

## Integration with Frontend

### JavaScript (Fetch + SSE)

```javascript
async function streamChat(query) {
  const response = await fetch('http://localhost:8001/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query, top_k: 15, temperature: 0.7 })
  });

  const reader = response.body.getReader();
  const decoder = new TextDecoder();

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    for (const line of decoder.decode(value).split('\n')) {
      if (!line.startsWith('data: ')) continue;
      const event = JSON.parse(line.slice(6));

      if (event.type === 'sources') {
        console.log('Sources:', event.content);          // provenance metadata
      } else if (event.type === 'token') {
        process.stdout.write(event.content);             // stream token
      } else if (event.type === 'error') {
        console.error('Error:', event.content);
      }
    }
  }
}
```

## Troubleshooting

### Out of Memory (OOM)

```python
# app/config.py
LOAD_IN_4BIT = True
CHUNK_SIZE = 200          # smaller chunks
TOP_K_VECTOR = 50         # fewer candidates
TOP_K_LEXICAL = 50
```

### Slow Generation

Switch to a cloud provider for inference:

```env
LLM_PROVIDER=gemini
GOOGLE_API_KEY=your-key
```

Or reduce local generation budget:

```python
MAX_NEW_TOKENS = 512
TEMPERATURE = 0.0          # greedy decoding (fastest)
```

### Local Model Not Loading

- **Transformers format**: ensure `config.json` and weight shards are inside `ai-engine/model/`
- **GGUF format**: ensure the file ends in `.gguf` and is placed directly in `ai-engine/model/`

### API Key Error

- Verify `OPENROUTER_API_KEY` or `GOOGLE_API_KEY` in `ai-engine/.env`
- Confirm internet access from the server host

### Reranker Gives Wrong Rankings

The default model `mmarco-mMiniLMv2-L12-H384-v1` is multilingual and handles Indonesian text well. If rankings still seem off:
- Check the `reranking_stage` in the trace file (see [traces/README.md](traces/README.md))
- Increase `TOP_K_RERANKED` so more context reaches the LLM
- Adjust `SYSTEM_PROMPT` to instruct the LLM to reason more carefully over the context

## Features

- Hybrid search (vector + BM25 lexical)
- Re-ranking with a multilingual cross-encoder
- Structure-aware chunking preserving Bab / Pasal / Ayat metadata
- Logical page number extraction from PDF headers/footers
- Citation deduplication — identical structural origins merged into one reference
- Rich source provenance payload (surrounding chunks, similarity score)
- Token streaming via SSE
- Saga-compatible document indexing and deletion by `document_id`
- Automatic JSON execution traces for every query
- RAGAS evaluation pipeline
- Graceful degradation — server starts in TEST MODE if optional dependencies are missing

## License

MIT