"""
Unit tests for async API client
"""

import pytest
import asyncio
from bentong_ginger.async_client.api_client import AsyncAPIClient

@pytest.mark.asyncio
async def test_unpaywall_batch():
    """Test batch Unpaywall checking"""
    client = AsyncAPIClient(rate_limit=0.1)
    dois = ['10.1234/test1', '10.1234/test2', 'invalid-doi']
    
    results = await client.check_unpaywall_batch(dois, 'test@example.com')
    
    assert len(results) == 3
    assert all('is_oa' in result for result in results.values())

@pytest.mark.asyncio
async def test_semaphore_limiting():
    """Test that semaphore limits concurrent requests"""
    client = AsyncAPIClient(rate_limit=0.1)
    
    # Test with many DOIs to verify semaphore works
    many_dois = [f'10.1234/test{i}' for i in range(20)]
    
    start_time = asyncio.get_event_loop().time()
    results = await client.check_unpaywall_batch(many_dois, 'test@example.com')
    end_time = asyncio.get_event_loop().time()
    
    # Should take some time due to rate limiting
    assert end_time - start_time > 1.0
    assert len(results) == 20
