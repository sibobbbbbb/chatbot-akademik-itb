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
