"""
Rate limiting utilities for Bentong Ginger RAG Corpus
"""

import time
from typing import Callable, Any
import logging

logger = logging.getLogger(__name__)

class ExponentialBackoff:
    """Exponential backoff with jitter for API rate limiting"""
    
    def __init__(self, base_delay: float = 1.0, max_delay: float = 60.0, max_retries: int = 3):
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.max_retries = max_retries
        self.last_request_time = 0
    
    def wait(self):
        """Basic rate limiting wait"""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        if time_since_last < self.base_delay:
            time.sleep(self.base_delay - time_since_last)
        self.last_request_time = time.time()
    
    def retry_with_backoff(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function with exponential backoff retry"""
        for attempt in range(self.max_retries):
            try:
                self.wait()
                result = func(*args, **kwargs)
                return result
            except Exception as e:
                if attempt == self.max_retries - 1:
                    raise
                
                delay = min(self.base_delay * (2 ** attempt), self.max_delay)
                jitter = delay * 0.1 * (time.time() % 1)
                total_delay = delay + jitter
                
                logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying in {total_delay:.2f}s")
                time.sleep(total_delay)
