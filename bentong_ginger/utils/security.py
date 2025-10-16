"""
Security utilities for Bentong Ginger RAG Corpus
"""

import re
import logging
from typing import Any

class SecretRedactingFormatter(logging.Formatter):
    """Formatter that redacts secrets from log messages"""
    
    SECRET_PATTERNS = [
        (r'(?i)(api[_-]?key|token|secret|password|auth|bearer)\s*[:=]\s*["\']?([^"\'\s,}\]]{8,})', r'\1: [REDACTED]'),
        (r'(?i)(authorization:\s*(?:bearer|basic)\s+)([a-zA-Z0-9+/=]{20,})', r'\1[REDACTED]'),
        (r'(sk-[a-zA-Z0-9]{20,})', '[REDACTED_API_KEY]'),
    ]
    
    def format(self, record: Any) -> str:
        message = super().format(record)
        for pattern, replacement in self.SECRET_PATTERNS:
            message = re.sub(pattern, replacement, message)
        return message

def setup_secure_logging(log_file: str, level: str = 'INFO'):
    """Setup logging with secret redaction"""
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, level.upper()))
    
    # Clear existing handlers
    logger.handlers.clear()
    
    # File handler
    file_handler = logging.FileHandler(log_file)
    file_handler.setFormatter(SecretRedactingFormatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    ))
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(SecretRedactingFormatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    ))
    
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger
