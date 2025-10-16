"""
API Search Script for Bentong Ginger RAG Corpus
Searches CrossRef, Semantic Scholar, and Unpaywall APIs for relevant papers
"""

import requests
import time
import csv
import json
import yaml
from typing import List, Dict, Any, Optional
from pathlib import Path
from datetime import datetime
import logging

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/api_search.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class APISearcher:
    """Search multiple APIs for Bentong ginger research papers"""
    
    def __init__(self, config_path: str = "config"):
        """Initialize with configuration"""
        self.config_path = Path(config_path)
        self.load_config()
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'BentongGingerRAG/1.0 (Academic Research)'
        })
        
        # Rate limiting
        self.last_request_time = 0
        self.min_request_interval = 1.0  # 1 second between requests
    
    def load_config(self):
        """Load configuration files"""
        try:
            with open(self.config_path / "keywords.yaml", 'r', encoding='utf-8') as f:
                self.keywords = yaml.safe_load(f)
            
            with open(self.config_path / "sources.yaml", 'r', encoding='utf-8') as f:
                self.sources = yaml.safe_load(f)
            
            with open(self.config_path / "settings.yaml", 'r', encoding='utf-8') as f:
                self.settings = yaml.safe_load(f)
                
        except FileNotFoundError as e:
            logger.error(f"Configuration file not found: {e}")
            raise
        except yaml.YAMLError as e:
            logger.error(f"Error parsing YAML configuration: {e}")
            raise
    
    def rate_limit(self):
        """Implement rate limiting"""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        
        if time_since_last < self.min_request_interval:
            sleep_time = self.min_request_interval - time_since_last
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    def search_crossref(self, query: str, max_results: int = 100) -> List[Dict[str, Any]]:
        """
        Search CrossRef API for papers
        
        Args:
            query: Search query string
            max_results: Maximum number of results to return
            
        Returns:
            List of paper metadata dictionaries
        """
        self.rate_limit()
        
        url = "https://api.crossref.org/works"
        params = {
            'query': query,
            'rows': min(max_results, 100),  # CrossRef limit
            'sort': 'relevance',
            'order': 'desc'
        }
        
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            papers = []
            
            for item in data.get('message', {}).get('items', []):
                paper = {
                    'title': item.get('title', [''])[0] if item.get('title') else '',
                    'authors': [author.get('given', '') + ' ' + author.get('family', '') 
                              for author in item.get('author', [])],
                    'year': item.get('published-print', {}).get('date-parts', [[None]])[0][0],
                    'journal': item.get('container-title', [''])[0] if item.get('container-title') else '',
                    'doi': item.get('DOI', ''),
                    'url': item.get('URL', ''),
                    'abstract': item.get('abstract', ''),
                    'source': 'CrossRef',
                    'query': query
                }
                
                # Filter out papers without titles
                if paper['title']:
                    papers.append(paper)
            
            logger.info(f"CrossRef search '{query}': {len(papers)} results")
            return papers
            
        except requests.exceptions.RequestException as e:
            logger.error(f"CrossRef API error for query '{query}': {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error in CrossRef search: {e}")
            return []
    
    def search_semantic_scholar(self, query: str, max_results: int = 100) -> List[Dict[str, Any]]:
        """
        Search Semantic Scholar API for papers
        
        Args:
            query: Search query string
            max_results: Maximum number of results to return
            
        Returns:
            List of paper metadata dictionaries
        """
        self.rate_limit()
        
        url = "https://api.semanticscholar.org/graph/v1/paper/search"
        params = {
            'query': query,
            'limit': min(max_results, 100),  # Semantic Scholar limit
            'fields': 'title,authors,year,venue,abstract,paperId,openAccessPdf'
        }
        
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            papers = []
            
            for item in data.get('data', []):
                # Extract authors
                authors = []
                for author in item.get('authors', []):
                    name = author.get('name', '')
                    if name:
                        authors.append(name)
                
                paper = {
                    'title': item.get('title', ''),
                    'authors': authors,
                    'year': item.get('year'),
                    'journal': item.get('venue', ''),
                    'doi': '',  # Semantic Scholar doesn't always provide DOI
                    'url': f"https://www.semanticscholar.org/paper/{item.get('paperId', '')}",
                    'abstract': item.get('abstract', ''),
                    'source': 'Semantic Scholar',
                    'query': query,
                    'open_access_pdf': item.get('openAccessPdf', {}).get('url', '')
                }
                
                if paper['title']:
                    papers.append(paper)
            
            logger.info(f"Semantic Scholar search '{query}': {len(papers)} results")
            return papers
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Semantic Scholar API error for query '{query}': {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error in Semantic Scholar search: {e}")
            return []
    
    def check_unpaywall(self, doi: str) -> Dict[str, Any]:
        """
        Check Unpaywall for open access availability
        
        Args:
            doi: DOI string
            
        Returns:
            Dictionary with OA information
        """
        if not doi:
            return {'is_oa': False, 'oa_url': '', 'error': 'No DOI provided'}
        
        self.rate_limit()
        
        url = f"https://api.unpaywall.org/v2/{doi}"
        params = {
            'email': 'bookmyrumah@gmail.com'  # Required by Unpaywall
        }
        
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            return {
                'is_oa': data.get('is_oa', False),
                'oa_url': data.get('best_oa_location', {}).get('url', ''),
                'license': data.get('best_oa_location', {}).get('license', ''),
                'error': None
            }
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Unpaywall API error for DOI '{doi}': {e}")
            return {'is_oa': False, 'oa_url': '', 'error': str(e)}
        except Exception as e:
            logger.error(f"Unexpected error in Unpaywall check: {e}")
            return {'is_oa': False, 'oa_url': '', 'error': str(e)}
    
    def search_all_apis(self, queries: List[str]) -> List[Dict[str, Any]]:
        """
        Search all APIs with given queries
        
        Args:
            queries: List of search query strings
            
        Returns:
            Combined list of papers from all APIs
        """
        all_papers = []
        seen_dois = set()
        
        for query in queries:
            logger.info(f"Searching with query: '{query}'")
            
            # Search CrossRef
            crossref_papers = self.search_crossref(query)
            for paper in crossref_papers:
                if paper['doi'] and paper['doi'] not in seen_dois:
                    seen_dois.add(paper['doi'])
                    all_papers.append(paper)
                elif not paper['doi'] and paper['title'] not in [p['title'] for p in all_papers]:
                    all_papers.append(paper)
            
            # Search Semantic Scholar
            semantic_papers = self.search_semantic_scholar(query)
            for paper in semantic_papers:
                if paper['title'] not in [p['title'] for p in all_papers]:
                    all_papers.append(paper)
            
            # Small delay between queries
            time.sleep(2)
        
        # Check Unpaywall for papers with DOIs
        logger.info("Checking Unpaywall for open access availability...")
        for paper in all_papers:
            if paper.get('doi'):
                oa_info = self.check_unpaywall(paper['doi'])
                paper.update(oa_info)
        
        logger.info(f"Total unique papers found: {len(all_papers)}")
        return all_papers
    
    def save_results(self, papers: List[Dict[str, Any]], output_file: str = "logs/api_search_results.csv"):
        """
        Save search results to CSV file
        
        Args:
            papers: List of paper dictionaries
            output_file: Output CSV file path
        """
        if not papers:
            logger.warning("No papers to save")
            return
        
        # Ensure output directory exists
        Path(output_file).parent.mkdir(parents=True, exist_ok=True)
        
        # Define CSV columns
        fieldnames = [
            'title', 'authors', 'year', 'journal', 'doi', 'url', 'abstract',
            'source', 'query', 'is_oa', 'oa_url', 'license', 'error'
        ]
        
        with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            
            for paper in papers:
                # Flatten authors list
                paper_copy = paper.copy()
                paper_copy['authors'] = '; '.join(paper.get('authors', []))
                writer.writerow(paper_copy)
        
        logger.info(f"Saved {len(papers)} papers to {output_file}")
    
    def generate_search_queries(self) -> List[str]:
        """Generate search queries from configuration"""
        queries = []
        
        # English core keywords
        for keyword in self.keywords['english_core']:
            queries.append(f'"{keyword}"')
        
        # Additional English keywords for Malaysian focus
        for keyword in self.keywords['english_core']:
            if 'Malaysia' in keyword or 'MARDI' in keyword:
                queries.append(f'"{keyword}"')
        
        # Combined queries
        for keyword in self.keywords['english_core'][:3]:  # Top 3 English keywords
            for location in self.keywords['location_institution_terms'][:3]:  # Top 3 locations
                queries.append(f'"{keyword}" AND "{location}"')
        
        # Boolean queries from config
        queries.extend(self.keywords['search_templates']['boolean_queries'])
        
        return queries


def main():
    """Main execution function"""
    logger.info("Starting API search for Bentong ginger research")
    
    try:
        # Initialize searcher
        searcher = APISearcher()
        
        # Generate search queries
        queries = searcher.generate_search_queries()
        logger.info(f"Generated {len(queries)} search queries")
        
        # Search all APIs
        papers = searcher.search_all_apis(queries)
        
        # Save results
        searcher.save_results(papers)
        
        # Print summary
        print(f"\nSearch completed!")
        print(f"Total papers found: {len(papers)}")
        print(f"Results saved to: logs/api_search_results.csv")
        
        # Show sample results
        if papers:
            print(f"\nSample results:")
            for i, paper in enumerate(papers[:3]):
                print(f"{i+1}. {paper['title'][:80]}...")
                print(f"   Authors: {', '.join(paper['authors'][:3])}")
                print(f"   Year: {paper['year']}, Journal: {paper['journal']}")
                print(f"   DOI: {paper['doi']}, OA: {paper.get('is_oa', False)}")
                print()
        
    except Exception as e:
        logger.error(f"Error in main execution: {e}")
        raise


if __name__ == "__main__":
    main()
