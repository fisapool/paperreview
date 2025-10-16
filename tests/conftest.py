"""
Test configuration and fixtures for Bentong Ginger RAG Corpus
"""

import pytest
from pathlib import Path
import tempfile
import shutil

@pytest.fixture
def temp_output_dir():
    """Create temporary output directory for tests"""
    temp_dir = tempfile.mkdtemp()
    yield Path(temp_dir)
    shutil.rmtree(temp_dir)

@pytest.fixture
def sample_paper():
    """Sample paper metadata for testing"""
    return {
        'title': 'Effects of Gamma Irradiation on Bentong Ginger',
        'authors': ['Ahmad, M.', 'Siti, N.'],
        'year': 2021,
        'journal': 'Journal of Agricultural Science',
        'doi': '10.1234/test.2021.001',
        'url': 'https://example.com/paper.pdf',
        'source': 'CrossRef'
    }

@pytest.fixture
def malicious_paper():
    """Paper with malicious content for security testing"""
    return {
        'title': '../../../etc/passwd',
        'authors': ['../../evil'],
        'year': 2021,
        'source': 'test'
    }

@pytest.fixture
def empty_paper():
    """Paper with empty/missing fields for edge case testing"""
    return {
        'title': '',
        'authors': [],
        'year': None,
        'source': ''
    }
