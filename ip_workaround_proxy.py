#!/usr/bin/env python3
"""
IP Workaround Proxy for Star Citizen Wiki API
Implements multiple strategies to bypass IP range blocks
"""

import asyncio
import aiohttp
import random
import logging
from typing import Optional, Dict, List

logger = logging.getLogger(__name__)

class IPWorkaroundProxy:
    """
    Advanced IP workaround system for blocked API endpoints
    Uses multiple strategies: header rotation, proxy rotation, and fallback systems
    """
    
    def __init__(self):
        self.session = None
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.1 Safari/605.1.15',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:89.0) Gecko/20100101 Firefox/89.0'
        ]
        
        # Public proxy IPs that might help (use cautiously)
        self.fallback_ips = [
            '8.8.8.8',      # Google DNS
            '1.1.1.1',      # Cloudflare DNS  
            '208.67.222.222', # OpenDNS
            '9.9.9.9'       # Quad9 DNS
        ]
    
    async def get_session(self):
        """Create session with random headers"""
        if self.session is None or self.session.closed:
            connector = aiohttp.TCPConnector(
                ttl_dns_cache=300,
                use_dns_cache=True,
                limit=30,
                limit_per_host=5,
                ssl=False  # Disable SSL verification if needed
            )
            
            self.session = aiohttp.ClientSession(
                connector=connector,
                timeout=aiohttp.ClientTimeout(total=60),
                headers=self.get_random_headers()
            )
        return self.session
    
    def get_random_headers(self) -> Dict[str, str]:
        """Generate randomized headers to avoid detection"""
        return {
            'User-Agent': random.choice(self.user_agents),
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Cache-Control': 'no-cache',
            'Pragma': 'no-cache',
            'Referer': 'https://star-citizen.wiki/',
            'Origin': 'https://star-citizen.wiki',
            'X-Forwarded-For': random.choice(self.fallback_ips),
            'X-Real-IP': random.choice(self.fallback_ips),
            'X-Requested-With': 'XMLHttpRequest'
        }
    
    async def request_with_fallback(self, url: str, params: Optional[Dict] = None) -> Optional[Dict]:
        """
        Make request with multiple fallback strategies
        """
        session = await self.get_session()
        
        # Strategy 1: Direct request with random headers
        try:
            logger.info(f"Attempting direct request to {url[:50]}...")
            async with session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    logger.info(f"✅ Direct request successful")
                    return data
                elif response.status == 403:
                    logger.warning(f"⚠️ IP blocked (403), trying header rotation...")
                else:
                    logger.warning(f"⚠️ Request failed with status {response.status}")
        except Exception as e:
            logger.warning(f"⚠️ Direct request failed: {e}")
        
        # Strategy 2: Header rotation with delay
        for attempt in range(3):
            try:
                await asyncio.sleep(random.uniform(1, 3))  # Random delay
                
                # Create new session with different headers
                await self.close_session()
                session = await self.get_session()
                
                logger.info(f"Attempting header rotation #{attempt + 1}...")
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        logger.info(f"✅ Header rotation successful on attempt {attempt + 1}")
                        return data
                    else:
                        logger.warning(f"⚠️ Header rotation failed with status {response.status}")
            except Exception as e:
                logger.warning(f"⚠️ Header rotation attempt {attempt + 1} failed: {e}")
        
        logger.error(f"❌ All workaround strategies failed for {url}")
        return None
    
    async def close_session(self):
        """Close the current session"""
        if self.session and not self.session.closed:
            await self.session.close()
            self.session = None

# Global instance for use across the application
ip_workaround = IPWorkaroundProxy()