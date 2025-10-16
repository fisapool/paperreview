"""
Selenium Web Scraper for Malaysian Academic Sources
Scrapes MARDI, MyJurnal, and Malaysian university repositories for Bentong ginger research
"""

import time
import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
import yaml
from datetime import datetime

# Selenium imports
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
        logging.FileHandler('logs/selenium_scraper.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class MalaysianAcademicScraper:
    """Selenium-based scraper for Malaysian academic sources"""
    
    def __init__(self, config_path: str = "config"):
        """Initialize Selenium scraper"""
        self.config_path = Path(config_path)
        self.load_config()
        self.driver = None
        self.wait = None
        
        # Create output directories
        self.html_pages_dir = Path("sources/html_pages")
        self.html_pages_dir.mkdir(parents=True, exist_ok=True)
    
    def load_config(self):
        """Load configuration"""
        try:
            with open(self.config_path / "keywords.yaml", 'r', encoding='utf-8') as f:
                self.keywords = yaml.safe_load(f)
            
            with open(self.config_path / "sources.yaml", 'r', encoding='utf-8') as f:
                self.sources = yaml.safe_load(f)
                
        except FileNotFoundError as e:
            logger.error(f"Configuration file not found: {e}")
            raise
        except yaml.YAMLError as e:
            logger.error(f"Error parsing YAML configuration: {e}")
            raise
    
    def setup_driver(self, headless: bool = True):
        """Set up Chrome WebDriver with Selenium"""
        try:
            chrome_options = Options()
            if headless:
                chrome_options.add_argument("--headless")
            
            # Additional options for better performance
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--window-size=1920,1080")
            chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
            
            # Install and setup ChromeDriver
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.wait = WebDriverWait(self.driver, 10)
            
            logger.info("Chrome WebDriver initialized successfully")
            
        except Exception as e:
            logger.error(f"Error setting up WebDriver: {e}")
            raise
    
    def close_driver(self):
        """Close the WebDriver"""
        if self.driver:
            self.driver.quit()
            logger.info("WebDriver closed")
    
    def scrape_mardi_website(self) -> List[Dict[str, Any]]:
        """
        Scrape MARDI website for Bentong ginger research
        
        Returns:
            List of scraped documents
        """
        logger.info("Scraping MARDI website for Bentong ginger research")
        
        documents = []
        base_url = "https://www.mardi.gov.my"
        
        try:
            # Search for Bentong ginger on MARDI website
            search_queries = [
                "Bentong ginger",
                "halia Bentong", 
                "Zingiber officinale",
                "gamma irradiation ginger"
            ]
            
            for query in search_queries:
                logger.info(f"Searching MARDI for: {query}")
                
                # Navigate to search page
                search_url = f"{base_url}/search?q={query}"
                self.driver.get(search_url)
                time.sleep(3)
                
                # Look for search results
                try:
                    results = self.wait.until(
                        EC.presence_of_all_elements_located((By.CSS_SELECTOR, ".search-result, .result-item, .publication-item"))
                    )
                    
                    for result in results[:10]:  # Limit to first 10 results
                        try:
                            title_elem = result.find_element(By.CSS_SELECTOR, "h3, .title, .publication-title")
                            title = title_elem.text.strip()
                            
                            # Look for link
                            link_elem = result.find_element(By.CSS_SELECTOR, "a")
                            url = link_elem.get_attribute("href")
                            
                            # Look for description/abstract
                            try:
                                desc_elem = result.find_element(By.CSS_SELECTOR, ".description, .abstract, .summary")
                                description = desc_elem.text.strip()
                            except NoSuchElementException:
                                description = ""
                            
                            # Look for date
                            try:
                                date_elem = result.find_element(By.CSS_SELECTOR, ".date, .published-date")
                                date = date_elem.text.strip()
                            except NoSuchElementException:
                                date = ""
                            
                            document = {
                                "title": title,
                                "url": url,
                                "description": description,
                                "date": date,
                                "source": "MARDI",
                                "query": query,
                                "scraped_at": datetime.now().isoformat()
                            }
                            
                            documents.append(document)
                            logger.info(f"Found MARDI document: {title[:50]}...")
                            
                        except Exception as e:
                            logger.warning(f"Error parsing MARDI result: {e}")
                            continue
                
                except TimeoutException:
                    logger.warning(f"No results found for MARDI query: {query}")
                    continue
                
                time.sleep(2)  # Rate limiting
        
        except Exception as e:
            logger.error(f"Error scraping MARDI website: {e}")
        
        return documents
    
    def scrape_myjurnal(self) -> List[Dict[str, Any]]:
        """
        Scrape MyJurnal for Bentong ginger research
        
        Returns:
            List of scraped documents
        """
        logger.info("Scraping MyJurnal for Bentong ginger research")
        
        documents = []
        base_url = "https://myjurnal.my"
        
        try:
            # Search queries for MyJurnal
            search_queries = [
                "Bentong ginger",
                "Zingiber officinale",
                "ginger Malaysia",
                "halia Malaysia"
            ]
            
            for query in search_queries:
                logger.info(f"Searching MyJurnal for: {query}")
                
                # Navigate to MyJurnal search
                search_url = f"{base_url}/search?q={query}"
                self.driver.get(search_url)
                time.sleep(3)
                
                # Look for journal articles
                try:
                    articles = self.wait.until(
                        EC.presence_of_all_elements_located((By.CSS_SELECTOR, ".article-item, .journal-item, .search-result"))
                    )
                    
                    for article in articles[:10]:  # Limit to first 10 results
                        try:
                            title_elem = article.find_element(By.CSS_SELECTOR, "h3, .title, .article-title")
                            title = title_elem.text.strip()
                            
                            # Look for link
                            link_elem = article.find_element(By.CSS_SELECTOR, "a")
                            url = link_elem.get_attribute("href")
                            
                            # Look for authors
                            try:
                                authors_elem = article.find_element(By.CSS_SELECTOR, ".authors, .author-list")
                                authors = authors_elem.text.strip()
                            except NoSuchElementException:
                                authors = ""
                            
                            # Look for journal name
                            try:
                                journal_elem = article.find_element(By.CSS_SELECTOR, ".journal, .publication")
                                journal = journal_elem.text.strip()
                            except NoSuchElementException:
                                journal = ""
                            
                            # Look for year
                            try:
                                year_elem = article.find_element(By.CSS_SELECTOR, ".year, .date")
                                year = year_elem.text.strip()
                            except NoSuchElementException:
                                year = ""
                            
                            document = {
                                "title": title,
                                "authors": authors,
                                "journal": journal,
                                "year": year,
                                "url": url,
                                "source": "MyJurnal",
                                "query": query,
                                "scraped_at": datetime.now().isoformat()
                            }
                            
                            documents.append(document)
                            logger.info(f"Found MyJurnal article: {title[:50]}...")
                            
                        except Exception as e:
                            logger.warning(f"Error parsing MyJurnal result: {e}")
                            continue
                
                except TimeoutException:
                    logger.warning(f"No results found for MyJurnal query: {query}")
                    continue
                
                time.sleep(2)  # Rate limiting
        
        except Exception as e:
            logger.error(f"Error scraping MyJurnal: {e}")
        
        return documents
    
    def scrape_university_repositories(self) -> List[Dict[str, Any]]:
        """
        Scrape Malaysian university repositories for theses and dissertations
        
        Returns:
            List of scraped documents
        """
        logger.info("Scraping Malaysian university repositories")
        
        documents = []
        
        # University repository URLs
        university_repos = [
            {
                "name": "UPM",
                "url": "https://www.upm.edu.my",
                "search_path": "/search?q=ginger"
            },
            {
                "name": "UKM", 
                "url": "https://www.ukm.my",
                "search_path": "/search?q=halia"
            },
            {
                "name": "USM",
                "url": "https://www.usm.my", 
                "search_path": "/search?q=Zingiber"
            }
        ]
        
        for uni in university_repos:
            try:
                logger.info(f"Scraping {uni['name']} repository")
                
                search_url = uni['url'] + uni['search_path']
                self.driver.get(search_url)
                time.sleep(3)
                
                # Look for thesis/dissertation results
                try:
                    results = self.wait.until(
                        EC.presence_of_all_elements_located((By.CSS_SELECTOR, ".thesis-item, .dissertation-item, .search-result"))
                    )
                    
                    for result in results[:5]:  # Limit to first 5 results per university
                        try:
                            title_elem = result.find_element(By.CSS_SELECTOR, "h3, .title, .thesis-title")
                            title = title_elem.text.strip()
                            
                            # Look for link
                            link_elem = result.find_element(By.CSS_SELECTOR, "a")
                            url = link_elem.get_attribute("href")
                            
                            # Look for author
                            try:
                                author_elem = result.find_element(By.CSS_SELECTOR, ".author, .student")
                                author = author_elem.text.strip()
                            except NoSuchElementException:
                                author = ""
                            
                            # Look for year
                            try:
                                year_elem = result.find_element(By.CSS_SELECTOR, ".year, .date")
                                year = year_elem.text.strip()
                            except NoSuchElementException:
                                year = ""
                            
                            document = {
                                "title": title,
                                "author": author,
                                "year": year,
                                "url": url,
                                "source": f"{uni['name']} Repository",
                                "type": "thesis",
                                "scraped_at": datetime.now().isoformat()
                            }
                            
                            documents.append(document)
                            logger.info(f"Found {uni['name']} thesis: {title[:50]}...")
                            
                        except Exception as e:
                            logger.warning(f"Error parsing {uni['name']} result: {e}")
                            continue
                
                except TimeoutException:
                    logger.warning(f"No results found for {uni['name']}")
                    continue
                
                time.sleep(2)  # Rate limiting
        
        except Exception as e:
            logger.error(f"Error scraping university repositories: {e}")
        
        return documents
    
    def save_scraped_data(self, documents: List[Dict[str, Any]], filename: str = "scraped_documents.json"):
        """
        Save scraped documents to JSON file
        
        Args:
            documents: List of scraped documents
            filename: Output filename
        """
        output_path = self.html_pages_dir / filename
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(documents, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Saved {len(documents)} scraped documents to {output_path}")
    
    def scrape_all_sources(self) -> List[Dict[str, Any]]:
        """
        Scrape all Malaysian academic sources
        
        Returns:
            Combined list of all scraped documents
        """
        logger.info("Starting comprehensive scraping of Malaysian academic sources")
        
        all_documents = []
        
        try:
            # Setup WebDriver
            self.setup_driver(headless=True)
            
            # Scrape MARDI
            mardi_docs = self.scrape_mardi_website()
            all_documents.extend(mardi_docs)
            
            # Scrape MyJurnal
            myjurnal_docs = self.scrape_myjurnal()
            all_documents.extend(myjurnal_docs)
            
            # Scrape university repositories
            uni_docs = self.scrape_university_repositories()
            all_documents.extend(uni_docs)
            
            # Save all documents
            self.save_scraped_data(all_documents)
            
            logger.info(f"Scraping completed: {len(all_documents)} total documents found")
            
        except Exception as e:
            logger.error(f"Error in comprehensive scraping: {e}")
        
        finally:
            # Always close the driver
            self.close_driver()
        
        return all_documents


def main():
    """Main execution function"""
    logger.info("Starting Selenium-based scraping of Malaysian academic sources")
    
    try:
        # Initialize scraper
        scraper = MalaysianAcademicScraper()
        
        # Scrape all sources
        documents = scraper.scrape_all_sources()
        
        # Print summary
        print(f"\nScraping Summary:")
        print(f"Total documents found: {len(documents)}")
        
        # Group by source
        sources = {}
        for doc in documents:
            source = doc.get('source', 'Unknown')
            if source not in sources:
                sources[source] = 0
            sources[source] += 1
        
        print(f"\nDocuments by source:")
        for source, count in sources.items():
            print(f"  {source}: {count}")
        
        logger.info("Selenium scraping completed")
        
    except Exception as e:
        logger.error(f"Error in main execution: {e}")
        raise


if __name__ == "__main__":
    main()
