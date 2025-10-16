"""
Metadata schema and validation for Bentong Ginger RAG Corpus
"""

from typing import List, Optional, Dict, Any
from dataclasses import dataclass, asdict
from datetime import datetime
import json
import uuid


@dataclass
class DocumentMetadata:
    """Schema for document metadata in the corpus"""
    
    # Core identifiers
    id: str
    title: str
    authors: List[str]
    year: int
    journal: str
    type: str  # journal|thesis|report|conference|patent
    
    # Institution and provenance
    institution: str  # MARDI|UPM|UKM|USM|...
    provenance: str  # Source database/repository
    
    # Identifiers and URLs
    doi: Optional[str] = None
    url: str = ""
    language: str = "en"  # en|ms
    
    # File information
    file_path: str = ""
    abstract: Optional[str] = None
    
    # Quality and scoring
    quality_score: int = 0  # -1 to +3
    notes: Optional[str] = None
    
    # Timestamps
    download_date: str = ""
    
    def __post_init__(self):
        """Validate and set defaults after initialization"""
        if not self.download_date:
            self.download_date = datetime.now().isoformat()
        
        if not self.id:
            self.id = f"doc_{uuid.uuid4().hex[:8]}"
        
        # Validate type
        valid_types = ["journal", "thesis", "report", "conference", "patent"]
        if self.type not in valid_types:
            raise ValueError(f"Invalid document type: {self.type}. Must be one of {valid_types}")
        
        # Validate language
        valid_languages = ["en", "ms"]
        if self.language not in valid_languages:
            raise ValueError(f"Invalid language: {self.language}. Must be one of {valid_languages}")
        
        # Validate quality score
        if not -1 <= self.quality_score <= 3:
            raise ValueError(f"Invalid quality score: {self.quality_score}. Must be between -1 and 3")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return asdict(self)
    
    def to_json(self) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DocumentMetadata':
        """Create instance from dictionary"""
        return cls(**data)
    
    @classmethod
    def from_json(cls, json_str: str) -> 'DocumentMetadata':
        """Create instance from JSON string"""
        data = json.loads(json_str)
        return cls.from_dict(data)


@dataclass
class ChunkMetadata:
    """Schema for text chunk metadata"""
    
    # Chunk identifiers
    id: str
    text: str
    source_id: str
    
    # Position information
    page: Optional[int] = None
    section: Optional[str] = None
    chunk_index: int = 0
    
    # Language and processing
    language: str = "en"
    token_count: int = 0
    
    # Source metadata (flattened for ChromaDB)
    title: str = ""
    authors: List[str] = None
    year: int = 0
    institution: str = ""
    quality_score: int = 0
    
    def __post_init__(self):
        """Set defaults after initialization"""
        if self.authors is None:
            self.authors = []
        
        if not self.id:
            self.id = f"{self.source_id}_chunk_{self.chunk_index:03d}"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return asdict(self)
    
    def to_json(self) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ChunkMetadata':
        """Create instance from dictionary"""
        return cls(**data)
    
    @classmethod
    def from_json(cls, json_str: str) -> 'ChunkMetadata':
        """Create instance from JSON string"""
        data = json.loads(json_str)
        return cls.from_dict(data)


def validate_metadata(metadata: DocumentMetadata) -> List[str]:
    """
    Validate metadata and return list of validation errors
    
    Args:
        metadata: DocumentMetadata instance to validate
        
    Returns:
        List of validation error messages (empty if valid)
    """
    errors = []
    
    # Required fields
    if not metadata.title.strip():
        errors.append("Title is required")
    
    if not metadata.authors:
        errors.append("At least one author is required")
    
    if not metadata.year or metadata.year < 1900 or metadata.year > 2030:
        errors.append("Valid year is required")
    
    if not metadata.journal.strip():
        errors.append("Journal/source is required")
    
    # Institution validation
    valid_institutions = ["MARDI", "UPM", "UKM", "USM", "UM", "UTM", "Other"]
    if metadata.institution not in valid_institutions:
        errors.append(f"Invalid institution: {metadata.institution}")
    
    # DOI format validation (if provided)
    if metadata.doi and not metadata.doi.startswith("10."):
        errors.append("DOI format appears invalid")
    
    return errors


def create_sample_metadata() -> DocumentMetadata:
    """Create a sample metadata record for testing"""
    return DocumentMetadata(
        id="doc_sample_001",
        title="Effects of Gamma Irradiation on Bentong Ginger Bioactive Compounds",
        authors=["Ahmad, M.", "Siti, N.", "Rahman, A."],
        year=2021,
        journal="Journal of Agricultural Science",
        type="journal",
        institution="MARDI",
        provenance="CrossRef",
        doi="10.1234/jas.2021.001",
        url="https://example.com/paper",
        language="en",
        file_path="sources/raw_pdfs/2021_Ahmad_gamma-irradiation-bentong_MARDI.pdf",
        abstract="This study investigated the effects of gamma irradiation...",
        quality_score=3,
        notes="Primary experimental data on Bentong ginger",
        download_date="2025-10-16T10:18:00"
    )


if __name__ == "__main__":
    # Test the schema
    sample = create_sample_metadata()
    print("Sample metadata:")
    print(sample.to_json())
    
    # Test validation
    errors = validate_metadata(sample)
    print(f"\nValidation errors: {errors}")
    
    # Test chunk metadata
    chunk = ChunkMetadata(
        text="This study investigated the effects of gamma irradiation on Bentong ginger...",
        source_id="doc_sample_001",
        page=1,
        section="Introduction",
        chunk_index=0,
        title=sample.title,
        authors=sample.authors,
        year=sample.year,
        institution=sample.institution,
        quality_score=sample.quality_score
    )
    print(f"\nSample chunk metadata:")
    print(chunk.to_json())
