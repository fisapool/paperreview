"""
Integration tests for the complete pipeline
"""

import pytest
from unittest.mock import patch, Mock

def test_search_download_pipeline(temp_output_dir):
    """Integration test: search -> download pipeline"""
    from bentong_ginger.core.searcher import APISearcher
    from bentong_ginger.core.downloader import DownloadManager
    
    # Mock the API responses
    with patch('requests.Session.get') as mock_get:
        mock_response = Mock()
        mock_response.json.return_value = {
            'message': {'items': [{
                'title': 'Test Paper',
                'authors': [{'given': 'Test', 'family': 'Author'}],
                'year': 2021,
                'journal': 'Test Journal',
                'doi': '10.1234/test',
                'url': 'https://example.com/paper.pdf'
            }]}
        }
        mock_get.return_value = mock_response
        
        # Search (with small limit)
        searcher = APISearcher()
        papers = searcher.search_crossref('Bentong ginger', max_results=2)
        
        assert len(papers) > 0
        
        # Download
        downloader = DownloadManager()
        downloader.raw_pdfs_dir = temp_output_dir
        
        for paper in papers[:1]:  # Download just one
            result = downloader.download_single_paper(paper)
            if result['status'] == 'success':
                assert (temp_output_dir / result['file_path']).exists()

def test_config_validation():
    """Test that Pydantic configuration validation works"""
    from bentong_ginger.config.settings import Settings, TextProcessingConfig, DownloadConfig
    
    # Test valid configuration
    valid_config = TextProcessingConfig(
        chunk_size_tokens=800,
        chunk_overlap_tokens=160,
        min_chunk_size=100,
        max_chunk_size=1200
    )
    assert valid_config.chunk_size_tokens == 800
    
    # Test invalid configuration
    with pytest.raises(ValueError):
        TextProcessingConfig(
            chunk_size_tokens=100,
            chunk_overlap_tokens=200  # Overlap > chunk size should fail
        )

def test_security_logging():
    """Test that secret redaction works in logging"""
    from bentong_ginger.utils.security import SecretRedactingFormatter
    import logging
    
    formatter = SecretRedactingFormatter()
    
    # Create a log record with secrets
    record = logging.LogRecord(
        name='test',
        level=logging.INFO,
        pathname='',
        lineno=0,
        msg='API key: sk-1234567890abcdef',
        args=(),
        exc_info=None
    )
    
    formatted = formatter.format(record)
    assert '[REDACTED]' in formatted
    assert 'sk-1234567890abcdef' not in formatted
