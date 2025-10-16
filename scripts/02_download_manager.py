"""
Download Manager for Bentong Ginger RAG Corpus
Downloads PDFs from curated candidate list with logging and rate limiting
"""

import requests
import csv
import time
import os
import re
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging
import yaml

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/download_manager.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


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
        
        # Rate limiting
        self.last_request_time = 0
        self.min_request_interval = self.settings['download']['rate_limit_seconds']
        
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
    
    def rate_limit(self):
        """Implement rate limiting"""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        
        if time_since_last < self.min_request_interval:
            sleep_time = self.min_request_interval - time_since_last
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    def sanitize_filename(self, filename: str) -> str:
        """
        Sanitize filename for safe filesystem storage
        
        Args:
            filename: Original filename
            
        Returns:
            Sanitized filename
        """
        # Remove or replace invalid characters
        filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
        filename = re.sub(r'\s+', '_', filename)  # Replace spaces with underscores
        filename = filename.strip('._')  # Remove leading/trailing dots and underscores
        
        # Limit length
        max_length = self.settings['download']['max_filename_length']
        if len(filename) > max_length:
            name, ext = os.path.splitext(filename)
            filename = name[:max_length-len(ext)] + ext
        
        return filename
    
    def generate_filename(self, paper: Dict[str, Any]) -> str:
        """
        Generate filename from paper metadata
        
        Args:
            paper: Paper metadata dictionary
            
        Returns:
            Generated filename
        """
        # Extract first author
        first_author = ""
        if paper.get('authors'):
            authors = paper['authors'] if isinstance(paper['authors'], list) else paper['authors'].split('; ')
            if authors:
                first_author = authors[0].split(',')[0].strip()  # Take first part before comma
                first_author = re.sub(r'[^a-zA-Z\s]', '', first_author)  # Keep only letters and spaces
                first_author = re.sub(r'\s+', '', first_author)  # Remove spaces
        
        # Extract year
        year = str(paper.get('year', 'unknown'))
        
        # Create short title (first 50 characters)
        title = paper.get('title', 'untitled')
        short_title = re.sub(r'[^a-zA-Z0-9\s]', '', title)[:50]
        short_title = re.sub(r'\s+', '_', short_title)
        
        # Get source
        source = paper.get('source', 'unknown')
        
        # Generate filename
        filename = f"{year}_{first_author}_{short_title}_{source}.pdf"
        return self.sanitize_filename(filename)
    
    def download_pdf(self, url: str, filename: str) -> Dict[str, Any]:
        """
        Download PDF from URL
        
        Args:
            url: PDF URL
            filename: Local filename to save as
            
        Returns:
            Download result dictionary
        """
        self.rate_limit()
        
        try:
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
            
        except requests.exceptions.RequestException as e:
            return {
                'status': 'error',
                'error_message': str(e),
                'file_size': 0
            }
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


def main():
    """Main execution function"""
    logger.info("Starting PDF download manager")
    
    try:
        # Initialize download manager
        downloader = DownloadManager()
        
        # Check if candidate list exists
        candidate_file = "logs/api_search_results.csv"
        if not Path(candidate_file).exists():
            logger.error(f"Candidate file not found: {candidate_file}")
            logger.info("Please run 01_search_apis.py first to generate candidate list")
            return
        
        # Download PDFs
        downloader.download_from_csv(candidate_file, max_downloads=10)  # Limit for testing
        
        logger.info("Download process completed")
        
    except Exception as e:
        logger.error(f"Error in main execution: {e}")
        raise


if __name__ == "__main__":
    main()
