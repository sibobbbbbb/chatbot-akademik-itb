"""
Utility functions for the RAG Engine.
"""
import json
import logging
import time
from datetime import datetime
from functools import wraps
from pathlib import Path
from typing import Callable, Any, List, Dict


# ── Logging ──────────────────────────────────────────────────────────────────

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


# ── Decorators ────────────────────────────────────────────────────────────────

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


# ── Text Utilities ────────────────────────────────────────────────────────────

def clean_text(text: str) -> str:
    """
    Clean text by removing excessive whitespace and very short lines.

    Args:
        text: Raw text to clean

    Returns:
        Cleaned text
    """
    lines = text.split("\n")
    cleaned_lines = []
    for line in lines:
        cleaned_line = " ".join(line.split())
        if cleaned_line and len(cleaned_line) > 3:
            cleaned_lines.append(cleaned_line)
    return "\n".join(cleaned_lines)


def count_tokens(text: str) -> int:
    """
    Approximate token count using simple word splitting.

    Args:
        text: Text to count tokens for

    Returns:
        Approximate token count
    """
    return len(text.split())


# ── Trace / Debug ─────────────────────────────────────────────────────────────

def save_trace(
    query: str,
    retrieved_docs: List[Dict],
    reranked_docs: List[Dict],
    context: str,
    response: str,
) -> str:
    """
    Save the execution trace of a RAG query for debugging.

    Args:
        query: User's original query
        retrieved_docs: Documents retrieved by the hybrid search
        reranked_docs: Documents after re-ranking
        context: The exact text context sent to the LLM
        response: The final response from the LLM

    Returns:
        Path to the saved trace file, or empty string on failure
    """
    trace_dir = Path("traces")
    trace_dir.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_query = "".join([c if c.isalnum() else "_" for c in query])[:30]
    filename = f"trace_{timestamp}_{safe_query}.json"
    filepath = trace_dir / filename

    def _clean_docs(docs: List[Dict]) -> List[Dict]:
        cleaned = []
        for d in docs:
            score = d.get("rerank_score", d.get("score", d.get("rrf_score", 0)))
            snippet = d.get("text", "")
            if len(snippet) > 1500:
                snippet = snippet[:1500] + "..."
            cleaned.append({
                "source": d.get("source", d.get("metadata", {}).get("source", "Unknown")),
                "score": score,
                "text_snippet": snippet,
                "full_metadata": d.get("metadata", {}),
            })
        return cleaned

    trace_data = {
        "timestamp": datetime.now().isoformat(),
        "query": query,
        "retrieval_stage": {
            "total_retrieved": len(retrieved_docs),
            "documents": _clean_docs(retrieved_docs),
        },
        "reranking_stage": {
            "total_reranked": len(reranked_docs),
            "documents": _clean_docs(reranked_docs),
        },
        "llm_stage": {
            "context_length_chars": len(context),
            "context_text": context,
            "response": response,
        },
    }

    try:
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(trace_data, f, ensure_ascii=False, indent=2)
        logging.getLogger(__name__).info(f"RAG trace saved to {filepath}")
        return str(filepath)
    except Exception as e:
        logging.getLogger(__name__).error(f"Failed to save RAG trace: {e}")
        return ""
