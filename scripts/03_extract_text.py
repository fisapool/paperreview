"""
Text Extraction Script for Bentong Ginger RAG Corpus
Extracts text from PDFs using GROBID, pdfplumber, and Tesseract OCR
"""

import os
import json
import subprocess
import logging
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
import yaml

# PDF processing libraries
import pdfplumber
import fitz  # PyMuPDF
import pytesseract
from PIL import Image
import io

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/text_extraction.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class TextExtractor:
    """Extract text from PDFs using multiple methods"""
    
    def __init__(self, config_path: str = "config"):
        """Initialize text extractor"""
        self.config_path = Path(config_path)
        self.load_config()
        
        # Create output directories
        self.text_dir = Path("sources/text")
        self.ocr_dir = Path("sources/ocr_text")
        self.metadata_dir = Path("sources/metadata")
        
        for dir_path in [self.text_dir, self.ocr_dir, self.metadata_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)
        
        # Initialize GROBID (if available)
        self.grobid_available = self.check_grobid()
        
        # Initialize Tesseract
        self.tesseract_available = self.check_tesseract()
    
    def load_config(self):
        """Load configuration files"""
        try:
            with open(self.config_path / "settings.yaml", 'r', encoding='utf-8') as f:
                self.settings = yaml.safe_load(f)
        except FileNotFoundError as e:
            logger.error(f"Configuration file not found: {e}")
            raise
        except yaml.YAMLError as e:
            logger.error(f"Error parsing YAML configuration: {e}")
            raise
    
    def check_grobid(self) -> bool:
        """Check if GROBID is available"""
        try:
            # Try to start GROBID server (this would be done via Docker in production)
            # For now, we'll assume it's not available and use fallback methods
            logger.info("GROBID not configured, using fallback text extraction methods")
            return False
        except Exception as e:
            logger.warning(f"GROBID not available: {e}")
            return False
    
    def check_tesseract(self) -> bool:
        """Check if Tesseract is available"""
        try:
            pytesseract.get_tesseract_version()
            logger.info("Tesseract OCR available")
            return True
        except Exception as e:
            logger.warning(f"Tesseract not available: {e}")
            return False
    
    def extract_with_pdfplumber(self, pdf_path: Path) -> Tuple[str, Dict[str, Any]]:
        """
        Extract text using pdfplumber
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Tuple of (extracted_text, metadata)
        """
        try:
            text = ""
            metadata = {
                'method': 'pdfplumber',
                'pages': 0,
                'characters': 0,
                'success': True
            }
            
            with pdfplumber.open(pdf_path) as pdf:
                metadata['pages'] = len(pdf.pages)
                
                for page_num, page in enumerate(pdf.pages):
                    page_text = page.extract_text()
                    if page_text:
                        text += f"\n--- Page {page_num + 1} ---\n"
                        text += page_text
                
                metadata['characters'] = len(text)
            
            return text, metadata
            
        except Exception as e:
            logger.error(f"Error extracting text with pdfplumber from {pdf_path}: {e}")
            return "", {'method': 'pdfplumber', 'success': False, 'error': str(e)}
    
    def extract_with_pymupdf(self, pdf_path: Path) -> Tuple[str, Dict[str, Any]]:
        """
        Extract text using PyMuPDF
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Tuple of (extracted_text, metadata)
        """
        try:
            text = ""
            metadata = {
                'method': 'pymupdf',
                'pages': 0,
                'characters': 0,
                'success': True
            }
            
            doc = fitz.open(pdf_path)
            metadata['pages'] = doc.page_count
            
            for page_num in range(doc.page_count):
                page = doc.load_page(page_num)
                page_text = page.get_text()
                if page_text:
                    text += f"\n--- Page {page_num + 1} ---\n"
                    text += page_text
            
            doc.close()
            metadata['characters'] = len(text)
            
            return text, metadata
            
        except Exception as e:
            logger.error(f"Error extracting text with PyMuPDF from {pdf_path}: {e}")
            return "", {'method': 'pymupdf', 'success': False, 'error': str(e)}
    
    def is_image_based_pdf(self, pdf_path: Path) -> bool:
        """
        Check if PDF is image-based (scanned document)
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            True if PDF appears to be image-based
        """
        try:
            doc = fitz.open(pdf_path)
            text_ratio = 0
            
            # Check first few pages
            for page_num in range(min(3, doc.page_count)):
                page = doc.load_page(page_num)
                text = page.get_text()
                text_length = len(text.strip())
                
                # If page has very little text, it's likely image-based
                if text_length < 100:  # Threshold for image-based detection
                    text_ratio += 1
            
            doc.close()
            
            # If most pages have little text, consider it image-based
            return text_ratio >= 2
            
        except Exception as e:
            logger.warning(f"Error checking if PDF is image-based: {e}")
            return False
    
    def extract_with_ocr(self, pdf_path: Path) -> Tuple[str, Dict[str, Any]]:
        """
        Extract text using OCR (Tesseract)
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Tuple of (extracted_text, metadata)
        """
        if not self.tesseract_available:
            return "", {'method': 'ocr', 'success': False, 'error': 'Tesseract not available'}
        
        try:
            text = ""
            metadata = {
                'method': 'ocr',
                'pages': 0,
                'characters': 0,
                'success': True
            }
            
            doc = fitz.open(pdf_path)
            metadata['pages'] = doc.page_count
            
            for page_num in range(doc.page_count):
                page = doc.load_page(page_num)
                
                # Convert page to image
                mat = fitz.Matrix(2.0, 2.0)  # Increase resolution
                pix = page.get_pixmap(matrix=mat)
                img_data = pix.tobytes("png")
                
                # OCR the image
                image = Image.open(io.BytesIO(img_data))
                page_text = pytesseract.image_to_string(
                    image, 
                    lang='eng+msa'  # English and Malay
                )
                
                if page_text.strip():
                    text += f"\n--- Page {page_num + 1} ---\n"
                    text += page_text
            
            doc.close()
            metadata['characters'] = len(text)
            
            return text, metadata
            
        except Exception as e:
            logger.error(f"Error extracting text with OCR from {pdf_path}: {e}")
            return "", {'method': 'ocr', 'success': False, 'error': str(e)}
    
    def extract_text(self, pdf_path: Path) -> Tuple[str, Dict[str, Any]]:
        """
        Extract text from PDF using best available method
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Tuple of (extracted_text, metadata)
        """
        logger.info(f"Extracting text from: {pdf_path}")
        
        # Try pdfplumber first (fastest)
        text, metadata = self.extract_with_pdfplumber(pdf_path)
        if metadata['success'] and len(text.strip()) > 100:
            logger.info(f"Successfully extracted text with pdfplumber: {len(text)} characters")
            return text, metadata
        
        # Try PyMuPDF as fallback
        text, metadata = self.extract_with_pymupdf(pdf_path)
        if metadata['success'] and len(text.strip()) > 100:
            logger.info(f"Successfully extracted text with PyMuPDF: {len(text)} characters")
            return text, metadata
        
        # If both fail, try OCR (for scanned documents)
        if self.is_image_based_pdf(pdf_path):
            logger.info("PDF appears to be image-based, trying OCR...")
            text, metadata = self.extract_with_ocr(pdf_path)
            if metadata['success']:
                logger.info(f"Successfully extracted text with OCR: {len(text)} characters")
                return text, metadata
        
        # If all methods fail
        logger.error(f"Failed to extract text from {pdf_path}")
        return "", {'method': 'none', 'success': False, 'error': 'All extraction methods failed'}
    
    def save_extracted_text(self, text: str, pdf_path: Path, metadata: Dict[str, Any]):
        """
        Save extracted text to file
        
        Args:
            text: Extracted text
            pdf_path: Original PDF path
            metadata: Extraction metadata
        """
        # Generate output filename
        output_filename = pdf_path.stem + "_extracted.txt"
        output_path = self.text_dir / output_filename
        
        # Save text
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(text)
        
        # Save metadata
        metadata_filename = pdf_path.stem + "_metadata.json"
        metadata_path = self.metadata_dir / metadata_filename
        
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Saved extracted text to: {output_path}")
        logger.info(f"Saved metadata to: {metadata_path}")
    
    def process_pdf(self, pdf_path: Path) -> bool:
        """
        Process a single PDF file
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Extract text
            text, metadata = self.extract_text(pdf_path)
            
            if not metadata['success']:
                logger.error(f"Failed to extract text from {pdf_path}")
                return False
            
            # Save extracted text and metadata
            self.save_extracted_text(text, pdf_path, metadata)
            
            return True
            
        except Exception as e:
            logger.error(f"Error processing PDF {pdf_path}: {e}")
            return False
    
    def process_all_pdfs(self, pdf_dir: Path = Path("sources/raw_pdfs")):
        """
        Process all PDFs in directory
        
        Args:
            pdf_dir: Directory containing PDFs
        """
        if not pdf_dir.exists():
            logger.error(f"PDF directory not found: {pdf_dir}")
            return
        
        pdf_files = list(pdf_dir.glob("*.pdf"))
        if not pdf_files:
            logger.warning(f"No PDF files found in {pdf_dir}")
            return
        
        logger.info(f"Processing {len(pdf_files)} PDF files")
        
        success_count = 0
        error_count = 0
        
        for pdf_path in pdf_files:
            logger.info(f"Processing: {pdf_path.name}")
            
            if self.process_pdf(pdf_path):
                success_count += 1
            else:
                error_count += 1
        
        logger.info(f"Processing completed: {success_count} successful, {error_count} failed")


def main():
    """Main execution function"""
    logger.info("Starting text extraction from PDFs")
    
    try:
        # Initialize extractor
        extractor = TextExtractor()
        
        # Process all PDFs
        extractor.process_all_pdfs()
        
        logger.info("Text extraction completed")
        
    except Exception as e:
        logger.error(f"Error in main execution: {e}")
        raise


if __name__ == "__main__":
    main()
