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
import difflib
import re
import time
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


def _load_document_titles() -> dict:
    """
    Load filename → official title mapping from document_titles.json.
    Returns a dict keyed by lowercase filename stem (no extension) for fast lookup.
    """
    titles_path = Path(__file__).parent / "document_titles.json"
    if not titles_path.exists():
        return {}
    try:
        import json as _json
        raw = _json.loads(titles_path.read_text(encoding="utf-8"))
        result = {}
        for fname, title in raw.items():
            if fname.startswith("_"):
                continue
            stem = fname.lower()
            if stem.endswith(".pdf"):
                stem = stem[:-4]
            result[stem] = title
        return result
    except Exception as e:
        logger.warning(f"Could not load document_titles.json: {e}")
        return {}


_DOCUMENT_TITLES: dict = _load_document_titles()


def _get_indexed_doc_titles() -> list:
    """Return list of human-readable titles for all currently indexed documents.

    Reads unique source filenames from the BM25 metadata (which reflects what
    has actually been ingested), then maps them to friendly titles via
    document_titles.json. Falls back to the raw filename if no mapping exists.
    """
    if retriever is None or not getattr(retriever, "bm25_metadata", None):
        return []
    seen = set()
    titles = []
    for meta in retriever.bm25_metadata:
        source = meta.get("source", "")
        if not source or source in seen:
            continue
        seen.add(source)
        stem = source.lower()
        if stem.endswith(".pdf"):
            stem = stem[:-4]
        title = _DOCUMENT_TITLES.get(stem, source)
        titles.append(title)
    return titles



_IDENTITY_PHRASES = [
    "chatbot apa", "bot apa", "aplikasi apa", "ini apa", "apa ini",
    "kamu itu apa", "kamu siapa", "siapa kamu", "siapa anda", "anda siapa",
    "kamu itu", "kamu adalah", "kamu bisa apa", "bisa tanya apa",
    "bisa bantu apa", "bisa membantu apa", "apa yang bisa",
    "untuk apa", "apa fungsi", "apa kegunaan", "apa tujuan",
    "perkenalkan diri", "perkenalkan kamu", "perkenalkan anda",
    "what are you", "what is this", "who are you",
]
_DOCUMENT_LIST_PHRASES = [
    "dokumen apa", "dokumen apa saja", "ada dokumen", "dokumen tersedia",
    "dokumen yang ada", "list dokumen", "daftar dokumen",
    "apa saja dokumen", "dokumen mana", "file apa",
]


# Split by language so the reply can come back in the language it was asked in.
_GREETING_PHRASES = {
    "id": {
        "halo", "hai", "hay", "helo", "hola",
        "pagi", "siang", "sore", "malam", "met pagi", "met siang", "met sore",
        "met malam", "selamat pagi", "selamat siang", "selamat sore",
        "selamat malam", "selamat datang",
        "assalamualaikum", "asalamualaikum", "assalamualaikum warahmatullahi",
        "assalamualaikum warahmatullahi wabarakatuh", "salam", "salam kenal",
        "permisi", "misi", "punten",
        "apa kabar", "gimana kabarnya",
    },
    "en": {
        "hi", "hey", "hello", "greetings", "yo", "howdy",
        "good morning", "good afternoon", "good evening", "good day",
        "how are you", "how is it going", "whats up",
    },
}
_THANKS_PHRASES = {
    "id": {
        "terima kasih", "terimakasih", "makasih", "makasi", "trims",
        "trimakasih", "nuhun", "matur nuwun", "syukron",
        "ok terima kasih", "oke makasih", "sip makasih",
    },
    "en": {
        "thanks", "thank you", "thx", "tq", "thanks a lot", "many thanks",
        "thank you very much", "appreciate it",
    },
}
# Trailing address terms that don't change a greeting's meaning: "halo bot".
# "there" earns its place here rather than in the phrase list: it covers "hi
# there", "hey there" and "hello there" at once, and it is only ever stripped
# from a message that is nothing but a pleasantry, so "is there a deadline?"
# is untouched. Without it "hi there" missed the list and reached the meta
# classifier, which read it as a question about the bot and answered every
# greeting with the full capability blurb.
_SMALLTALK_FILLER = {
    "bot", "kak", "min", "admin", "gan", "ya", "yaa", "dong", "nih", "deh",
    "wr", "wb", "wrwb", "semua", "banget", "bang", "pak", "bu", "mas", "mbak",
    "there", "all", "everyone",
}
# Safe to strip from the front of a real question. Time-of-day words are
# excluded on purpose: "pagi ini ada kuliah?" is a question, not a greeting.
_PREFIX_GREETINGS = {
    "halo", "hai", "hay", "hi", "hey", "helo", "hello", "hola",
    "assalamualaikum", "asalamualaikum", "permisi", "misi", "punten", "salam",
    "selamat pagi", "selamat siang", "selamat sore", "selamat malam",
    "met pagi", "met siang", "met sore", "met malam",
    "good morning", "good afternoon", "good evening",
}


def _normalise_smalltalk(text: str) -> list[str]:
    """Lowercase, drop punctuation, and squash drawn-out spellings.

    Collapsing runs of three or more identical letters is what lets "halooo"
    and "hiii" match the same entry as "halo" and "hi" without listing every
    spelling anyone might type.
    """
    lowered = re.sub(r"[^\w\s']", " ", text.lower())
    squashed = re.sub(r"(.)\1{2,}", r"\1", lowered)
    return [w for w in squashed.split() if w]


# Function words that rarely cross between the two languages, used to pick a
# reply language for canned responses that never reach the LLM.
_EN_MARKERS = {
    "the", "what", "how", "is", "are", "do", "does", "can", "could", "you",
    "your", "my", "of", "for", "and", "to", "with", "when", "where", "which",
    "why", "who", "please", "there", "about", "many", "much", "should", "i",
    "this", "that", "it", "am", "was", "were", "will", "would", "have", "has",
    "wht", "wat", "whats", "hw", "pls", "u", "ur", "thx",
}
_ID_MARKERS = {
    "apa", "bagaimana", "berapa", "kapan", "siapa", "yang", "dan", "untuk",
    "dengan", "saya", "kamu", "anda", "itu", "ini", "bisa", "adalah", "di",
    "ke", "dari", "tidak", "boleh", "harus", "mau", "tolong", "gimana",
}


def _detect_language(text: str) -> str:
    """Return 'en' or 'id' for a message, defaulting to Indonesian.

    Canned replies (greetings, refusals, the identity blurb) never pass
    through the LLM, so they cannot inherit its "answer in the same language"
    instruction — the language has to be chosen here instead.
    """
    words = set(_normalise_smalltalk(text))
    if not words:
        return "id"
    english = len(words & _EN_MARKERS)
    indonesian = len(words & _ID_MARKERS)
    if english > indonesian:
        return "en"
    if indonesian > english:
        return "id"
    # No function words either way: fall back to the phrase lists.
    phrase = " ".join(_normalise_smalltalk(text))
    if phrase in _GREETING_PHRASES["en"] or phrase in _THANKS_PHRASES["en"]:
        return "en"
    return "id"


def _match_smalltalk(text: str) -> tuple[str, str] | None:
    """Return (kind, lang) when the whole of `text` is a pleasantry."""
    words = _normalise_smalltalk(text)
    while words and words[-1] in _SMALLTALK_FILLER:
        words.pop()
    if not words:
        return None
    phrase = " ".join(words)
    for lang in ("id", "en"):
        if phrase in _THANKS_PHRASES[lang]:
            return "thanks", lang
        if phrase in _GREETING_PHRASES[lang]:
            return "greeting", lang
    return None


def _split_greeting(query: str) -> tuple[str | None, str, str]:
    """Separate an opening pleasantry from the real question.

    Returns (kind, lang, remainder). An empty remainder means the message was
    nothing but a pleasantry. Otherwise the remainder is the question with the
    greeting removed, so "halo, berapa SKS minimal?" retrieves on "berapa SKS
    minimal?" instead of dragging "halo" into the search.
    """
    text = query.strip()
    if not text:
        return None, "id", ""

    # 1. The entire message is a pleasantry.
    whole = _match_smalltalk(text)
    if whole:
        return whole[0], whole[1], ""

    # 2. A leading clause is: "halo, berapa SKS minimal?"
    parts = re.split(r"[,.!?;\n]+", text, maxsplit=1)
    if len(parts) == 2 and parts[1].strip():
        lead = _match_smalltalk(parts[0])
        if lead:
            return lead[0], lead[1], parts[1].strip()

    # 3. A leading greeting with no punctuation: "halo berapa SKS minimal".
    #    Requires something substantial left over, so "halo semua" stays a greeting.
    words = text.split()
    for size in (3, 2, 1):
        if len(words) > size + 1:
            head_phrase = " ".join(_normalise_smalltalk(" ".join(words[:size])))
            if head_phrase in _PREFIX_GREETINGS:
                return "greeting", _detect_language(head_phrase), " ".join(words[size:]).strip()

    return None, _detect_language(text), text


