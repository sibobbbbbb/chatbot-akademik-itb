"""
Data Ingestion Module: Extract, parse, chunk, and index documents.
"""
import logging
import pickle
from typing import List, Dict, Tuple, Optional
from pathlib import Path
import pandas as pd
import pdfplumber

from rank_bm25 import BM25Okapi
import chromadb
from chromadb.utils import embedding_functions

from config import (
    CHUNK_SIZE, CHUNK_OVERLAP, BM25_INDEX_PATH, BM25_METADATA_PATH,
    CHROMA_PERSIST_DIR, CHROMA_COLLECTION_NAME, EMBEDDING_MODEL_NAME,
    EMBEDDING_DEVICE, UPLOAD_DIR
)
from utils import setup_logging, log_execution_time, clean_text, count_tokens

logger = setup_logging(__name__)


class DocumentParser:
    """Parse documents from various formats (PDF, Excel, CSV)."""
    
    @staticmethod
    def parse_pdf(file_path: str) -> str:
        """
        Extract text from PDF files.
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Extracted text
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
            Extracted text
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
    Implement semantic chunking strategy with overlap.
    Uses token-based chunking approximation.
    """
    
    def __init__(self, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP):
        """
        Initialize chunker.
        
        Args:
            chunk_size: Target tokens per chunk
            overlap: Overlap tokens between chunks
        """
        self.chunk_size = chunk_size
        self.overlap = overlap
    
    def chunk_text(self, text: str, metadata: Dict) -> List[Dict]:
        """
        Chunk text into semantic segments with metadata.
        
        Args:
            text: Raw text to chunk
            metadata: Metadata to attach to chunks (source, date, etc.)
            
        Returns:
            List of chunk dictionaries with text and metadata
        """
        # Clean text
        text = clean_text(text)
        
        # Split by sentences first for better semantic boundaries
        sentences = text.replace("! ", "!|||").replace("? ", "?|||").replace(". ", ".|||").split("|||")
        sentences = [s.strip() for s in sentences if s.strip()]
        
        chunks = []
        current_chunk = []
        current_tokens = 0
        
        for sentence in sentences:
            sentence_tokens = count_tokens(sentence)
            
            # If adding this sentence exceeds chunk size, save current chunk
            if current_tokens + sentence_tokens > self.chunk_size and current_chunk:
                chunk_text = " ".join(current_chunk)
                chunks.append({
                    "text": chunk_text,
                    "tokens": current_tokens,
                    "metadata": metadata.copy()
                })
                
                # Keep last few sentences for overlap
                overlap_sentences = current_chunk[-(self.overlap // 10):] if len(current_chunk) > 1 else []
                current_chunk = overlap_sentences + [sentence]
                current_tokens = sum(count_tokens(s) for s in current_chunk)
            else:
                current_chunk.append(sentence)
                current_tokens += sentence_tokens
        
        # Add remaining chunk
        if current_chunk:
            chunk_text = " ".join(current_chunk)
            chunks.append({
                "text": chunk_text,
                "tokens": current_tokens,
                "metadata": metadata.copy()
            })
        
        logger.info(f"Created {len(chunks)} chunks from document")
        return chunks


class DataIndexer:
    """
    Index documents into ChromaDB (vector) and BM25 (lexical) indices.
    """
    
    def __init__(self):
        """Initialize indexer with ChromaDB client and BM25 components."""
        # Initialize ChromaDB client (persistent)
        self.chroma_client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
        self.collection = None
        self._init_chromadb()
        
        # BM25 components
        self.bm25_corpus = []  # List of chunked texts
        self.bm25_metadata = []  # List of metadata for each chunk
        self.bm25_index = None
        self._load_bm25_index()
    
    def _init_chromadb(self):
        """Initialize or get ChromaDB collection."""
        try:
            # Initialize configured embedding function
            device = EMBEDDING_DEVICE if EMBEDDING_DEVICE != "auto" else None
            emb_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
                model_name=EMBEDDING_MODEL_NAME,
                device=device
            )
            
            self.collection = self.chroma_client.get_or_create_collection(
                name=CHROMA_COLLECTION_NAME,
                embedding_function=emb_fn,
                metadata={"hnsw:space": "cosine"}
            )
            logger.info(f"ChromaDB collection '{CHROMA_COLLECTION_NAME}' initialized with {EMBEDDING_MODEL_NAME}")
        except Exception as e:
            logger.error(f"Error initializing ChromaDB: {str(e)}")
            raise
    
    def _load_bm25_index(self):
        """Load existing BM25 index from disk if available."""
        try:
            if BM25_INDEX_PATH.exists() and BM25_METADATA_PATH.exists():
                with open(BM25_INDEX_PATH, 'rb') as f:
                    self.bm25_index = pickle.load(f)
                with open(BM25_METADATA_PATH, 'rb') as f:
                    self.bm25_corpus, self.bm25_metadata = pickle.load(f)
                logger.info(f"Loaded existing BM25 index with {len(self.bm25_corpus)} documents")
        except Exception as e:
            logger.warning(f"Could not load BM25 index: {str(e)}")
            self.bm25_corpus = []
            self.bm25_metadata = []
            self.bm25_index = None
    
    def _save_bm25_index(self):
        """Save BM25 index to disk."""
        try:
            BM25_INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
            with open(BM25_INDEX_PATH, 'wb') as f:
                pickle.dump(self.bm25_index, f)
            with open(BM25_METADATA_PATH, 'wb') as f:
                pickle.dump((self.bm25_corpus, self.bm25_metadata), f)
            logger.info("BM25 index saved to disk")
        except Exception as e:
            logger.error(f"Error saving BM25 index: {str(e)}")
            raise
    
    @log_execution_time
    def index_chunks(self, chunks: List[Dict], source_file: str) -> None:
        """
        Index chunks into both ChromaDB and BM25.
        
        Args:
            chunks: List of chunk dictionaries with text and metadata
            source_file: Name of source file
        """
        try:
            # Prepare data for ChromaDB
            ids = []
            texts = []
            metadatas = []
            
            for idx, chunk in enumerate(chunks):
                chunk_id = f"{source_file}_{idx}"
                ids.append(chunk_id)
                texts.append(chunk["text"])
                
                # Prepare metadata
                meta = chunk.get("metadata", {})
                meta["source"] = source_file
                meta["chunk_id"] = idx
                metadatas.append(meta)
                
                # Add to BM25
                self.bm25_corpus.append(chunk["text"])
                self.bm25_metadata.append(meta)
            
            # Index into ChromaDB
            self.collection.add(
                ids=ids,
                documents=texts,
                metadatas=metadatas
            )
            
            # Rebuild BM25 index
            if self.bm25_corpus:
                tokenized_corpus = [doc.lower().split() for doc in self.bm25_corpus]
                self.bm25_index = BM25Okapi(tokenized_corpus)
            
            # Save indices
            self._save_bm25_index()
            
            logger.info(f"Indexed {len(chunks)} chunks from {source_file}")
        except Exception as e:
            logger.error(f"Error indexing chunks: {str(e)}")
            raise
    
    def get_collection_size(self) -> int:
        """Get current number of documents in collection."""
        return self.collection.count()


@log_execution_time
def ingest_document(file_path: str, source_name: str, indexer: DataIndexer) -> Dict:
    """
    Main function to ingest a document end-to-end.
    
    Args:
        file_path: Path to document file
        source_name: Source identifier
        indexer: DataIndexer instance
        
    Returns:
        Status dictionary
    """
    try:
        # Determine file type and parse
        file_ext = Path(file_path).suffix.lower()
        
        if file_ext == ".pdf":
            text = DocumentParser.parse_pdf(file_path)
        elif file_ext in [".xlsx", ".xls"]:
            text = DocumentParser.parse_excel(file_path)
        elif file_ext == ".csv":
            text = DocumentParser.parse_csv(file_path)
        else:
            raise ValueError(f"Unsupported file format: {file_ext}")
        
        # Chunk the document
        chunker = SemanticChunker(chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP)
        chunks = chunker.chunk_text(
            text=text,
            metadata={"source": source_name, "file_type": file_ext}
        )
        
        # Index chunks
        indexer.index_chunks(chunks, source_file=source_name)
        
        return {
            "status": "success",
            "source": source_name,
            "chunks_created": len(chunks),
            "total_documents": indexer.get_collection_size()
        }
    except Exception as e:
        logger.error(f"Error ingesting document {file_path}: {str(e)}")
        return {
            "status": "error",
            "source": source_name,
            "error": str(e)
        }
