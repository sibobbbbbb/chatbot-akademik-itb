"""
Hybrid Retriever: Combine Vector Search (ChromaDB) and Lexical Search (BM25)
using Reciprocal Rank Fusion (RRF).
"""
import pickle
from typing import Dict, List, Optional, Tuple

import chromadb
from chromadb.utils import embedding_functions
from rank_bm25 import BM25Okapi

from app.config import (
    TOP_K_VECTOR, TOP_K_LEXICAL, CHROMA_PERSIST_DIR, CHROMA_COLLECTION_NAME,
    EMBEDDING_MODEL_NAME, EMBEDDING_DEVICE,
)
from app.utils import setup_logging, log_execution_time

logger = setup_logging(__name__)


class HybridRetriever:
    """
    Hybrid search combining dense Vector Search and sparse BM25 Lexical Search,
    fused using Reciprocal Rank Fusion (RRF).
    """

    def __init__(self, bm25_index_path: str, bm25_metadata_path: str):
        """
        Initialize hybrid retriever.

        Args:
            bm25_index_path: Path to serialized BM25 index
            bm25_metadata_path: Path to BM25 metadata pickle
        """
        self.chroma_client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
        self.collection = None
        self._init_chromadb()

        self.bm25_index = None
        self.bm25_corpus: List[str] = []
        self.bm25_metadata: List[Dict] = []
        self._load_bm25_index(bm25_index_path, bm25_metadata_path)
        self._profiles: Optional[Dict[str, Dict]] = None

    def _init_chromadb(self):
        """Load ChromaDB collection with configured embedding function."""
        try:
            device = EMBEDDING_DEVICE if EMBEDDING_DEVICE != "auto" else None
            emb_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
                model_name=EMBEDDING_MODEL_NAME,
                device=device,
            )
            self.collection = self.chroma_client.get_collection(
                name=CHROMA_COLLECTION_NAME,
                embedding_function=emb_fn,
            )
            logger.info("ChromaDB collection loaded for retrieval")
        except Exception as e:
            logger.warning(f"ChromaDB collection not found: {str(e)}")
            self.collection = None

    def _load_bm25_index(self, index_path: str, metadata_path: str):
        """Load BM25 index and metadata from disk."""
        try:
            with open(index_path, "rb") as f:
                self.bm25_index = pickle.load(f)
            with open(metadata_path, "rb") as f:
                self.bm25_corpus, self.bm25_metadata = pickle.load(f)
            logger.info(f"BM25 index loaded with {len(self.bm25_corpus)} documents")
        except Exception as e:
            logger.warning(f"Could not load BM25 index: {str(e)}")
            self.bm25_index = None

    @log_execution_time
    def vector_search(self, query: str, top_k: int = TOP_K_VECTOR) -> List[Dict]:
        """
        Dense vector search via ChromaDB cosine similarity.

        Args:
            query: User query string
            top_k: Number of results to return

        Returns:
            List of retrieved documents with similarity scores
        """
        if not self.collection:
            logger.warning("ChromaDB collection not initialized")
            return []

        try:
            results = self.collection.query(
                query_texts=[query],
                n_results=top_k,
                include=["documents", "metadatas", "distances"],
            )
            documents = []
            if results["documents"] and results["documents"][0]:
                for i, doc_text in enumerate(results["documents"][0]):
                    # Convert cosine distance to similarity
                    score = results["distances"][0][i] if results["distances"] else 0
                    similarity = 1 - score
                    metadata = results["metadatas"][0][i] if results["metadatas"] else {}
                    documents.append({
                        "text": doc_text,
                        "score": similarity,
                        "similarity_score": similarity,
                        "metadata": metadata,
                        "source": "vector",
                        "document_id": metadata.get("document_id", ""),
                        "document_version": metadata.get("document_version", ""),
                        "chunk_index": metadata.get("chunk_index", 0),
                        "document_name": metadata.get("source", ""),
                    })
            logger.info(f"Vector search retrieved {len(documents)} documents")
            return documents
        except Exception as e:
            logger.error(f"Error in vector search: {str(e)}")
            return []

    @log_execution_time
    def lexical_search(self, query: str, top_k: int = TOP_K_LEXICAL) -> List[Dict]:
        """
        Sparse BM25 lexical keyword search.

        Args:
            query: User query string
            top_k: Number of results to return

        Returns:
            List of retrieved documents with BM25 scores
        """
        if not self.bm25_index or not self.bm25_corpus:
            logger.warning("BM25 index not initialized")
            return []

        try:
            # Normalize "YYYY/YYYY" → "YYYY YYYY" so year ranges in queries match
            # document tokens where years are stored as separate whitespace-delimited tokens.
            import re as _re
            normalized = _re.sub(r'(\d{4})/(\d{4})', r'\1 \2', query.lower())
            # "cumlaude" → "cum laude" so BM25 exact-match finds document tokens "cum" and "laude"
            normalized = _re.sub(r'\bcumlaude\b', 'cum laude', normalized)
            tokenized_query = normalized.split()
            scores = self.bm25_index.get_scores(tokenized_query)
            top_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:top_k]

            documents = []
            for idx in top_indices:
                if scores[idx] > 0:
                    meta = self.bm25_metadata[idx]
                    documents.append({
                        "text": self.bm25_corpus[idx],
                        "score": float(scores[idx]),
                        "similarity_score": float(scores[idx]),
                        "metadata": meta,
                        "source": "lexical",
                        "document_id": meta.get("document_id", ""),
                        "document_version": meta.get("document_version", ""),
                        "chunk_index": meta.get("chunk_index", 0),
                        "document_name": meta.get("source", ""),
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
        k: int = 60,
    ) -> List[Dict]:
        """
        Merge vector and lexical results using Reciprocal Rank Fusion.
        RRF formula: score(d) = Σ 1 / (k + rank(d))

        Args:
            vector_docs: Results from vector search
            lexical_docs: Results from lexical search
            k: RRF constant (typically 60)

        Returns:
            Fused and sorted document list with RRF scores
        """
        rrf_scores: Dict[str, float] = {}
        document_map: Dict[str, Dict] = {}

        for rank, doc in enumerate(vector_docs, 1):
            key = doc["text"]
            rrf_scores[key] = rrf_scores.get(key, 0) + 1 / (k + rank)
            if key not in document_map:
                document_map[key] = doc.copy()

        for rank, doc in enumerate(lexical_docs, 1):
            key = doc["text"]
            rrf_scores[key] = rrf_scores.get(key, 0) + 1 / (k + rank)
            if key not in document_map:
                document_map[key] = doc.copy()

        fused = []
        for key, rrf_score in sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True):
            result = document_map[key].copy()
            result["rrf_score"] = rrf_score
            result["similarity_score"] = rrf_score
            fused.append(result)

        return fused

    def retrieve(
        self,
        query: str,
        top_k_vector: int = TOP_K_VECTOR,
        top_k_lexical: int = TOP_K_LEXICAL,
        metadata_filter: Optional[Dict] = None,
    ) -> List[Dict]:
        """
        Perform hybrid retrieval with RRF fusion.

        Args:
            query: User query
            top_k_vector: Top-K for vector search
            top_k_lexical: Top-K for lexical search
            metadata_filter: Optional metadata filter dict

        Returns:
            Fused and sorted list of documents
        """
        logger.info(f"Performing hybrid retrieval for query: '{query}'")

        vector_results = self.vector_search(query, top_k_vector)
        lexical_results = self.lexical_search(query, top_k_lexical)

        if metadata_filter:
            vector_results = self._filter_by_metadata(vector_results, metadata_filter)
            lexical_results = self._filter_by_metadata(lexical_results, metadata_filter)

        fused_results = self.reciprocal_rank_fusion(vector_results, lexical_results)
        logger.info(f"Hybrid retrieval returned {len(fused_results)} unique documents")
        return fused_results

    @staticmethod
    def _filter_by_metadata(documents: List[Dict], metadata_filter: Dict) -> List[Dict]:
        """Filter documents by metadata key-value pairs."""
        return [
            doc for doc in documents
            if all(doc.get("metadata", {}).get(k) == v for k, v in metadata_filter.items())
        ]

    def get_surrounding_context(self, source_name: str, chunk_index: int) -> Tuple[str, str]:
        """
        Fetch the previous and next chunk text for a given chunk index.
        In data_ingestion.py, chunk IDs are formatted as f"{source_file}_{idx}".
        """
        if not self.collection:
            return "", ""

        prev_id = f"{source_name}_{chunk_index - 1}"
        next_id = f"{source_name}_{chunk_index + 1}"
        
        try:
            results = self.collection.get(ids=[prev_id, next_id])
            prev_text = ""
            next_text = ""
            
            if results and results["ids"]:
                for i, doc_id in enumerate(results["ids"]):
                    if doc_id == prev_id and results["documents"]:
                        prev_text = results["documents"][i]
                    elif doc_id == next_id and results["documents"]:
                        next_text = results["documents"][i]
            
            return prev_text, next_text
        except Exception as e:
            logger.warning(f"Error fetching surrounding context: {e}")
            return "", ""

    def document_profiles(self) -> Dict[str, Dict]:
        """What each indexed document looks like structurally, read once.

        Returns {source: {"chapters": set of bab titles, "ayat_ratio": float}}.
        Callers use this to work out how documents relate to one another
        without being told about any of them in advance.
        """
        if self._profiles is None:
            profiles: Dict[str, Dict] = {}
            try:
                results = self.collection.get(include=["metadatas"]) if self.collection else {}
                for meta in (results.get("metadatas") or []):
                    meta = meta or {}
                    source = meta.get("source") or ""
                    if not source:
                        continue
                    entry = profiles.setdefault(
                        source, {"chapters": set(), "_total": 0, "_with_ayat": 0}
                    )
                    entry["_total"] += 1
                    bab = (meta.get("bab") or "").strip().lower()
                    if bab:
                        entry["chapters"].add(bab)
                    if (meta.get("ayat") or "").strip():
                        entry["_with_ayat"] += 1
                for entry in profiles.values():
                    total = entry.pop("_total") or 1
                    entry["ayat_ratio"] = entry.pop("_with_ayat") / total
            except Exception as e:
                logger.warning(f"Could not profile indexed documents: {str(e)}")
                profiles = {}
            self._profiles = profiles
        return self._profiles

    def get_chunks_by_bab(self, source: str, bab: str) -> List[Dict]:
        """Fetch every chunk of one chapter of a document, ignoring search rank.

        Rules written once per programme level sit in consecutive articles of
        the same chapter, and ranking will not surface the later ones from a
        question that names no level — the Sarjana graduation-predicate article
        sits around rank 92 for "how do I get cum laude". Reading the chapter
        by metadata sidesteps ranking entirely.
        """
        if not self.collection or not source or not bab:
            return []

        try:
            results = self.collection.get(
                where={"$and": [{"source": source}, {"bab": bab}]},
                include=["documents", "metadatas"],
            )
            chunks = []
            if results and results["documents"]:
                for i, doc_text in enumerate(results["documents"]):
                    meta = results["metadatas"][i] if results["metadatas"] else {}
                    chunks.append({
                        "text": doc_text,
                        "metadata": meta,
                        "document_id": meta.get("document_id", ""),
                        "document_name": meta.get("source", ""),
                        "document_version": meta.get("document_version", ""),
                        "chunk_index": meta.get("chunk_index", 0),
                        "score": 0.0,
                        "similarity_score": 0.0,
                        "source": "level-coverage",
                    })
            return chunks
        except Exception as e:
            logger.error(f"Error fetching chunks by bab: {str(e)}")
            return []

    def get_chunks_by_pasal(self, source: str, pasal: str) -> List[Dict]:
        """Fetch all chunks for a specific pasal in a document, regardless of search rank."""
        if not self.collection or not source or not pasal:
            return []
            
        try:
            results = self.collection.get(
                where={"$and": [{"source": source}, {"pasal": pasal}]},
                include=["documents", "metadatas"]
            )
            
            chunks = []
            if results and results["documents"]:
                for i, doc_text in enumerate(results["documents"]):
                    meta = results["metadatas"][i] if results["metadatas"] else {}
                    chunks.append({
                        "text": doc_text,
                        "metadata": meta,
                        "document_id": meta.get("document_id", ""),
                        "chunk_index": meta.get("chunk_index", 0),
                        "source": "completeness"
                    })
            
            return chunks
        except Exception as e:
            logger.warning(f"Error fetching pasal chunks: {e}")
            return []
