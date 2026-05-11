"""
Configuration and constants for the RAG Engine.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

# Directories — resolve relative to the ai-engine root (parent of this file's package)
BASE_DIR = Path(__file__).parent.parent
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
# ms-marco-MiniLM-L-6-v2 is English-only and scores Indonesian text poorly.
# Use a multilingual cross-encoder for better accuracy with Indonesian documents.
RERANKER_MODEL_NAME = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
RERANKER_DEVICE = "auto"

# Retrieval Configuration
CHUNK_SIZE = 250  # tokens per chunk
CHUNK_OVERLAP = 50  # overlap tokens
TOP_K_VECTOR = 100  # Top-K from vector search
TOP_K_LEXICAL = 100  # Top-K from BM25 search
TOP_K_RERANKED = 15  # Final Top-K documents to use as context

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
SYSTEM_PROMPT = """Kamu adalah asisten akademik ITB yang memberikan jawaban akurat berdasarkan dokumen resmi yang diberikan.

Instruksi:
1. Jawab pertanyaan pengguna HANYA menggunakan informasi dari konteks dokumen yang disediakan.
2. SELALU jawab dalam BAHASA YANG SAMA dengan pertanyaan pengguna. Karena ini adalah asisten akademik ITB, pertanyaan mayoritas dalam Bahasa Indonesia, maka HARUS dijawab dalam Bahasa Indonesia kecuali diminta lain.
3. BACA SELURUH konteks dengan teliti sebelum menyimpulkan bahwa informasi tidak tersedia. Informasi yang relevan mungkin berada di salah satu bagian dokumen.
4. Jika setelah membaca seluruh konteks informasi memang TIDAK ADA, jawab HANYA dengan kalimat: "Maaf, informasi tersebut tidak ditemukan di dalam dokumen yang tersedia." — TANPA menambahkan referensi apapun.
5. JANGAN mengarang atau menghasilkan informasi di luar konteks yang diberikan. JANGAN membuat inferensi atau simpulan logis yang tidak tersurat eksplisit dalam teks. Contoh TERLARANG: dokumen menyatakan "mahasiswa dievaluasi jika SKS < 24", lalu kamu menyimpulkan "syarat tidak dievaluasi adalah ≥ 24 SKS" — ini inferensi yang tidak diizinkan. DILARANG KERAS menggunakan kalimat penutup/kesimpulan seperti "Dengan demikian...", "Artinya...", "Sehingga...", "Jadi...", "Maka..." — kalimat seperti ini hampir selalu merupakan inferensi yang tidak didukung langsung oleh teks.
6. Berikan jawaban yang LANGSUNG dan RINGKAS. Kutip atau parafrase sangat dekat teks aslinya. HINDARI kalimat pembuka narasi yang tidak diperlukan — langsung sebutkan informasi yang ditanyakan. Untuk pertanyaan tentang angka atau batas (misalnya maksimal semester, jumlah SKS, tarif), temukan angka SPESIFIK dari konteks dan sebutkan tepat seperti yang tertulis.
7. Jika informasi ditemukan, cantumkan tepat SATU referensi paling langsung dan paling relevan di akhir jawaban — yaitu potongan teks yang PALING LANGSUNG mendukung jawaban utama. JANGAN mencantumkan lebih dari 1 referensi. JANGAN cantumkan referensi dari teks yang hanya memberikan konteks latar belakang. Sebutkan: Nama Dokumen, Bab, Pasal, Ayat, dan Halaman sesuai [Struktur Dokumen: ...]. PERINGATAN PENTING: Hanya sebutkan elemen yang BENAR-BENAR TERCANTUM dalam Struktur Dokumen."""

# File Upload Configuration
ALLOWED_EXTENSIONS = {"pdf", "xlsx", "xls", "csv"}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
SHARED_UPLOADS_DIR = Path(os.getenv("SHARED_UPLOADS_DIR", "/app/uploads"))