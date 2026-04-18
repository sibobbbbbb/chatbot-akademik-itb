"""
Simplified RAG Engine - Minimal dependencies for testing.
"""
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import sys

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Academic RAG Engine (Test Mode)",
    description="Simplified RAG system for testing",
    version="1.0.0-test"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Models
class ChatRequest(BaseModel):
    query: str
    top_k: int = 3
    temperature: float = 0.7

class ChatResponse(BaseModel):
    query: str
    response: str
    sources: list

# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize on startup."""
    logger.info("🚀 RAG Engine (Test Mode) Starting...")
    logger.warning("⚠️  Running in TEST MODE - some features disabled")
    logger.info("   → ChromaDB: Not required")
    logger.info("   → LLM Model: Not required")
    logger.info("   → Ready for frontend integration testing")
    logger.info("✅ Server initialized!")

# Health check
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "mode": "test",
        "components": {
            "api": "ready",
            "indexer": "disabled",
            "retriever": "disabled",
            "reranker": "disabled",
            "llm": "disabled"
        }
    }

# Info endpoint
@app.get("/info")
async def get_info():
    """Get system information."""
    return {
        "name": "Academic RAG Engine",
        "version": "1.0.0-test",
        "mode": "test",
        "documents": 0,
        "message": "This is a test instance. Install full dependencies for production use."
    }

# Test chat endpoint
@app.post("/api/chat-sync", response_model=ChatResponse)
async def chat_sync(request: ChatRequest) -> ChatResponse:
    """Test chat endpoint (synchronous)."""
    logger.info(f"Test query: {request.query}")
    
    # Generate test response
    test_response = f"""
[Test Response Mode]

Query: {request.query}

To use the full RAG Engine, you need to:
1. Install all dependencies from requirements.txt
2. Download a local LLM model to ai-engine/model/
3. Upload documents via /api/upload endpoint
4. Then chat queries will use hybrid search + re-ranking

This test instance is ready for frontend integration testing.
"""
    
    return ChatResponse(
        query=request.query,
        response=test_response,
        sources=["test-mode"]
    )

@app.post("/api/chat")
async def chat_stream(request: ChatRequest):
    """Test streaming endpoint."""
    logger.info(f"Test stream query: {request.query}")
    
    async def generate():
        # Send test response as SSE
        yield 'data: {"type": "sources", "content": ["test-mode"]}\n\n'
        yield 'data: {"type": "token", "content": "[Test"}\n\n'
        yield 'data: {"type": "token", "content": " Mode]"}\n\n'
        yield 'data: {"type": "token", "content": " - Install dependencies for full RAG Engine"}\n\n'
        yield 'data: {"type": "done"}\n\n'
    
    from fastapi.responses import StreamingResponse
    return StreamingResponse(generate(), media_type="text/event-stream")

@app.get("/docs")
async def custom_docs():
    """Documentation."""
    return {
        "message": "Use /docs (Swagger UI) or /redoc (ReDoc) for API documentation",
        "endpoints": {
            "GET /health": "System health check",
            "GET /info": "System information",
            "POST /api/chat-sync": "Synchronous chat (test mode)",
            "POST /api/chat": "Streaming chat with SSE (test mode)"
        },
        "to_enable_full_features": [
            "1. pip install -r requirements.txt",
            "2. Download LLM to ai-engine/model/",
            "3. Restart server",
            "4. Upload documents to /api/upload"
        ]
    }

if __name__ == "__main__":
    import uvicorn
    logger.info("Starting server on http://localhost:8001")
    logger.info("Swagger UI: http://localhost:8001/docs")
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8001,
        log_level="info"
    )
