"""
Enhanced Research Tools Integration
Integrates Researchably, Scholarcy, and Sorcero for comprehensive research processing
"""

import requests
import json
import time
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
import yaml

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/enhanced_research_tools.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class EnhancedResearchTools:
    """Integration with Researchably, Scholarcy, and Sorcero"""
    
    def __init__(self, config_path: str = "config"):
        """Initialize enhanced research tools"""
        self.config_path = Path(config_path)
        self.load_config()
        
        # API endpoints (these would need to be configured with actual API keys)
        self.researchably_api = "https://api.researchably.com/v1"
        self.scholarcy_api = "https://api.scholarcy.com/v1"
        self.sorcero_api = "https://api.sorcero.com/v1"
        
        # Create output directories
        self.enhanced_dir = Path("sources/enhanced_analysis")
        self.enhanced_dir.mkdir(parents=True, exist_ok=True)
    
    def load_config(self):
        """Load configuration"""
        try:
            with open(self.config_path / "settings.yaml", 'r', encoding='utf-8') as f:
                self.settings = yaml.safe_load(f)
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            raise
    
    def search_researchably(self, query: str, max_results: int = 50) -> List[Dict[str, Any]]:
        """
        Search Researchably for relevant papers
        
        Args:
            query: Search query
            max_results: Maximum number of results
            
        Returns:
            List of papers from Researchably
        """
        logger.info(f"Searching Researchably for: {query}")
        
        try:
            # Note: This is a placeholder - actual implementation would require
            # Researchably API key and proper endpoint configuration
            headers = {
                'Authorization': f'Bearer {os.getenv("RESEARCHABLY_API_KEY", "")}',
                'Content-Type': 'application/json'
            }
            
            params = {
                'query': query,
                'limit': max_results,
                'fields': 'title,authors,abstract,doi,url,year,journal'
            }
            
            response = requests.get(
                f"{self.researchably_api}/search",
                headers=headers,
                params=params,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                papers = []
                
                for item in data.get('results', []):
                    paper = {
                        'title': item.get('title', ''),
                        'authors': item.get('authors', []),
                        'abstract': item.get('abstract', ''),
                        'doi': item.get('doi', ''),
                        'url': item.get('url', ''),
                        'year': item.get('year'),
                        'journal': item.get('journal', ''),
                        'source': 'Researchably',
                        'query': query
                    }
                    papers.append(paper)
                
                logger.info(f"Researchably search returned {len(papers)} results")
                return papers
            
            else:
                logger.error(f"Researchably API error: {response.status_code}")
                return []
        
        except Exception as e:
            logger.error(f"Error searching Researchably: {e}")
            return []
    
    def process_with_scholarcy(self, text: str, title: str = "") -> Dict[str, Any]:
        """
        Process text with Scholarcy for summarization and key point extraction
        
        Args:
            text: Text to process
            title: Document title
            
        Returns:
            Scholarcy analysis results
        """
        logger.info(f"Processing with Scholarcy: {title[:50]}...")
        
        try:
            # Note: This is a placeholder - actual implementation would require
            # Scholarcy API key and proper endpoint configuration
            headers = {
                'Authorization': f'Bearer {os.getenv("SCHOLARCY_API_KEY", "")}',
                'Content-Type': 'application/json'
            }
            
            data = {
                'text': text,
                'title': title,
                'options': {
                    'extract_key_points': True,
                    'generate_summary': True,
                    'identify_methods': True,
                    'extract_entities': True
                }
            }
            
            response = requests.post(
                f"{self.scholarcy_api}/analyze",
                headers=headers,
                json=data,
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                
                analysis = {
                    'summary': result.get('summary', ''),
                    'key_points': result.get('key_points', []),
                    'methods': result.get('methods', []),
                    'entities': result.get('entities', []),
                    'confidence_score': result.get('confidence_score', 0),
                    'processing_time': result.get('processing_time', 0)
                }
                
                logger.info(f"Scholarcy analysis completed for: {title[:50]}")
                return analysis
            
            else:
                logger.error(f"Scholarcy API error: {response.status_code}")
                return {}
        
        except Exception as e:
            logger.error(f"Error processing with Scholarcy: {e}")
            return {}
    
    def analyze_with_sorcero(self, text: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze content with Sorcero for scientific content analysis
        
        Args:
            text: Text to analyze
            metadata: Document metadata
            
        Returns:
            Sorcero analysis results
        """
        logger.info(f"Analyzing with Sorcero: {metadata.get('title', 'Unknown')[:50]}...")
        
        try:
            # Note: This is a placeholder - actual implementation would require
            # Sorcero API key and proper endpoint configuration
            headers = {
                'Authorization': f'Bearer {os.getenv("SORCERO_API_KEY", "")}',
                'Content-Type': 'application/json'
            }
            
            data = {
                'text': text,
                'metadata': metadata,
                'analysis_types': [
                    'scientific_entities',
                    'methodology_extraction',
                    'result_extraction',
                    'citation_analysis',
                    'domain_classification'
                ]
            }
            
            response = requests.post(
                f"{self.sorcero_api}/analyze",
                headers=headers,
                json=data,
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                
                analysis = {
                    'scientific_entities': result.get('scientific_entities', []),
                    'methodology': result.get('methodology', {}),
                    'results': result.get('results', []),
                    'citations': result.get('citations', []),
                    'domain': result.get('domain', ''),
                    'confidence': result.get('confidence', 0),
                    'relevance_score': result.get('relevance_score', 0)
                }
                
                logger.info(f"Sorcero analysis completed")
                return analysis
            
            else:
                logger.error(f"Sorcero API error: {response.status_code}")
                return {}
        
        except Exception as e:
            logger.error(f"Error analyzing with Sorcero: {e}")
            return {}
    
    def enhanced_paper_processing(self, paper: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process a single paper through all enhanced research tools
        
        Args:
            paper: Paper metadata and content
            
        Returns:
            Enhanced analysis results
        """
        enhanced_paper = paper.copy()
        
        # Get paper text (this would come from our text extraction pipeline)
        text = paper.get('text', '')
        if not text:
            logger.warning(f"No text content for paper: {paper.get('title', 'Unknown')}")
            return enhanced_paper
        
        # Process with Scholarcy
        scholarcy_analysis = self.process_with_scholarcy(text, paper.get('title', ''))
        enhanced_paper['scholarcy_analysis'] = scholarcy_analysis
        
        # Analyze with Sorcero
        sorcero_analysis = self.analyze_with_sorcero(text, paper)
        enhanced_paper['sorcero_analysis'] = sorcero_analysis
        
        # Calculate enhanced quality score
        enhanced_paper['enhanced_quality_score'] = self.calculate_enhanced_quality_score(
            paper, scholarcy_analysis, sorcero_analysis
        )
        
        return enhanced_paper
    
    def calculate_enhanced_quality_score(self, paper: Dict[str, Any], 
                                       scholarcy: Dict[str, Any], 
                                       sorcero: Dict[str, Any]) -> float:
        """
        Calculate enhanced quality score using multiple analysis tools
        
        Args:
            paper: Original paper data
            scholarcy: Scholarcy analysis results
            sorcero: Sorcero analysis results
            
        Returns:
            Enhanced quality score (0-1)
        """
        score = 0.0
        
        # Base score from original quality scoring
        base_score = paper.get('quality_score', 0) / 3.0  # Normalize to 0-1
        score += base_score * 0.3
        
        # Scholarcy confidence score
        scholarcy_confidence = scholarcy.get('confidence_score', 0)
        score += scholarcy_confidence * 0.3
        
        # Sorcero relevance score
        sorcero_relevance = sorcero.get('relevance_score', 0)
        score += sorcero_relevance * 0.2
        
        # Key points quality (more key points = higher quality)
        key_points = scholarcy.get('key_points', [])
        key_points_score = min(len(key_points) / 10.0, 1.0)  # Normalize to 0-1
        score += key_points_score * 0.1
        
        # Scientific entities (more entities = more scientific content)
        entities = sorcero.get('scientific_entities', [])
        entities_score = min(len(entities) / 20.0, 1.0)  # Normalize to 0-1
        score += entities_score * 0.1
        
        return min(score, 1.0)  # Cap at 1.0
    
    def process_corpus_with_enhanced_tools(self, corpus_file: str = "corpus/chunks.jsonl"):
        """
        Process entire corpus with enhanced research tools
        
        Args:
            corpus_file: Path to corpus chunks file
        """
        if not Path(corpus_file).exists():
            logger.error(f"Corpus file not found: {corpus_file}")
            return
        
        logger.info(f"Processing corpus with enhanced research tools: {corpus_file}")
        
        enhanced_corpus = []
        
        # Read corpus chunks
        with open(corpus_file, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                if line.strip():
                    try:
                        chunk = json.loads(line)
                        
                        # Process with enhanced tools
                        enhanced_chunk = self.enhanced_paper_processing(chunk)
                        enhanced_corpus.append(enhanced_chunk)
                        
                        if line_num % 10 == 0:
                            logger.info(f"Processed {line_num} chunks")
                        
                        # Rate limiting
                        time.sleep(1)
                    
                    except json.JSONDecodeError as e:
                        logger.error(f"Error parsing line {line_num}: {e}")
                        continue
        
        # Save enhanced corpus
        enhanced_file = self.enhanced_dir / "enhanced_corpus.jsonl"
        with open(enhanced_file, 'w', encoding='utf-8') as f:
            for chunk in enhanced_corpus:
                f.write(json.dumps(chunk, ensure_ascii=False) + '\n')
        
        logger.info(f"Enhanced corpus saved to: {enhanced_file}")
        logger.info(f"Processed {len(enhanced_corpus)} chunks with enhanced tools")
        
        return enhanced_corpus


def main():
    """Main execution function"""
    logger.info("Starting enhanced research tools processing")
    
    try:
        # Initialize enhanced tools
        enhanced_tools = EnhancedResearchTools()
        
        # Process corpus with enhanced tools
        enhanced_corpus = enhanced_tools.process_corpus_with_enhanced_tools()
        
        # Print summary
        print(f"\nEnhanced Processing Summary:")
        print(f"Total chunks processed: {len(enhanced_corpus)}")
        
        # Calculate average enhanced quality score
        if enhanced_corpus:
            avg_quality = sum(chunk.get('enhanced_quality_score', 0) for chunk in enhanced_corpus) / len(enhanced_corpus)
            print(f"Average enhanced quality score: {avg_quality:.3f}")
        
        logger.info("Enhanced research tools processing completed")
        
    except Exception as e:
        logger.error(f"Error in main execution: {e}")
        raise


if __name__ == "__main__":
    main()
