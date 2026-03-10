"""
Re-Ranker Module: Use Cross-Encoder to re-rank hybrid search results
for better precision.
"""
import logging
from typing import List, Dict, Tuple
import torch
from sentence_transformers import CrossEncoder

from config import RERANKER_MODEL_NAME, RERANKER_DEVICE, TOP_K_RERANKED
from utils import setup_logging, log_execution_time

logger = setup_logging(__name__)


class ReRanker:
    """
    Re-rank candidate documents using a Cross-Encoder model
    to improve precision of retrieval.
    """
    
    def __init__(self, model_name: str = RERANKER_MODEL_NAME, device: str = RERANKER_DEVICE):
        """
        Initialize Cross-Encoder model.
        
        Args:
            model_name: HuggingFace model identifier
            device: Device to run model on (cuda/cpu)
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
        top_k: int = TOP_K_RERANKED
    ) -> List[Dict]:
        """
        Re-rank documents by scoring query-document pairs.
        
        Args:
            query: User query
            documents: List of candidate documents from hybrid retriever
            top_k: Number of top documents to return
            
        Returns:
            Top-k re-ranked documents with cross-encoder scores
        """
        if not documents:
            logger.warning("No documents to re-rank")
            return []
        
        try:
            # Prepare pairs for cross-encoder
            pairs = [[query, doc["text"]] for doc in documents]
            
            # Score all pairs
            scores = self.model.predict(pairs)
            
            # Attach scores to documents
            for i, doc in enumerate(documents):
                doc["rerank_score"] = float(scores[i])
            
            # Sort by re-rank score (descending)
            reranked = sorted(documents, key=lambda x: x["rerank_score"], reverse=True)
            
            # Return top-k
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
            Relevance score (higher is more relevant)
        """
        try:
            score = self.model.predict([[query, document]])
            return float(score[0])
        except Exception as e:
            logger.error(f"Error scoring pair: {str(e)}")
            return 0.0
