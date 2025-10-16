"""
Async API client for Bentong Ginger RAG Corpus
"""

import asyncio
import aiohttp
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

class AsyncAPIClient:
    """Async API client for parallel requests"""
    
    def __init__(self, rate_limit: float = 1.0):
        self.rate_limit = rate_limit
        self.semaphore = asyncio.Semaphore(10)  # Max 10 concurrent requests
    
    async def check_unpaywall_batch(self, dois: List[str], email: str) -> Dict[str, Dict]:
        """Check Unpaywall for multiple DOIs in parallel"""
        async with aiohttp.ClientSession() as session:
            tasks = [self._check_single_unpaywall(session, doi, email) for doi in dois if doi]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            return {
                doi: result if not isinstance(result, Exception) else {'is_oa': False, 'error': str(result)}
                for doi, result in zip(dois, results)
            }
    
    async def _check_single_unpaywall(self, session: aiohttp.ClientSession, doi: str, email: str) -> Dict:
        """Check single DOI with rate limiting"""
        async with self.semaphore:
            await asyncio.sleep(self.rate_limit)
            url = f"https://api.unpaywall.org/v2/{doi}"
            params = {'email': email}
            
            try:
                async with session.get(url, params=params, timeout=30) as response:
                    response.raise_for_status()
                    data = await response.json()
                    return {
                        'is_oa': data.get('is_oa', False),
                        'oa_url': data.get('best_oa_location', {}).get('url', ''),
                        'license': data.get('best_oa_location', {}).get('license', ''),
                        'error': None
                    }
            except Exception as e:
                logger.error(f"Unpaywall error for {doi}: {e}")
                return {'is_oa': False, 'oa_url': '', 'error': str(e)}