_SMALLTALK_RESPONSES = {
    "greeting": {
        "id": "Halo! Ada yang bisa saya bantu seputar akademik ITB?",
        "en": "Hello! What would you like to know about ITB academic matters?",
    },
    "thanks": {
        "id": (
            "Sama-sama! Kalau ada pertanyaan lain seputar akademik ITB, "
            "silakan tanyakan."
        ),
        "en": (
            "You're welcome! If you have any other questions about ITB "
            "academic matters, just ask."
        ),
    },
}


def _build_smalltalk_response(kind: str, lang: str = "id") -> str:
    replies = _SMALLTALK_RESPONSES.get(kind, _SMALLTALK_RESPONSES["greeting"])
    return replies.get(lang, replies["id"])


def _detect_meta_query(query: str) -> str | None:
    """Return 'identity' or 'doclist' if query is purely a chatbot meta question, else None.

    For mixed queries (e.g. "kapan wisuda? ini chatbot apa?"), returns None so the
    full RAG pipeline handles the substantive question instead of short-circuiting.
    """
    q = query.lower().strip()

    meta_type = None
    for phrase in _DOCUMENT_LIST_PHRASES:
        if phrase in q:
            meta_type = "doclist"
            break
    if not meta_type:
        for phrase in _IDENTITY_PHRASES:
            if phrase in q:
                meta_type = "identity"
                break

    if not meta_type:
        return None

    # Split into individual sentences/clauses and check whether any non-meta
    # substantive content exists. If so, skip the fast-path.
    all_meta_phrases = list(_DOCUMENT_LIST_PHRASES) + list(_IDENTITY_PHRASES)
    parts = re.split(r'[?!.\n،,]', q)
    for part in parts:
        part = part.strip()
        if len(part) < 4:
            continue
        if not any(phrase in part for phrase in all_meta_phrases):
            # Found a clause that is NOT a meta phrase → mixed query, use RAG
            return None

    return meta_type


def _extract_retrieval_query(query: str) -> str:
    """For mixed queries, strip meta-only clauses so retrieval stays focused.

    Example: "kapan wisuda? ini chatbot apa?" → "kapan wisuda"
    If nothing is stripped (query is purely substantive), returns original query.
    """
    all_meta_phrases = list(_DOCUMENT_LIST_PHRASES) + list(_IDENTITY_PHRASES)
    parts = re.split(r'[?!.\n،,]', query)
    substantive = []
    for part in parts:
        stripped = part.strip()
        if len(stripped) < 4:
            continue
        if not any(phrase in stripped.lower() for phrase in all_meta_phrases):
            substantive.append(stripped)
    return " ".join(substantive) if substantive else query


def _build_meta_response(meta_type: str, lang: str = "id") -> str:
    """Return response for meta queries. Document list is always dynamic.

    Document titles stay as they are: they name real records, so translating
    them would misrepresent what is on file.
    """
    titles = _get_indexed_doc_titles()
    numbered = "\n".join(f"{i+1}. {t}" for i, t in enumerate(titles))
    en = lang == "en"

    if meta_type == "doclist":
        if titles:
            header = (
                "These are the official documents available in this system:"
                if en else
                "Dokumen resmi yang tersedia di sistem ini:"
            )
            return f"{header}\n\n{numbered}"
        return (
            "No documents have been indexed yet. Please contact an admin to upload them."
            if en else
            "Belum ada dokumen yang ter-index. Silakan hubungi admin untuk mengunggah dokumen."
        )

    intro = (
        "I am the ITB Academic Assistant — an AI chatbot that answers questions "
        "about Institut Teknologi Bandung's academic regulations and information, "
        "based on official documents.\n\n"
        if en else
        "Saya adalah Asisten Akademik ITB — chatbot berbasis AI yang menjawab "
        "pertanyaan seputar peraturan dan informasi akademik Institut Teknologi Bandung "
        "berdasarkan dokumen resmi.\n\n"
    )
    if titles:
        label = "Documents I can cite:" if en else "Dokumen yang dapat saya jadikan referensi:"
        doc_section = f"{label}\n{numbered}"
    else:
        doc_section = (
            "No documents have been indexed in this system yet."
            if en else
            "Belum ada dokumen yang ter-index di sistem ini."
        )

    closing = "\n\nGo ahead and ask your question!" if en else "\n\nSilakan ajukan pertanyaan Anda!"
    return intro + doc_section + closing


# Keywords that strongly indicate an academic (non-meta) query.
# If any of these appear, skip the LLM classifier entirely.
_ACADEMIC_KEYWORDS = {
    "sks", "ipk", "ukt", "ipi", "semester", "pasal", "mahasiswa", "program",
    "nilai", "cuti", "yudisium", "peraturan", "kalender", "biaya", "toefl",
    "cumlaude", "cum laude", "sarjana", "magister", "doktor", "fakultas",
    "wisuda", "sidang", "skripsi", "tesis", "disertasi", "kurikulum",
    "beasiswa", "bab", "ayat", "rektor", "itb", "akademik", "kuliah",
    "mata kuliah", "ujian", "uas", "uts", "krs", "frs", "sp", "ta",
}


def _should_run_meta_classifier(query: str) -> bool:
    """Return True if the LLM classifier should be invoked for this query.

    Only runs for short queries that contain no obvious academic keywords,
    to avoid adding latency to normal academic questions.
    """
    q = query.lower()
    if len(q) > 120:
        return False
    return not any(kw in q for kw in _ACADEMIC_KEYWORDS)


def _llm_classify_meta(query: str, engine) -> tuple[str | None, str | None]:
    """Ask the LLM whether this is a chatbot identity/capability question.

    Returns (meta_type, lang). The language comes back from the same call
    because the model reads intent and language together and, unlike a keyword
    heuristic, is not thrown by a typo such as "wht this?".
    """
    prompt = (
        "Apakah pertanyaan berikut HANYA bertanya tentang identitas atau kemampuan "
        "chatbot/aplikasi ini sendiri?\n"
        "Contoh yang harus dijawab 'ya': 'lo siapa?', 'apaan ini?', 'ini buat apa?', "
        "'gimana cara pakainya?', 'kamu itu apa?'\n"
        "Contoh yang harus dijawab 'tidak': pertanyaan apa pun tentang akademik, "
        "pendidikan, peraturan, kurikulum, tesis, disertasi, SKS, wisuda, atau topik "
        "lain — meskipun tidak spesifik tentang ITB.\n"
        "Jawab HANYA dengan format '<ya|tidak>|<id|en>', di mana bagian kedua "
        "adalah bahasa pertanyaan tersebut (id = Indonesia, en = Inggris). "
        "Contoh: 'ya|en' atau 'tidak|id'.\n\n"
        f"Pertanyaan: {query}"
    )
    try:
        if engine.backend == "openrouter":
            resp = engine.openrouter_client.post(
                "/chat/completions",
                json={
                    "model": engine.openrouter_model,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 10,
                    "temperature": 0,
                },
            )
            resp.raise_for_status()
            answer = resp.json()["choices"][0]["message"]["content"].strip().lower()
        elif engine.backend == "gemini":
            import google.generativeai as genai
            response = engine.gemini_model.generate_content(
                prompt,
                generation_config=genai.GenerationConfig(max_output_tokens=10, temperature=0),
            )
            answer = response.text.strip().lower()
        else:
            return None, None

        verdict, _, reported = answer.partition("|")
        lang = reported.strip()[:2]
        lang = lang if lang in ("id", "en") else None
        if verdict.strip().startswith("ya"):
            logger.info(f"[meta-classifier] '{query}' → identity (LLM, lang={lang})")
            return "identity", lang
        return None, lang
    except Exception as e:
        logger.warning(f"Meta classifier LLM call failed ({e}). Treating as non-meta.")
    return None, None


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
    raw_src = doc.get("document_name") or meta.get('source', 'Unknown')

    # Priority: (1) document_title in metadata, (2) mapping file, (3) cleaned filename
    src = meta.get('document_title') or None
    if not src:
        stem = raw_src.lower()
        if stem.endswith('.pdf'):
            stem = stem[:-4]
        src = _DOCUMENT_TITLES.get(stem) or _DOCUMENT_TITLES.get(stem.replace('_', ' '))
    if not src:
        src = raw_src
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


def _get_kalender_year_key(src_lower: str) -> str:
    """Extract 'YYYY_YYYY' from a Kalender source filename, or empty string."""
    m = re.search(r'(20\d{2})[_\-](20\d{2})', src_lower)
    return m.group(0).replace('-', '_') if m else ""


