"""
Selenium-based PDF Downloader for Academic Sources
Uses Selenium to download PDFs from sources that require JavaScript or have complex access patterns
"""

import time
import os
import logging
from pathlib import Path
from typing import Dict, Any, Optional
import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/selenium_downloader.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class SeleniumPDFDownloader:
    """Selenium-based PDF downloader for complex academic sources"""
    
    def __init__(self):
        """Initialize Selenium downloader"""
        self.driver = None
        self.wait = None
        
        # Create output directories
        self.raw_pdfs_dir = Path("sources/raw_pdfs")
        self.raw_pdfs_dir.mkdir(parents=True, exist_ok=True)
    
    def setup_driver(self, headless: bool = True):
        """Set up Chrome WebDriver"""
        try:
            chrome_options = Options()
            if headless:
                chrome_options.add_argument("--headless")
            
            # Options for PDF handling
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--window-size=1920,1080")
            
            # Set download directory
            prefs = {
                "download.default_directory": str(self.raw_pdfs_dir.absolute()),
                "download.prompt_for_download": False,
                "download.directory_upgrade": True,
                "plugins.always_open_pdf_externally": True
            }
            chrome_options.add_experimental_option("prefs", prefs)
            
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.wait = WebDriverWait(self.driver, 10)
            
            logger.info("Chrome WebDriver initialized for PDF downloading")
            
        except Exception as e:
            logger.error(f"Error setting up WebDriver: {e}")
            raise
    
    def close_driver(self):
        """Close the WebDriver"""
        if self.driver:
            self.driver.quit()
            logger.info("WebDriver closed")
    
    def download_pdf_from_url(self, url: str, filename: str) -> Dict[str, Any]:
        """
        Download PDF from URL using Selenium
        
        Args:
            url: PDF URL
            filename: Local filename to save as
            
        Returns:
            Download result dictionary
        """
        try:
            logger.info(f"Downloading PDF from: {url}")
            
            # Navigate to the URL
            self.driver.get(url)
            time.sleep(3)
            
            # Check if it's a direct PDF link
            if url.lower().endswith('.pdf'):
                # Direct PDF download
                response = requests.get(url, stream=True)
                if response.status_code == 200:
                    file_path = self.raw_pdfs_dir / filename
                    with open(file_path, 'wb') as f:
                        for chunk in response.iter_content(chunk_size=8192):
                            f.write(chunk)
                    
                    return {
                        'status': 'success',
                        'file_path': str(file_path),
                        'file_size': file_path.stat().st_size,
                        'method': 'direct_download'
                    }
            
            # Look for PDF download links
            try:
                pdf_links = self.driver.find_elements(By.CSS_SELECTOR, "a[href*='.pdf'], a[href*='download'], .pdf-link, .download-link")
                
                if pdf_links:
                    # Click the first PDF link
                    pdf_link = pdf_links[0]
                    pdf_url = pdf_link.get_attribute("href")
                    
                    if not pdf_url.startswith('http'):
                        pdf_url = self.driver.current_url.rsplit('/', 1)[0] + '/' + pdf_url
                    
                    # Download the PDF
                    response = requests.get(pdf_url, stream=True)
                    if response.status_code == 200:
                        file_path = self.raw_pdfs_dir / filename
                        with open(file_path, 'wb') as f:
                            for chunk in response.iter_content(chunk_size=8192):
                                f.write(chunk)
                        
                        return {
                            'status': 'success',
                            'file_path': str(file_path),
                            'file_size': file_path.stat().st_size,
                            'method': 'selenium_link'
                        }
            
            except Exception as e:
                logger.warning(f"Error finding PDF links: {e}")
            
            # Look for embedded PDF viewers
            try:
                # Check if there's an embedded PDF viewer
                pdf_viewer = self.driver.find_element(By.CSS_SELECTOR, "embed[type='application/pdf'], iframe[src*='.pdf']")
                
                if pdf_viewer:
                    pdf_src = pdf_viewer.get_attribute("src")
                    if not pdf_src.startswith('http'):
                        pdf_src = self.driver.current_url.rsplit('/', 1)[0] + '/' + pdf_src
                    
                    # Download the embedded PDF
                    response = requests.get(pdf_src, stream=True)
                    if response.status_code == 200:
                        file_path = self.raw_pdfs_dir / filename
                        with open(file_path, 'wb') as f:
                            for chunk in response.iter_content(chunk_size=8192):
                                f.write(chunk)
                        
                        return {
                            'status': 'success',
                            'file_path': str(file_path),
                            'file_size': file_path.stat().st_size,
                            'method': 'embedded_pdf'
                        }
            
            except NoSuchElementException:
                pass
            
            # If no PDF found, save the page content for manual review
            page_content = self.driver.page_source
            html_file = self.raw_pdfs_dir / f"{filename.replace('.pdf', '')}.html"
            with open(html_file, 'w', encoding='utf-8') as f:
                f.write(page_content)
            
            return {
                'status': 'no_pdf_found',
                'file_path': str(html_file),
                'file_size': html_file.stat().st_size,
                'method': 'html_save',
                'note': 'No PDF found, saved HTML content'
            }
        
        except Exception as e:
            logger.error(f"Error downloading PDF from {url}: {e}")
            return {
                'status': 'error',
                'error_message': str(e),
                'file_size': 0
            }
    
    def download_from_candidate_list(self, candidate_file: str = "logs/api_search_results.csv"):
        """
        Download PDFs from candidate list using Selenium
        
        Args:
            candidate_file: Path to CSV file with candidate papers
        """
        if not Path(candidate_file).exists():
            logger.error(f"Candidate file not found: {candidate_file}")
            return
        
        import csv
        papers = []
        with open(candidate_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            papers = list(reader)
        
        if not papers:
            logger.warning("No papers to download")
            return
        
        logger.info(f"Starting Selenium-based download of {len(papers)} papers")
        
        # Setup WebDriver
        self.setup_driver(headless=True)
        
        success_count = 0
        error_count = 0
        
        try:
            for i, paper in enumerate(papers, 1):
                logger.info(f"Downloading {i}/{len(papers)}: {paper.get('title', 'Unknown')[:50]}...")
                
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
                title = paper.get('title', 'unknown')
                year = paper.get('year', 'unknown')
                first_author = paper.get('authors', 'unknown').split(';')[0].split(',')[0].strip()
                
                filename = f"{year}_{first_author}_{title[:30].replace(' ', '_')}.pdf"
                filename = "".join(c for c in filename if c.isalnum() or c in '._-')[:100]
                
                # Download PDF
                result = self.download_pdf_from_url(download_url, filename)
                
                if result['status'] == 'success':
                    success_count += 1
                    logger.info(f"Successfully downloaded: {filename} ({result['file_size']} bytes)")
                else:
                    error_count += 1
                    logger.error(f"Failed to download: {result.get('error_message', 'Unknown error')}")
                
                # Rate limiting
                time.sleep(2)
        
        finally:
            self.close_driver()
        
        logger.info(f"Selenium download completed: {success_count} successful, {error_count} failed")


def main():
    """Main execution function"""
    logger.info("Starting Selenium-based PDF downloader")
    
    try:
        # Initialize downloader
        downloader = SeleniumPDFDownloader()
        
        # Download from candidate list
        downloader.download_from_candidate_list()
        
        logger.info("Selenium PDF download completed")
        
    except Exception as e:
        logger.error(f"Error in main execution: {e}")
        raise


if __name__ == "__main__":
    main()
