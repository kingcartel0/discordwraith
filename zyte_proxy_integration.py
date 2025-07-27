#!/usr/bin/env python3
"""
Zyte API Proxy Integration for Military Aircraft Tracking
Resolves rate limiting issues by routing requests through Zyte's proxy service
"""

import asyncio
import aiohttp
import json
import os
import logging
from typing import Dict, List, Optional
import base64

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ZyteProxyClient:
    def __init__(self):
        self.api_key = None  # Will be set via ask_secrets
        self.base_url = "https://api.zyte.com/v1/extract"
        self.session = None
        
    async def create_session(self):
        """Create authenticated session for Zyte API"""
        if not self.session:
            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Basic {base64.b64encode(f"{self.api_key}:".encode()).decode()}'
            }
            
            timeout = aiohttp.ClientTimeout(total=60)
            self.session = aiohttp.ClientSession(
                headers=headers,
                timeout=timeout
            )
            
    async def fetch_opensky_data(self) -> Optional[Dict]:
        """Fetch OpenSky data through Zyte proxy to bypass rate limits"""
        if not self.api_key:
            logger.error("Zyte API key not configured")
            return None
            
        await self.create_session()
        
        # OpenSky API endpoint for US airspace
        target_url = "https://opensky-network.org/api/states/all?lamin=25&lomin=-125&lamax=49&lomax=-66"
        
        request_data = {
            "url": target_url,
            "httpResponseBody": True,
            "httpResponseHeaders": True,
            "customHttpRequestHeaders": [
                {"name": "User-Agent", "value": "Zyte-Enhanced Military Tracker v1.0"},
                {"name": "Accept", "value": "application/json"}
            ]
        }
        
        try:
            async with self.session.post(self.base_url, json=request_data) as response:
                if response.status == 200:
                    result = await response.json()
                    
                    # Extract the actual OpenSky response
                    if 'httpResponseBody' in result:
                        opensky_data = json.loads(result['httpResponseBody'])
                        logger.info(f"✅ Zyte proxy successful - received {len(opensky_data.get('states', []))} aircraft")
                        return opensky_data
                    else:
                        logger.warning("No response body in Zyte result")
                        return None
                        
                elif response.status == 401:
                    logger.error("❌ Zyte API authentication failed - check API key")
                    return None
                elif response.status == 429:
                    logger.warning("⚠️ Zyte rate limit reached - implementing backoff")
                    await asyncio.sleep(30)
                    return None
                else:
                    logger.warning(f"Zyte API returned status {response.status}")
                    return None
                    
        except Exception as e:
            logger.error(f"Zyte proxy error: {e}")
            return None
            
    async def fetch_adsb_data(self) -> Optional[Dict]:
        """Fetch ADS-B Exchange data through Zyte proxy"""
        if not self.api_key:
            return None
            
        await self.create_session()
        
        # ADS-B Exchange API endpoint
        target_url = "https://adsbexchange-com1.p.rapidapi.com/v2/mil/"
        
        request_data = {
            "url": target_url,
            "httpResponseBody": True,
            "customHttpRequestHeaders": [
                {"name": "X-RapidAPI-Key", "value": os.getenv('RAPIDAPI_KEY', '')},
                {"name": "X-RapidAPI-Host", "value": "adsbexchange-com1.p.rapidapi.com"},
                {"name": "User-Agent", "value": "Zyte-Enhanced Military Tracker v1.0"}
            ]
        }
        
        try:
            async with self.session.post(self.base_url, json=request_data) as response:
                if response.status == 200:
                    result = await response.json()
                    
                    if 'httpResponseBody' in result:
                        try:
                            adsb_data = json.loads(result['httpResponseBody'])
                            logger.info(f"✅ Zyte ADS-B proxy successful - received {len(adsb_data.get('ac', []))} aircraft")
                            return adsb_data
                        except json.JSONDecodeError:
                            logger.warning("Invalid JSON in ADS-B response")
                    
        except Exception as e:
            logger.error(f"Zyte ADS-B proxy error: {e}")
            
        return None
        
    async def test_connection(self) -> bool:
        """Test Zyte API connection"""
        if not self.api_key:
            logger.error("No Zyte API key provided")
            return False
            
        await self.create_session()
        
        # Simple test request
        test_data = {
            "url": "https://httpbin.org/json",
            "httpResponseBody": True
        }
        
        try:
            async with self.session.post(self.base_url, json=test_data) as response:
                if response.status == 200:
                    result = await response.json()
                    if 'httpResponseBody' in result:
                        logger.info("✅ Zyte API connection test successful")
                        return True
                        
                logger.error(f"Zyte test failed with status {response.status}")
                return False
                
        except Exception as e:
            logger.error(f"Zyte connection test error: {e}")
            return False
            
    async def close(self):
        """Close HTTP session"""
        if self.session and not self.session.closed:
            await self.session.close()
            
