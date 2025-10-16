"""
Download Manager for Bentong Ginger RAG Corpus
Downloads PDFs from curated candidate list with logging and rate limiting
Refactored to use bentong_ginger package modules
"""

from bentong_ginger.core.downloader import DownloadManager
from bentong_ginger.utils.security import setup_secure_logging

logger = setup_secure_logging('logs/download_manager.log')


# All functionality moved to bentong_ginger.core.downloader module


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