def _apply_recency_boost(docs: list, query: str = "", all_docs: list = None) -> list:
    """
    For versioned yearly documents (e.g. Kalender Pendidikan), apply one of
    two strategies based on whether the query names an academic year:

    • Query names a specific year range (e.g. "2024/2025"):
        If the reranker missed target-year Kalender chunks, inject the best
        ones from the full retrieved set (all_docs) to replace non-Kalender
        tail entries. This corrects cross-encoder bias toward the current year.

    • Query has no explicit year:
        Reorder docs so current-year Kalender chunks come first (primary answer),
        and old-year Kalender chunks move to the end as supplemental comparison
        context. Inject at least 1 chunk per missing older year from all_docs.

    Non-versioned documents (P3M, Buku Peraturan, etc.) are always unaffected.
    """
    from datetime import date

    def _is_kalender(doc):
        return "kalender" in doc.get("metadata", {}).get("source", "").lower()

    def _src(doc):
        return doc.get("metadata", {}).get("source", "").lower()

    def _score(doc):
        return doc.get("rerank_score", doc.get("rrf_score", 0))

    # Case 1: query mentions an explicit year in any common format.
    # Returns a list of (yr1_str, yr2_str) academic year pairs.
    def _extract_explicit_year_ranges(q: str) -> list[tuple[str, str]]:
        ranges: set[tuple[int, int]] = set()
        ql = q.lower()

        # Month name → month number (for semester determination)
        month_map = {
            'januari': 1, 'februari': 2, 'maret': 3, 'april': 4, 'mei': 5,
            'juni': 6, 'juli': 7, 'agustus': 8, 'september': 9,
            'oktober': 10, 'november': 11, 'desember': 12,
            'january': 1, 'february': 2, 'march': 3, 'may': 5, 'june': 6,
            'july': 7, 'august': 8, 'october': 10, 'december': 12,
        }

        # Priority 1: exact "YYYY/YYYY" or "YYYY-YYYY" range
        for m in re.finditer(r'\b(20\d{2})[/\-](20\d{2})\b', q):
            yr1, yr2 = int(m.group(1)), int(m.group(2))
            if yr2 == yr1 + 1:
                ranges.add((yr1, yr2))

        # Priority 2: abbreviated "YY/YY" or "YY-YY" range (e.g. "25/26")
        for m in re.finditer(r'\b(2\d)[/\-](2\d)\b', q):
            a, b = int(m.group(1)), int(m.group(2))
            if b == a + 1:
                ranges.add((2000 + a, 2000 + b))

        # If we found explicit ranges, use ONLY those — don't expand further
        if ranges:
            return [(str(yr1), str(yr2)) for yr1, yr2 in sorted(ranges)]

        # Priority 3: month name + year (full or 2-digit) e.g. "Juli 2026", "Juli 26"
        months_pat = '|'.join(month_map.keys())
        for m in re.finditer(rf'\b({months_pat})\s+(\d{{2,4}})\b', ql):
            mn = month_map[m.group(1)]
            yr_raw = int(m.group(2))
            yr = yr_raw if yr_raw > 100 else (2000 + yr_raw if 20 <= yr_raw <= 39 else None)
            if not yr:
                continue
            # Aug–Dec → semester 1 → academic year yr/(yr+1)
            # Jan–Jul → semester 2 → academic year (yr-1)/yr
            if mn >= 8:
                ranges.add((yr, yr + 1))
            else:
                ranges.add((yr - 1, yr))

        if ranges:
            return [(str(yr1), str(yr2)) for yr1, yr2 in sorted(ranges)]

        # Priority 4: standalone full 4-digit year (ambiguous — include both neighboring)
        for m in re.finditer(r'\b(20\d{2})\b', q):
            yr = int(m.group(1))
            ranges.add((yr - 1, yr))
            ranges.add((yr, yr + 1))

        return [(str(yr1), str(yr2)) for yr1, yr2 in sorted(ranges)]

    year_range = _extract_explicit_year_ranges(query)
    if year_range:
        query_patterns = set()
        for yr1, yr2 in year_range:
            query_patterns.add(f"{yr1}_{yr2}")
            query_patterns.add(f"{yr1}-{yr2}")

        def _matches(doc):
            return _is_kalender(doc) and any(p in _src(doc) for p in query_patterns)

        logger.info(f"[recency_boost] year_range={year_range}, query_patterns={query_patterns}")
        logger.info(f"[recency_boost] docs sources: {[_src(d) for d in docs if _is_kalender(d)][:5]}")
        if all_docs:
            kalender_in_all = [_src(d) for d in all_docs if _is_kalender(d)]
            logger.info(f"[recency_boost] kalender in all_docs: {list(set(kalender_in_all))[:10]}")
            matching = [d for d in all_docs if _matches(d)]
            logger.info(f"[recency_boost] matching target-year in all_docs: {len(matching)}")

        if not any(_matches(d) for d in docs) and all_docs:
            candidates = sorted(
                [d for d in all_docs if _matches(d)],
                key=_score, reverse=True
            )
            logger.info(f"[recency_boost] injecting {len(candidates[:3])} candidates from target year")
            if candidates:
                inject = candidates[:3]
                remaining = [d for d in docs if not (
                    _is_kalender(d) and not _matches(d)
                )]
                docs = inject + remaining[: max(0, len(docs) - len(inject))]

        # Always strip non-target-year Kalender chunks — explicit year means no comparison needed
        docs = [d for d in docs if not _is_kalender(d) or _matches(d)]
        return docs

    # Case 2: no explicit year — current year primary, old years supplemental comparison
    today = date.today()
    yr_start = today.year - 1 if today.month < 8 else today.year
    yr_end = yr_start + 1
    current_patterns = [f"{yr_start}_{yr_end}", f"{yr_start}-{yr_end}"]

    def _is_current_year(doc):
        return any(p in _src(doc) for p in current_patterns)

    # Check calendar intent FIRST so we can decide whether to inject or drop Kalender chunks
    _CALENDAR_QUERY_KEYWORDS = [
        "kapan", "tanggal", "jadwal", "kalender", "awal kuliah", "akhir kuliah",
        "libur", "liburan", r"\buts\b", r"\buas\b", "ujian tengah", "ujian akhir",
        "perkuliahan", "wisuda", "yudisium", "pendaftaran ulang", "registrasi",
        r"\bkrs\b", "pengisian rencana studi", r"\bsemester i\b", r"\bsemester ii\b",
        r"\bsemester 1\b", r"\bsemester 2\b", "semester ganjil", "semester genap",
    ]
    query_lower = query.lower()
    is_calendar_query = any(re.search(kw, query_lower) for kw in _CALENDAR_QUERY_KEYWORDS)

    if not is_calendar_query:
        # Non-calendar query: drop stray Kalender chunks entirely
        return [d for d in docs if not _is_kalender(d)]

    # For "nearest/next" temporal queries about events (wisuda, ujian, etc.), ensure
    # multiple current-year calendar chunks are present so the LLM can compare ALL
    # dates and pick the actual upcoming one — not just the first chunk it finds.
    _TEMPORAL_NEXT_KEYWORDS = [
        "terdekat", "berikutnya", "selanjutnya", "akan datang", "dari hari ini", "mendatang",
    ]
    is_temporal_next_query = any(kw in query_lower for kw in _TEMPORAL_NEXT_KEYWORDS)

    # Calendar query: ensure current-year Kalender chunks are present.
    # For temporal-next queries, inject up to 5 chunks to cover all date entries
    # (e.g. Wisuda 1/2/3 may live in different chunks/sections).
    inject_count = 5 if is_temporal_next_query else 3
    has_current_kalender = any(_is_kalender(d) and _is_current_year(d) for d in docs)
    if not has_current_kalender and all_docs:
        candidates = sorted(
            [d for d in all_docs if _is_kalender(d) and _is_current_year(d)],
            key=_score, reverse=True
        )[:inject_count]
        if candidates:
            non_kalender = [d for d in docs if not _is_kalender(d)]
            docs = candidates + non_kalender[: max(0, len(docs) - len(candidates))]
            has_current_kalender = True
    elif has_current_kalender and is_temporal_next_query and all_docs:
        # Already have some current-year chunks, but for terdekat/berikutnya queries
        # top-up to inject_count so all wisuda/schedule entries are visible to the LLM.
        current_in_docs = [d for d in docs if _is_kalender(d) and _is_current_year(d)]
        if len(current_in_docs) < inject_count:
            existing_texts = {d["text"] for d in docs}
            extra = sorted(
                [d for d in all_docs
                 if _is_kalender(d) and _is_current_year(d) and d["text"] not in existing_texts],
                key=_score, reverse=True
            )[: inject_count - len(current_in_docs)]
            if extra:
                # Replace lowest-scoring non-kalender tail entries with the extra chunks
                non_kal = [d for d in docs if not _is_kalender(d)]
                kal = [d for d in docs if _is_kalender(d)]
                non_kal_trimmed = non_kal[: max(0, len(non_kal) - len(extra))]
                docs = kal + extra + non_kal_trimmed

    if not has_current_kalender:
        return docs

    # Calendar query: primary first, old-year Kalender at end as comparison
    primary = [d for d in docs if not _is_kalender(d) or _is_current_year(d)]
    old_kalender = [d for d in docs if _is_kalender(d) and not _is_current_year(d)]

    # Ensure each older Kalender year is represented by at least 1 chunk
    if all_docs:
        represented = {_get_kalender_year_key(_src(d)) for d in old_kalender if _get_kalender_year_key(_src(d))}
        all_old_year_keys = {
            _get_kalender_year_key(_src(d))
            for d in all_docs
            if _is_kalender(d) and not _is_current_year(d) and _get_kalender_year_key(_src(d))
        }
        for yk in sorted(all_old_year_keys - represented):
            top = sorted(
                [d for d in all_docs if _get_kalender_year_key(_src(d)) == yk],
                key=_score, reverse=True
            )
            if top:
                old_kalender.append(top[0])

    return primary + old_kalender


