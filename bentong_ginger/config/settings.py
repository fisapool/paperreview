"""
Pydantic configuration settings for Bentong Ginger RAG Corpus
"""

from pydantic import BaseSettings, Field, validator
from typing import List, Dict, Optional
import yaml
from pathlib import Path

class TextProcessingConfig(BaseSettings):
    chunk_size_tokens: int = Field(800, ge=100, le=2000)
    chunk_overlap_tokens: int = Field(160, ge=0, le=500)
    min_chunk_size: int = Field(100, ge=50)
    max_chunk_size: int = Field(1200, ge=500)
    
    @validator('chunk_overlap_tokens')
    def validate_overlap(cls, v, values):
        if 'chunk_size_tokens' in values and v >= values['chunk_size_tokens']:
            raise ValueError('Overlap must be less than chunk size')
        return v

class DownloadConfig(BaseSettings):
    rate_limit_seconds: float = Field(1.0, ge=0.1)
    max_retries: int = Field(3, ge=1, le=10)
    timeout_seconds: int = Field(30, ge=5, le=300)
    max_filename_length: int = Field(200, ge=50, le=255)

class Settings(BaseSettings):
    text_processing: TextProcessingConfig
    download: DownloadConfig
    
    @classmethod
    def from_yaml(cls, yaml_path: str = "config/settings.yaml"):
        """Load and validate YAML configuration"""
        with open(yaml_path, 'r') as f:
            config_data = yaml.safe_load(f)
        
        # Transform YAML structure to Pydantic structure
        return cls(
            text_processing=TextProcessingConfig(**config_data['text_processing']),
            download=DownloadConfig(**config_data['download'])
        )

# Global settings instance
settings = Settings.from_yaml()
