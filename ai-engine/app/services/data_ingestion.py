"""
Data Ingestion Module: Extract, parse, chunk, and index documents.
"""
import logging
import pickle
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd
import pdfplumber
from chromadb.utils import embedding_functions
from rank_bm25 import BM25Okapi
import chromadb

from app.config import (
    CHUNK_SIZE, CHUNK_OVERLAP, BM25_INDEX_PATH, BM25_METADATA_PATH,
    CHROMA_PERSIST_DIR, CHROMA_COLLECTION_NAME, EMBEDDING_MODEL_NAME,
    EMBEDDING_DEVICE, UPLOAD_DIR,
)
from app.utils import setup_logging, log_execution_time, clean_text, count_tokens

logger = setup_logging(__name__)

_DOC_TITLES_CACHE: Optional[Dict[str, str]] = None

# Words that signal the start of contact/address info — stop title extraction here
_COVER_STOP_WORDS = {"jalan", "jl.", "telepon", "telp", "fax", "email", "www.", "http"}

# Known OCR word misreads (e.g. from PDFs pre-OCR'd outside this pipeline) -> correct spelling.
# Static dictionary 
_OCR_WORD_CORRECTIONS: Dict[str, str] = {
    "insidut": "institut",
}

_OCR_WORD_RE = (
    re.compile(r"\b(" + "|".join(re.escape(k) for k in _OCR_WORD_CORRECTIONS) + r")\b",
               re.IGNORECASE)
    if _OCR_WORD_CORRECTIONS else None
)


def _match_case(src: str, repl: str) -> str:
    if src.isupper():
        return repl.upper()
    if src.istitle():
        return repl.title()
    if src.islower():
        return repl.lower()
    return repl


def _normalize_ocr_words(text: str) -> str:
    """Fix known OCR word misreads (e.g. 'INSIDUT' -> 'INSTITUT'). Static dict only."""
    if not text or _OCR_WORD_RE is None:
        return text

    def fix(m):
        matched = m.group(0)
        return _match_case(matched, _OCR_WORD_CORRECTIONS[matched.lower()])

    return _OCR_WORD_RE.sub(fix, text)