def _get_chunk_source_name(raw_src: str) -> str:
    """Reproduce the source_name that data_ingestion embeds in [Struktur Dokumen: ...] headers."""
    stem = Path(raw_src).stem if raw_src else ""
    name = stem.replace("_", " ").strip()
    name = re.sub(r"\s*\(\d+\)\s*$", "", name).strip()
    return name


def _get_kalender_year_label(doc: dict) -> str:
    """Return 'YYYY/YYYY' for Kalender docs, empty string for others."""
    src = doc.get("metadata", {}).get("source", "").lower()
    if "kalender" not in src:
        return ""
    m = re.search(r'(20\d{2})[_\-](20\d{2})', src)
    return f"{m.group(1)}/{m.group(2)}" if m else ""


def _build_rag_context(reranked_docs: list, current_yr_start: int) -> str:
    """
    Build context string for LLM, labelling Kalender docs by year so the LLM
    knows which is the active year (primary answer) and which are historical
    (comparison section).
    """
    current_patterns = [f"{current_yr_start}_{current_yr_start + 1}",
                        f"{current_yr_start}-{current_yr_start + 1}"]

    def clean_filename(fname):
        if fname.lower().endswith('.pdf'):
            fname = fname[:-4]
        return fname.replace('_', ' ')

    parts = []
    for doc in reranked_docs:
        meta = doc.get('metadata', {})
        raw_src = meta.get('source', 'Unknown')
        stem = raw_src.lower().removesuffix('.pdf')
        official_title = (
            _DOCUMENT_TITLES.get(stem)
            or _DOCUMENT_TITLES.get(stem.replace('_', ' '))
            or meta.get('document_title')
        )
        display_name = official_title or clean_filename(raw_src)

        # Replace filename in [Struktur Dokumen: ...] header so LLM sees the official title
        chunk_text = doc['text']
        if official_title:
            chunk_source_name = _get_chunk_source_name(raw_src)
            chunk_text = chunk_text.replace(
                f"[Struktur Dokumen: {chunk_source_name}",
                f"[Struktur Dokumen: {official_title}",
                1,
            )

        year_label = _get_kalender_year_label(doc)
        if year_label:
            src_lower = raw_src.lower()
            is_current = any(p in src_lower for p in current_patterns)
            tag = "TAHUN AKTIF" if is_current else "PERBANDINGAN TAHUN SEBELUMNYA"
            label = f"[{display_name} — {year_label} ({tag})]"
        else:
            label = f"[{display_name}]"
        parts.append(f"{label}\n{chunk_text}")

    return "\n---\n".join(parts)


def _build_sources_payload(
    reranked_docs: list,
    retriever: Any,
) -> list:
    """Build the sources payload (all reranked chunks) for both streaming and sync endpoints."""
    sources_payload = []
    for doc in reranked_docs:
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


# Students ask in words the regulations never use. Nobody writes "DO" in a
# Rector's decree — the rule is filed under "pemantauan dan evaluasi", which
# then leads to "penghentian studi". Without a bridge the chapter that
# actually rules on the question never reaches the candidate pool: for
# "berapa IPK minimum agar tidak di-DO?" the Sarjana clause (Pasal 37 ayat 9,
# "IPK kurang dari 2,00") sat at pool rank 28 and the reranker dropped it, so
# the answer claimed no such rule exists while citing the graduation chapter.
# "DO" is matched case-sensitively — lowercase "do" is an English auxiliary
# that appears in half the English questions.
_TOPIC_SYNONYMS = {
    "evaluasi": (
        re.compile(r"\bdi[-\s]?DO\b"),
        re.compile(r"\bDO\b"),
        re.compile(
            r"\b(drop\s?out|dropout|putus\s+studi|penghentian\s+studi|"
            r"dikeluarkan|gagal\s+studi|expelled|dismissed)\b",
            re.I,
        ),
    ),
    # How many credits it takes to graduate is set by the curriculum article
    # (PER 30/2026 Pasal 2), which lives in a chapter no ranking reaches from
    # the words students use. Naming the level pulls it in — "berapa SKS
    # minimal untuk lulus program magister?" answers 42–48 — but the same
    # question without a level surfaces the evaluation and graduation
    # chapters instead, leaving the model to report a gap. The chapter title
    # doubles as the keyword, since the boost matches against bab metadata.
    "program pendidikan akademik": (
        re.compile(
            r"\b(sks|kredit|credits?)\b[^?.]{0,40}\b(lulus|kelulusan|"
            r"graduate|graduation)\b",
            re.I,
        ),
        re.compile(
            r"\b(lulus|kelulusan|graduate|graduation)\b[^?.]{0,40}\b"
            r"(sks|kredit|credits?)\b",
            re.I,
        ),
        re.compile(r"\bbeban\s+(sks|belajar|studi)\b", re.I),
    ),
}


def _apply_topic_boost(docs: list, query: str, all_docs: list, retriever=None) -> list:
    """
    If a topic keyword from the query is poorly represented in the reranked
    top-k (fewer than 2 chunks with that keyword in their bab/section header),
    inject the top-2 chunks from all_docs where the keyword appears in the
    bab metadata. Uses RRF score (not reranker) so keyword-focused chunks
    that the reranker under-scores are still surfaced.

    Each winner then drags in its on-topic siblings from the same chapter,
    because winning the rank and answering the question are different things.
    For "berapa IPK minimum agar tidak di-DO?" the winning passage from the
    current regulation was the Magister ayat; the Sarjana ayat two lines above
    it — the one holding "IPK kurang dari 2,00" — was left behind, and the
    only Sarjana copy in context came from the superseded 2024 book, which
    instruction 9 correctly tells the model to ignore. The answer then denied
    a rule that exists. Chapters run to 195 chunks, so only siblings that
    carry a distinctive term from the question are taken.

    Only acts on clear topic keywords — not generic terms — to avoid false
    positive injection.
    """
    SIBLINGS_PER_CHAPTER = 6
    TOPIC_KEYWORDS = [
        "cuti", "beasiswa", "wisuda", "yudisium", "sidang", "pkm",
        "mbkm", "magang", "kp", "kerja praktek", "kkn", "skripsi",
        "tesis", "disertasi", "predikat", "cumlaude", "evaluasi",
    ]

    def _score(doc):
        return doc.get("rrf_score", 0)

    query_lower = query.lower()
    matched_keywords = [kw for kw in TOPIC_KEYWORDS if kw in query_lower]
    for canonical, patterns in _TOPIC_SYNONYMS.items():
        if canonical in matched_keywords:
            continue
        if any(rx.search(query) for rx in patterns):
            matched_keywords.append(canonical)
    if not matched_keywords:
        return docs

    for kw in matched_keywords:
        # Count how many reranked chunks have the keyword in their bab header
        in_bab = [
            d for d in docs
            if kw in d.get("metadata", {}).get("bab", "").lower()
        ]
        if len(in_bab) >= 2:
            continue  # already well-represented

        # Best candidate from each of the top two documents. The same chapter
        # usually exists in both the current regulation and the handbook it
        # replaced, and taking the top two overall can land both on the older
        # one: "berapa SKS minimal untuk lulus?" pulled BAB II twice from the
        # 2024 handbook and answered 54 SKS for Magister, leaving instruction
        # 9 no newer text to prefer over it — PER 30/2026 Pasal 2 says 42–48.
        ranked = sorted(
            [d for d in all_docs
             if kw in d.get("metadata", {}).get("bab", "").lower()
             and d not in docs],
            key=_score, reverse=True
        )
        candidates, seen_sources = [], set()
        for doc in ranked:
            source = doc.get("metadata", {}).get("source") or doc.get("document_name")
            if source in seen_sources:
                continue
            seen_sources.add(source)
            candidates.append(doc)
            if len(candidates) >= 2:
                break

        if not candidates:
            continue

        key_terms = _query_key_terms(query)
        siblings = []
        if retriever is not None and key_terms:
            for cand in candidates:
                meta = cand.get("metadata", {})
                source = meta.get("source") or cand.get("document_name")
                bab = meta.get("bab")
                if not source or not bab:
                    continue
                try:
                    chapter = retriever.get_chunks_by_bab(source, bab)
                except Exception as e:
                    logger.warning(f"Topic-boost chapter lookup failed ({e}).")
                    continue
                scored = []
                for chunk in chapter:
                    compact = _compact(chunk.get("text", ""))
                    hits = sum(compact.count(term) for term in key_terms)
                    if hits:
                        scored.append((hits, chunk))
                scored.sort(key=lambda pair: pair[0], reverse=True)
                siblings.extend(chunk for _, chunk in scored[:SIBLINGS_PER_CHAPTER])

        seen = {d.get("text", "")[:120] for d in docs}
        injected = []
        for chunk in candidates + siblings:
            key = chunk.get("text", "")[:120]
            if key in seen:
                continue
            seen.add(key)
            injected.append(chunk)
        if injected:
            docs = injected + docs

    return docs


