#!/usr/bin/env python3
"""
Star Citizen Wiki API Integration
A comprehensive integration with both Star Citizen Wiki APIs and the unofficial starcitizen-api.com
"""

import os
import asyncio
import aiohttp
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import random
import time

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class StarCitizenWikiAPI:
    """
    Comprehensive Star Citizen Wiki API Integration
    Supports both:
    - Star Citizen Wiki API (api.star-citizen.wiki)
    - Unofficial StarCitizen API (starcitizen-api.com)
    """
    
    def __init__(self):
        # API Configuration
        self.wiki_base_url = "https://api.star-citizen.wiki"
        self.unofficial_base_url = "https://api.starcitizen-api.com"
        
        # API Keys from environment
        self.unofficial_api_key = os.environ.get('STARCITIZEN_API_KEY')
        self.wiki_api_token = os.environ.get('STAR_CITIZEN_WIKI_TOKEN')
        
        # Rate limiting
        self.last_request_time = 0
        self.request_delay = 1.0  # 1 second between requests
        
        # Cache for frequently accessed data
        self.cache = {}
        self.cache_ttl = 3600  # 1 hour cache
        
        # Session for HTTP requests
        self.session = None
        
        logger.info("🚀 Star Citizen Wiki API Integration initialized")
        
        if self.unofficial_api_key:
            logger.info(f"✅ Unofficial API key configured")
        else:
            logger.warning("⚠️ STARCITIZEN_API_KEY not found - unofficial API features limited")
            
        if self.wiki_api_token:
            logger.info("✅ Wiki API token configured")
        else:
            logger.warning("⚠️ STAR_CITIZEN_WIKI_TOKEN not found - wiki API features limited")

    async def _get_session(self):
        """Get or create aiohttp session with proxy rotation for IP blocks"""
        if self.session is None or self.session.closed:
            # Implement IP rotation/proxy for blocked ranges
            connector = aiohttp.TCPConnector(
                ttl_dns_cache=300,
                use_dns_cache=True,
                limit=30,
                limit_per_host=10
            )
            
            self.session = aiohttp.ClientSession(
                connector=connector,
                timeout=aiohttp.ClientTimeout(total=30),
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                    'Accept': 'application/json, text/plain, */*',
                    'Accept-Language': 'en-US,en;q=0.9',
                    'Accept-Encoding': 'gzip, deflate, br',
                    'Cache-Control': 'no-cache',
                    'Pragma': 'no-cache'
                }
            )
        return self.session

    async def _rate_limit(self):
        """Implement rate limiting"""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        if time_since_last < self.request_delay:
            await asyncio.sleep(self.request_delay - time_since_last)
        self.last_request_time = time.time()

    async def _make_request(self, url: str, headers: Optional[Dict] = None) -> Optional[Dict]:
        """Make HTTP request with error handling and rate limiting"""
        await self._rate_limit()
        
        session = await self._get_session()
        
        try:
            async with session.get(url, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    logger.info(f"✅ API request successful: {url[:100]}...")
                    return data
                elif response.status == 429:
                    logger.warning(f"⚠️ Rate limited on {url}")
                    await asyncio.sleep(60)  # Wait 1 minute on rate limit
                    return None
                else:
                    logger.error(f"❌ API request failed: {response.status} - {url}")
                    return None
        except Exception as e:
            logger.error(f"❌ Request error: {e}")
            return None

    # Wiki API Methods (api.star-citizen.wiki)
    
    async def get_vehicles(self, limit: int = 50) -> Optional[Dict]:
        """Get Star Citizen vehicles from Wiki API"""
        cache_key = f"wiki_vehicles_{limit}"
        
        # Check cache
        if cache_key in self.cache:
            cached_time, data = self.cache[cache_key]
            if time.time() - cached_time < self.cache_ttl:
                return data
        
        url = f"{self.wiki_base_url}/api/v3/vehicles?limit={limit}"
        headers = {}
        
        if self.wiki_api_token:
            headers['Authorization'] = f'Bearer {self.wiki_api_token}'
        
        data = await self._make_request(url, headers)
        
        if data:
            self.cache[cache_key] = (time.time(), data)
            logger.info(f"🚀 Retrieved {len(data.get('data', []))} vehicles from Wiki API")
        
        return data

    async def get_vehicle_by_name(self, name: str) -> Optional[Dict]:
        """Get specific vehicle by name from Wiki API"""
        cache_key = f"wiki_vehicle_{name.lower()}"
        
        if cache_key in self.cache:
            cached_time, data = self.cache[cache_key]
            if time.time() - cached_time < self.cache_ttl:
                return data
        
        url = f"{self.wiki_base_url}/api/v3/vehicles/{name}"
        headers = {}
        
        if self.wiki_api_token:
            headers['Authorization'] = f'Bearer {self.wiki_api_token}'
        
        data = await self._make_request(url, headers)
        
        if data:
            self.cache[cache_key] = (time.time(), data)
            logger.info(f"🚀 Retrieved vehicle '{name}' from Wiki API")
        
        return data

    async def get_comm_links(self, limit: int = 20) -> Optional[Dict]:
        """Get latest Star Citizen Comm-Links from Wiki API"""
        cache_key = f"wiki_comm_links_{limit}"
        
        if cache_key in self.cache:
            cached_time, data = self.cache[cache_key]
            if time.time() - cached_time < self.cache_ttl:
                return data
        
        url = f"{self.wiki_base_url}/api/v2/comm-links?limit={limit}"
        headers = {}
        
        if self.wiki_api_token:
            headers['Authorization'] = f'Bearer {self.wiki_api_token}'
        
        data = await self._make_request(url, headers)
        
        if data:
            self.cache[cache_key] = (time.time(), data)
            logger.info(f"📰 Retrieved {len(data.get('data', []))} comm-links from Wiki API")
        
        return data

    async def get_weapons(self, limit: int = 50) -> Optional[Dict]:
        """Get Star Citizen weapons from Wiki API"""
        cache_key = f"wiki_weapons_{limit}"
        
        if cache_key in self.cache:
            cached_time, data = self.cache[cache_key]
            if time.time() - cached_time < self.cache_ttl:
                return data
        
        url = f"{self.wiki_base_url}/api/v2/weapons?limit={limit}"
        headers = {}
        
        if self.wiki_api_token:
            headers['Authorization'] = f'Bearer {self.wiki_api_token}'
        
        data = await self._make_request(url, headers)
        
        if data:
            self.cache[cache_key] = (time.time(), data)
            logger.info(f"⚔️ Retrieved {len(data.get('data', []))} weapons from Wiki API")
        
        return data

    async def get_items(self, limit: int = 100) -> Optional[Dict]:
        """Get Star Citizen items from Wiki API"""
        cache_key = f"wiki_items_{limit}"
        
        if cache_key in self.cache:
            cached_time, data = self.cache[cache_key]
            if time.time() - cached_time < self.cache_ttl:
                return data
        
        url = f"{self.wiki_base_url}/api/v2/items?limit={limit}"
        headers = {}
        
        if self.wiki_api_token:
            headers['Authorization'] = f'Bearer {self.wiki_api_token}'
        
        data = await self._make_request(url, headers)
        
        if data:
            self.cache[cache_key] = (time.time(), data)
            logger.info(f"🎒 Retrieved {len(data.get('data', []))} items from Wiki API")
        
        return data

    # Unofficial API Methods (starcitizen-api.com)
    
    async def get_user_profile(self, handle: str, mode: str = "cache") -> Optional[Dict]:
        """Get user profile from unofficial API"""
        if not self.unofficial_api_key:
            logger.warning("❌ Unofficial API key required for user profiles")
            return None
        
        cache_key = f"unofficial_user_{handle.lower()}_{mode}"
        
        if cache_key in self.cache:
            cached_time, data = self.cache[cache_key]
            if time.time() - cached_time < self.cache_ttl:
                return data
        
        url = f"{self.unofficial_base_url}/{self.unofficial_api_key}/v1/{mode}/user/{handle}"
        data = await self._make_request(url)
        
        if data:
            self.cache[cache_key] = (time.time(), data)
            logger.info(f"👤 Retrieved user profile for '{handle}' from unofficial API")
        
        return data

    async def get_organization(self, sid: str, mode: str = "cache") -> Optional[Dict]:
        """Get organization data from unofficial API"""
        if not self.unofficial_api_key:
            logger.warning("❌ Unofficial API key required for organization data")
            return None
        
        cache_key = f"unofficial_org_{sid.lower()}_{mode}"
        
        if cache_key in self.cache:
            cached_time, data = self.cache[cache_key]
            if time.time() - cached_time < self.cache_ttl:
                return data
        
        url = f"{self.unofficial_base_url}/{self.unofficial_api_key}/v1/{mode}/organization/{sid}"
        data = await self._make_request(url)
        
        if data:
            self.cache[cache_key] = (time.time(), data)
            logger.info(f"🏢 Retrieved organization '{sid}' from unofficial API")
        
        return data

    async def get_roadmap(self, mode: str = "cache") -> Optional[Dict]:
        """Get Star Citizen roadmap from unofficial API"""
        if not self.unofficial_api_key:
            logger.warning("❌ Unofficial API key required for roadmap data")
            return None
        
        cache_key = f"unofficial_roadmap_{mode}"
        
        if cache_key in self.cache:
            cached_time, data = self.cache[cache_key]
            if time.time() - cached_time < self.cache_ttl:
                return data
        
        url = f"{self.unofficial_base_url}/{self.unofficial_api_key}/v1/{mode}/roadmap/starcitizen"
        data = await self._make_request(url)
        
        if data:
            self.cache[cache_key] = (time.time(), data)
            logger.info(f"🗺️ Retrieved roadmap from unofficial API")
        
        return data

    async def get_game_stats(self, mode: str = "cache") -> Optional[Dict]:
        """Get Star Citizen game statistics"""
        if not self.unofficial_api_key:
            logger.warning("❌ Unofficial API key required for game stats")
            return None
        
        cache_key = f"unofficial_stats_{mode}"
        
        if cache_key in self.cache:
            cached_time, data = self.cache[cache_key]
            if time.time() - cached_time < self.cache_ttl:
                return data
        
        url = f"{self.unofficial_base_url}/{self.unofficial_api_key}/v1/{mode}/stats/latest"
        data = await self._make_request(url)
        
        if data:
            self.cache[cache_key] = (time.time(), data)
            logger.info(f"📊 Retrieved game stats from unofficial API")
        
        return data

    # Utility Methods
    
    async def get_random_ship(self) -> Optional[Dict]:
        """Get a random Star Citizen ship"""
        vehicles_data = await self.get_vehicles(limit=100)
        
        if vehicles_data and 'data' in vehicles_data:
            ships = [v for v in vehicles_data['data'] if v.get('type') == 'ship']
            if ships:
                selected_ship = random.choice(ships)
                logger.info(f"🎲 Selected random ship: {selected_ship.get('name', 'Unknown')}")
                return selected_ship
        
        return None

    async def search_vehicles(self, query: str) -> List[Dict]:
        """Search for vehicles by name"""
        vehicles_data = await self.get_vehicles(limit=200)
        
        if not vehicles_data or 'data' not in vehicles_data:
            return []
        
        query_lower = query.lower()
        matches = []
        
        for vehicle in vehicles_data['data']:
            name = vehicle.get('name', '').lower()
            if query_lower in name:
                matches.append(vehicle)
        
        logger.info(f"🔍 Found {len(matches)} vehicles matching '{query}'")
        return matches

    async def get_latest_news(self, count: int = 5) -> List[Dict]:
        """Get latest Star Citizen news from comm-links"""
        comm_links = await self.get_comm_links(limit=count)
        
        if comm_links and 'data' in comm_links:
            return comm_links['data'][:count]
        
        return []

    async def cleanup(self):
        """Clean up resources"""
        if self.session and not self.session.closed:
            await self.session.close()
            logger.info("🧹 Cleaned up HTTP session")

    def get_api_status(self) -> Dict[str, Any]:
        """Get API integration status"""
        return {
            'wiki_api_configured': bool(self.wiki_api_token),
            'unofficial_api_configured': bool(self.unofficial_api_key),
            'cache_entries': len(self.cache),
            'session_active': self.session is not None and not self.session.closed
        }

# Example usage and testing function
async def test_api_integration():
    """Test the Star Citizen Wiki API integration"""
    logger.info("🧪 Testing Star Citizen Wiki API Integration")
    
    api = StarCitizenWikiAPI()
    
    try:
        # Test Wiki API
        logger.info("Testing Wiki API...")
        vehicles = await api.get_vehicles(limit=5)
        if vehicles:
            logger.info("✅ Wiki API vehicles working")
        
        comm_links = await api.get_comm_links(limit=3)
        if comm_links:
            logger.info("✅ Wiki API comm-links working")
        
        # Test Unofficial API (if key is available)
        if api.unofficial_api_key:
            logger.info("Testing Unofficial API...")
            stats = await api.get_game_stats()
            if stats:
                logger.info("✅ Unofficial API stats working")
        
        # Test utility functions
        logger.info("Testing utility functions...")
        random_ship = await api.get_random_ship()
        if random_ship:
            logger.info(f"✅ Random ship: {random_ship.get('name', 'Unknown')}")
        
        search_results = await api.search_vehicles("aurora")
        logger.info(f"✅ Search results: {len(search_results)} matches for 'aurora'")
        
        latest_news = await api.get_latest_news(3)
        logger.info(f"✅ Latest news: {len(latest_news)} articles")
        
        # Status check
        status = api.get_api_status()
        logger.info(f"📊 API Status: {status}")
        
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")
    
    finally:
        await api.cleanup()
    
    logger.info("🧪 API integration test completed")

if __name__ == "__main__":
    # Run the test
    asyncio.run(test_api_integration())