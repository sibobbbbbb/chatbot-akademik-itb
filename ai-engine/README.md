# Academic RAG (Retrieval-Augmented Generation) Engine

A high-performance local AI engine for querying academic documents using **Hybrid Search (Vector + Lexical)**, **Re-ranking**, and **Local LLM Inference** — all running on-premise with strict data privacy.

## 🎯 Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    FastAPI Web Server (Port 8001)               │
├─────────────────────────────────────────────────────────────────┤
│  POST /api/upload      → Process PDFs/Excel → ChromaDB + BM25   │
│  POST /api/chat        → Streaming SSE responses                │
│  POST /api/chat-sync   → Synchronous responses (testing)        │
│  GET  /health          → System health check                    │
│  GET  /info            → System information                     │
└─────────────────────────────────────────────────────────────────┘
           │
           ├─→ [Data Ingestion Pipeline]
           │   ├─ PDF/Excel Parser
           │   ├─ Semantic Chunker (500 tokens, 100 overlap)
           │   ├─ ChromaDB (Vector DB)
           │   └─ BM25 Index (Lexical Search)
           │
           ├─→ [Hybrid Retrieval Engine]
           │   ├─ Vector Search (ChromaDB)
           │   ├─ Lexical Search (BM25)
           │   └─ Reciprocal Rank Fusion (RRF)
           │
           ├─→ [Re-Ranking Module]
           │   └─ Cross-Encoder (ms-marco-MiniLM-L-6-v2)
           │
           └─→ [LLM Generation Engine]
               ├─ Local Model (4-bit quantized)
               └─ Token Streaming (SSE)
```

## 📋 Requirements

- **Python**: 3.10+
- **GPU**: ≤ 24GB VRAM (with 4-bit quantization)
- **Storage**: ~50GB for models + databases
- **Framework**: FastAPI + Uvicorn
- **Vector DB**: ChromaDB (persistent, local)
- **Search**: sentence-transformers + rank-bm25
- **LLM**: transformers + bitsandbytes (4-bit)

## 🚀 Quick Start

### 1. Install Dependencies

```bash
cd ai-engine
pip install -r requirements.txt
```

### 2. Configure the LLM Provider

If you want to use Qwen through OpenRouter, create a local `.env` file in `ai-engine/` and set:

```env
LLM_PROVIDER=openrouter
OPENROUTER_API_KEY=sk-or-your-key-here
OPENROUTER_MODEL=qwen/qwen-2.5-7b-instruct
OPENROUTER_SITE_URL=http://localhost:5173
OPENROUTER_APP_NAME=chatbot-akademik-itb
```

You can copy the template from `.env.example`.

If you want to keep the current fully local mode, leave `LLM_PROVIDER=local` and place a model in `ai-engine/model/`.

### 3. Download & Place Local Model

Download your preferred model from HuggingFace and place it in:
```
ai-engine/model/
```

For example:
- **Mistral 7B**: `mistralai/Mistral-7B-Instruct-v0.2`
- **Llama 2 7B**: `meta-llama/Llama-2-7b-chat-hf`

### 4. Start the Server

```bash
python main.py
```

Or with uvicorn:
```bash
uvicorn main:app --reload --port 8001
```

### 5. Open Documentation

Visit: **http://localhost:8001/docs** (Swagger UI)

## 📚 API Endpoints

### Health Check
```bash
GET /health
```

### System Info
```bash
GET /info
```

### Upload Document
```bash
POST /api/upload
Content-Type: multipart/form-data

File: document.pdf
```

**Response:**
```json
{
  "status": "success",
  "filename": "document.pdf",
  "chunks_created": 15,
  "total_documents": 45
}
```

### Chat (Streaming - Recommended)
```bash
POST /api/chat
Content-Type: application/json

{
  "query": "What is machine learning?",
  "top_k": 3,
  "temperature": 0.7
}
```

**Response** (Server-Sent Events - SSE):
```
data: {"type": "sources", "content": ["doc1.pdf", "doc2.pdf"]}

data: {"type": "token", "content": "Machine"}

data: {"type": "token", "content": " learning"}

...

data: {"type": "done"}
```

### Chat (Sync - Testing)
```bash
POST /api/chat-sync
Content-Type: application/json

