"""
FastAPI Main Server: Integration point for all RAG components.
Provides REST API endpoints for chat and document upload.
"""
import os
import warnings

# Suppress annoying warnings from AI libraries
os.environ["TRANSFORMERS_VERBOSITY"] = "error"
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
warnings.filterwarnings("ignore", category=UserWarning, module="huggingface_hub")

import logging
import asyncio
import json
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional
from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from contextlib import asynccontextmanager
from pydantic import BaseModel, ConfigDict

# Try to import config
try:
    from app.config import (
        CORS_ORIGINS, CORS_CREDENTIALS, CORS_METHODS, CORS_HEADERS,
        API_PORT, API_HOST, BM25_INDEX_PATH, BM25_METADATA_PATH,
        ALLOWED_EXTENSIONS, MAX_FILE_SIZE, UPLOAD_DIR, TOP_K_RERANKED,
        TOP_K_VECTOR, TOP_K_LEXICAL, SHARED_UPLOADS_DIR
    )
except ImportError:
    # Fallback config if config.py has issues
    CORS_ORIGINS = ["*"]
    CORS_CREDENTIALS = True
    CORS_METHODS = ["*"]
    CORS_HEADERS = ["*"]
    API_PORT = 8001
    API_HOST = "0.0.0.0"
    BM25_INDEX_PATH = Path("indices/bm25_index.pkl")
    BM25_METADATA_PATH = Path("indices/bm25_metadata.pkl")
    ALLOWED_EXTENSIONS = {"pdf", "xlsx", "xls", "csv"}
    MAX_FILE_SIZE = 50 * 1024 * 1024
    UPLOAD_DIR = Path("uploads")
    SHARED_UPLOADS_DIR = Path("/app/uploads")
    TOP_K_RERANKED = 3

# Try to import modules (graceful degradation)
try:
    from app.utils import setup_logging, log_execution_time, save_trace
