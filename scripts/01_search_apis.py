"""
API Search Script for Bentong Ginger RAG Corpus
Searches CrossRef, Semantic Scholar, and Unpaywall APIs for relevant papers
Refactored to use bentong_ginger package modules
"""

from bentong_ginger.core.searcher import APISearcher
from bentong_ginger.utils.security import setup_secure_logging

logger = setup_secure_logging('logs/api_search.log')


# All functionality moved to bentong_ginger.core.searcher module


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