_PROGRAM_LEVELS = ("Sarjana", "Magister", "Doktor", "Profesi")
# A question that already names a level should not be widened to the others.
_LEVEL_MENTION_RE = re.compile(
    r"\b(sarjana|magister|doktor|profesi|s1|s2|s3|undergraduate|bachelor|"
    r"master|doctoral|phd)\b",
    re.I,
)
# How these per-level articles are phrased. Anchoring on "lulusan Program X"
# distinguishes a rule *for* a level from a passing mention: the articles open
# by listing every level ("predikat kelulusan Program Sarjana, Magister, dan
# Doktor"), and tariff tables name programmes without ruling on them.
_LEVEL_PROVISION_RE = {
    lvl: re.compile(rf"lulusan\s+Program\s+{lvl}", re.I) for lvl in _PROGRAM_LEVELS
}
# Words too common to identify a topic.
_TOPIC_STOPWORDS = {
    "bagaimana", "cara", "untuk", "yang", "dengan", "adalah", "apakah", "apa",
    "saya", "kita", "bisa", "dapat", "harus", "syarat", "berapa", "kapan",
    "dimana", "mengapa", "kenapa", "tentang", "dalam", "pada", "dari", "agar",
    "supaya", "mendapatkan", "mendapat", "memperoleh", "program", "mahasiswa",
    "lulusan", "predikat", "ketentuan", "persyaratan",
    "what", "how", "when", "where", "which", "does", "can", "could", "should",
    "the", "and", "for", "with", "from", "about", "that", "this", "there",
    "get", "getting", "obtain", "requirements", "requirement", "student",
    "students", "programme",
}


def _compact(text: str) -> str:
    """Lowercase and drop everything but letters and digits.

    Comparing this way makes spelling variants equal. The corpus is not
    consistent — the Magister guide writes "Cumlaude" where the academic
    regulations write "Cum Laude" — and the query rewriter normalises the
    user's wording only sometimes, so an exact match found one document and
    missed the other depending on the run.
    """
    return re.sub(r"[^a-z0-9]+", "", text.lower())


def _query_key_terms(query: str) -> list:
    """The words that make this question different from any other question."""
    terms = [
        _compact(w)
        for w in re.findall(r"\w{3,}", query.lower())
        if w not in _TOPIC_STOPWORDS
    ]
    return [t for t in terms if t]


# Below this the two passages are different provisions that happen to share an
# ayat number — the handbook's "Waktu studi Program Doktor terdiri atas 4 tahap"
# scores 0.03 against the regulation's perpanjangan clause, and is left alone.
_PARITY_MIN_RATIO = 0.5
# Two documents are the same work re-issued when their chapter titles overlap
# this much. Measured on the corpus: the 2024 handbook and PER 30/2026 share
# 0.56, and every unrelated pair sits at 0.10 or below.
_FAMILY_MIN_CHAPTER_OVERLAP = 0.30
# Both sides must be article-structured. Parity matches ayat against ayat, so
# this is what the mechanism needs anyway, and it is what keeps calendars and
# programme guides out of it: regulations carry an ayat on 0.85 to 0.97 of
# their chunks, guides on 0.11 or less, calendars on none. Calendars would
# otherwise look like the strongest family of all — consecutive years share
# 0.93 of their headings — and injecting one year's dates beside another's is
# exactly what instruction 8 exists to prevent.
_FAMILY_MIN_AYAT_RATIO = 0.50
_DOC_YEAR_RE = re.compile(r"(?<!\d)((?:19|20)\d{2})(?!\d)")
_LEVEL_IN_TEXT_RE = re.compile(r"Program\s+(Sarjana|Magister|Doktor|Profesi)", re.I)
_supersession_cache: dict | None = None


def _document_year(source: str) -> int | None:
    """The latest year named in a filename, which is its edition."""
    years = [int(y) for y in _DOC_YEAR_RE.findall(source.replace("_", " "))]
    return max(years) if years else None


def _supersession_map(retriever) -> dict:
    """Which document replaced each superseded one, worked out from the index.

    Nothing here names a regulation. Documents that share a substantial part
    of their chapter titles are editions of the same work, and within such a
    family the one carrying the later year in its filename is the one in
    force. A new edition added to the corpus is picked up on the next start
    without anyone editing this file — which is the point, since the pairing
    that prompted this was PER 30/2026 over the 2024 handbook and that will
    not be the last one.
    """
    global _supersession_cache
    if _supersession_cache is not None:
        return _supersession_cache

    try:
        profiles = retriever.document_profiles()
    except Exception as e:
        logger.warning(f"Supersession profiling failed ({e}).")
        _supersession_cache = {}
        return _supersession_cache

    articled = {
        source: profile for source, profile in profiles.items()
        if profile.get("ayat_ratio", 0) >= _FAMILY_MIN_AYAT_RATIO
        and profile.get("chapters")
        and _document_year(source) is not None
    }

    mapping: dict = {}
    for source, profile in articled.items():
        year = _document_year(source)
        best, best_year = None, year
        for other, other_profile in articled.items():
            if other == source:
                continue
            other_year = _document_year(other)
            if other_year is None or other_year <= best_year:
                continue
            chapters, other_chapters = profile["chapters"], other_profile["chapters"]
            union = chapters | other_chapters
            if not union:
                continue
            if len(chapters & other_chapters) / len(union) < _FAMILY_MIN_CHAPTER_OVERLAP:
                continue
            best, best_year = other, other_year
        if best:
            mapping[source] = best

    if mapping:
        for old, new in mapping.items():
            logger.info(f"[supersession] '{old}' is superseded by '{new}'")
    _supersession_cache = mapping
    return mapping


def _parity_text(text: str) -> str:
    """Chunk body without its structure header or ayat marker, lowercased."""
    flat = " ".join(text.split())
    body = flat[flat.find("]") + 1:].strip() if "]" in flat[:200] else flat
    return re.sub(r"^\(\d+\)\s*", "", body).lower()


def _apply_supersession_parity(docs: list, retriever, max_injected: int = 8) -> list:
    """Put the regulation in force beside the handbook it replaced.

    The reranker prefers the 2024 handbook: it scans cleanly where PER
    30/2026 does not, so its chunks read better. Instruction 9a can only
    prefer the current regulation when the current regulation is in the
    context at all, and for "berapa lama masa studi maksimal?" the handbook's
    Pasal 54 took four of the fifteen slots while the regulation's
    counterpart sat at pool rank 40. The answer gave the superseded "2 tahun"
    where the rule in force says 1,5 to 2.

    Candidates are locked to the same chapter and ayat number first, then
    chosen on wording. Wording alone picks the wrong passage: sibling ayat are
    the same sentence with the level and the numbers swapped, so the Magister
    clause matches the Sarjana one more closely than it matches its own
    replacement, whose numbers changed. Where both passages name programme
    levels, they must agree.
    """
    replaced_by = _supersession_map(retriever)
    if not replaced_by:
        return docs

    superseded = [
        d for d in docs
        if (d.get("metadata", {}).get("source") or "") in replaced_by
        and (d.get("metadata", {}).get("bab") or "").strip()
        and (d.get("metadata", {}).get("ayat") or "").strip()
    ]
    if not superseded:
        return docs

    seen = {d.get("text", "")[:120] for d in docs}
    chapter_cache: dict = {}
    injected = []

    for doc in superseded:
        if len(injected) >= max_injected:
            break
        meta = doc.get("metadata", {})
        bab, ayat = meta["bab"].strip(), meta["ayat"].strip()
        in_force = replaced_by[meta.get("source") or ""]
        if (in_force, bab) not in chapter_cache:
            try:
                chapter_cache[(in_force, bab)] = retriever.get_chunks_by_bab(in_force, bab)
            except Exception as e:
                logger.warning(f"Supersession lookup failed ({e}).")
                chapter_cache[(in_force, bab)] = []
        candidates = [
            c for c in chapter_cache[(in_force, bab)]
            if (c.get("metadata", {}).get("ayat") or "").strip() == ayat
        ]
        if not candidates:
            continue

        original = _parity_text(doc.get("text", ""))
        best, best_ratio = None, 0.0
        for cand in candidates:
            ratio = difflib.SequenceMatcher(
                None, original[:220], _parity_text(cand.get("text", ""))[:220]
            ).ratio()
            if ratio > best_ratio:
                best, best_ratio = cand, ratio
        if best is None or best_ratio < _PARITY_MIN_RATIO:
            continue

        old_levels = {m.lower() for m in _LEVEL_IN_TEXT_RE.findall(original)}
        new_levels = {
            m.lower() for m in _LEVEL_IN_TEXT_RE.findall(_parity_text(best.get("text", "")))
        }
        if old_levels and new_levels and not (old_levels & new_levels):
            continue

        key = best.get("text", "")[:120]
        if key in seen:
            continue
        seen.add(key)
        injected.append(best)

    if not injected:
        return docs
    logger.info(f"[supersession] injected {len(injected)} chunks from the regulation in force")
    return injected + docs