except ImportError:
    def setup_logging(name):
        logger = logging.getLogger(name)
        logger.setLevel(logging.INFO)
        if not logger.handlers:
            handler = logging.StreamHandler()
            handler.setFormatter(logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s"))
            logger.addHandler(handler)
        return logger
    log_execution_time = lambda f: f
    save_trace = lambda *args, **kwargs: None

# Optional imports for full RAG functionality
DATA_INGESTION_AVAILABLE = False
RETRIEVER_AVAILABLE = False
RERANKER_AVAILABLE = False
LLM_AVAILABLE = False

# Dummy classes for when modules aren't available
class DummyIndexer:
    def get_collection_size(self):
        return 0

try:
    from app.services.data_ingestion import DataIndexer, ingest_document, DocumentParser, StructureAwareChunker
    DATA_INGESTION_AVAILABLE = True
except ImportError as e:
    logging.warning(f"Data ingestion module not available: {e}")
    DataIndexer = DummyIndexer

try:
    from app.services.hybrid_retriever import HybridRetriever
    RETRIEVER_AVAILABLE = True
except ImportError as e:
    logging.warning(f"Hybrid retriever not available: {e}")
    HybridRetriever = None

try:
    from app.services.re_ranker import ReRanker
    RERANKER_AVAILABLE = True
except ImportError as e:
    logging.warning(f"Re-ranker not available: {e}")
    ReRanker = None

try:
    from app.services.llm_engine import LLMEngine
    LLM_AVAILABLE = True
except ImportError as e:
    logging.warning(f"LLM engine not available: {e}")
    LLMEngine = None

# Setup logging
logger = setup_logging(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Academic RAG Engine API",
    description="Local LLM RAG system for academic documents",
    version="1.0.0",
    lifespan=lambda app: lifespan(app)
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=CORS_CREDENTIALS,
    allow_methods=CORS_METHODS,
    allow_headers=CORS_HEADERS,
)

# Global instances (initialized on startup)
indexer: Any = None
retriever: Any = None
reranker: Any = None
llm_engine: Any = None

# In-memory registry for background indexing jobs {document_id: {"status": str, "error": str|None}}
_index_jobs: Dict[str, Dict] = {}


# ── Citation helpers ─────────────────────────────────────────────────────────

_STRUCT_HEADER_RE = re.compile(r'\[Struktur Dokumen: ([^\]]+)\]')
_PASAL_RE = re.compile(r'^Pasal\s+\d+$', re.IGNORECASE)
_HALAMAN_RE = re.compile(r'^Halaman\s+(\d+)$', re.IGNORECASE)
_AYAT_NUM_RE = re.compile(r'^\((\d+)\)')
_BAB_KEYWORD_RE = re.compile(r'^(BAB|LAMPIRAN|BAGIAN|Bab|Lampiran|Bagian)\s+', re.IGNORECASE)
_TEXT_AYAT_RE = re.compile(r'\((\d+)\)')


def _find_last_ayat_in_text(text: str) -> str:
    """Return the last (N) ayat marker that appears at LINE START in the chunk body."""
    body = _STRUCT_HEADER_RE.sub('', text, count=1)
    last_num = None
    for line in body.splitlines():
        line = line.strip()
        m = re.match(r'^\((\d+)\)', line)
        if m:
            last_num = m.group(1)
    return f"Ayat ({last_num})" if last_num else ''


def _parse_struct_from_text(text: str) -> dict:
    """
    Parse the [Struktur Dokumen: ...] prefix embedded in a chunk to recover
    structural labels even when ChromaDB metadata values are garbage.
    """
    result: dict = {}
    m = _STRUCT_HEADER_RE.search(text)
    if not m:
        return result
    for part in (p.strip() for p in m.group(1).split(' - ')):
        if not part:
            continue
        # Page: "Halaman N" where N is a valid page number
        hm = _HALAMAN_RE.match(part)
        if hm and int(hm.group(1)) <= 999:
            result.setdefault('page', part)
            continue
        # Pasal: "Pasal N"
        if _PASAL_RE.match(part):
            result.setdefault('pasal', part)
            continue
        # Ayat: starts with (N) — extract only the number, not the full sentence
        am = _AYAT_NUM_RE.match(part)
        if am:
            result.setdefault('ayat', f"Ayat ({am.group(1)})")
            continue
        # Bab: short header that starts with a known keyword
        if len(part) <= 60 and _BAB_KEYWORD_RE.match(part):
            result.setdefault('bab', part)
    return result


def _build_citation_name(doc: dict) -> str:
    """
    Build a clean source citation display name from document metadata,
    with validation and fallback parsing from the embedded [Struktur Dokumen: ...] text.
    """
    meta = doc.get('metadata', {})
    src = doc.get("document_name") or meta.get('source', 'Unknown')
    if src.lower().endswith('.pdf'):
        src = src[:-4]
    src = src.replace('_', ' ')

    fallback = _parse_struct_from_text(doc.get('text', ''))

    def _pick(field: str, raw_value: str) -> str:
        """Return raw_value if valid for field, else fallback, else empty string."""
        if field == 'bab':
            ok = bool(raw_value and len(raw_value) <= 60 and _BAB_KEYWORD_RE.match(raw_value))
            return raw_value if ok else fallback.get('bab', '')
        if field == 'pasal':
            ok = bool(raw_value and _PASAL_RE.match(raw_value))
            return raw_value if ok else fallback.get('pasal', '')
        if field == 'ayat':
            # Find the last (N) marker in the chunk text body — may be higher than the
            # chunk-start ayat stored in metadata (chunk can span multiple ayats).
            text_last = _find_last_ayat_in_text(doc.get('text', ''))
            if text_last:
                meta_num = int(re.search(r'\d+', raw_value).group()) if raw_value and re.search(r'\d+', raw_value) else 0
                text_num = int(re.search(r'\d+', text_last).group())
                if text_num > meta_num:
                    return text_last
            ok = bool(raw_value and len(raw_value) <= 15)
            return raw_value if ok else fallback.get('ayat', '')
        if field == 'page':
            if raw_value:
                nm = re.search(r'\d+', raw_value)
                ok = bool(nm and int(nm.group()) <= 999)
                return raw_value if ok else fallback.get('page', '')
            return fallback.get('page', '')
        return ''

    structs = []
    for field in ('bab', 'pasal', 'ayat', 'page'):
        val = _pick(field, meta.get(field, ''))
        if val:
            structs.append(val)

    if structs:
        src = f"{src} ({', '.join(structs)})"
    return src


def _build_sources_payload(
    reranked_docs: list,
    retriever: Any,
) -> list:
    """Build the sources payload (top-1 chunk) for both streaming and sync endpoints."""
    sources_payload = []
    for doc in reranked_docs[:1]:
        meta = doc.get('metadata', {})
        citation = _build_citation_name(doc)

        prev_snippet, next_snippet = "", ""
        chunk_index = doc.get("chunk_index")
        original_source = meta.get('source', '')
        if chunk_index is not None and original_source:
            prev_snippet, next_snippet = retriever.get_surrounding_context(original_source, chunk_index)

        rerank_score = doc.get("rerank_score")
        if rerank_score is not None:
            sim_score = 1 / (1 + math.exp(-rerank_score))
        else:
            sim_score = float(doc.get("rrf_score", 0.0))

        sources_payload.append({
            "document_id":      doc.get("document_id", ""),
            "document_name":    citation,
            "document_version": doc.get("document_version") or None,
            "chunk_index":      chunk_index,
            "snippet":          doc.get("text", ""),
            "previous_snippet": prev_snippet if prev_snippet else None,
            "next_snippet":     next_snippet if next_snippet else None,
            "similarity_score": sim_score,
        })
    return sources_payload


# ── Pydantic models ───────────────────────────────────────────────────────────

# Pydantic models
class ChatRequest(BaseModel):
    """Request model for chat endpoint."""
    query: str
    top_k: int = TOP_K_RERANKED
    temperature: float = 0.7
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "query": "What is the capital of Indonesia?",
                "top_k": 3,
                "temperature": 0.7
            }
        }
    )


