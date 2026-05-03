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
                return match.group(1)
        return str(physical_num)

    @staticmethod
    def parse_pdf(file_path: str) -> str:
        """
        Extract text from PDF files using pdfplumber (preserves table structure).

        Args:
            file_path: Path to PDF file

        Returns:
            Extracted text with page markers
        """
        try:
            text = ""
            with pdfplumber.open(file_path) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    logical_page = DocumentParser._get_logical_page_number(page, page_num + 1)
                    text += f"\n--- Page {logical_page} ---\n"
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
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


class StructureAwareChunker:
    """
    Structure-aware token-based chunking.
    Tracks 'Bab', 'Pasal', and 'Ayat' headers to inject structural context into chunks.
    """

    def __init__(self, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP):
        self.chunk_size = chunk_size
        self.overlap = overlap
        # Regex patterns for Indonesian legal/academic documents
        self.bab_pattern = re.compile(r"^(?i:Bab\s+[IVXLCDM]+|Bagian\s+[IVXLCDM\d\.]+|Ringkasan\s+.*|Prakata)|^[IVXLCDM]+\.\s+[A-Z].*|^[IVXLCDM]+\.\d+\s+[A-Z].*")
        self.pasal_pattern = re.compile(r"(?i)^(Pasal\s+\d+)")
        self.ayat_pattern = re.compile(r"(?i)^(Ayat\s+\d+|\(\d+\))")
        self.page_pattern = re.compile(r"(?i)^---\s*Page\s+(\d+)\s*---")
        self.toc_pattern = re.compile(r"\.{3,}\s*\d+$")

    def chunk_text(self, text: str, metadata: Dict) -> List[Dict]:
        text = clean_text(text)
        lines = text.split("\n")

        chunks: List[Dict] = []
        current_chunk_lines: List[str] = []
        current_tokens = 0
        
        current_bab = ""
        current_pasal = ""
        current_ayat = ""
        current_page = ""

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Update structural state
            # Skip TOC lines (usually contain many dots like '....')
            is_toc = "...." in line or "...." in line or re.search(r"\.{3,}\s*\d+$", line)
            
            page_match = self.page_pattern.match(line)
            if page_match:
                current_page = f"Halaman {page_match.group(1)}"
            elif not is_toc and self.bab_pattern.match(line):
                current_bab = re.sub(r"\s*\.+\s*\d*$", "", line).strip()
                current_pasal = ""
                current_ayat = ""
            elif not is_toc and self.pasal_pattern.match(line):
                current_pasal = re.sub(r"\s*\.+\s*\d*$", "", line).strip()
                current_ayat = ""
            elif not is_toc and self.ayat_pattern.match(line):
                # Format (1) as Ayat (1)
                clean_ayat = re.sub(r"\s*\.+\s*\d*$", "", line).strip()
                if clean_ayat.startswith("(") and clean_ayat.endswith(")"):
                    current_ayat = f"Ayat {clean_ayat}"
                else:
                    current_ayat = clean_ayat

            line_tokens = count_tokens(line)

        current_chunk_data = []
        current_tokens = 0

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Skip TOC
            if self.toc_pattern.search(line):
                continue

            # Track structure updates
            if self.page_pattern.match(line):
                page_match = self.page_pattern.match(line)
                current_page = f"Halaman {page_match.group(1)}"
            else:
                if self.bab_pattern.match(line):
                    current_bab = line
                    current_pasal = None
                    current_ayat = None
                elif self.pasal_pattern.match(line):
                    current_pasal = line
                    current_ayat = None
                elif self.ayat_pattern.match(line):
                    clean_ayat = line.split(" ")[0] if line.startswith("(") else line
                    if clean_ayat.startswith("(") and clean_ayat.endswith(")"):
                        current_ayat = f"Ayat {clean_ayat}"
                    else:
                        current_ayat = clean_ayat

            line_tokens = count_tokens(line)

            if current_tokens + line_tokens > self.chunk_size and current_chunk_data:
                # Build the chunk text
                chunk_text = "\n".join(d[0] for d in current_chunk_data)
                
                # The state of the chunk is the state of its first line
                start_state = current_chunk_data[0]
                chunk_bab, chunk_pasal, chunk_ayat, chunk_page = start_state[1:5]
                
                # Prepend structural context so LLM reads it
                structural_header = []
                if chunk_bab: structural_header.append(chunk_bab)
                if chunk_pasal: structural_header.append(chunk_pasal)
                if chunk_ayat: structural_header.append(chunk_ayat)
                if chunk_page: structural_header.append(chunk_page)
                
                if structural_header:
                    header_str = " - ".join(structural_header)
                    chunk_text = f"[Struktur Dokumen: {header_str}]\n{chunk_text}"

                # Update metadata
                chunk_meta = metadata.copy()
                if chunk_bab: chunk_meta["bab"] = chunk_bab
                if chunk_pasal: chunk_meta["pasal"] = chunk_pasal
                if chunk_ayat: chunk_meta["ayat"] = chunk_ayat
                if chunk_page: chunk_meta["page"] = chunk_page

                chunks.append({
                    "text": chunk_text,
                    "tokens": current_tokens,
                    "metadata": chunk_meta,
                })

                # Overlap: keep the last few lines
                overlap_count = self.overlap // 20
                if len(current_chunk_data) > 1:
                    current_chunk_data = current_chunk_data[-overlap_count:] if overlap_count > 0 else []
                else:
                    current_chunk_data = []
                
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
            if chunk_bab: structural_header.append(chunk_bab)
            if chunk_pasal: structural_header.append(chunk_pasal)
            if chunk_ayat: structural_header.append(chunk_ayat)
            if chunk_page: structural_header.append(chunk_page)
            
            if structural_header:
                header_str = " - ".join(structural_header)
                chunk_text = f"[Struktur Dokumen: {header_str}]\n{chunk_text}"

            chunk_meta = metadata.copy()
            if chunk_bab: chunk_meta["bab"] = chunk_bab
            if chunk_pasal: chunk_meta["pasal"] = chunk_pasal
            if chunk_ayat: chunk_meta["ayat"] = chunk_ayat
            if chunk_page: chunk_meta["page"] = chunk_page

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
        """
        try:
            ids, texts, metadatas = [], [], []

            for idx, chunk in enumerate(chunks):
                chunk_id = f"{source_file}_{idx}"
                ids.append(chunk_id)
                texts.append(chunk["text"])

                meta = chunk.get("metadata", {})
                meta["source"] = source_file
                meta["chunk_id"] = idx
                meta["document_id"] = document_id
                meta["document_version"] = document_version
                meta["chunk_index"] = idx
                meta["year"] = year
                meta["category"] = category
                metadatas.append(meta)

                self.bm25_corpus.append(chunk["text"])
                self.bm25_metadata.append(meta)

            self.collection.add(ids=ids, documents=texts, metadatas=metadatas)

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

        indexer.index_chunks(chunks, source_file=source_name)

        return {
            "status": "success",
            "source": source_name,
            "chunks_created": len(chunks),
            "total_documents": indexer.get_collection_size(),
        }
    except Exception as e:
        logger.error(f"Error ingesting document {file_path}: {str(e)}")
        return {"status": "error", "source": source_name, "error": str(e)}
