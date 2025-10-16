"""
Text Chunking Script for Bentong Ginger RAG Corpus
Creates 500-1000 token chunks with 20% overlap for vector storage
"""

import json
import re
from pathlib import Path
from typing import List, Dict, Any, Tuple
import logging
from datetime import datetime

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/text_chunking.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class TextChunker:
    """Chunk text into overlapping segments for vector storage"""
    
    def __init__(self, config_path: str = "config"):
        """Initialize text chunker"""
        self.config_path = Path(config_path)
        self.load_config()
        
        # Create output directories
        self.corpus_dir = Path("corpus")
        self.corpus_dir.mkdir(parents=True, exist_ok=True)
    
    def load_config(self):
        """Load configuration"""
        try:
            import yaml
            with open(self.config_path / "settings.yaml", 'r', encoding='utf-8') as f:
                self.settings = yaml.safe_load(f)
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            # Use default settings
            self.settings = {
                'text_processing': {
                    'chunk_size_tokens': 800,
                    'chunk_overlap_tokens': 160,
                    'min_chunk_size': 100,
                    'max_chunk_size': 1200
                }
            }
    
    def estimate_tokens(self, text: str) -> int:
        """
        Estimate token count (rough approximation)
        
        Args:
            text: Text to count tokens for
            
        Returns:
            Estimated token count
        """
        # Rough approximation: 1 token ≈ 4 characters for English
        # This is a simple heuristic; for production, use tiktoken or similar
        return len(text.split()) * 1.3  # Words * 1.3 for subword tokens
    
    def clean_text(self, text: str) -> str:
        """
        Clean extracted text
        
        Args:
            text: Raw extracted text
            
        Returns:
            Cleaned text
        """
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove page headers/footers (simple patterns)
        text = re.sub(r'--- Page \d+ ---', '', text)
        text = re.sub(r'Page \d+', '', text)
        
        # Remove common PDF artifacts
        text = re.sub(r'^\d+\s*$', '', text, flags=re.MULTILINE)  # Page numbers
        text = re.sub(r'^[^\w\s]*$', '', text, flags=re.MULTILINE)  # Lines with only symbols
        
        # Clean up multiple newlines
        text = re.sub(r'\n\s*\n\s*\n', '\n\n', text)
        
        return text.strip()
    
    def split_into_sections(self, text: str) -> List[Dict[str, Any]]:
        """
        Split text into logical sections
        
        Args:
            text: Full text content
            
        Returns:
            List of sections with metadata
        """
        sections = []
        
        # Common section headers (case insensitive)
        section_patterns = [
            r'^(Abstract|Introduction|Literature Review|Methodology|Methods|Materials and Methods)',
            r'^(Results|Findings|Discussion|Conclusion|References|Acknowledgments)',
            r'^(\d+\.?\s+[A-Z][^.]*)$',  # Numbered sections
            r'^([A-Z][^.]*:)$'  # Section headers ending with colon
        ]
        
        # Split by sections
        current_section = ""
        current_title = "Introduction"
        
        lines = text.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Check if line is a section header
            is_header = False
            for pattern in section_patterns:
                if re.match(pattern, line, re.IGNORECASE):
                    # Save previous section
                    if current_section.strip():
                        sections.append({
                            'title': current_title,
                            'text': current_section.strip(),
                            'tokens': self.estimate_tokens(current_section)
                        })
                    
                    # Start new section
                    current_section = line + '\n'
                    current_title = line
                    is_header = True
                    break
            
            if not is_header:
                current_section += line + '\n'
        
        # Add final section
        if current_section.strip():
            sections.append({
                'title': current_title,
                'text': current_section.strip(),
                'tokens': self.estimate_tokens(current_section)
            })
        
        return sections
    
    def create_chunks(self, text: str, source_id: str, title: str, authors: List[str], 
                     year: int, institution: str, quality_score: int) -> List[Dict[str, Any]]:
        """
        Create overlapping chunks from text
        
        Args:
            text: Full text content
            source_id: Source document ID
            title: Document title
            authors: List of authors
            year: Publication year
            institution: Publishing institution
            quality_score: Quality score
            
        Returns:
            List of chunk dictionaries
        """
        # Clean text
        text = self.clean_text(text)
        
        # Split into sections
        sections = self.split_into_sections(text)
        
        chunks = []
        chunk_index = 0
        
        for section in sections:
            section_text = section['text']
            section_title = section['title']
            
            # If section is small enough, use as single chunk
            if section['tokens'] <= self.settings['text_processing']['chunk_size_tokens']:
                chunk = {
                    'id': f"{source_id}_chunk_{chunk_index:03d}",
                    'text': section_text,
                    'source_id': source_id,
                    'page': None,  # We don't have page info from text extraction
                    'section': section_title,
                    'chunk_index': chunk_index,
                    'language': 'en',  # Default, could be detected
                    'token_count': section['tokens'],
                    'title': title,
                    'authors': authors,
                    'year': year,
                    'institution': institution,
                    'quality_score': quality_score
                }
                chunks.append(chunk)
                chunk_index += 1
            
            else:
                # Split large section into overlapping chunks
                section_chunks = self.split_section_into_chunks(
                    section_text, section_title, source_id, chunk_index,
                    title, authors, year, institution, quality_score
                )
                chunks.extend(section_chunks)
                chunk_index += len(section_chunks)
        
        return chunks
    
    def split_section_into_chunks(self, text: str, section_title: str, source_id: str,
                                start_index: int, title: str, authors: List[str],
                                year: int, institution: str, quality_score: int) -> List[Dict[str, Any]]:
        """
        Split a large section into overlapping chunks
        
        Args:
            text: Section text
            section_title: Section title
            source_id: Source document ID
            start_index: Starting chunk index
            title: Document title
            authors: List of authors
            year: Publication year
            institution: Publishing institution
            quality_score: Quality score
            
        Returns:
            List of chunk dictionaries
        """
        chunks = []
        
        # Split by paragraphs first
        paragraphs = text.split('\n\n')
        
        current_chunk = ""
        current_tokens = 0
        chunk_index = start_index
        
        for paragraph in paragraphs:
            paragraph = paragraph.strip()
            if not paragraph:
                continue
            
            paragraph_tokens = self.estimate_tokens(paragraph)
            
            # If adding this paragraph would exceed chunk size, save current chunk
            if current_tokens + paragraph_tokens > self.settings['text_processing']['chunk_size_tokens']:
                if current_chunk.strip():
                    chunk = {
                        'id': f"{source_id}_chunk_{chunk_index:03d}",
                        'text': current_chunk.strip(),
                        'source_id': source_id,
                        'page': None,
                        'section': section_title,
                        'chunk_index': chunk_index,
                        'language': 'en',
                        'token_count': current_tokens,
                        'title': title,
                        'authors': authors,
                        'year': year,
                        'institution': institution,
                        'quality_score': quality_score
                    }
                    chunks.append(chunk)
                    chunk_index += 1
                
                # Start new chunk with overlap
                overlap_text = self.get_overlap_text(current_chunk)
                current_chunk = overlap_text + '\n\n' + paragraph
                current_tokens = self.estimate_tokens(current_chunk)
            
            else:
                # Add paragraph to current chunk
                if current_chunk:
                    current_chunk += '\n\n' + paragraph
                else:
                    current_chunk = paragraph
                current_tokens += paragraph_tokens
        
        # Add final chunk
        if current_chunk.strip():
            chunk = {
                'id': f"{source_id}_chunk_{chunk_index:03d}",
                'text': current_chunk.strip(),
                'source_id': source_id,
                'page': None,
                'section': section_title,
                'chunk_index': chunk_index,
                'language': 'en',
                'token_count': current_tokens,
                'title': title,
                'authors': authors,
                'year': year,
                'institution': institution,
                'quality_score': quality_score
            }
            chunks.append(chunk)
        
        return chunks
    
    def get_overlap_text(self, text: str) -> str:
        """
        Get overlap text from the end of a chunk
        
        Args:
            text: Full chunk text
            
        Returns:
            Overlap text (last N tokens)
        """
        overlap_tokens = self.settings['text_processing']['chunk_overlap_tokens']
        
        # Split into sentences for better overlap
        sentences = text.split('. ')
        
        overlap_text = ""
        current_tokens = 0
        
        # Add sentences from the end until we reach overlap token count
        for sentence in reversed(sentences):
            sentence_tokens = self.estimate_tokens(sentence)
            if current_tokens + sentence_tokens <= overlap_tokens:
                overlap_text = sentence + '. ' + overlap_text
                current_tokens += sentence_tokens
            else:
                break
        
        return overlap_text.strip()
    
    def process_extracted_texts(self, text_dir: Path = Path("sources/text")):
        """
        Process all extracted text files
        
        Args:
            text_dir: Directory containing extracted text files
        """
        if not text_dir.exists():
            logger.error(f"Text directory not found: {text_dir}")
            return
        
        text_files = list(text_dir.glob("*_extracted.txt"))
        if not text_files:
            logger.warning(f"No extracted text files found in {text_dir}")
            return
        
        logger.info(f"Processing {len(text_files)} extracted text files")
        
        all_chunks = []
        processed_count = 0
        
        for text_file in text_files:
            logger.info(f"Processing: {text_file.name}")
            
            try:
                # Read extracted text
                with open(text_file, 'r', encoding='utf-8') as f:
                    text = f.read()
                
                # Read metadata
                metadata_file = text_file.parent.parent / "metadata" / text_file.name.replace("_extracted.txt", "_metadata.json")
                metadata = {}
                if metadata_file.exists():
                    with open(metadata_file, 'r', encoding='utf-8') as f:
                        metadata = json.load(f)
                
                # Generate source ID from filename
                source_id = text_file.stem.replace("_extracted", "")
                
                # Create chunks
                chunks = self.create_chunks(
                    text=text,
                    source_id=source_id,
                    title=metadata.get('title', 'Unknown Title'),
                    authors=metadata.get('authors', ['Unknown Author']),
                    year=metadata.get('year', 2025),
                    institution=metadata.get('institution', 'Unknown'),
                    quality_score=metadata.get('quality_score', 0)
                )
                
                all_chunks.extend(chunks)
                processed_count += 1
                
                logger.info(f"Created {len(chunks)} chunks from {text_file.name}")
                
            except Exception as e:
                logger.error(f"Error processing {text_file.name}: {e}")
        
        # Save all chunks to JSONL
        chunks_file = self.corpus_dir / "chunks.jsonl"
        with open(chunks_file, 'w', encoding='utf-8') as f:
            for chunk in all_chunks:
                f.write(json.dumps(chunk, ensure_ascii=False) + '\n')
        
        logger.info(f"Saved {len(all_chunks)} chunks to {chunks_file}")
        logger.info(f"Processed {processed_count} text files")
        
        # Print statistics
        total_tokens = sum(chunk['token_count'] for chunk in all_chunks)
        avg_tokens = total_tokens / len(all_chunks) if all_chunks else 0
        
        print(f"\nChunking Statistics:")
        print(f"Total chunks: {len(all_chunks)}")
        print(f"Total tokens: {total_tokens}")
        print(f"Average tokens per chunk: {avg_tokens:.1f}")
        print(f"Files processed: {processed_count}")


def main():
    """Main execution function"""
    logger.info("Starting text chunking process")
    
    try:
        # Initialize chunker
        chunker = TextChunker()
        
        # Process all extracted texts
        chunker.process_extracted_texts()
        
        logger.info("Text chunking completed")
        
    except Exception as e:
        logger.error(f"Error in main execution: {e}")
        raise


if __name__ == "__main__":
    main()
