"""
Re-Ranker Module: Use a multilingual Cross-Encoder to re-rank hybrid search results
for higher precision on Indonesian academic documents.
"""
from typing import Dict, List

import torch
from sentence_transformers import CrossEncoder

from app.config import RERANKER_MODEL_NAME, RERANKER_DEVICE, TOP_K_RERANKED, RERANKER_MAX_CHARS, RERANKER_BATCH_SIZE
from app.utils import setup_logging, log_execution_time

logger = setup_logging(__name__)


class ReRanker:
    """
    Re-rank candidate documents using a Cross-Encoder model.

    Uses `mmarco-mMiniLMv2-L12-H384-v1` (multilingual) instead of the
    English-only `ms-marco-MiniLM-L-6-v2` to correctly score Indonesian text.
    """

    def __init__(
        self,
        model_name: str = RERANKER_MODEL_NAME,
        device: str = RERANKER_DEVICE,
    ):
        """
        Initialize Cross-Encoder model.

        Args:
            model_name: HuggingFace model identifier
            device: Device to run model on ('cuda', 'cpu', or 'auto')
        """
        try:
            selected_device = device
            if device == "auto":
                selected_device = "cuda" if torch.cuda.is_available() else "cpu"
            elif device == "cuda" and not torch.cuda.is_available():
                logger.warning("CUDA requested for re-ranker but not available. Falling back to CPU.")
                selected_device = "cpu"

            self.model = CrossEncoder(model_name, device=selected_device)
            self.model_name = model_name
            self.device = selected_device
            logger.info(f"Re-ranker model loaded: {model_name} (device={selected_device})")
        except Exception as e:
            logger.error(f"Error loading re-ranker model: {str(e)}")
            raise

    @log_execution_time
    def rerank(
        self,
        query: str,
        documents: List[Dict],
        top_k: int = TOP_K_RERANKED,
    ) -> List[Dict]:
        """
        Re-rank documents by scoring query-document pairs with the Cross-Encoder.

        Args:
            query: User query
            documents: Candidate documents from hybrid retriever
            top_k: Number of top documents to return

        Returns:
            Top-k re-ranked documents with cross-encoder scores attached
        """
        if not documents:
            logger.warning("No documents to re-rank")
            return []

        try:
            # Truncate each chunk before scoring — benchmark on CPU shows 200 chars
            # (≈30 words of content after the [Struktur Dokumen] header) is the
            # sweet spot: 2.1s vs 4.1s for 512 chars and 4.7s for full text.
            pairs = [[query, doc["text"][:RERANKER_MAX_CHARS]] for doc in documents]
            scores = self.model.predict(pairs, batch_size=RERANKER_BATCH_SIZE, show_progress_bar=False)

            for i, doc in enumerate(documents):
                doc["rerank_score"] = float(scores[i])

            reranked = sorted(documents, key=lambda x: x["rerank_score"], reverse=True)
            top_results = reranked[:top_k]

            logger.info(f"Re-ranked {len(documents)} documents, returning top {len(top_results)}")
            return top_results
        except Exception as e:
            logger.error(f"Error during re-ranking: {str(e)}")
            # Fallback: return original documents sorted by retrieval score
            return sorted(documents, key=lambda x: x.get("rrf_score", 0), reverse=True)[:top_k]

    def score_pair(self, query: str, document: str) -> float:
        """
        Score a single query-document pair.

        Args:
            query: Query text
            document: Document text

        Returns:
            Relevance score (higher = more relevant)
        """
        try:
            score = self.model.predict([[query, document]])
            return float(score[0])
        except Exception as e:
            logger.error(f"Error scoring pair: {str(e)}")
            return 0.0
