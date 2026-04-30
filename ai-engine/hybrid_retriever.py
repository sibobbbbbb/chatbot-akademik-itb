"""
Hybrid Retriever: Combine Vector Search (ChromaDB) and Lexical Search (BM25)
using Reciprocal Rank Fusion (RRF).
"""
import logging
from typing import List, Dict, Optional, Tuple
import chromadb
from chromadb.utils import embedding_functions
from rank_bm25 import BM25Okapi
import pickle

from config import (
    TOP_K_VECTOR, TOP_K_LEXICAL, CHROMA_PERSIST_DIR, CHROMA_COLLECTION_NAME,
    EMBEDDING_MODEL_NAME, EMBEDDING_DEVICE
)
from utils import setup_logging, log_execution_time

logger = setup_logging(__name__)


class HybridRetriever:
    """
    Hybrid search combining Vector and Lexical search with RRF fusion.
    """
    
    def __init__(self, bm25_index_path: str, bm25_metadata_path: str):
        """
        Initialize hybrid retriever.
        
        Args:
            bm25_index_path: Path to serialized BM25 index
            bm25_metadata_path: Path to BM25 metadata
        """
        # Initialize ChromaDB
        self.chroma_client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
        self.collection = None
        self._init_chromadb()
        
        # Load BM25 index
        self.bm25_index = None
        self.bm25_corpus = []
        self.bm25_metadata = []
        self._load_bm25_index(bm25_index_path, bm25_metadata_path)
    
    def _init_chromadb(self):
        """Initialize ChromaDB collection."""
        try:
            device = EMBEDDING_DEVICE if EMBEDDING_DEVICE != "auto" else None
            emb_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
                model_name=EMBEDDING_MODEL_NAME,
                device=device
            )
            self.collection = self.chroma_client.get_collection(
                name=CHROMA_COLLECTION_NAME,
                embedding_function=emb_fn
            )
            logger.info("ChromaDB collection loaded for retrieval")
        except Exception as e:
            logger.warning(f"ChromaDB collection not found: {str(e)}")
            self.collection = None
    
    def _load_bm25_index(self, index_path: str, metadata_path: str):
        """Load BM25 index from disk."""
        try:
            with open(index_path, 'rb') as f:
                self.bm25_index = pickle.load(f)
            with open(metadata_path, 'rb') as f:
                self.bm25_corpus, self.bm25_metadata = pickle.load(f)
            logger.info(f"BM25 index loaded with {len(self.bm25_corpus)} documents")
        except Exception as e:
            logger.warning(f"Could not load BM25 index: {str(e)}")
            self.bm25_index = None
    
    @log_execution_time
    def vector_search(self, query: str, top_k: int = TOP_K_VECTOR) -> List[Dict]:
        """
        Search using ChromaDB vector similarity.
        
        Args:
            query: User query
            top_k: Number of top results to return
            
        Returns:
            List of retrieved documents with scores
        """
        if not self.collection:
            logger.warning("ChromaDB collection not initialized")
            return []
        
        try:
            results = self.collection.query(
                query_texts=[query],
                n_results=top_k
            )
            
            documents = []
            if results["documents"] and results["documents"][0]:
                for i, doc_text in enumerate(results["documents"][0]):
                    score = results["distances"][0][i] if results["distances"] else 0
                    # Convert distance to similarity (1 - distance for cosine)
                    similarity = 1 - score
                    metadata = results["metadatas"][0][i] if results["metadatas"] else {}
                    
                    documents.append({
                        "text": doc_text,
                        "score": similarity,
                        "metadata": metadata,
                        "source": "vector"
                    })
            
            logger.info(f"Vector search retrieved {len(documents)} documents")
            return documents
        except Exception as e:
            logger.error(f"Error in vector search: {str(e)}")
            return []
    
    @log_execution_time
    def lexical_search(self, query: str, top_k: int = TOP_K_LEXICAL) -> List[Dict]:
        """
        Search using BM25 lexical matching.
        
        Args:
            query: User query
            top_k: Number of top results to return
            
        Returns:
            List of retrieved documents with scores
        """
        if not self.bm25_index or not self.bm25_corpus:
            logger.warning("BM25 index not initialized")
            return []
        
        try:
            # Tokenize query
            tokenized_query = query.lower().split()
            
            # Get BM25 scores
            scores = self.bm25_index.get_scores(tokenized_query)
            
            # Get top-k indices
            top_indices = sorted(
                range(len(scores)),
                key=lambda i: scores[i],
                reverse=True
            )[:top_k]
            
            documents = []
            for idx in top_indices:
                if scores[idx] > 0:  # Only include positive scores
                    documents.append({
                        "text": self.bm25_corpus[idx],
                        "score": scores[idx],
                        "metadata": self.bm25_metadata[idx],
                        "source": "lexical"
                    })
            
            logger.info(f"Lexical search retrieved {len(documents)} documents")
            return documents
        except Exception as e:
            logger.error(f"Error in lexical search: {str(e)}")
            return []
    
    @staticmethod
    def reciprocal_rank_fusion(
        vector_docs: List[Dict],
        lexical_docs: List[Dict],
        k: int = 60
    ) -> List[Dict]:
        """
        Combine vector and lexical search results using RRF.
        RRF formula: score = sum(1 / (k + rank))
        
        Args:
            vector_docs: Results from vector search
            lexical_docs: Results from lexical search
            k: Parameter for RRF (typically 60)
            
        Returns:
            Merged documents with RRF scores, sorted descending
        """
        rrf_scores = {}
        document_map = {}  # Store full document data
        
        # Process vector search results
        for rank, doc in enumerate(vector_docs, 1):
            doc_text = doc["text"]
            rrf_scores[doc_text] = rrf_scores.get(doc_text, 0) + 1 / (k + rank)
            if doc_text not in document_map:
                document_map[doc_text] = doc.copy()
        
        # Process lexical search results
        for rank, doc in enumerate(lexical_docs, 1):
            doc_text = doc["text"]
            rrf_scores[doc_text] = rrf_scores.get(doc_text, 0) + 1 / (k + rank)
            if doc_text not in document_map:
                document_map[doc_text] = doc.copy()
        
        # Sort by RRF score
        fused_results = []
        for doc_text, rrf_score in sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True):
            result = document_map[doc_text].copy()
            result["rrf_score"] = rrf_score
            fused_results.append(result)
        
        return fused_results
    
    def retrieve(
        self,
        query: str,
        top_k_vector: int = TOP_K_VECTOR,
        top_k_lexical: int = TOP_K_LEXICAL,
        metadata_filter: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Perform hybrid retrieval with RRF fusion.
        
        Args:
            query: User query
            top_k_vector: Top-K for vector search
            top_k_lexical: Top-K for lexical search
            metadata_filter: Optional metadata filters
            
        Returns:
            Fused and sorted list of documents
        """
        logger.info(f"Performing hybrid retrieval for query: '{query}'")
        
        # Perform both searches
        vector_results = self.vector_search(query, top_k_vector)
        lexical_results = self.lexical_search(query, top_k_lexical)
        
        # Apply metadata filtering if provided
        if metadata_filter:
            vector_results = self._filter_by_metadata(vector_results, metadata_filter)
            lexical_results = self._filter_by_metadata(lexical_results, metadata_filter)
        
        # Fuse results using RRF
        fused_results = self.reciprocal_rank_fusion(vector_results, lexical_results)
        
        logger.info(f"Hybrid retrieval returned {len(fused_results)} unique documents")
        return fused_results
    
    @staticmethod
    def _filter_by_metadata(documents: List[Dict], metadata_filter: Dict) -> List[Dict]:
        """
        Filter documents by metadata.
        
        Args:
            documents: List of documents
            metadata_filter: Filter criteria (e.g., {"source": "document.pdf"})
            
        Returns:
            Filtered documents
        """
        filtered = []
        for doc in documents:
            metadata = doc.get("metadata", {})
            if all(metadata.get(k) == v for k, v in metadata_filter.items()):
                filtered.append(doc)
        return filtered
