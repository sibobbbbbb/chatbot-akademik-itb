"""
Configuration and constants for the RAG Engine.
"""
import os
from pathlib import Path

# Directories
BASE_DIR = Path(__file__).parent
MODEL_DIR = BASE_DIR / "model"
DB_DIR = BASE_DIR / "chroma_db"
INDEX_DIR = BASE_DIR / "indices"

# Create necessary directories
DB_DIR.mkdir(exist_ok=True)
INDEX_DIR.mkdir(exist_ok=True)

# Model Configuration
MODEL_NAME = "local-model"  # Local model identifier
MODEL_PATH = str(MODEL_DIR)
DEVICE = "auto"  # Options: "auto", "cuda", "cpu"
LOAD_IN_4BIT = True
LOAD_IN_8BIT = False

# Embedding Model Configuration
EMBEDDING_MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"
EMBEDDING_DEVICE = "auto"

# Re-ranker Model Configuration
RERANKER_MODEL_NAME = "cross-encoder/ms-marco-MiniLM-L-6-v2"
RERANKER_DEVICE = "auto"

# Retrieval Configuration
CHUNK_SIZE = 500  # tokens per chunk
CHUNK_OVERLAP = 100  # overlap tokens
TOP_K_VECTOR = 10  # Top-K from vector search
TOP_K_LEXICAL = 10  # Top-K from BM25 search
TOP_K_RERANKED = 3  # Final Top-K documents to use as context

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
MAX_NEW_TOKENS = 512
TEMPERATURE = 0.7
TOP_P = 0.95
TOP_K = 50
REPETITION_PENALTY = 1.2

# System Prompt Template
SYSTEM_PROMPT = """You are an academic assistant specialized in providing accurate and helpful information based on provided context. 

Instructions:
1. Answer the user's query strictly using the provided context.
2. If the answer is not found in the context, respond with: "Information not found in the provided documents."
3. Do NOT hallucinate or generate information beyond the context.
4. Provide clear, structured, and academic-style responses.
5. If relevant, cite the source document in your response."""

# File Upload Configuration
ALLOWED_EXTENSIONS = {"pdf", "xlsx", "xls", "csv"}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