def _apply_program_level_coverage(query: str, docs: list, retriever):
    """Make sure a level-agnostic question sees every level's provision.

    Many ITB rules — graduation predicates, study limits, credit loads — are
    written once per programme level. Ask "how do I get cum laude?" and the
    ranking happily fills its budget with the Doctoral article, because every
    one of those passages matches the wording equally well. The reader gets a
    confident answer that silently applies to one level.

    Ranking cannot be nudged into fixing this: for that question the Sarjana
    article sits at vector rank 92 and Magister at 105, and probes aimed at a
    specific level return neighbouring articles about course grades instead.
    The levels do sit in consecutive articles of one chapter, though, so the
    chapter is read directly by metadata and the missing articles taken from
    there.

    Returns (docs, levels_with_a_provision).
    """
    if _LEVEL_MENTION_RE.search(query):
        return docs, set()

    key_terms = _query_key_terms(query)

    def on_topic(text: str) -> bool:
        if not key_terms:
            return True
        compact = _compact(text)
        return any(term in compact for term in key_terms)

    def provisions_for(text: str) -> set:
        return {lvl for lvl, rx in _LEVEL_PROVISION_RE.items() if rx.search(text)}

    present, chapters = set(), set()
    for d in docs:
        text = d.get("text", "")
        found = provisions_for(text)
        if not found or not on_topic(text):
            continue
        present |= found
        meta = d.get("metadata", {})
        source = meta.get("source") or d.get("document_name")
        bab = meta.get("bab")
        if source and bab:
            chapters.add((source, bab))

    if not present:
        return docs, set()  # not a level-split topic; leave the ranking alone
    missing = [lvl for lvl in _PROGRAM_LEVELS if lvl not in present]
    if not missing or not chapters:
        return docs, present

    def topic_density(text: str) -> int:
        """How squarely a passage is about the question.

        Chapters open with an article that merely lists the predicates, and it
        mentions the level and the topic, so taking the first match in document
        order picked the list rather than the criteria. Counting occurrences
        favours the article that actually rules on it.
        """
        compact = _compact(text)
        return sum(compact.count(term) for term in key_terms)

    seen = {d.get("text", "")[:120] for d in docs}
    added = []
    candidates: dict = {lvl: [] for lvl in missing}
    for source, bab in chapters:
        try:
            siblings = retriever.get_chunks_by_bab(source, bab)
        except Exception as e:
            logger.warning(f"Level-coverage chapter lookup failed ({e}).")
            continue
        for chunk in siblings:
            text = chunk.get("text", "")
            if text[:120] in seen:
                continue
            for lvl in provisions_for(text) & set(missing):
                density = topic_density(text)
                if density:
                    candidates[lvl].append((density, chunk))

    for lvl in missing:
        best = sorted(candidates[lvl], key=lambda pair: pair[0], reverse=True)[:1]
        for _, chunk in best:
            key = chunk.get("text", "")[:120]
            if key in seen:
                continue
            seen.add(key)
            added.append(chunk)
            present.add(lvl)
    missing = [lvl for lvl in missing if lvl not in present]

    if added:
        logger.info(
            f"[level-coverage] added {len(added)} chunk(s); "
            f"levels now {sorted(present)}"
        )
    return docs + added, present


def _apply_pasal_completeness(docs: list, retriever) -> list:
    """
    If any chunk of a given (document_id, pasal) made it into the reranked
    top-k, pull in ALL chunks of that SAME pasal directly from ChromaDB.
    
    The chunks are injected as a contiguous block, sorted by chunk_index,
    replacing the highest-ranked chunk of that pasal in the list. This ensures
    the LLM reads the complete, unbroken text of the pasal in the correct order,
    even if some chunks scored too low to make the initial retrieval top-k.
    """
    def _key(doc):
        pasal = doc.get("metadata", {}).get("pasal")
        src = doc.get("metadata", {}).get("source") or doc.get("document_name")
        return (src, pasal) if pasal and src else None

    present_keys = {_key(d) for d in docs if _key(d)}
    if not present_keys:
        return docs

    # Fetch complete chunks for each pasal from DB
    key_to_all_chunks = {}
    for k in present_keys:
        src, pasal = k
        chunks = retriever.get_chunks_by_pasal(src, pasal)
        if chunks:
            # Sort by chunk_index to ensure continuity
            chunks.sort(key=lambda x: x.get("metadata", {}).get("chunk_index", 0))
            
            # Deduplicate by text (safety measure)
            unique_chunks = []
            seen_texts = set()
            for c in chunks:
                if c["text"] not in seen_texts:
                    seen_texts.add(c["text"])
                    unique_chunks.append(c)
            
            key_to_all_chunks[k] = unique_chunks

    new_docs = []
    seen_keys = set()
    for d in docs:
        k = _key(d)
        if k:
            if k not in seen_keys:
                if k in key_to_all_chunks:
                    new_docs.extend(key_to_all_chunks[k])
                else:
                    new_docs.append(d)  # fallback
                seen_keys.add(k)
        else:
            # If doc has no pasal metadata, just keep it as is
            if not any(d["text"] == nd["text"] for nd in new_docs):
                new_docs.append(d)

    return new_docs


_ANSWER_LANGUAGE_HINT = {
    "en": (
        "\n\n[Language] The user wrote in English. Answer entirely in English. "
        "Keep document titles, and the BAB/Pasal/Ayat citation labels, exactly "
        "as they appear in the source."
    ),
    "id": "",
}


def _with_level_coverage_hint(query: str, query_levels: set) -> str:
    """Name the programme levels actually present, rather than trusting a rule.

    The system prompt already says to cover every level when the question names
    none, but it is the last of ten long instructions and compliance wavered —
    the same question answered for four levels in English and two in
    Indonesian. Listing the levels found in this particular context turns a
    general rule into a concrete checklist, which is what made the equivalent
    language hint reliable.
    """
    # Driven by how many levels have a provision of their own. Contexts that
    # merely name several programmes in passing — a UKT tariff table lists them
    # all — produce fewer than two and are left alone.
    if _LEVEL_MENTION_RE.search(query):
        return query
    present = [lvl for lvl in _PROGRAM_LEVELS if lvl in query_levels]
    if len(present) < 2:
        return query
    listed = ", ".join(f"Program {lvl}" for lvl in present)
    return (
        f"{query}\n\n[Cakupan jenjang] Konteks memuat ketentuan untuk {len(present)} "
        f"jenjang: {listed}. Pertanyaan tidak menyebut jenjang tertentu, jadi jawab "
        f"untuk SEMUA jenjang tersebut, satu per satu dengan subjudul per jenjang. "
        f"Menghilangkan salah satu jenjang membuat jawaban tidak lengkap."
    )


def _with_language_hint(query: str, lang: str) -> str:
    """Pin the answer language instead of leaving the model to infer it.

    The system prompt says to answer in the user's language but then adds that
    Indonesian is the default, which is contradictory enough that a terse or
    misspelled English question came back in Indonesian. The classifier has
    already established the language, so state it outright.
    """
    return query + _ANSWER_LANGUAGE_HINT.get(lang, "")


def _maybe_add_comparison_hint(query: str, context: str) -> str:
    """
    If the context contains both TAHUN AKTIF and PERBANDINGAN year data,
    append an in-context reminder so the LLM reliably generates the
    comparison section. Requires both tags to be present so that queries
    where only PERBANDINGAN chunks appear (edge case) don't get a spurious hint.
    """
    if "(TAHUN AKTIF)" in context and "(PERBANDINGAN TAHUN SEBELUMNYA)" in context:
        years = sorted(set(re.findall(r'(\d{4}/\d{4}) \(PERBANDINGAN', context)))
        years_str = ", ".join(years) if years else "tahun sebelumnya"
        return (
            query
            + f"\n\n[PENGINGAT SISTEM: konteks mengandung data {years_str} bertanda PERBANDINGAN "
            f"TAHUN SEBELUMNYA. Setelah jawaban utama dari TAHUN AKTIF, WAJIB tambahkan section "
            f"'---\\n**Data tahun sebelumnya:**' dengan bullet per tahun sesuai instruksi 8.]"
        )
    return query


