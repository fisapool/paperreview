"""
Unit tests for downloader functionality
"""

import pytest
from bentong_ginger.core.downloader import DownloadManager

def test_filename_security(temp_output_dir, malicious_paper):
    """Test filename generation prevents path traversal"""
    manager = DownloadManager()
    manager.raw_pdfs_dir = temp_output_dir
    
    filename = manager.generate_filename(malicious_paper)
    
    # Should not contain path traversal
    assert '..' not in filename
    assert '/' not in filename
    assert '\\' not in filename
    assert filename.endswith('.pdf')

def test_filename_empty_fields(temp_output_dir, empty_paper):
    """Test filename generation with missing fields"""
    manager = DownloadManager()
    manager.raw_pdfs_dir = temp_output_dir
    
    filename = manager.generate_filename(empty_paper)
    
    # Should have fallback values
    assert filename.endswith('.pdf')
    assert len(filename) > 10
    assert 'unknown' in filename.lower()

def test_filename_normal_fields(temp_output_dir, sample_paper):
    """Test filename generation with normal fields"""
    manager = DownloadManager()
    manager.raw_pdfs_dir = temp_output_dir
    
    filename = manager.generate_filename(sample_paper)
    
    # Should contain expected components
    assert filename.endswith('.pdf')
    assert '2021' in filename
    assert 'Ahmad' in filename
    assert 'CrossRef' in filename

def test_path_traversal_protection(temp_output_dir):
    """Test that path traversal attempts are blocked"""
    manager = DownloadManager()
    manager.raw_pdfs_dir = temp_output_dir
    
    # Test various path traversal attempts
    malicious_papers = [
        {'title': '../../../etc/passwd', 'authors': ['test'], 'year': 2021, 'source': 'test'},
        {'title': '..\\..\\windows\\system32', 'authors': ['test'], 'year': 2021, 'source': 'test'},
        {'title': '/etc/passwd', 'authors': ['test'], 'year': 2021, 'source': 'test'},
    ]
    
    for paper in malicious_papers:
        filename = manager.generate_filename(paper)
        # Should not contain path separators
        assert '/' not in filename
        assert '\\' not in filename
        assert '..' not in filename
