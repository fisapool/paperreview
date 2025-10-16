"""
Unit tests for searcher functionality
"""

import pytest
import time
from unittest.mock import Mock, patch
from bentong_ginger.core.searcher import APISearcher

def test_deduplication_performance():
    """Test O(1) deduplication with large dataset"""
    searcher = APISearcher()
    papers = [{'title': f'Paper {i}', 'doi': f'10.{i}'} for i in range(1000)]
    
    # Should complete quickly (< 1 second)
    start = time.time()
    deduplicated = searcher._deduplicate_papers(papers)
    duration = time.time() - start
    
    assert duration < 1.0, "Deduplication too slow"
    assert len(deduplicated) == 1000

@patch('requests.Session.get')
def test_crossref_search(mock_get, sample_paper):
    """Test CrossRef API search with mocked response"""
    mock_response = Mock()
    mock_response.json.return_value = {
        'message': {'items': [sample_paper]}
    }
    mock_get.return_value = mock_response
    
    searcher = APISearcher()
    results = searcher.search_crossref('test query')
    
    assert len(results) > 0
    assert results[0]['title'] == sample_paper['title']

def test_deduplication_logic():
    """Test deduplication logic with various scenarios"""
    searcher = APISearcher()
    
    # Test with DOIs
    papers_with_doi = [
        {'title': 'Paper 1', 'doi': '10.1234/test1'},
        {'title': 'Paper 2', 'doi': '10.1234/test1'},  # Duplicate DOI
        {'title': 'Paper 3', 'doi': '10.1234/test2'}
    ]
    
    deduplicated = searcher._deduplicate_papers(papers_with_doi)
    assert len(deduplicated) == 2  # Should remove duplicate DOI
    
    # Test with titles only
    papers_with_titles = [
        {'title': 'Same Title', 'doi': ''},
        {'title': 'Same Title', 'doi': ''},  # Duplicate title
        {'title': 'Different Title', 'doi': ''}
    ]
    
    deduplicated = searcher._deduplicate_papers(papers_with_titles)
    assert len(deduplicated) == 2  # Should remove duplicate title
