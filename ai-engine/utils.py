"""
Utility functions for the RAG Engine.
"""
import logging
import time
from functools import wraps
from typing import Callable, Any

# Configure logging
def setup_logging(name: str, level: str = "INFO") -> logging.Logger:
    """Setup logger with formatting."""
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level))
    
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    
    return logger

# Timing decorator
def log_execution_time(func: Callable) -> Callable:
    """Decorator to log execution time of functions."""
    @wraps(func)
    def wrapper(*args, **kwargs) -> Any:
        logger = logging.getLogger(func.__module__)
        start_time = time.time()
        result = func(*args, **kwargs)
        elapsed_time = time.time() - start_time
        logger.info(f"{func.__name__} completed in {elapsed_time:.2f}s")
        return result
    return wrapper

# Text cleaning utilities
def clean_text(text: str) -> str:
    """
    Clean text by removing excessive whitespace and special characters.
    
    Args:
        text: Raw text to clean
        
    Returns:
        Cleaned text
    """
    # Remove multiple spaces
    text = " ".join(text.split())
    # Remove common header/footer patterns
    lines = text.split("\n")
    cleaned_lines = [
        line for line in lines
        if line.strip() and len(line.strip()) > 3
    ]
    return "\n".join(cleaned_lines)

# Token counter (approximate)
def count_tokens(text: str) -> int:
    """
    Approximate token count using simple word splitting.
    For accurate counting, use tiktoken, but this is a fallback.
    
    Args:
        text: Text to count tokens for
        
    Returns:
        Approximate token count
    """
    return len(text.split())

import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict

def save_trace(
    query: str, 
    retrieved_docs: List[Dict], 
    reranked_docs: List[Dict], 
    context: str, 
    response: str
) -> str:
    """
    Save the execution trace of a RAG query to help debug missing context errors.
    
    Args:
        query: User's original query
        retrieved_docs: Documents retrieved by the hybrid search
        reranked_docs: Documents after re-ranking
        context: The exact text context sent to the LLM
        response: The final response from the LLM
        
    Returns:
        Path to the saved trace file
    """
    trace_dir = Path("traces")
    trace_dir.mkdir(exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    # Clean query to be safe for filename (limit length)
    safe_query = "".join([c if c.isalnum() else "_" for c in query])[:30]
    filename = f"trace_{timestamp}_{safe_query}.json"
    filepath = trace_dir / filename
    
    # Strip heavy data from retrieved docs if necessary, but we want scores
    def clean_docs_for_trace(docs):
        cleaned = []
        for d in docs:
            # Determine which score to use. Prefer rerank_score if available.
            score = d.get("rerank_score", d.get("score", d.get("rrf_score", 0)))
            text_snippet = d.get("text", "")
            if len(text_snippet) > 1500:
                text_snippet = text_snippet[:1500] + "..."
            
            cleaned.append({
                "source": d.get("source", d.get("metadata", {}).get("source", "Unknown")),
                "score": score,
                "text_snippet": text_snippet,
                "full_metadata": d.get("metadata", {})
            })
        return cleaned

    trace_data = {
        "timestamp": datetime.now().isoformat(),
        "query": query,
        "retrieval_stage": {
            "total_retrieved": len(retrieved_docs),
            "documents": clean_docs_for_trace(retrieved_docs)
        },
        "reranking_stage": {
            "total_reranked": len(reranked_docs),
            "documents": clean_docs_for_trace(reranked_docs)
        },
        "llm_stage": {
            "context_length_chars": len(context),
            "context_text": context,
            "response": response
        }
    }
    
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(trace_data, f, ensure_ascii=False, indent=2)
        logging.getLogger(__name__).info(f"RAG trace saved to {filepath}")
        return str(filepath)
    except Exception as e:
        logging.getLogger(__name__).error(f"Failed to save RAG trace: {e}")
        return ""

