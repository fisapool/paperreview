"""
API Search functionality for Bentong Ginger RAG Corpus
Refactored from scripts/01_search_apis.py with security and performance improvements
"""

import requests
import time
import csv
import json
import yaml
import asyncio
from typing import List, Dict, Any, Optional
from pathlib import Path
from datetime import datetime
import logging

from ..utils.security import setup_secure_logging
from ..utils.rate_limiter import ExponentialBackoff
from ..async_client.api_client import AsyncAPIClient

logger = setup_secure_logging('logs/api_search.log')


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
        
        # Rate limiting with exponential backoff
        self.rate_limiter = ExponentialBackoff(base_delay=1.0, max_delay=60.0, max_retries=3)
    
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
    
    def search_crossref(self, query: str, max_results: int = 100) -> List[Dict[str, Any]]:
        """
        Search CrossRef API for papers
        
        Args:
            query: Search query string
            max_results: Maximum number of results to return
            
        Returns:
            List of paper metadata dictionaries
        """
        def _search():
            url = "https://api.crossref.org/works"
            params = {
                'query': query,
                'rows': min(max_results, 100),  # CrossRef limit
                'sort': 'relevance',
                'order': 'desc'
            }
            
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
        
        try:
            return self.rate_limiter.retry_with_backoff(_search)
        except Exception as e:
            logger.error(f"CrossRef API error for query '{query}': {e}")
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
        def _search():
            url = "https://api.semanticscholar.org/graph/v1/paper/search"
            params = {
                'query': query,
                'limit': min(max_results, 100),  # Semantic Scholar limit
                'fields': 'title,authors,year,venue,abstract,paperId,openAccessPdf'
            }
            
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
        
        try:
            return self.rate_limiter.retry_with_backoff(_search)
        except Exception as e:
            logger.error(f"Semantic Scholar API error for query '{query}': {e}")
            return []
    
    def _deduplicate_papers(self, papers: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Deduplicate papers using O(1) set-based approach
        
        Args:
            papers: List of paper dictionaries
            
        Returns:
            Deduplicated list of papers
        """
        seen_dois = set()
        seen_titles = set()
        deduplicated = []
        
        for paper in papers:
            doi = paper.get('doi', '')
            title_key = paper.get('title', '').lower().strip()
            
            if doi and doi not in seen_dois:
                seen_dois.add(doi)
                if title_key:
                    seen_titles.add(title_key)
                deduplicated.append(paper)
            elif title_key and title_key not in seen_titles:
                seen_titles.add(title_key)
                deduplicated.append(paper)
        
        return deduplicated
    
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
        seen_titles = set()
        
        for query in queries:
            logger.info(f"Searching with query: '{query}'")
            
            # Search CrossRef
            crossref_papers = self.search_crossref(query)
            for paper in crossref_papers:
                if paper['doi'] and paper['doi'] not in seen_dois:
                    seen_dois.add(paper['doi'])
                    all_papers.append(paper)
                elif not paper['doi']:
                    title_key = paper['title'].lower().strip()
                    if title_key and title_key not in seen_titles:
                        seen_titles.add(title_key)
                        all_papers.append(paper)
            
            # Search Semantic Scholar
            semantic_papers = self.search_semantic_scholar(query)
            for paper in semantic_papers:
                title_key = paper['title'].lower().strip()
                doi = paper.get('doi', '')
                if doi and doi not in seen_dois:
                    seen_dois.add(doi)
                    if title_key:
                        seen_titles.add(title_key)
                    all_papers.append(paper)
                elif title_key and title_key not in seen_titles:
                    seen_titles.add(title_key)
                    all_papers.append(paper)
            
            # Small delay between queries
            time.sleep(2)
        
        # Check Unpaywall for papers with DOIs using async batch processing
        logger.info("Checking Unpaywall for open access availability...")
        dois = [p.get('doi') for p in all_papers if p.get('doi')]
        if dois:
            async_client = AsyncAPIClient(rate_limit=1.0)
            oa_results = asyncio.run(async_client.check_unpaywall_batch(dois, 'bookmyrumah@gmail.com'))
            for paper in all_papers:
                if paper.get('doi') and paper['doi'] in oa_results:
                    paper.update(oa_results[paper['doi']])
        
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
