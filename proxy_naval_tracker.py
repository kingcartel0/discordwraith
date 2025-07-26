#!/usr/bin/env python3
"""
Proxy-Enhanced Naval Vessel Tracker
Implements proxy rotation to bypass location restrictions
"""

import asyncio
import aiohttp
import logging
import random
import time
from typing import Dict, List, Optional
import json

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ProxyNavalTracker:
    """Naval vessel tracker with proxy rotation for location restrictions"""
    
    def __init__(self):
        self.session = None
        self.working_proxies = []
        self.current_proxy_index = 0
        self.rapid_api_key = "77b9100810msh57e8495de7c40b4p1e1cd1jsn003e11a5caa3"
        
        # Free proxy sources
        self.proxy_sources = [
            'https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt',
            'https://raw.githubusercontent.com/clarketm/proxy-list/master/proxy-list-raw.txt',
            'https://raw.githubusercontent.com/roosterkid/openproxylist/main/HTTPS_RAW.txt'
        ]
        
        # Strategic zones for naval monitoring
        self.naval_zones = {
            'strait_of_gibraltar': {'lat': 36.1300, 'lon': -5.3500, 'radius': 50},
            'suez_canal': {'lat': 30.4500, 'lon': 32.3500, 'radius': 30},
            'strait_of_hormuz': {'lat': 26.5667, 'lon': 56.2500, 'radius': 40}
        }
    
    async def fetch_proxy_list(self) -> List[str]:
        """Fetch fresh proxy list from multiple sources"""
        all_proxies = []
        
        try:
            timeout = aiohttp.ClientTimeout(total=10)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                for source in self.proxy_sources:
                    try:
                        async with session.get(source) as response:
                            if response.status == 200:
                                text = await response.text()
                                proxies = [line.strip() for line in text.split('\n') if ':' in line]
                                all_proxies.extend(proxies)
                                logger.info(f"Fetched {len(proxies)} proxies from {source}")
                    except Exception as e:
                        logger.debug(f"Failed to fetch from {source}: {e}")
        
        except Exception as e:
            logger.error(f"Error fetching proxy lists: {e}")
        
        # Remove duplicates and return random sample
        unique_proxies = list(set(all_proxies))
        return random.sample(unique_proxies, min(50, len(unique_proxies)))
    
    async def test_proxy(self, proxy: str) -> bool:
        """Test if proxy is working"""
        try:
            proxy_url = f"http://{proxy}"
            timeout = aiohttp.ClientTimeout(total=5)
            
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(
                    'http://httpbin.org/ip',
                    proxy=proxy_url
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        logger.debug(f"Proxy {proxy} working - IP: {data.get('origin')}")
                        return True
                        
        except Exception as e:
            logger.debug(f"Proxy {proxy} failed: {e}")
            
        return False
    
    async def refresh_proxy_pool(self):
        """Refresh working proxy pool"""
        logger.info("Refreshing proxy pool...")
        
        # Fetch new proxy list
        proxy_candidates = await self.fetch_proxy_list()
        
        # Test proxies concurrently (max 10 at a time)
        semaphore = asyncio.Semaphore(10)
        
        async def test_with_semaphore(proxy):
            async with semaphore:
                return proxy if await self.test_proxy(proxy) else None
        
        # Test all proxies
        test_tasks = [test_with_semaphore(proxy) for proxy in proxy_candidates]
        results = await asyncio.gather(*test_tasks, return_exceptions=True)
        
        # Collect working proxies
        self.working_proxies = [proxy for proxy in results if proxy and isinstance(proxy, str)]
        
        logger.info(f"Found {len(self.working_proxies)} working proxies")
        
        if not self.working_proxies:
            logger.warning("No working proxies found - using direct connection")
    
    def get_next_proxy(self) -> Optional[str]:
        """Get next proxy in rotation"""
        if not self.working_proxies:
            return None
        
        proxy = self.working_proxies[self.current_proxy_index]
        self.current_proxy_index = (self.current_proxy_index + 1) % len(self.working_proxies)
        return proxy
    
    async def create_session_with_proxy(self, proxy: Optional[str] = None) -> aiohttp.ClientSession:
        """Create HTTP session with proxy"""
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json',
            'X-RapidAPI-Key': self.rapid_api_key,
            'X-RapidAPI-Host': 'marinetraffic8.p.rapidapi.com'
        }
        
        timeout = aiohttp.ClientTimeout(total=15)
        
        if proxy:
            proxy_url = f"http://{proxy}"
            connector = aiohttp.TCPConnector()
            return aiohttp.ClientSession(
                headers=headers,
                timeout=timeout,
                connector=connector
            )
        else:
            return aiohttp.ClientSession(headers=headers, timeout=timeout)
    
    async def get_vessels_with_proxy_rotation(self, zone_name: str, zone_config: Dict) -> List[Dict]:
        """Get vessel data using proxy rotation"""
        vessels = []
        max_retries = 5
        
        for attempt in range(max_retries):
            proxy = self.get_next_proxy()
            
            try:
                session = await self.create_session_with_proxy(proxy)
                
                # Calculate bounding box
                lat_min = zone_config['lat'] - (zone_config['radius'] / 111)
                lat_max = zone_config['lat'] + (zone_config['radius'] / 111)
                lon_min = zone_config['lon'] - (zone_config['radius'] / 111)
                lon_max = zone_config['lon'] + (zone_config['radius'] / 111)
                
                # Try MarineTraffic API
                url = "https://marinetraffic8.p.rapidapi.com/vessels-in-bounding-box"
                params = {
                    'minlat': lat_min,
                    'maxlat': lat_max,
                    'minlon': lon_min,
                    'maxlon': lon_max,
                    'format': 'json'
                }
                
                proxy_param = {'proxy': f"http://{proxy}"} if proxy else {}
                
                async with session.get(url, params=params, **proxy_param) as response:
                    if response.status == 200:
                        data = await response.json()
                        if isinstance(data, list):
                            for vessel in data:
                                vessel['zone_name'] = zone_name
                                vessel['detection_source'] = f"MarineTraffic via {proxy or 'direct'}"
                                vessels.append(vessel)
                            
                            logger.info(f"Success with {proxy or 'direct'}: {len(vessels)} vessels in {zone_name}")
                            break
                    else:
                        logger.warning(f"API returned {response.status} with {proxy or 'direct'}")
                
                await session.close()
                
                # If we got vessels, break out of retry loop
                if vessels:
                    break
                    
            except Exception as e:
                logger.debug(f"Attempt {attempt + 1} failed with {proxy or 'direct'}: {e}")
                if 'session' in locals():
                    await session.close()
                
                # Wait before retry
                await asyncio.sleep(2)
        
        return vessels
    
    async def get_alternative_vessel_sources(self, zone_name: str, zone_config: Dict) -> List[Dict]:
        """Get vessel data from alternative sources without restrictions"""
        vessels = []
        
        try:
            # MyShipTracking (usually no location restrictions)
            lat_min = zone_config['lat'] - (zone_config['radius'] / 111)
            lat_max = zone_config['lat'] + (zone_config['radius'] / 111)
            lon_min = zone_config['lon'] - (zone_config['radius'] / 111)
            lon_max = zone_config['lon'] + (zone_config['radius'] / 111)
            
            url = "https://www.myshiptracking.com/requests/vesselsonmap.php"
            params = {
                'type': 'json',
                'minlat': lat_min,
                'maxlat': lat_max,
                'minlon': lon_min,
                'maxlon': lon_max
            }
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Referer': 'https://www.myshiptracking.com/'
            }
            
            timeout = aiohttp.ClientTimeout(total=10)
            async with aiohttp.ClientSession(headers=headers, timeout=timeout) as session:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        if isinstance(data, list):
                            for vessel in data:
                                vessel['zone_name'] = zone_name
                                vessel['detection_source'] = 'MyShipTracking'
                                vessels.append(vessel)
                            logger.info(f"MyShipTracking: {len(data)} vessels in {zone_name}")
        
        except Exception as e:
            logger.debug(f"MyShipTracking failed for {zone_name}: {e}")
        
        return vessels
    
    def is_military_vessel(self, vessel_data: Dict) -> bool:
        """Determine if vessel is military"""
        vessel_name = str(vessel_data.get('SHIPNAME', vessel_data.get('shipname', ''))).upper()
        vessel_type = str(vessel_data.get('TYPE_NAME', vessel_data.get('type', ''))).upper()
        
        military_patterns = [
            'DESTROYER', 'FRIGATE', 'CRUISER', 'CARRIER', 'SUBMARINE',
            'HMS', 'USS', 'USCGC', 'NAVY', 'NAVAL', 'MILITARY',
            'DDG', 'FFG', 'CG', 'CVN', 'SSN', 'ARLEIGH BURKE'
        ]
        
        for pattern in military_patterns:
            if pattern in vessel_name or pattern in vessel_type:
                return True
        
        return False
    
    async def run_proxy_naval_monitoring(self):
        """Run naval monitoring with proxy rotation"""
        logger.info("🚢 Starting proxy-enhanced naval monitoring")
        
        # Refresh proxy pool
        await self.refresh_proxy_pool()
        
        all_vessels = []
        military_count = 0
        
        # Monitor each zone
        for zone_key, zone_config in self.naval_zones.items():
            zone_name = zone_key.replace('_', ' ').title()
            
            # Try MarineTraffic with proxy rotation
            marinetraffic_vessels = await self.get_vessels_with_proxy_rotation(zone_name, zone_config)
            
            # Try alternative sources
            alternative_vessels = await self.get_alternative_vessel_sources(zone_name, zone_config)
            
            # Combine results
            zone_vessels = marinetraffic_vessels + alternative_vessels
            all_vessels.extend(zone_vessels)
            
            # Count military vessels
            for vessel in zone_vessels:
                if self.is_military_vessel(vessel):
                    military_count += 1
                    logger.info(f"🚢 MILITARY VESSEL: {vessel.get('SHIPNAME', 'Unknown')} in {zone_name}")
            
            # Small delay between zones
            await asyncio.sleep(2)
        
        logger.info(f"Proxy naval monitoring complete: {len(all_vessels)} total vessels, {military_count} military")
        return all_vessels

# Test function
async def test_proxy_naval_tracking():
    """Test proxy-enhanced naval tracking"""
    tracker = ProxyNavalTracker()
    
    try:
        vessels = await tracker.run_proxy_naval_monitoring()
        logger.info(f"Test completed: Found {len(vessels)} vessels")
        
        # Show sample results
        for vessel in vessels[:5]:  # Show first 5
            name = vessel.get('SHIPNAME', vessel.get('shipname', 'Unknown'))
            zone = vessel.get('zone_name', 'Unknown')
            source = vessel.get('detection_source', 'Unknown')
            logger.info(f"Sample: {name} in {zone} via {source}")
            
    except Exception as e:
        logger.error(f"Test failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_proxy_naval_tracking())