def _flag_title_for_review(source_file: str, auto_title: str) -> None:
    """Append source_file -> auto title to titles_needs_review.json. Dedupes; never raises."""
    try:
        import json as _json
        review_path = Path(__file__).parent.parent.parent / "titles_needs_review.json"
        data: Dict[str, str] = {}
        if review_path.exists():
            try:
                data = _json.loads(review_path.read_text(encoding="utf-8")) or {}
            except Exception:
                data = {}
        if data.get(source_file) == auto_title:
            return
        data[source_file] = auto_title
        review_path.write_text(_json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as e:
        logger.debug(f"Could not update titles_needs_review.json: {e}")


def _extract_pdf_title(file_path: str) -> str:
    """
    Auto-extract document title from a PDF file.
    Priority: PDF metadata Title → cover page text heuristic.
    Returns empty string if extraction fails or yields nothing useful.
    """
    try:
        with pdfplumber.open(file_path) as pdf:
            # 1. PDF metadata Title field
            meta_title = _normalize_ocr_words((pdf.metadata or {}).get("Title", "").strip())
            if meta_title and 5 < len(meta_title) < 200:
                return meta_title

            # 2. First page text — take first meaningful lines as title
            if not pdf.pages:
                return ""
            text = _normalize_ocr_words((pdf.pages[0].extract_text() or "").strip())
            if not text:
                return ""

            lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
            title_parts: list[str] = []
            for line in lines[:10]:
                # Stop at contact/address info
                if any(sw in line.lower() for sw in _COVER_STOP_WORDS):
                    break
                # Skip single characters, page numbers, very long lines
                if len(line) < 3 or len(line) > 120:
                    continue
                # Stop if we've gathered enough (4+ parts or 120+ chars total so far)
                title_parts.append(line)
                if len(title_parts) >= 4 or sum(len(p) for p in title_parts) >= 120:
                    break

            if title_parts:
                return " ".join(title_parts)
    except Exception as e:
        logger.debug(f"PDF title extraction failed for {file_path}: {e}")
    return ""


def _resolve_document_title(source_file: str, file_path: Optional[str] = None) -> str:
    """
    Resolve the official document title using three-tier lookup:
    1. Manual mapping in document_titles.json (highest priority)
    2. Auto-extracted from PDF cover/metadata (when file_path provided)
    3. Cleaned-up filename (fallback)
    """
    global _DOC_TITLES_CACHE
    if _DOC_TITLES_CACHE is None:
        titles_path = Path(__file__).parent.parent.parent / "document_titles.json"
        _DOC_TITLES_CACHE = {}
        if titles_path.exists():
            try:
                import json as _json
                raw = _json.loads(titles_path.read_text(encoding="utf-8"))
                for fname, title in raw.items():
                    if fname.startswith("_"):
                        continue
                    stem = fname.lower()
                    if stem.endswith(".pdf"):
                        stem = stem[:-4]
                    _DOC_TITLES_CACHE[stem] = title
            except Exception as e:
                logger.warning(f"Could not load document_titles.json: {e}")

    stem = source_file.lower()
    if stem.endswith(".pdf"):
        stem = stem[:-4]

    # 1. Manual mapping
    manual = _DOC_TITLES_CACHE.get(stem) or _DOC_TITLES_CACHE.get(stem.replace("_", " "))
    if manual:
        return manual

    # 2. Auto-extract from PDF
    if file_path and str(file_path).lower().endswith(".pdf"):
        auto = _extract_pdf_title(str(file_path))
        if auto:
            logger.info(f"Auto-extracted title for '{source_file}': {auto}")
            _flag_title_for_review(source_file, auto)
            return auto

    # 3. Fallback: cleaned filename
    return source_file


class DocumentParser:
    """Parse documents from various formats (PDF, Excel, CSV)."""

    @staticmethod
    def _get_logical_page_number(page, physical_num: int) -> str:
        """Heuristic to extract printed page number from footer/header."""
        words = page.extract_words()
        if not words:
            return str(physical_num)

        words.sort(key=lambda w: w['bottom'], reverse=True)
        bottom_y = words[0]['bottom']
        bottom_words = [w for w in words if abs(bottom_y - w['bottom']) < 5]
        bottom_words.sort(key=lambda w: w['x0'])

        if bottom_words:
            last_word = bottom_words[-1]['text']
            match = re.search(r'\b(\d+)\b', last_word)
            if match:
                num = int(match.group(1))
                # Reject years (2000+), NIPs (very long), or zero — only accept real page nums
                if 1 <= num <= 999:
                    return match.group(1)
        return str(physical_num)

    @staticmethod
    @staticmethod
    def _normalize_ocr_numbers(text: str) -> str:
        """Fix OCR misreads in parenthesized article numbers, e.g. (lO) → (10)."""
        def fix_num(m):
            inner = m.group(1)
            fixed = inner.replace('l', '1').replace('I', '1').replace('O', '0')
            try:
                int(fixed)
                return f'({fixed})'
            except ValueError:
                return m.group(0)
        return re.sub(r'\(([lI\d][lIO\d]+)\)', fix_num, text)

    @staticmethod
    def _ocr_page(file_path: str, page_index: int) -> str:
        """Read one page as an image. Empty string if OCR is unavailable.

        Only called for pages pdfplumber found no text on. Rendering and
        recognising a page costs a second or two, so a document with a text
        layer never pays for this.
        """
        try:
            try:
                import pymupdf
            except ImportError:  # older releases only ship the fitz name
                import fitz as pymupdf
            import pytesseract
            from PIL import Image
        except ImportError:
            logger.warning("OCR requested but pymupdf/pytesseract are not installed")
            return ""

        try:
            with pymupdf.open(file_path) as document:
                page = document[page_index]
                # 300 dpi: below this tesseract starts losing the digits in
                # article numbers, which is exactly what the chunker reads.
                pixmap = page.get_pixmap(dpi=300)
                image = Image.frombytes(
                    "RGB", (pixmap.width, pixmap.height), pixmap.samples
                )
            return pytesseract.image_to_string(image, lang="ind+eng")
        except Exception as e:
            logger.warning(f"OCR failed on page {page_index + 1} of {file_path}: {e}")
            return ""

    def parse_pdf(file_path: str) -> str:
        """
        Extract text from PDF files using pdfplumber (preserves table structure).

        Pages with no text layer are read by OCR instead. Signed copies of the
        ITB regulations are scans — PER 20B and PER 20E carry no extractable
        text at all, and without this they index as one chunk holding nothing
        but page markers, so every question they cover is answered "tidak
        tersedia" while the file sits in the corpus looking loaded.

        Args:
            file_path: Path to PDF file

        Returns:
            Extracted text with page markers
        """
        try:
            text = ""
            ocr_pages = 0
            with pdfplumber.open(file_path) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    logical_page = DocumentParser._get_logical_page_number(page, page_num + 1)
                    text += f"\n--- Page {logical_page} ---\n"
                    page_text = page.extract_text()
                    if not (page_text or "").strip():
                        page_text = DocumentParser._ocr_page(file_path, page_num)
                        if page_text.strip():
                            ocr_pages += 1
                    if page_text:
                        page_text = DocumentParser._normalize_ocr_numbers(page_text)
                        text += _normalize_ocr_words(page_text) + "\n"
            if ocr_pages:
                logger.info(f"OCR recovered {ocr_pages} page(s) of {file_path}")
            logger.info(f"Successfully parsed PDF: {file_path}")
            return text
        except Exception as e:
            logger.error(f"Error parsing PDF {file_path}: {str(e)}")
            raise

    @staticmethod
    def parse_excel(file_path: str) -> str:
        """
        Extract text from Excel files.

        Args:
            file_path: Path to Excel file

        Returns:
            Extracted text with sheet markers
        """
        try:
            excel_file = pd.ExcelFile(file_path)
            text = ""
            for sheet_name in excel_file.sheet_names:
                df = pd.read_excel(file_path, sheet_name=sheet_name)
                text += f"\n--- Sheet: {sheet_name} ---\n"
                text += df.to_string(index=False)
                text += "\n"
            logger.info(f"Successfully parsed Excel: {file_path}")
            return text
        except Exception as e:
            logger.error(f"Error parsing Excel {file_path}: {str(e)}")
            raise

    @staticmethod
    def parse_csv(file_path: str) -> str:
        """
        Extract text from CSV files.

        Args:
            file_path: Path to CSV file

        Returns:
            Extracted text
        """
        try:
            df = pd.read_csv(file_path)
            text = df.to_string(index=False)
            logger.info(f"Successfully parsed CSV: {file_path}")
            return text
        except Exception as e:
            logger.error(f"Error parsing CSV {file_path}: {str(e)}")
            raise


_ENGLISH_STRUCTURE_WORDS = ("chapter", "article", "section", "part", "appendix",
                            "annex", "schedule", "paragraph", "clause")


def _looks_english(header: str | None) -> bool:
    """True when the nearest structural header is an English one."""
    return bool(header) and header.strip().lower().startswith(_ENGLISH_STRUCTURE_WORDS)


# The scanner reads these as digits inside a Pasal number. Confined to that
# one position, where a letter cannot be meant literally.
_OCR_DIGIT_LOOKALIKES = str.maketrans({"S": "5", "I": "1", "l": "1", "O": "0"})
# Case-insensitive on the word only: making the whole pattern case-insensitive
# would fold the lookalike class too and let "Pasal ini ..." match as "Pasal i".
_PASAL_HEADING_RE = re.compile(r"^(?i:Pasal)\s*([0-9SIlO]{1,3})\b")


def _normalise_pasal(line: str) -> str:
    """Canonical "Pasal N" from a heading the OCR mangled.

    PER 30/2026 scans run the word into its number and swap letters for
    digits — "Pasal1", "PasalS", "PasalSS" for 55, "PasalS3" for 53. A
    pattern demanding a space left 121 of that document's 347 chunks with no
    pasal at all, whole chapters among them, so pasal completeness could not
    gather an article's ayat from the regulation actually in force and its
    citations came out without an article number.

    Returns the line untouched when it is not a Pasal heading, which leaves
    Article and Section headings as they were.
    """
    match = _PASAL_HEADING_RE.match(line)
    if not match:
        return line
    number = match.group(1).translate(_OCR_DIGIT_LOOKALIKES)
    return f"Pasal {int(number)}" if number.isdigit() else line


class StructureAwareChunker:
    """
    Structure-aware token-based chunking.
    Tracks 'Bab', 'Pasal', and 'Ayat' headers to inject structural context into chunks.
    """

    def __init__(self, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP):
        self.chunk_size = chunk_size
        self.overlap = overlap
        # Regex patterns for Indonesian legal/academic documents
        # bab_pattern: match explicit keywords OR multi-char Roman-numeral section heads.
        # Requires {2,} for Roman-numeral-only headers to avoid matching single OCR letters
        # like "D.", "C.", "L." that appear in bullet lists.
        self.bab_pattern = re.compile(
            r"^(?i:Bab\s*[IVXLCDM]+|Bagian\s+[IVXLCDM\d\.]+|Lampiran\s+[IVXLCDM\d]+"
            r"|Ringkasan\s+.*|Prakata"
            # English equivalents, so English-language regulations get the same
            # structural context injected as the Indonesian ones.
            r"|Chapter\s+[IVXLCDM\d]+|Part\s+[IVXLCDM\d]+|Appendix\s+[IVXLCDM\d]+"
            r"|Annex\s+[IVXLCDM\d]+|Schedule\s+[IVXLCDM\d]+|Preface|Summary\s+.*)"
            r"|^[IVXLCDM]{2,}\.\s+[A-Z].*"
            r"|^[IVXLCDM]+\.\d+\s+[A-Z].*"
            r"|^\d+\.\d+\s+[A-Z].*"   # "2.2 Perencanaan..." (numbered subsections)
            r"|^\d+\.\s+[A-Z].*"       # "1. SEMESTER I..." (numbered main sections)
        )
        # force_bab_pattern: subset of bab_pattern used to trigger forced chunk splits.
        # Intentionally excludes `^\d+\.\s+[A-Z].*` (single-level numbered items like
        # "3. Lulus dengan Pujian...") because those are plain list items in many docs
        # (e.g. P3M), not real section boundaries. Only multi-level numbers (2.2, V.4)
        # and explicit Bab/Bagian/Lampiran keywords are strong enough to force a split.
        self.force_bab_pattern = re.compile(
            r"^(?i:Bab\s*[IVXLCDM]+|Bagian\s+[IVXLCDM\d\.]+|Lampiran\s+[IVXLCDM\d]+"
            r"|Ringkasan\s+.*|Prakata"
            r"|Chapter\s+[IVXLCDM\d]+|Part\s+[IVXLCDM\d]+|Appendix\s+[IVXLCDM\d]+"
            r"|Annex\s+[IVXLCDM\d]+|Schedule\s+[IVXLCDM\d]+)"
            r"|^[IVXLCDM]{2,}\.\s+[A-Z].*"
            r"|^[IVXLCDM]+\.\d+\s+[A-Z].*"
            r"|^\d+\.\d+\s+[A-Z].*"
        )
        # "Section" sits at the Pasal level: in English regulations an Article
        # or Section is the unit a citation points at, the way Pasal is here.
        self.pasal_pattern = re.compile(
            r"^(?:(?i:Pasal)\s*[0-9SIlO]{1,3}|(?i:Article|Section)\s+\d+)\b"
        )
        self.ayat_pattern = re.compile(
            r"(?i)^(Ayat\s+\d+|Paragraph\s+\d+|Clause\s+\d+|\(\d+\))"
        )
        self.page_pattern = re.compile(r"(?i)^---\s*Page\s+(\d+)\s*---")
        self.toc_pattern = re.compile(r"\.{3,}\s*\d+$")

    def chunk_text(self, text: str, metadata: Dict) -> List[Dict]:
        text = clean_text(text)
        lines = text.split("\n")

        # Build a clean document name from the source filename so it appears in
        # every chunk header — this lets BM25 match document-level terms (e.g.
        # "Program Magister") even when they don't appear in the chunk body.
        raw_source = metadata.get("source", "")
        source_name = Path(raw_source).stem if raw_source else ""
        source_name = source_name.replace("_", " ").strip()
        # Remove trailing copy-number suffix like " (2)"
        source_name = re.sub(r"\s*\(\d+\)\s*$", "", source_name).strip()

        chunks: List[Dict] = []
        current_chunk_data = []
        current_tokens = 0

        current_bab = ""
        current_pasal = ""
        current_ayat = ""
        current_page = ""
        expecting_bab_title = False

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Skip TOC
            if self.toc_pattern.search(line):
                continue

            if expecting_bab_title:
                expecting_bab_title = False
                if len(line) <= 120 and not self.page_pattern.match(line) and not self.pasal_pattern.match(line) and not self.ayat_pattern.match(line) and not self.force_bab_pattern.match(line):
                    old_bab = current_bab
                    current_bab = f"{current_bab} {line}"
                    current_chunk_data = [
                        (t[0], current_bab if t[1] == old_bab else t[1], t[2], t[3], t[4], t[5])
                        for t in current_chunk_data
                    ]

            # Track structure updates
            force_ayat_split = False
            force_bab_split = False
            if self.page_pattern.match(line):
                page_match = self.page_pattern.match(line)
                current_page = f"Halaman {page_match.group(1)}"
            else:
                if self.force_bab_pattern.match(line) and not line.rstrip().endswith('.') and not line.rstrip().endswith(';'):
                    _bab_line = re.sub(r"(?i)^(Bab)([IVXLCDM])", r"\1 \2", line)
                    _num_m = re.match(r'^([\d.]+)', _bab_line) if re.match(r'^\d+\.', _bab_line) else None
                    new_bab = ("Bagian " + _num_m.group(1).rstrip('.')) if _num_m else _bab_line
                    # Split at section boundary so each section gets its own chunk
                    # with the correct bab metadata (only when a previous bab exists).
                    if new_bab != current_bab and current_bab and current_chunk_data:
                        force_bab_split = True
                    current_bab = new_bab
                    expecting_bab_title = True
                    current_pasal = None
                    current_ayat = None
                elif self.pasal_pattern.match(line):
                    current_pasal = _normalise_pasal(line)
                    current_ayat = None
                elif self.ayat_pattern.match(line):
                    m = re.match(r'^(\(\d+\))', line)
                    if m:
                        # A bare "(1)" carries no language of its own. Label it to
                        # match the surrounding document so an English regulation
                        # doesn't end up citing "Article 5 > Ayat (1)".
                        unit = "Paragraph" if _looks_english(current_pasal or current_bab) else "Ayat"
                        new_ayat = f"{unit} {m.group(1)}"
                    elif re.match(r'^(Ayat|Paragraph|Clause)\s+\d+', line, re.IGNORECASE):
                        new_ayat = " ".join(line.split()[:2])
                    else:
                        new_ayat = line
                    # Force a clean split at each numbered ayat boundary so the
                    # new chunk starts exactly at this ayat (prevents metadata mismatch).
                    if new_ayat != current_ayat and current_chunk_data:
                        force_ayat_split = True
                    current_ayat = new_ayat

            line_tokens = count_tokens(line)

            if (current_tokens + line_tokens > self.chunk_size or force_ayat_split or force_bab_split) and current_chunk_data:
                # Build the chunk text
                chunk_text = "\n".join(d[0] for d in current_chunk_data)
                
                # The state of the chunk is the state of its first line
                start_state = current_chunk_data[0]
                chunk_bab, chunk_pasal, chunk_ayat, chunk_page = start_state[1:5]
                
                # Prepend structural context so LLM reads it
                structural_header = []
                if source_name: structural_header.append(source_name)
                if chunk_bab: structural_header.append(chunk_bab)
                if chunk_pasal: structural_header.append(chunk_pasal)
                if chunk_ayat: structural_header.append(chunk_ayat)
                if chunk_page: structural_header.append(chunk_page)
                
                if structural_header:
                    header_str = " - ".join(structural_header)
                    chunk_text = f"[Struktur Dokumen: {header_str}]\n{chunk_text}"

                # Update metadata — always set ALL structural fields so upsert
                # fully overwrites any stale values from a previous indexing run.
                chunk_meta = metadata.copy()
                chunk_meta["bab"] = chunk_bab or ""
                chunk_meta["pasal"] = chunk_pasal or ""
                chunk_meta["ayat"] = chunk_ayat or ""
                chunk_meta["page"] = chunk_page or ""

                chunks.append({
                    "text": chunk_text,
                    "tokens": current_tokens,
                    "metadata": chunk_meta,
                })

                # Section/ayat boundary: start fresh; token overflow: keep overlap.
                if force_ayat_split or force_bab_split:
                    current_chunk_data = []
                else:
                    overlap_count = self.overlap // 20
                    current_chunk_data = current_chunk_data[-overlap_count:] if overlap_count > 0 and len(current_chunk_data) > 1 else []

                current_chunk_data.append((line, current_bab, current_pasal, current_ayat, current_page, line_tokens))
                current_tokens = sum(d[5] for d in current_chunk_data)
            else:
                current_chunk_data.append((line, current_bab, current_pasal, current_ayat, current_page, line_tokens))
                current_tokens += line_tokens

        if current_chunk_data:
            chunk_text = "\n".join(d[0] for d in current_chunk_data)

            start_state = current_chunk_data[0]
            chunk_bab, chunk_pasal, chunk_ayat, chunk_page = start_state[1:5]

            structural_header = []
            if source_name: structural_header.append(source_name)
            if chunk_bab: structural_header.append(chunk_bab)
            if chunk_pasal: structural_header.append(chunk_pasal)
            if chunk_ayat: structural_header.append(chunk_ayat)
            if chunk_page: structural_header.append(chunk_page)
            
            if structural_header:
                header_str = " - ".join(structural_header)
                chunk_text = f"[Struktur Dokumen: {header_str}]\n{chunk_text}"

            chunk_meta = metadata.copy()
            chunk_meta["bab"] = chunk_bab or ""
            chunk_meta["pasal"] = chunk_pasal or ""
            chunk_meta["ayat"] = chunk_ayat or ""
            chunk_meta["page"] = chunk_page or ""

            chunks.append({
                "text": chunk_text,
                "tokens": current_tokens,
                "metadata": chunk_meta,
            })

        logger.info(f"Created {len(chunks)} chunks from document")
        return chunks


class DataIndexer:
    """
    Index documents into ChromaDB (vector search) and BM25 (lexical search).
    """

    def __init__(self):
        """Initialize indexer with ChromaDB client and BM25 components."""
        self.chroma_client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
        self.collection = None
        self._init_chromadb()

        self.bm25_corpus: List[str] = []
        self.bm25_metadata: List[Dict] = []
        self.bm25_index = None
        self._load_bm25_index()

    def _init_chromadb(self):
        """Initialize or get ChromaDB collection with configured embedding function."""
        try:
            device = EMBEDDING_DEVICE if EMBEDDING_DEVICE != "auto" else None
            emb_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
                model_name=EMBEDDING_MODEL_NAME,
                device=device,
            )
            self.collection = self.chroma_client.get_or_create_collection(
                name=CHROMA_COLLECTION_NAME,
                embedding_function=emb_fn,
                metadata={"hnsw:space": "cosine"},
            )
            logger.info(
                f"ChromaDB collection '{CHROMA_COLLECTION_NAME}' initialized with {EMBEDDING_MODEL_NAME}"
            )
        except Exception as e:
            logger.error(f"Error initializing ChromaDB: {str(e)}")
            raise

    def _load_bm25_index(self):
        """Load existing BM25 index from disk if available."""
        try:
            if BM25_INDEX_PATH.exists() and BM25_METADATA_PATH.exists():
                with open(BM25_INDEX_PATH, "rb") as f:
                    self.bm25_index = pickle.load(f)
                with open(BM25_METADATA_PATH, "rb") as f:
                    self.bm25_corpus, self.bm25_metadata = pickle.load(f)
                logger.info(f"Loaded existing BM25 index with {len(self.bm25_corpus)} documents")
        except Exception as e:
            logger.warning(f"Could not load BM25 index: {str(e)}")
            self.bm25_corpus = []
            self.bm25_metadata = []
            self.bm25_index = None

    def _save_bm25_index(self):
        """Persist BM25 index to disk."""
        try:
            BM25_INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
            with open(BM25_INDEX_PATH, "wb") as f:
                pickle.dump(self.bm25_index, f)
            with open(BM25_METADATA_PATH, "wb") as f:
                pickle.dump((self.bm25_corpus, self.bm25_metadata), f)
            logger.info("BM25 index saved to disk")
        except Exception as e:
            logger.error(f"Error saving BM25 index: {str(e)}")
            raise

    @log_execution_time
    def index_chunks(
        self,
        chunks: List[Dict],
        source_file: str,
        document_id: str = "",
        document_version: str = "",
        year: int = 0,
        category: str = "",
        file_path: Optional[str] = None,
    ) -> None:
        """
        Index chunks into both ChromaDB and BM25.

        Args:
            chunks: List of chunk dictionaries with text and metadata
            source_file: Name of the source file (used as identifier)
            document_id: PostgreSQL document UUID for provenance tracking
            document_version: Document version string
            year: Document publication year
            category: Document category
            file_path: Actual path to the file (used for PDF title auto-extraction)
        """
        doc_title = _resolve_document_title(source_file, file_path=file_path)

        try:
            ids, texts, metadatas = [], [], []

            for idx, chunk in enumerate(chunks):
                chunk_id = f"{source_file}_{idx}"
                ids.append(chunk_id)
                texts.append(chunk["text"])

                meta = chunk.get("metadata", {})
                meta["source"] = source_file
                meta["document_title"] = doc_title
                meta["chunk_id"] = idx
                meta["document_id"] = document_id
                meta["document_version"] = document_version
                meta["chunk_index"] = idx
                meta["year"] = year
                meta["category"] = category
                metadatas.append(meta)

                self.bm25_corpus.append(chunk["text"])
                self.bm25_metadata.append(meta)

            self.collection.upsert(ids=ids, documents=texts, metadatas=metadatas)

            if self.bm25_corpus:
                tokenized_corpus = [doc.lower().split() for doc in self.bm25_corpus]
                self.bm25_index = BM25Okapi(tokenized_corpus)

            self._save_bm25_index()
            logger.info(f"Indexed {len(chunks)} chunks from {source_file}")
        except Exception as e:
            logger.error(f"Error indexing chunks: {str(e)}")
            raise

    def delete_document(self, document_id: str) -> int:
        """
        Delete all chunks with the given document_id from ChromaDB and BM25.

        Args:
            document_id: PostgreSQL document UUID to delete

        Returns:
            Number of chunks deleted
        """
        if not document_id:
            return 0

        try:
            results = self.collection.get(where={"document_id": document_id})
            count = len(results.get("ids", []))

            if count > 0:
                self.collection.delete(where={"document_id": document_id})

                # Rebuild BM25 corpus without the deleted document
                new_corpus: List[str] = []
                new_metadata: List[Dict] = []
                for text, meta in zip(self.bm25_corpus, self.bm25_metadata):
                    if meta.get("document_id") != document_id:
                        new_corpus.append(text)
                        new_metadata.append(meta)

                self.bm25_corpus = new_corpus
                self.bm25_metadata = new_metadata

                if self.bm25_corpus:
                    tokenized_corpus = [doc.lower().split() for doc in self.bm25_corpus]
                    self.bm25_index = BM25Okapi(tokenized_corpus)
                else:
                    self.bm25_index = None

                self._save_bm25_index()
                logger.info(f"Deleted {count} chunks for document_id={document_id}")

            return count

        except Exception as e:
            logger.error(f"Error deleting document {document_id}: {str(e)}")
            raise

    def update_metadata(self, document_id: str, new_metadata: dict) -> int:
        """
        Update metadata for all chunks of a specific document in ChromaDB and BM25.
        Only fields provided in new_metadata will be updated.
        """
        if not document_id or not new_metadata:
            return 0
            
        try:
            results = self.collection.get(where={"document_id": document_id})
            ids = results.get("ids", [])
            if not ids:
                return 0
                
            old_metadatas = results.get("metadatas", [])
            updated_metadatas = []
            
            for meta in old_metadatas:
                meta_copy = meta.copy() if meta else {}
                for k, v in new_metadata.items():
                    if v is not None:
                        meta_copy[k] = v
                # ChromaDB does not accept None values in metadata — strip them out.
                meta_copy = {k: v for k, v in meta_copy.items() if v is not None}
                updated_metadatas.append(meta_copy)
                
            self.collection.update(ids=ids, metadatas=updated_metadatas)
            
            # Update BM25 metadata in memory
            for i, meta in enumerate(self.bm25_metadata):
                if meta.get("document_id") == document_id:
                    for k, v in new_metadata.items():
                        if v is not None:
                            self.bm25_metadata[i][k] = v
            self._save_bm25_index()
            
            logger.info(f"Updated metadata for {len(ids)} chunks of document_id={document_id}")
            return len(ids)
            
        except Exception as e:
            logger.error(f"Error updating metadata for document {document_id}: {str(e)}")
            raise

    def get_collection_size(self) -> int:
        """Return the current number of documents in the ChromaDB collection."""
        return self.collection.count()