def _maybe_add_temporal_filter_hint(query: str) -> str:
    """
    For queries asking about the nearest/next upcoming event, append an explicit
    reminder with today's date so the LLM reliably filters out past dates.
    This mirrors the _maybe_add_comparison_hint pattern — it injects a hard
    instruction into the query rather than relying solely on the system prompt.
    """
    from datetime import date as _date
    _TEMPORAL_NEXT_KEYWORDS = [
        "terdekat", "berikutnya", "selanjutnya", "akan datang", "dari hari ini", "mendatang",
    ]
    query_lower = query.lower()
    if not any(kw in query_lower for kw in _TEMPORAL_NEXT_KEYWORDS):
        return query

    today = _date.today()
    BULAN_ID = [
        "", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
        "Juli", "Agustus", "September", "Oktober", "November", "Desember",
    ]
    today_str = f"{today.day} {BULAN_ID[today.month]} {today.year}"
    return (
        query
        + f"\n\n[PENGINGAT SISTEM: Hari ini adalah {today_str}. "
        f"WAJIB abaikan semua tanggal yang sudah sebelum {today_str} (sudah terlewat). "
        f"Jawab HANYA dengan tanggal yang belum terlewat (≥ {today_str}). "
        f"Jika hanya ada satu tanggal yang belum terlewat, sebutkan hanya itu.]"
    )


# ── Query Rewriting ───────────────────────────────────────────────────────────