class IndexRequest(BaseModel):
    """Request model for the Saga Pattern index endpoint."""
    document_id: str
    file_path: str
    document_name: str = ""
    document_version: Optional[str] = None
    year: Optional[int] = None
    category: Optional[str] = None


class ChatResponse(BaseModel):
    """Response model for chat endpoint."""
    query: str
    response: str
    sources: List[Any]
    contexts: List[str] = []


class UploadResponse(BaseModel):
    """Response model for upload endpoint."""
    status: str
    filename: str
    chunks_created: int
    total_documents: int


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize all components on server startup."""
    global indexer, retriever, reranker, llm_engine
    
    try:
        logger.info("🚀 Starting RAG Engine Initialization...")
        
        # Check which components are available
        full_mode = all([DATA_INGESTION_AVAILABLE, RETRIEVER_AVAILABLE, RERANKER_AVAILABLE, LLM_AVAILABLE])
        
        if full_mode:
            logger.info("✅ Full RAG Mode - All dependencies available")
            
            # Initialize Data Indexer
            logger.info("1. Initializing Data Indexer...")
            indexer = DataIndexer()
            logger.info("   ✓ Data Indexer ready")
            
            # Initialize Hybrid Retriever
            logger.info("2. Initializing Hybrid Retriever...")
            retriever = HybridRetriever(
                bm25_index_path=str(BM25_INDEX_PATH),
                bm25_metadata_path=str(BM25_METADATA_PATH)
            )
            logger.info("   ✓ Hybrid Retriever ready")
            
            # Initialize Re-Ranker
            logger.info("3. Initializing Re-Ranker...")
            reranker = ReRanker()
            logger.info("   ✓ Re-Ranker ready")
            
            # Initialize LLM Engine
            logger.info("4. Initializing LLM Engine (this may take a minute)...")
            llm_engine = LLMEngine()
            logger.info(
                f"   ✓ LLM Engine ready (provider={getattr(llm_engine, 'provider', 'local')}, backend={getattr(llm_engine, 'backend', 'unknown')})"
            )
            
            logger.info("✅ RAG Engine fully initialized and ready to serve!")
        else:
            logger.warning("⚠️  TEST MODE - Some dependencies missing")
            logger.info("   → Data Ingestion: " + ("✓" if DATA_INGESTION_AVAILABLE else "✗ (Install: chromadb, PyMuPDF, pandas)"))
            logger.info("   → Hybrid Retriever: " + ("✓" if RETRIEVER_AVAILABLE else "✗ (Install: chromadb, rank-bm25)"))
            logger.info("   → Re-Ranker: " + ("✓" if RERANKER_AVAILABLE else "✗ (Install: sentence-transformers)"))
            logger.info("   → LLM Engine: " + ("✓" if LLM_AVAILABLE else "✗ (Install: torch, transformers, bitsandbytes)"))
            logger.info("")
            logger.info("Running in TEST MODE for frontend integration testing")
            logger.info("Install all requirements: pip install -r requirements.txt")
            logger.info("✅ Server ready for testing!")
        
    except Exception as e:
        logger.error(f"❌ Initialization error: {str(e)}")
        logger.warning("Continuing in TEST MODE...")
        
    yield


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    full_mode = all([DATA_INGESTION_AVAILABLE, RETRIEVER_AVAILABLE, RERANKER_AVAILABLE, LLM_AVAILABLE])
    
    return {
        "status": "healthy",
        "mode": "full" if full_mode else "test",
        "components": {
            "indexer": "ready" if indexer else ("available" if DATA_INGESTION_AVAILABLE else "missing"),
            "retriever": "ready" if retriever else ("available" if RETRIEVER_AVAILABLE else "missing"),
            "reranker": "ready" if reranker else ("available" if RERANKER_AVAILABLE else "missing"),
            "llm": "ready" if llm_engine else ("available" if LLM_AVAILABLE else "missing"),
            "llm_provider": getattr(llm_engine, "provider", "unavailable") if llm_engine else "unavailable",
            "llm_backend": getattr(llm_engine, "backend", "unavailable") if llm_engine else "unavailable"
        },
        "message": "Full RAG functionality available" if full_mode else "Running in TEST MODE - install all dependencies for full features"
    }


# Info endpoint
@app.get("/info")
async def get_info():
    """Get information about the RAG system."""
    full_mode = all([DATA_INGESTION_AVAILABLE, RETRIEVER_AVAILABLE, RERANKER_AVAILABLE, LLM_AVAILABLE])
    llm_provider = getattr(llm_engine, "provider", "unavailable") if llm_engine else "unavailable"
    
    return {
        "name": "Academic RAG Engine",
        "version": "1.0.0",
        "mode": "full" if full_mode else "test",
        "documents": indexer.get_collection_size() if indexer else 0,
        "features": ["hybrid_search", "re_ranking", "streaming", f"{llm_provider}_llm"] if full_mode else ["basic_api"],
        "llm_provider": llm_provider,
        "llm_backend": getattr(llm_engine, "backend", "unavailable") if llm_engine else "unavailable",
        "missing_dependencies": {
            "data_ingestion": not DATA_INGESTION_AVAILABLE,
            "retriever": not RETRIEVER_AVAILABLE,
            "reranker": not RERANKER_AVAILABLE,
            "llm": not LLM_AVAILABLE
        }
    }


# Upload documents endpoint
@app.post("/api/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)) -> UploadResponse:
    """
    Upload and ingest a document (PDF, Excel, CSV).
    
    Args:
        file: Document file to upload
        
    Returns:
        Upload status and statistics
    """
    global indexer
    
    if not DATA_INGESTION_AVAILABLE or not indexer:
        raise HTTPException(
            status_code=503,
            detail="Document ingestion not available. Install dependencies: pip install chromadb PyMuPDF pandas openpyxl"
        )
    
    try:
        # Validate file type
        file_ext = Path(file.filename).suffix.lower().lstrip(".")
        if file_ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"File type .{file_ext} not allowed. Allowed: {ALLOWED_EXTENSIONS}"
            )
        
        # Validate file size
        content = await file.read()
        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail=f"File size exceeds limit of {MAX_FILE_SIZE / 1024 / 1024:.0f}MB"
            )
        
        # Save file temporarily
        upload_path = UPLOAD_DIR / file.filename
        with open(upload_path, "wb") as f:
            f.write(content)
        
        logger.info(f"Processing uploaded file: {file.filename}")
        
        # Ingest document
        result = ingest_document(
            file_path=str(upload_path),
            source_name=file.filename,
            indexer=indexer
        )
        
        if result["status"] == "error":
            raise HTTPException(
                status_code=400,
                detail=f"Error processing document: {result.get('error', 'Unknown error')}"
            )
        
        # Reload BM25 index so the retriever picks up the newly indexed documents
        if retriever is not None:
            retriever._load_bm25_index(
                str(BM25_INDEX_PATH),
                str(BM25_METADATA_PATH)
            )
            logger.info("BM25 index reloaded after document upload")
        
        return UploadResponse(
            status="success",
            filename=file.filename,
            chunks_created=result["chunks_created"],
            total_documents=result["total_documents"]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# index endpoint — non-blocking: starts a background task and returns 202 immediately
@app.post("/api/documents/index", status_code=202)
async def index_document(req: IndexRequest, background_tasks: BackgroundTasks):
    """
    Start indexing a document from a shared volume path into ChromaDB + BM25.
    Returns 202 immediately; poll GET /api/documents/status/{document_id} for result.
    """
    global indexer

    if not DATA_INGESTION_AVAILABLE or not indexer:
        raise HTTPException(
            status_code=503,
            detail="Indexer not available. Install dependencies: pip install -r requirements.txt"
        )

    file_path = Path(req.file_path)
    if not file_path.exists():
        raise HTTPException(
            status_code=400,
            detail=f"File not found at path: {req.file_path}"
        )

    file_ext = file_path.suffix.lower().lstrip(".")
    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: .{file_ext}. Allowed: {ALLOWED_EXTENSIONS}"
        )

    _index_jobs[req.document_id] = {"status": "processing", "error": None}

    def _do_index():
        global indexer, retriever
        try:
            source_name = req.document_name or file_path.name

            if file_ext == "pdf":
                text = DocumentParser.parse_pdf(str(file_path))
            elif file_ext in ("xlsx", "xls"):
                text = DocumentParser.parse_excel(str(file_path))
            elif file_ext == "csv":
                text = DocumentParser.parse_csv(str(file_path))
            else:
                raise ValueError(f"Unsupported file type: .{file_ext}")

            chunker = StructureAwareChunker()
            chunks = chunker.chunk_text(
                text=text,
                metadata={"source": source_name, "file_type": file_ext},
            )

            indexer.index_chunks(
                chunks=chunks,
                source_file=source_name,
                document_id=req.document_id,
                document_version=req.document_version or "",
                year=req.year or 0,
                category=req.category or "",
            )

            if retriever is not None:
                retriever._load_bm25_index(str(BM25_INDEX_PATH), str(BM25_METADATA_PATH))
                logger.info("BM25 index reloaded after background indexing")

            _index_jobs[req.document_id] = {"status": "done", "error": None}
            logger.info(f"Background indexing completed for document {req.document_id}")

        except Exception as e:
            logger.error(f"Background indexing failed for {req.document_id}: {str(e)}")
            _index_jobs[req.document_id] = {"status": "failed", "error": str(e)}

    background_tasks.add_task(_do_index)

    return {"status": "accepted", "document_id": req.document_id}


@app.get("/api/documents/status/{document_id}")
async def get_document_index_status(document_id: str):
    """
    Poll the status of a background indexing job started via POST /api/documents/index.
    Returns: {"document_id": str, "status": "processing"|"done"|"failed", "error": str|None}
    """
    job = _index_jobs.get(document_id)
    if job is None:
        raise HTTPException(
            status_code=404,
            detail=f"No indexing job found for document_id: {document_id}"
        )
    return {"document_id": document_id, **job}


# delete endpoint
@app.delete("/api/documents/{document_id}")
async def delete_document_embeddings(document_id: str):
    """
    Delete all embeddings for a document from ChromaDB + BM25.
    """
    global indexer

    if not DATA_INGESTION_AVAILABLE or not indexer:
        raise HTTPException(
            status_code=503,
            detail="Indexer not available. Install dependencies: pip install -r requirements.txt"
        )

    try:
        chunks_deleted = indexer.delete_document(document_id)

        # Reload BM25 in retriever so deleted document is no longer searchable
        if retriever is not None:
            retriever._load_bm25_index(str(BM25_INDEX_PATH), str(BM25_METADATA_PATH))
            logger.info(f"BM25 index reloaded after deleting document {document_id}")

        return {
            "status": "success",
            "document_id": document_id,
            "chunks_deleted": chunks_deleted,
        }

    except Exception as e:
        logger.error(f"Delete error for document {document_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# Chat endpoint with streaming
@app.post("/api/chat")
async def chat_stream(request: ChatRequest):
    """
    Chat endpoint with streaming response using Server-Sent Events (SSE).
    
    Args:
        request: ChatRequest with query and parameters
        
    Returns:
        StreamingResponse with SSE formatted tokens
    """
    global retriever, reranker, llm_engine
    
    # Check if full RAG is available
    if not all([RETRIEVER_AVAILABLE, RERANKER_AVAILABLE, LLM_AVAILABLE]):
        async def test_response():
            yield 'data: {"type": "error", "content": "Full RAG Engine not available. Install dependencies: pip install -r requirements.txt"}\n\n'
            yield 'data: {"type": "done"}\n\n'
        
        return StreamingResponse(
            test_response(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
        )
    
    if not all([retriever, reranker, llm_engine]):
        async def init_error():
            yield 'data: {"type": "error", "content": "RAG components not initialized. Check /health endpoint for details."}\n\n'
            yield 'data: {"type": "done"}\n\n'
        
        return StreamingResponse(
            init_error(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
        )
    
    async def generate_stream():
        """Generator function for SSE stream."""
        try:
            logger.info(f"Processing query: {request.query}")
            
            # Step 1: Hybrid Retrieval
            logger.info("Step 1: Performing hybrid retrieval...")
            retrieved_docs = retriever.retrieve(
                query=request.query,
                top_k_vector=TOP_K_VECTOR,
                top_k_lexical=TOP_K_LEXICAL
            )
            
            if not retrieved_docs:
                yield "data: " + json.dumps({
                    "type": "error",
                    "content": "No relevant documents found in knowledge base."
                }) + "\n\n"
                return
            
            # Step 2: Re-ranking
            logger.info("Step 2: Re-ranking retrieved documents...")
            reranked_docs = reranker.rerank(
                query=request.query,
                documents=retrieved_docs,
                top_k=request.top_k
            )
            
            # Prepare context from top documents
            def clean_filename(fname):
                if fname.lower().endswith('.pdf'): fname = fname[:-4]
                return fname.replace('_', ' ')

            context = "\n---\n".join([
                f"[{clean_filename(doc['metadata'].get('source', 'Unknown'))}]\n{doc['text']}"
                for doc in reranked_docs
            ])

            sources_payload = _build_sources_payload(reranked_docs, retriever)
                    
            yield "data: " + json.dumps({
                "type": "sources",
                "content": sources_payload
            }, ensure_ascii=False) + "\n\n"
            
            # Step 3: Generate response with streaming
            logger.info("Step 3: Generating response...")
            full_response = ""
            for token in llm_engine.generate_stream(
                query=request.query,
                context=context,
                temperature=request.temperature
            ):
                if token:
                    full_response += token
                    yield "data: " + json.dumps({
                        "type": "token",
                        "content": token
                    }) + "\n\n"
            
            # Save trace after completion
            try:
                save_trace(
                    query=request.query,
                    retrieved_docs=retrieved_docs,
                    reranked_docs=reranked_docs,
                    context=context,
                    response=full_response
                )
            except Exception as trace_err:
                logger.error(f"Error saving trace: {str(trace_err)}")

            # Send completion signal
            yield "data: " + json.dumps({
                "type": "done"
            }) + "\n\n"
            
            logger.info("Response generation completed")
            
        except Exception as e:
            logger.error(f"Error in chat stream: {str(e)}")
            yield "data: " + json.dumps({
                "type": "error",
                "content": f"Error generating response: {str(e)}"
            }) + "\n\n"
    
    return StreamingResponse(
        generate_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )


# Chat endpoint without streaming (for testing)
@app.post("/api/chat-sync", response_model=ChatResponse)
async def chat_sync(request: ChatRequest) -> ChatResponse:
    """
    Synchronous chat endpoint for testing (non-streaming).
    
    Args:
        request: ChatRequest with query and parameters
        
    Returns:
        ChatResponse with complete response
    """
    global retriever, reranker, llm_engine
    
    # Test mode fallback
    if not all([RETRIEVER_AVAILABLE, RERANKER_AVAILABLE, LLM_AVAILABLE]) or \
       not all([retriever, reranker, llm_engine]):
        return ChatResponse(
            query=request.query,
            response=f"""[TEST MODE Response]

