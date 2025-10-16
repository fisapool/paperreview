"""
Download Manager for Bentong Ginger RAG Corpus
Refactored from scripts/02_download_manager.py with security improvements
"""

import requests
import csv
import time
import os
import re
import uuid
import unicodedata
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging
import yaml

from ..utils.security import setup_secure_logging
from ..utils.rate_limiter import ExponentialBackoff

logger = setup_secure_logging('logs/download_manager.log')


class DownloadManager:
    """Manages PDF downloads with rate limiting and logging"""
    
    def __init__(self, config_path: str = "config"):
        """Initialize download manager"""
        self.config_path = Path(config_path)
        self.load_config()
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'BentongGingerRAG/1.0 (Academic Research)'
        })
        
        # Rate limiting with exponential backoff
        self.rate_limiter = ExponentialBackoff(base_delay=1.0, max_delay=60.0, max_retries=3)
        
        # Create output directories
        self.raw_pdfs_dir = Path("sources/raw_pdfs")
        self.raw_pdfs_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize download log
        self.download_log_path = Path("logs/download_log.csv")
        self.download_log_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_download_log()
    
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
    
    def init_download_log(self):
        """Initialize download log CSV file"""
        if not self.download_log_path.exists():
            with open(self.download_log_path, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(self.settings['logging']['download_log_columns'])
    
    def generate_filename(self, paper: Dict[str, Any]) -> str:
        """
        Generate secure filename with path traversal prevention
        
        Args:
            paper: Paper metadata dictionary
            
        Returns:
            Generated secure filename
        """
        # Safely extract and normalize first author
        first_author = "Unknown"
        if paper.get('authors'):
            authors = paper['authors'] if isinstance(paper['authors'], list) else paper['authors'].split('; ')
            if authors and authors[0]:
                author = unicodedata.normalize('NFC', str(authors[0]))
                author = ''.join(c for c in author if unicodedata.category(c)[0] != 'C')
                author = re.sub(r'[^a-zA-Z0-9]', '_', author)[:20]
                if author:
                    first_author = author
        
        # Safely extract year (validate range)
        year = paper.get('year', 'unknown')
        if isinstance(year, int) and 1900 <= year <= 2030:
            year = str(year)
        else:
            year = 'unknown'
        
        # Safely extract and normalize title
        title = "untitled"
        if paper.get('title'):
            title_raw = unicodedata.normalize('NFC', str(paper['title']))
            title_raw = ''.join(c for c in title_raw if unicodedata.category(c)[0] != 'C')
            title_clean = re.sub(r'[^a-zA-Z0-9]', '_', title_raw)[:30]
            if title_clean:
                title = title_clean
        
        source = re.sub(r'[^a-zA-Z0-9]', '_', str(paper.get('source', 'unknown')))[:10]
        
        filename = f"{year}_{first_author}_{title}_{source}.pdf"
        
        # Path traversal protection
        safe_path = self.raw_pdfs_dir / filename
        try:
            if not safe_path.resolve().is_relative_to(self.raw_pdfs_dir.resolve()):
                raise ValueError(f"Path traversal detected: {filename}")
        except ValueError:
            # Fallback to UUID-based filename if path is suspicious
            filename = f"doc_{uuid.uuid4().hex[:12]}.pdf"
        
        return filename
    
    def download_pdf(self, url: str, filename: str) -> Dict[str, Any]:
        """
        Download PDF from URL
        
        Args:
            url: PDF URL
            filename: Local filename to save as
            
        Returns:
            Download result dictionary
        """
        def _download():
            response = self.session.get(
                url, 
                timeout=self.settings['download']['timeout_seconds'],
                stream=True
            )
            response.raise_for_status()
            
            # Check if it's actually a PDF
            content_type = response.headers.get('content-type', '').lower()
            if 'pdf' not in content_type:
                return {
                    'status': 'error',
                    'error_message': f'Not a PDF file (content-type: {content_type})',
                    'file_size': 0
                }
            
            # Save file
            file_path = self.raw_pdfs_dir / filename
            file_size = 0
            
            with open(file_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        file_size += len(chunk)
            
            return {
                'status': 'success',
                'file_path': str(file_path),
                'file_size': file_size,
                'error_message': None
            }
        
        try:
            return self.rate_limiter.retry_with_backoff(_download)
        except Exception as e:
            return {
                'status': 'error',
                'error_message': f'Unexpected error: {str(e)}',
                'file_size': 0
            }
    
    def log_download(self, paper: Dict[str, Any], result: Dict[str, Any]):
        """
        Log download result to CSV
        
        Args:
            paper: Original paper metadata
            result: Download result
        """
        log_entry = {
            'url': paper.get('url', ''),
            'date': datetime.now().isoformat(),
            'status': result['status'],
            'filename': result.get('file_path', ''),
            'file_size': result.get('file_size', 0),
            'error_message': result.get('error_message', '')
        }
        
        with open(self.download_log_path, 'a', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=self.settings['logging']['download_log_columns'])
            writer.writerow(log_entry)
    
    def download_from_csv(self, csv_file: str, max_downloads: Optional[int] = None):
        """
        Download PDFs from curated candidate list CSV
        
        Args:
            csv_file: Path to CSV file with candidate papers
            max_downloads: Maximum number of downloads (None for all)
        """
        if not Path(csv_file).exists():
            logger.error(f"CSV file not found: {csv_file}")
            return
        
        papers = []
        with open(csv_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            papers = list(reader)
        
        if max_downloads:
            papers = papers[:max_downloads]
        
        logger.info(f"Starting download of {len(papers)} papers")
        
        success_count = 0
        error_count = 0
        
        for i, paper in enumerate(papers, 1):
            logger.info(f"Downloading {i}/{len(papers)}: {paper.get('title', 'Unknown')[:60]}...")
            
            # Determine download URL
            download_url = ""
            if paper.get('oa_url'):
                download_url = paper['oa_url']
            elif paper.get('url'):
                download_url = paper['url']
            else:
                logger.warning(f"No download URL for paper: {paper.get('title', 'Unknown')}")
                error_count += 1
                continue
            
            # Generate filename
            filename = self.generate_filename(paper)
            
            # Download
            result = self.download_pdf(download_url, filename)
            
            # Log result
            self.log_download(paper, result)
            
            if result['status'] == 'success':
                success_count += 1
                logger.info(f"Successfully downloaded: {filename} ({result['file_size']} bytes)")
            else:
                error_count += 1
                logger.error(f"Failed to download: {result['error_message']}")
            
            # Small delay between downloads
            time.sleep(1)
        
        logger.info(f"Download completed: {success_count} successful, {error_count} failed")
    
    def download_single_paper(self, paper: Dict[str, Any]) -> Dict[str, Any]:
        """
        Download a single paper
        
        Args:
            paper: Paper metadata dictionary
            
        Returns:
            Download result dictionary
        """
        # Determine download URL
        download_url = ""
        if paper.get('oa_url'):
            download_url = paper['oa_url']
        elif paper.get('url'):
            download_url = paper['url']
        else:
            return {
                'status': 'error',
                'error_message': 'No download URL available',
                'file_size': 0
            }
        
        # Generate filename
        filename = self.generate_filename(paper)
        
        # Download
        result = self.download_pdf(download_url, filename)
        
        # Log result
        self.log_download(paper, result)
        
        return result