def _rewrite_query(query: str, engine) -> str:
    """
    Call the configured LLM to fix typos and normalize the query before retrieval.
    Returns the corrected query, or the original if rewriting fails.
    """
    prompt = (
        "Perbaiki ejaan dan typo dalam pertanyaan berikut. "
        "Kembalikan HANYA pertanyaan yang sudah diperbaiki, tanpa penjelasan apapun.\n\n"
        f"Pertanyaan: {query}"
    )
    try:
        if engine.backend == "openrouter":
            resp = engine.openrouter_client.post(
                "/chat/completions",
                json={
                    "model": engine.openrouter_model,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 100,
                    "temperature": 0,
                },
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"].strip()

        if engine.backend == "gemini":
            import google.generativeai as genai
            response = engine.gemini_model.generate_content(
                prompt,
                generation_config=genai.GenerationConfig(max_output_tokens=100, temperature=0),
            )
            return response.text.strip()

    except Exception as e:
        logger.warning(f"Query rewrite failed ({e}). Using original.")

    return query


# ── Domain Classifier ────────────────────────────────────────────────────────

_OUT_OF_SCOPE_RESPONSES = {
    "id": (
        "Maaf, saya hanya dapat menjawab pertanyaan seputar akademik "
        "Institut Teknologi Bandung (ITB), seperti:\n"
        "- Peraturan akademik (SKS, IPK, evaluasi studi, cuti)\n"
        "- Biaya pendidikan (UKT/IPI)\n"
        "- Jadwal dan kalender akademik\n"
        "- Panduan Program Sarjana, Magister (S2), dan Doktor (S3)\n"
        "- Peraturan kemahasiswaan\n\n"
        "Silakan ajukan pertanyaan yang berkaitan dengan akademik ITB."
    ),
    "en": (
        "Sorry, I can only answer questions about academic matters at "
        "Institut Teknologi Bandung (ITB), such as:\n"
        "- Academic regulations (credits/SKS, GPA, study evaluation, leave)\n"
        "- Tuition fees (UKT/IPI)\n"
        "- Academic schedules and calendars\n"
        "- Undergraduate, Master's (S2), and Doctoral (S3) programme guides\n"
        "- Student regulations\n\n"
        "Please ask something related to ITB academic matters."
    ),
}


def _build_out_of_scope_response(lang: str = "id") -> str:
    return _OUT_OF_SCOPE_RESPONSES.get(lang, _OUT_OF_SCOPE_RESPONSES["id"])

# Written in English and carrying worked examples in both languages. The
# Indonesian-only wording made the model unreliable on English questions:
# "how many credits to graduate" came back as out-of-scope while the misspelled
# "hw many credits to graduate" passed. It also ignored a format instruction
# given only in prose, so the examples pin the shape down.
_DOMAIN_CLASSIFIER_PROMPT = (
    "You classify messages for an ITB (Institut Teknologi Bandung) academic "
    "chatbot. Messages may be in Indonesian or English.\n\n"
    "Categories:\n"
    "- sapaan : a greeting, small talk, or thanks with no question "
    "(halo, pagi, apa kabar, terima kasih, hello, hi, good morning, thanks).\n"
    "- akademik : anything about university study or campus administration — "
    "academic regulations, credits/SKS, GPA/IPK, tuition/UKT/IPI, academic "
    "calendar, study programmes, graduation/wisuda, students, lecturers, "
    "leave/cuti, study evaluation, scholarships, thesis, admission, campus "
    "information. Treat it as akademik even if ITB is not named and even if the "
    "wording is terse or misspelled.\n"
    "- lain : clearly unrelated to university study (politics, sport, weather, "
    "celebrities, general trivia, coding help).\n\n"
    "Answer with EXACTLY two fields separated by a pipe: "
    "<sapaan|akademik|lain>|<id|en>. The second field is the language of the "
    "message. No other text.\n\n"
    "Examples:\n"
    "berapa SKS minimal -> akademik|id\n"
    "hw many credits to graduate -> akademik|en\n"
    "how do I apply for leave -> akademik|en\n"
    "halo -> sapaan|id\n"
    "hello -> sapaan|en\n"
    "siapa presiden Indonesia -> lain|id\n"
    "what is the capital of France -> lain|en\n\n"
    "Message: {query}"
)


def _classify_query(query: str, engine) -> tuple[str, str | None]:
    """Return (kind, lang) where kind is 'greeting', 'academic', or 'out_of_scope'.

    Three categories rather than two: a greeting is neither an academic
    question nor a request worth refusing, and the binary version had no way
    to say so — every "halo" came back as out-of-scope and got the capability
    list. This runs in place of the old binary check, so it costs no extra
    call. Fails open to 'academic' so a classifier outage never silently
    swallows a real question.
    """
    prompt = _DOMAIN_CLASSIFIER_PROMPT.format(query=query)

    def interpret(answer: str) -> tuple[str, str | None]:
        verdict, _, reported = answer.strip().lower().partition("|")
        lang = reported.strip()[:2]
        lang = lang if lang in ("id", "en") else None
        verdict = verdict.strip()
        if verdict.startswith("sapaan"):
            return "greeting", lang
        if verdict.startswith("lain"):
            return "out_of_scope", lang
        return "academic", lang

    try:
        if engine.backend == "openrouter":
            resp = engine.openrouter_client.post(
                "/chat/completions",
                json={
                    "model": engine.openrouter_model,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 10,
                    "temperature": 0,
                },
            )
            resp.raise_for_status()
            return interpret(resp.json()["choices"][0]["message"]["content"])

        if engine.backend == "gemini":
            import google.generativeai as genai
            response = engine.gemini_model.generate_content(
                prompt,
                generation_config=genai.GenerationConfig(max_output_tokens=10, temperature=0),
            )
            return interpret(response.text)

    except Exception as e:
        logger.warning(f"Domain classifier failed ({e}). Allowing query through.")

    return "academic", None  # fail open


# ── Pydantic models ───────────────────────────────────────────────────────────

# Pydantic models
class MetadataUpdateRequest(BaseModel):
    metadata: Dict[str, Any]

class ChatRequest(BaseModel):
    """Request model for chat endpoint."""
    query: str
    top_k: int = TOP_K_RERANKED
    temperature: float = 0.7
    retrieval_mode: str = "hybrid"  # "hybrid", "vector", or "bm25"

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
            file_path=str(file_path),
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


@app.put("/api/documents/{document_id}/metadata")
async def update_document_metadata_embeddings(document_id: str, request: MetadataUpdateRequest):
    """
    Update metadata for an existing document in ChromaDB + BM25 without re-embedding.
    """
    global indexer

    if not DATA_INGESTION_AVAILABLE or not indexer:
        raise HTTPException(
            status_code=503,
            detail="Indexer not available. Install dependencies: pip install -r requirements.txt"
        )

    try:
        chunks_updated = indexer.update_metadata(document_id, request.metadata)
        
        if chunks_updated == 0:
            logger.warning(f"No chunks found to update for document {document_id}")

        return {
            "status": "success",
            "document_id": document_id,
            "chunks_updated": chunks_updated,
        }

    except Exception as e:
        logger.error(f"Update metadata error for document {document_id}: {str(e)}")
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
    
    def smalltalk_response(kind: str, lang: str) -> StreamingResponse:
        text = _build_smalltalk_response(kind, lang)
        async def stream():
            yield "data: " + json.dumps({"type": "sources", "content": []}, ensure_ascii=False) + "\n\n"
            yield "data: " + json.dumps({"type": "token", "content": text}, ensure_ascii=False) + "\n\n"
            yield "data: " + json.dumps({"type": "done"}) + "\n\n"
        return StreamingResponse(
            stream(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    # Peel any opening pleasantry off the message. A bare greeting is answered
    # here; a greeting in front of a real question is dropped so it never
    # reaches retrieval as search terms.
    greeting_kind, lang, query = _split_greeting(request.query)
    if greeting_kind and not query:
        return smalltalk_response(greeting_kind, lang)
    if greeting_kind:
        logger.info(f"Greeting stripped: '{request.query}' → '{query}'")
    # The remaining question decides the language for any canned reply below.
    lang = _detect_language(query)

    meta_type = _detect_meta_query(query)
    if not meta_type and _should_run_meta_classifier(query):
        meta_type, meta_lang = await asyncio.to_thread(_llm_classify_meta, query, llm_engine)
        lang = meta_lang or lang
    if meta_type:
        meta_text = _build_meta_response(meta_type, lang)
        async def meta_stream():
            yield "data: " + json.dumps({"type": "sources", "content": []}, ensure_ascii=False) + "\n\n"
            yield "data: " + json.dumps({"type": "token", "content": meta_text}, ensure_ascii=False) + "\n\n"
            yield "data: " + json.dumps({"type": "done"}) + "\n\n"
        return StreamingResponse(
            meta_stream(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    # Domain filter. The classifier also catches greetings the phrase list
    # missed, so an unusual one still gets a greeting rather than a refusal.
    if llm_engine:
        kind, kind_lang = await asyncio.to_thread(_classify_query, query, llm_engine)
        lang = kind_lang or lang
        if kind == "greeting":
            return smalltalk_response("greeting", lang)
        if kind == "out_of_scope":
            logger.info(f"Query rejected by domain classifier: '{query}'")
            async def out_of_scope_stream():
                yield "data: " + json.dumps({"type": "sources", "content": []}, ensure_ascii=False) + "\n\n"
                yield "data: " + json.dumps({"type": "token", "content": _build_out_of_scope_response(lang)}, ensure_ascii=False) + "\n\n"
                yield "data: " + json.dumps({"type": "done"}) + "\n\n"
            return StreamingResponse(
                out_of_scope_stream(),
                media_type="text/event-stream",
                headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
            )

    async def generate_stream():
        """Generator function for SSE stream."""
        try:
            t_total = time.time()
            logger.info(f"Processing query: {query}")

            # Step 0: Query Rewriting + meta-clause stripping
            t0 = time.time()
            retrieval_query = await asyncio.to_thread(_rewrite_query, query, llm_engine)
            retrieval_query = _extract_retrieval_query(retrieval_query)
            t_rewrite = time.time() - t0
            if retrieval_query != query:
                logger.info(f"[timing] query_rewrite={t_rewrite:.2f}s | '{query}' → '{retrieval_query}'")
            else:
                logger.info(f"[timing] query_rewrite={t_rewrite:.2f}s (no change)")

            # Step 1: Hybrid Retrieval
            t1 = time.time()
            retrieved_docs = retriever.retrieve(
                query=retrieval_query,
                top_k_vector=TOP_K_VECTOR,
                top_k_lexical=TOP_K_LEXICAL
            )
            logger.info(f"[timing] retrieval={time.time()-t1:.2f}s | docs={len(retrieved_docs)}")

            if not retrieved_docs:
                yield "data: " + json.dumps({
                    "type": "error",
                    "content": "No relevant documents found in knowledge base."
                }) + "\n\n"
                return

            # Step 2: Re-ranking
            t2 = time.time()
            reranked_docs = reranker.rerank(
                query=retrieval_query,
                documents=retrieved_docs,
                top_k=request.top_k
            )
            logger.info(f"[timing] rerank={time.time()-t2:.2f}s | top_k={len(reranked_docs)}")

            reranked_docs = _apply_recency_boost(reranked_docs, query=retrieval_query, all_docs=retrieved_docs)
            reranked_docs = _apply_topic_boost(reranked_docs, query=retrieval_query, all_docs=retrieved_docs, retriever=retriever)
            reranked_docs = _apply_supersession_parity(reranked_docs, retriever=retriever)
            reranked_docs = _apply_pasal_completeness(reranked_docs, retriever=retriever)
            reranked_docs, split_levels = _apply_program_level_coverage(query, reranked_docs, retriever)

            from datetime import date as _date
            _today = _date.today()
            _yr_start = _today.year - 1 if _today.month < 8 else _today.year
            context = _build_rag_context(reranked_docs, _yr_start)

            sources_payload = _build_sources_payload(reranked_docs, retriever)

            yield "data: " + json.dumps({
                "type": "sources",
                "content": sources_payload
            }, ensure_ascii=False) + "\n\n"

            # Step 3: Generate response with streaming
            t3 = time.time()
            effective_query = _maybe_add_comparison_hint(query, context)
            effective_query = _maybe_add_temporal_filter_hint(effective_query)
            effective_query = _with_level_coverage_hint(effective_query, split_levels)
            effective_query = _with_language_hint(effective_query, lang)
            full_response = ""
            for token in llm_engine.generate_stream(
                query=effective_query,
                context=context,
                temperature=request.temperature,
                doc_list=_get_indexed_doc_titles(),
            ):
                if token:
                    full_response += token
                    yield "data: " + json.dumps({
                        "type": "token",
                        "content": token
                    }) + "\n\n"
            logger.info(f"[timing] llm_generate={time.time()-t3:.2f}s")
            logger.info(f"[timing] TOTAL={time.time()-t_total:.2f}s")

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

            yield "data: " + json.dumps({"type": "done"}) + "\n\n"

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
    
    greeting_kind, lang, query = _split_greeting(request.query)
    if greeting_kind and not query:
        return ChatResponse(
            query=request.query,
            response=_build_smalltalk_response(greeting_kind, lang),
            sources=[],
            contexts=[],
        )

    # Fast-path: meta questions answered instantly without touching RAG pipeline
    meta_type = _detect_meta_query(query)
    if not meta_type and _should_run_meta_classifier(query):
        meta_type, meta_lang = await asyncio.to_thread(_llm_classify_meta, query, llm_engine)
        lang = meta_lang or lang
    if meta_type:
        return ChatResponse(
            query=request.query,
            response=_build_meta_response(meta_type, lang),
            sources=[],
            contexts=[],
        )

    # Domain filter: reject out-of-scope queries before entering RAG pipeline
    if llm_engine:
        kind, kind_lang = _classify_query(query, llm_engine)
        lang = kind_lang or lang
        if kind == "greeting":
            return ChatResponse(
                query=request.query,
                response=_build_smalltalk_response("greeting", lang),
                sources=[],
                contexts=[],
            )
        if kind == "out_of_scope":
            logger.info(f"Query rejected by domain classifier: '{query}'")
            return ChatResponse(
                query=request.query,
                response=_build_out_of_scope_response(lang),
                sources=[],
                contexts=[],
            )

    try:
        logger.info(f"Processing sync query: {request.query} [mode={request.retrieval_mode}]")

        # Strip meta clauses so mixed queries like "kapan wisuda? ini chatbot apa?"
        # retrieve on the substantive part only. LLM still receives the full query.
        retrieval_query = _extract_retrieval_query(query)
        if retrieval_query != query:
            logger.info(f"Retrieval query stripped: '{query}' → '{retrieval_query}'")

        # Retrieve based on mode
        mode = request.retrieval_mode.lower()
        if mode == "bm25":
            retrieved_docs = retriever.lexical_search(retrieval_query, top_k=TOP_K_LEXICAL)
        elif mode == "vector":
            retrieved_docs = retriever.vector_search(retrieval_query, top_k=TOP_K_VECTOR)
        else:
            retrieved_docs = retriever.retrieve(
                query=retrieval_query,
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
            query=retrieval_query,
            documents=retrieved_docs,
            top_k=request.top_k
        )
        reranked_docs = _apply_recency_boost(reranked_docs, query=retrieval_query, all_docs=retrieved_docs)
        reranked_docs = _apply_topic_boost(reranked_docs, query=retrieval_query, all_docs=retrieved_docs, retriever=retriever)
        reranked_docs = _apply_supersession_parity(reranked_docs, retriever=retriever)
        reranked_docs = _apply_pasal_completeness(reranked_docs, retriever=retriever)
        reranked_docs, split_levels = _apply_program_level_coverage(query, reranked_docs, retriever)

        from datetime import date as _date
        _today = _date.today()
        _yr_start = _today.year - 1 if _today.month < 8 else _today.year
        context = _build_rag_context(reranked_docs, _yr_start)
        
        # Generate response
        effective_query = _maybe_add_comparison_hint(query, context)
        effective_query = _maybe_add_temporal_filter_hint(effective_query)
        effective_query = _with_level_coverage_hint(effective_query, split_levels)
        effective_query = _with_language_hint(effective_query, lang)
        response = llm_engine.generate(
            query=effective_query,
            context=context,
            temperature=request.temperature,
            doc_list=_get_indexed_doc_titles(),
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
        # Use the processed context (with official doc titles) so RAGAS faithfulness
        # can verify claims against the same text the LLM used to generate the answer.
        contexts = context.split('\n---\n')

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