{
  "query": "What is machine learning?",
  "top_k": 3,
  "temperature": 0.7
}
```

**Response:**
```json
{
  "query": "What is machine learning?",
  "response": "Machine learning is...",
  "sources": ["doc1.pdf", "doc2.pdf"]
}
```

## 🏗️ Module Overview

### 1. **config.py**
- Centralized configuration
- Model paths, database settings, API config
- Generation parameters, prompt templates

### 2. **utils.py**
- Logging utilities
- Timing decorators
- Text cleaning functions
- Token counting

### 3. **data_ingestion.py**
- **DocumentParser**: Extract text from PDF/Excel/CSV
- **SemanticChunker**: Smart chunking with overlap
- **DataIndexer**: Index into ChromaDB + BM25

### 4. **hybrid_retriever.py**
- **HybridRetriever**: Combine vector + lexical search
- Reciprocal Rank Fusion (RRF) fusion algorithm
- Metadata filtering support

### 5. **re_ranker.py**
- **ReRanker**: Cross-Encoder for precision
- Score query-document pairs
- Return top-k refined results

### 6. **llm_engine.py**
- **LLMEngine**: Load local quantized models
- Stream token generation
- System prompts with context injection

### 7. **main.py**
- FastAPI server with CORS enabled
- Document upload pipeline
- Streaming chat endpoint (SSE)
- Sync chat endpoint (testing)

## 🔧 Configuration

Edit `config.py` to customize:

```python
# Model paths
MODEL_PATH = "ai-engine/model"
MODEL_NAME = "local-model"

# Retrieval
CHUNK_SIZE = 500  # tokens per chunk
TOP_K_VECTOR = 10
TOP_K_LEXICAL = 10
TOP_K_RERANKED = 3  # Final context docs

# Generation
MAX_NEW_TOKENS = 512
TEMPERATURE = 0.7

# LLM provider
LLM_PROVIDER = "local"  # or "openrouter"
OPENROUTER_MODEL = "qwen/qwen-2.5-7b-instruct"

# Server
API_PORT = 8001
CORS_ORIGINS = ["*"]  # Allow all origins
```

When `LLM_PROVIDER=openrouter`, the query and retrieved context are sent to OpenRouter for generation. In local mode, the current on-device model path is used instead.

## 📊 Performance Tuning

### Memory Optimization
- Use 4-bit quantization: `LOAD_IN_4BIT = True`
- Reduce `CHUNK_SIZE` if memory-constrained
- Use smaller embedding model: `sentence-transformers/all-MiniLM-L6-v2`

### Speed Optimization
- Increase `MAX_NEW_TOKENS` for longer responses
- Adjust `TOP_K_*` parameters
- Use GPU device: `DEVICE = "cuda"`

### Accuracy Optimization
- Better embedding model (larger, but slower)
- Keep `TOP_K_RERANKED = 3` for high precision
- Fine-tune system prompt in `SYSTEM_PROMPT`

## 🔐 Security & Privacy

✅ **Local mode keeps data on your machine**
- No cloud API calls in local mode
- No data sent to external services in local mode
- Persistent local vector database
- CORS configured for frontend integration

If you enable OpenRouter, the user query and retrieved context are sent to the OpenRouter API for generation.

## 🐛 Troubleshooting

### Out of Memory (OOM)
```python
# In config.py
LOAD_IN_4BIT = True  # Reduce from 8-bit
CHUNK_SIZE = 300  # Reduce chunk size
EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"  # Smaller
```

### Slow Generation
```python
# In config.py
MAX_NEW_TOKENS = 256  # Reduce tokens
TEMPERATURE = 0.0  # Use greedy decoding
TOP_K = 10  # Smaller search space
```

### Models Not Loading
- Verify model files in `ai-engine/model/`
- Check HuggingFace format (safetensors recommended)
- Ensure sufficient disk space

## 📈 Monitoring

View logs:
```bash
tail -f logs/rag_engine.log
```

Check document count:
```bash
curl http://localhost:8001/info
```

## 🤝 Integration with Frontend

### React/Vanilla JS Example

```javascript
async function streamChat(query) {
  const response = await fetch('http://localhost:8001/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      query: query,
      top_k: 3,
      temperature: 0.7
    })
  });

  const reader = response.body.getReader();
  const decoder = new TextDecoder();

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    const text = decoder.decode(value);
    const lines = text.split('\n');

    for (const line of lines) {
      if (line.startsWith('data: ')) {
        const json = JSON.parse(line.slice(6));
        if (json.type === 'token') {
          console.log(json.content);  // Print token
        } else if (json.type === 'sources') {
          console.log('Sources:', json.content);
        }
      }
    }
  }
}
```

## 📝 License

MIT

## ✨ Features Implemented

- ✅ Hybrid search (vector + lexical)
- ✅ Re-ranking with cross-encoders
- ✅ Local LLM inference (4-bit quantization)
- ✅ Token streaming (SSE)
- ✅ Document upload & parsing
- ✅ CORS enabled for web integration
- ✅ Comprehensive logging
- ✅ Health & info endpoints
- ✅ Modular architecture
- ✅ **Structure-Aware Chunking:** Smart chunking preserving Bab/Pasal/Ayat metadata accurately.
- ✅ **Logical Page Extraction:** Parses printed page numbers from footers/headers instead of physical PDF indices.
- ✅ **Citation Deduplication:** Automatically deduplicates references when multiple chunks share the same structural origin.

## 🚀 Next Steps

1. Download a model and place in `ai-engine/model/`
2. Run `python main.py`
3. Upload documents via `/api/upload`
4. Chat via `/api/chat` (or `/api/chat-sync`)
5. Integrate with your frontend!