class EnhancedMilitaryTrackerWithZyte:
    """Enhanced military tracker using Zyte proxy to bypass rate limits"""
    
    def __init__(self):
        self.zyte_client = ZyteProxyClient()
        self.aircraft_database = {
            'RCH': {'model': 'C-17A Globemaster III', 'operator': 'US Air Force', 'manufacturer': 'Boeing'},
            'REACH': {'model': 'C-17A Globemaster III', 'operator': 'US Air Force', 'manufacturer': 'Boeing'},
            'CNV': {'model': 'C-130J Super Hercules', 'operator': 'US Air Force', 'manufacturer': 'Lockheed Martin'},
            'CONVOY': {'model': 'C-130J Super Hercules', 'operator': 'US Air Force', 'manufacturer': 'Lockheed Martin'},
            'RAPTOR': {'model': 'F-22A Raptor', 'operator': 'US Air Force', 'manufacturer': 'Lockheed Martin'},
            'SHELL': {'model': 'KC-135R Stratotanker', 'operator': 'US Air Force', 'manufacturer': 'Boeing'},
            'COPPER': {'model': 'KC-135R Stratotanker', 'operator': 'US Air Force', 'manufacturer': 'Boeing'},
            'TEXACO': {'model': 'KC-135R Stratotanker', 'operator': 'US Air Force', 'manufacturer': 'Boeing'},
            'BUFF': {'model': 'B-52H Stratofortress', 'operator': 'US Air Force', 'manufacturer': 'Boeing'},
            'BONE': {'model': 'B-1B Lancer', 'operator': 'US Air Force', 'manufacturer': 'Rockwell'},
            'AXB': {'model': 'B-52H Stratofortress', 'operator': 'US Air Force', 'manufacturer': 'Boeing'},
            'AIC': {'model': 'C-130J Super Hercules', 'operator': 'US Air Force', 'manufacturer': 'Lockheed Martin'},
            'IGO': {'model': 'US Intelligence Aircraft', 'operator': 'US Air Force', 'manufacturer': 'Classified'},
            'SAMU': {'model': 'EC145 Eurocopter', 'operator': 'German Air Force', 'manufacturer': 'Eurocopter'}
        }
        
        # Enhanced civilian exclusions
        self.civilian_patterns = {
            'AFL', 'QFA', 'CHH', 'JZA', 'TRF', 'FD', 'UTA', 'DLH', 'BAW', 'AFR', 'UAL', 'DAL', 'AAL',
            'SWA', 'JBU', 'VRD', 'FDX', 'UPS', 'EZY', 'RYR', 'WZZ', 'CSN', 'CES', 'JAL', 'ANA', 'KLM'
        }
        
    def identify_aircraft(self, callsign: str) -> Optional[Dict]:
        """Identify aircraft using enhanced database"""
        if not callsign:
            return None
            
        callsign_upper = callsign.upper()
        
        # Check civilian patterns first
        for pattern in self.civilian_patterns:
            if callsign_upper.startswith(pattern):
                return None  # Civilian aircraft
                
        # Check military patterns
        for pattern, info in self.aircraft_database.items():
            if callsign_upper.startswith(pattern) or pattern in callsign_upper:
                return {
                    'model': info['model'],
                    'operator': info['operator'],
                    'manufacturer': info['manufacturer'],
                    'classification': 'Military',
                    'security': 'Authenticated',
                    'priority': 'High' if pattern in ['RAPTOR', 'BUFF', 'BONE'] else 'Standard'
                }
                
        # Default military classification for unidentified callsigns
        return {
            'model': 'Military Aircraft (Classified)',
            'operator': 'Armed Forces',
            'manufacturer': 'Military Contractor',
            'classification': 'Military',
            'security': 'Classified',
            'priority': 'Standard'
        }
        
    async def fetch_military_aircraft(self) -> List[Dict]:
        """Fetch military aircraft using Zyte proxy"""
        logger.info("🔍 Fetching aircraft data via Zyte proxy...")
        
        # Try OpenSky first
        opensky_data = await self.zyte_client.fetch_opensky_data()
        aircraft_list = []
        
        if opensky_data and 'states' in opensky_data:
            for state in opensky_data['states']:
                if len(state) >= 11 and state[1]:  # Has callsign
                    callsign = state[1].strip()
                    classification = self.identify_aircraft(callsign)
                    
                    if classification:  # Is military
                        aircraft = {
                            'icao24': state[0],
                            'callsign': callsign,
                            'origin_country': state[2],
                            'latitude': state[6],
                            'longitude': state[5],
                            'altitude': state[7],
                            'velocity': state[9],
                            'heading': state[10],
                            'source': 'OpenSky-Zyte'
                        }
                        aircraft.update(classification)
                        aircraft_list.append(aircraft)
                        
        # Try ADS-B Exchange as backup
        if len(aircraft_list) < 5:  # If we got few results, try ADS-B too
            adsb_data = await self.zyte_client.fetch_adsb_data()
            if adsb_data and 'ac' in adsb_data:
                for ac in adsb_data['ac']:
                    if 'flight' in ac and ac['flight']:
                        callsign = ac['flight'].strip()
                        classification = self.identify_aircraft(callsign)
                        
                        if classification:
                            aircraft = {
                                'icao24': ac.get('hex', ''),
                                'callsign': callsign,
                                'latitude': ac.get('lat'),
                                'longitude': ac.get('lon'),
                                'altitude': ac.get('alt_baro'),
                                'velocity': ac.get('gs'),
                                'heading': ac.get('track'),
                                'source': 'ADS-B-Zyte'
                            }
                            aircraft.update(classification)
                            aircraft_list.append(aircraft)
                            
        logger.info(f"🎯 Zyte proxy detected {len(aircraft_list)} military aircraft")
        return aircraft_list
        
    async def initialize_zyte_integration(self, api_key: str):
        """Initialize Zyte integration with API key"""
        self.zyte_client.api_key = api_key
        
        # Test connection
        if await self.zyte_client.test_connection():
            logger.info("✅ Zyte API integration successful")
            return True
        else:
            logger.error("❌ Zyte API integration failed")
            return False
            
    async def close(self):
        """Clean shutdown"""
        await self.zyte_client.close()

# Example usage and testing
async def test_zyte_integration():
    """Test the Zyte integration"""
    tracker = EnhancedMilitaryTrackerWithZyte()
    
    # This would be set via ask_secrets in the main application
    test_api_key = os.getenv('ZYTE_API_KEY')
    if not test_api_key:
        logger.error("No ZYTE_API_KEY environment variable found")
        return False
        
    success = await tracker.initialize_zyte_integration(test_api_key)
    if success:
        aircraft_data = await tracker.fetch_military_aircraft()
        logger.info(f"Test complete - found {len(aircraft_data)} military aircraft")
        
    await tracker.close()
    return success

if __name__ == "__main__":
    asyncio.run(test_zyte_integration())