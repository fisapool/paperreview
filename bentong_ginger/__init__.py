"""
Bentong Ginger RAG Corpus Package

A curated retrieval corpus for Bentong ginger research, prioritizing Malaysian sources
and focusing on English content with LLaMA 2 13B embeddings and QLoRA fine-tuning.
"""

__version__ = "0.2.0"
__author__ = "Bentong Ginger RAG Team"

from .config.settings import settings

__all__ = ["settings"]