@log_execution_time
def ingest_document(file_path: str, source_name: str, indexer: DataIndexer) -> Dict:
    """
    End-to-end document ingestion: parse → chunk → index.

    Args:
        file_path: Path to document file
        source_name: Human-readable source identifier
        indexer: DataIndexer instance

    Returns:
        Status dictionary with ingestion results
    """
    try:
        file_ext = Path(file_path).suffix.lower()

        if file_ext == ".pdf":
            text = DocumentParser.parse_pdf(file_path)
        elif file_ext in [".xlsx", ".xls"]:
            text = DocumentParser.parse_excel(file_path)
        elif file_ext == ".csv":
            text = DocumentParser.parse_csv(file_path)
        else:
            raise ValueError(f"Unsupported file format: {file_ext}")

        chunker = StructureAwareChunker(chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP)
        chunks = chunker.chunk_text(
            text=text,
            metadata={"source": source_name, "file_type": file_ext},
        )

        indexer.index_chunks(chunks, source_file=source_name, file_path=file_path)

        return {
            "status": "success",
            "source": source_name,
            "chunks_created": len(chunks),
            "total_documents": indexer.get_collection_size(),
        }
    except Exception as e:
        logger.error(f"Error ingesting document {file_path}: {str(e)}")
        return {"status": "error", "source": source_name, "error": str(e)}
