"""
Configuration and constants for the RAG Engine.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

# Directories
BASE_DIR = Path(__file__).parent
MODEL_DIR = BASE_DIR / "model"
DB_DIR = BASE_DIR / "chroma_db"
INDEX_DIR = BASE_DIR / "indices"

# Load environment variables from local .env files when present.
load_dotenv(BASE_DIR / ".env")
load_dotenv(BASE_DIR.parent / ".env", override=False)

# Create necessary directories
DB_DIR.mkdir(exist_ok=True)
INDEX_DIR.mkdir(exist_ok=True)

# Model Configuration
MODEL_NAME = "local-model"  # Local model identifier
MODEL_PATH = str(MODEL_DIR)
DEVICE = "auto"  # Options: "auto", "cuda", "cpu"
LOAD_IN_4BIT = True
LOAD_IN_8BIT = False

# LLM Provider Configuration
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "local").strip().lower()

# OpenRouter Config
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "qwen/qwen-2.5-7b-instruct").strip()
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1").strip()
OPENROUTER_SITE_URL = os.getenv("OPENROUTER_SITE_URL", "http://localhost:5173").strip()
OPENROUTER_APP_NAME = os.getenv("OPENROUTER_APP_NAME", "chatbot-akademik-itb").strip()
OPENROUTER_TIMEOUT = float(os.getenv("OPENROUTER_TIMEOUT", "60"))

# Google AI Studio / Gemini Config
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash").strip()

# Embedding Model Configuration
EMBEDDING_MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"
EMBEDDING_DEVICE = "auto"

# Re-ranker Model Configuration
RERANKER_MODEL_NAME = "cross-encoder/ms-marco-MiniLM-L-6-v2"
RERANKER_DEVICE = "auto"

# Retrieval Configuration
CHUNK_SIZE = 500  # tokens per chunk
CHUNK_OVERLAP = 100  # overlap tokens
TOP_K_VECTOR = 100  # Top-K from vector search
TOP_K_LEXICAL = 100  # Top-K from BM25 search
TOP_K_RERANKED = 30  # Final Top-K documents to use as context

# ChromaDB Configuration
CHROMA_PERSIST_DIR = str(DB_DIR)
CHROMA_COLLECTION_NAME = "academic_documents"

# BM25 Index
BM25_INDEX_PATH = INDEX_DIR / "bm25_index.pkl"
BM25_METADATA_PATH = INDEX_DIR / "bm25_metadata.pkl"

# API Configuration
API_PORT = 8001
API_HOST = "0.0.0.0"

# CORS Configuration
CORS_ORIGINS = ["*"]
CORS_CREDENTIALS = True
CORS_METHODS = ["*"]
CORS_HEADERS = ["*"]

# Logging Configuration
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

# LLM Generation Parameters
MAX_NEW_TOKENS = 2048
TEMPERATURE = 0.7
TOP_P = 0.95
TOP_K = 50
REPETITION_PENALTY = 1.2

# System Prompt Template
SYSTEM_PROMPT = """You are an academic assistant specialized in providing accurate and helpful information based on provided context. 

Instructions:
1. Answer the user's query strictly using the provided context.
2. ALWAYS answer in the SAME LANGUAGE as the user's query. Since this is an ITB academic assistant, queries will mostly be in Indonesian, so you MUST respond in Indonesian unless asked otherwise.
3. If the answer is not found in the context, respond with: "Maaf, informasi tersebut tidak ditemukan di dalam dokumen yang tersedia."
4. Do NOT hallucinate or generate information beyond the context.
5. Provide clear, structured, and academic-style responses.
6. If relevant, cite the source document in your response."""

# File Upload Configuration
ALLOWED_EXTENSIONS = {"pdf", "xlsx", "xls", "csv"}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
