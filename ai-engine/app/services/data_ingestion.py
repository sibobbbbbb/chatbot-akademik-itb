"""
Data Ingestion Module: Extract, parse, chunk, and index documents.
"""
import logging
import pickle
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
                    text += f"\n--- Page {page_num + 1} ---\n"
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


class SemanticChunker:
    """
    Sentence-aware token-based chunking with overlap.
    Splits text at sentence boundaries then groups by token budget.
    """

    def __init__(self, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP):
        """
        Initialize chunker.

        Args:
            chunk_size: Target tokens per chunk
            overlap: Overlap tokens between consecutive chunks
        """
        self.chunk_size = chunk_size
        self.overlap = overlap

    def chunk_text(self, text: str, metadata: Dict) -> List[Dict]:
        """
        Chunk text into semantic segments with metadata.

        Args:
            text: Raw text to chunk
            metadata: Metadata to attach to each chunk (source, date, etc.)

        Returns:
            List of chunk dictionaries with text and metadata
        """
        text = clean_text(text)

        # Split at sentence boundaries for better semantic coherence
        sentences = (
            text.replace("! ", "!|||")
                .replace("? ", "?|||")
                .replace(". ", ".|||")
                .split("|||")
        )
        sentences = [s.strip() for s in sentences if s.strip()]

        chunks: List[Dict] = []
        current_chunk: List[str] = []
        current_tokens = 0

        for sentence in sentences:
            sentence_tokens = count_tokens(sentence)

            if current_tokens + sentence_tokens > self.chunk_size and current_chunk:
                chunk_text = " ".join(current_chunk)
                chunks.append({
                    "text": chunk_text,
                    "tokens": current_tokens,
                    "metadata": metadata.copy(),
                })
                # Keep last few sentences as overlap
                overlap_sentences = (
                    current_chunk[-(self.overlap // 10):]
                    if len(current_chunk) > 1 else []
                )
                current_chunk = overlap_sentences + [sentence]
                current_tokens = sum(count_tokens(s) for s in current_chunk)
            else:
                current_chunk.append(sentence)
                current_tokens += sentence_tokens

        if current_chunk:
            chunks.append({
                "text": " ".join(current_chunk),
                "tokens": current_tokens,
                "metadata": metadata.copy(),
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

        chunker = SemanticChunker(chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP)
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