Your query: {request.query}

⚠️  Full RAG Engine is not available. This is a test response.

To enable full functionality:
1. Install dependencies: pip install -r requirements.txt
2. Download a local LLM model to ai-engine/model/
3. Upload documents via /api/upload
4. Restart the server

Current status:
- Data Ingestion: {"✓" if DATA_INGESTION_AVAILABLE else "✗"}
- Retriever: {"✓" if RETRIEVER_AVAILABLE else "✗"}
- Re-Ranker: {"✓" if RERANKER_AVAILABLE else "✗"}
- LLM Engine: {"✓" if LLM_AVAILABLE else "✗"}

This test server is ready for frontend integration testing!
""",
            sources=["test-mode"],
            contexts=[]
        )
    
    try:
        logger.info(f"Processing sync query: {request.query}")
        
        # Retrieve and re-rank
        retrieved_docs = retriever.retrieve(
            query=request.query,
            top_k_vector=TOP_K_VECTOR,
            top_k_lexical=TOP_K_LEXICAL
        )
        
        if not retrieved_docs:
            return ChatResponse(
                query=request.query,
                response="No relevant documents found in knowledge base.",
                sources=[],
                contexts=[]
            )
        
        reranked_docs = reranker.rerank(
            query=request.query,
            documents=retrieved_docs,
            top_k=request.top_k
        )
        
        # Prepare context
        def clean_filename(fname):
            if fname.lower().endswith('.pdf'): fname = fname[:-4]
            return fname.replace('_', ' ')

        context = "\n---\n".join([
            f"[{clean_filename(doc['metadata'].get('source', 'Unknown'))}]\n{doc['text']}"
            for doc in reranked_docs
        ])
        
        # Generate response
        response = llm_engine.generate(
            query=request.query,
            context=context,
            temperature=request.temperature
        )
        
        # Save trace
        try:
            save_trace(
                query=request.query,
                retrieved_docs=retrieved_docs,
                reranked_docs=reranked_docs,
                context=context,
                response=response
            )
        except Exception as trace_err:
            logger.error(f"Error saving trace: {str(trace_err)}")

        sources_payload = _build_sources_payload(reranked_docs, retriever)
        contexts = [doc['text'] for doc in reranked_docs]

        return ChatResponse(
            query=request.query,
            response=response,
            sources=sources_payload,
            contexts=contexts
        )
        
    except Exception as e:
        logger.error(f"Error in sync chat: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    
    logger.info(f"Starting RAG Engine on {API_HOST}:{API_PORT}")
    uvicorn.run(
        app,
        host=API_HOST,
        port=API_PORT,
        log_level="info"
    )
