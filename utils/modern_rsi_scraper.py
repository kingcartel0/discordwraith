#!/usr/bin/env python3
"""
Modern RSI scraper that adapts to the current RSI website structure
Extracts ALL ship data, images, specifications, and details from current RSI
"""

import os
import asyncio
import aiohttp
import json
import re
import logging
from typing import Dict, List, Optional, Any
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from .database_connection import db_manager

logger = logging.getLogger(__name__)

class ModernRSIScraper:
    """Modern RSI scraper that adapts to current website structure"""
    
    def __init__(self):
        self.base_url = "https://robertsspaceindustries.com"
        self.auth_token = os.getenv('RSI_AUTH_TOKEN')
        self.ship_data = {}
        
        if self.auth_token:
            logger.info("🔑 Modern RSI scraper with authentication")
        
        self.init_comprehensive_database()
    
    def init_comprehensive_database(self):
        """Initialize comprehensive ship database"""
        try:
            if not db_manager.use_postgresql:
                logger.warning("PostgreSQL not available")
                return
            
            # Enhanced ships table with all fields
            create_ships_table = '''
                CREATE TABLE IF NOT EXISTS rsi_comprehensive_ships (
                    id SERIAL PRIMARY KEY,
                    ship_id VARCHAR(255) UNIQUE NOT NULL,
                    name VARCHAR(500) NOT NULL,
                    manufacturer VARCHAR(255),
                    focus VARCHAR(255),
                    role VARCHAR(255),
                    size VARCHAR(100),
                    type VARCHAR(100),
                    description TEXT,
                    short_description TEXT,
                    technical_overview TEXT,
                    price_usd DECIMAL(10,2),
                    original_price DECIMAL(10,2),
                    warbond_price DECIMAL(10,2),
                    availability VARCHAR(100),
                    concept BOOLEAN DEFAULT FALSE,
                    flight_ready BOOLEAN DEFAULT FALSE,
                    limited BOOLEAN DEFAULT FALSE,
                    lti_included BOOLEAN DEFAULT FALSE,
                    insurance_months INTEGER,
                    length DECIMAL(8,2),
                    beam DECIMAL(8,2),
                    height DECIMAL(8,2),
                    mass DECIMAL(12,2),
                    cargo_capacity INTEGER,
                    fuel_capacity INTEGER,
                    quantum_fuel_capacity INTEGER,
                    crew_min INTEGER,
                    crew_max INTEGER,
                    max_speed INTEGER,
                    scm_speed INTEGER,
                    afterburner_speed INTEGER,
                    pitch_max DECIMAL(8,2),
                    yaw_max DECIMAL(8,2),
                    roll_max DECIMAL(8,2),
                    shields_hp INTEGER,
                    hull_hp INTEGER,
                    store_url TEXT,
                    holoviewer_url TEXT,
                    primary_image_url TEXT,
                    thumbnail_url TEXT,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            '''
            db_manager.execute_query(create_ships_table)
            
            # Ship images table for ALL images
            create_images_table = '''
                CREATE TABLE IF NOT EXISTS rsi_ship_images (
                    id SERIAL PRIMARY KEY,
                    ship_id VARCHAR(255) NOT NULL,
                    image_url TEXT NOT NULL,
                    image_type VARCHAR(100),
                    title VARCHAR(255),
                    description TEXT,
                    width INTEGER,
                    height INTEGER,
                    sort_order INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(ship_id, image_url)
                )
            '''
            db_manager.execute_query(create_images_table)
            
            logger.info("✅ Modern RSI database initialized")
            
        except Exception as e:
            logger.error(f"❌ Error initializing database: {e}")
    
    async def discover_current_ship_structure(self):
        """Discover the current RSI ship URL structure"""
        logger.info("🔍 Discovering current RSI ship URL structure...")
        
        # Setup authenticated session
        cookies = {}
        if self.auth_token:
            for pair in self.auth_token.split(';'):
                if '=' in pair:
                    key, value = pair.strip().split('=', 1)
                    cookies[key] = value
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Referer': 'https://robertsspaceindustries.com/'
        }
        
        ship_urls = set()
        
        async with aiohttp.ClientSession(headers=headers, cookies=cookies) as session:
            
            # Check main ship pages with current structure
            discovery_urls = [
                "/pledge/ships",
                "/store/pledge",
                "/comm-link/engineering",
                "/ships",
                "/starship-matrix"
            ]
            
            for discovery_url in discovery_urls:
                try:
                    full_url = f"{self.base_url}{discovery_url}"
                    logger.info(f"🔍 Exploring: {discovery_url}")
                    
                    async with session.get(full_url) as response:
                        if response.status == 200:
                            html = await response.text()
                            soup = BeautifulSoup(html, 'html.parser')
                            
                            # Extract all links that might be ships
                            links = soup.find_all('a', href=True)
                            
                            for link in links:
                                href = link['href']
                                if self._looks_like_ship_url(href):
                                    if href.startswith('/'):
                                        ship_urls.add(f"{self.base_url}{href}")
                                    else:
                                        ship_urls.add(href)
                            
                            # Also check for JavaScript data
                            scripts = soup.find_all('script')
                            for script in scripts:
                                if script.string:
                                    # Look for JSON data with ship information
                                    if 'ship' in script.string.lower():
                                        urls = self._extract_urls_from_script(script.string)
                                        ship_urls.update(urls)
                        
                        logger.info(f"📋 Found {len(ship_urls)} potential ship URLs")
                        
                except Exception as e:
                    logger.warning(f"⚠️ Error exploring {discovery_url}: {e}")
                    continue
            
            # Also try known patterns with different structures
            known_ships = [
                "carrack", "caterpillar", "constellation-andromeda", "cutlass-black",
                "freelancer", "hammerhead", "javelin", "mercury-star-runner", 
                "mustang-alpha", "aurora-mr", "hornet", "sabre", "gladius"
            ]
            
            url_patterns = [
                "/pledge/ships/{ship}",
                "/ships/{ship}",
                "/store/pledge/{ship}",
                "/starship-matrix/{ship}",
                "/comm-link/ships/{ship}"
            ]
            
            for ship in known_ships:
                for pattern in url_patterns:
                    test_url = f"{self.base_url}{pattern.format(ship=ship)}"
                    try:
                        async with session.head(test_url) as response:
                            if response.status == 200:
                                ship_urls.add(test_url)
                                logger.info(f"✅ Found working URL: {test_url}")
                    except Exception:
                        continue
        
        logger.info(f"🎯 Discovered {len(ship_urls)} ship URLs")
        return list(ship_urls)
    
    def _looks_like_ship_url(self, href: str) -> bool:
        """Check if URL looks like a ship page"""
        if not href:
            return False
        
        href_lower = href.lower()
        
        # Must contain ship-related terms
        ship_terms = ['ship', 'pledge', 'vehicle', 'starship']
        has_ship_term = any(term in href_lower for term in ship_terms)
        
        # Must not be excluded
        exclude_terms = [
            'javascript:', 'mailto:', '#', '.pdf', '.jpg', '.png', '.gif',
            '/search', '/compare', '/category', '/manufacturer', '/news',
            '/forum', '/community', '/support'
        ]
        has_exclude = any(term in href_lower for term in exclude_terms)
        
        return has_ship_term and not has_exclude
    
    def _extract_urls_from_script(self, script_content: str) -> List[str]:
        """Extract ship URLs from JavaScript content"""
        urls = []
        
        # Look for URL patterns in JSON or JavaScript
        url_patterns = [
            r'["\'](?:/ships/[^"\']*)["\']',
            r'["\'](?:/pledge/[^"\']*)["\']',
            r'["\'](?:/starship-matrix/[^"\']*)["\']'
        ]
        
        for pattern in url_patterns:
            matches = re.findall(pattern, script_content)
            for match in matches:
                clean_url = match.strip('"\'')
                if self._looks_like_ship_url(clean_url):
                    urls.append(f"{self.base_url}{clean_url}")
        
        return urls
    
    async def scrape_all_ships_modern(self):
        """Scrape all ships using modern methods"""
        logger.info("🚀 Starting modern RSI ship scraping...")
        
        # First discover current URL structure
        ship_urls = await self.discover_current_ship_structure()
        
        if not ship_urls:
            logger.warning("⚠️ No ship URLs discovered - trying alternative methods")
            ship_urls = await self._try_alternative_discovery()
        
        logger.info(f"📊 Processing {len(ship_urls)} ship URLs")
        
        # Setup authenticated session
        cookies = {}
        if self.auth_token:
            for pair in self.auth_token.split(';'):
                if '=' in pair:
                    key, value = pair.strip().split('=', 1)
                    cookies[key] = value
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Referer': 'https://robertsspaceindustries.com/'
        }
        
        total_ships = 0
        total_images = 0
        successful_ships = []
        
        async with aiohttp.ClientSession(headers=headers, cookies=cookies) as session:
            
            for ship_url in ship_urls[:25]:  # Process first 25 for testing
                try:
                    logger.info(f"🔍 Processing: {ship_url}")
                    
                    ship_data = await self._scrape_modern_ship(session, ship_url)
                    if ship_data and ship_data.get('name') and ship_data['name'] != 'Unknown Ship':
                        # Store ship data
                        await self._store_comprehensive_ship_data(ship_data)
                        total_ships += 1
                        
                        # Store all images
                        if ship_data.get('images'):
                            for image in ship_data['images']:
                                await self._store_comprehensive_ship_image(ship_data['ship_id'], image)
                                total_images += 1
                        
                        successful_ships.append(ship_data['name'])
                        logger.info(f"✅ {ship_data['name']} - {len(ship_data.get('images', []))} images")
                    else:
                        logger.warning(f"⚠️ No valid data from {ship_url}")
                    
                    # Respectful delay
                    await asyncio.sleep(2)
                    
                except Exception as e:
                    logger.error(f"❌ Error processing {ship_url}: {e}")
                    continue
            
            logger.info(f"🎉 Modern scraping completed!")
            logger.info(f"📊 Results: {total_ships} ships, {total_images} images")
            logger.info(f"✅ Successfully scraped: {', '.join(successful_ships[:10])}{'...' if len(successful_ships) > 10 else ''}")
    
    async def _try_alternative_discovery(self) -> List[str]:
        """Try alternative methods to discover ship URLs"""
        logger.info("🔍 Trying alternative ship discovery methods...")
        
        # Use the RSI API or known endpoints
        api_endpoints = [
            "/api/store/getGamePledges",
            "/api/ship-matrix/getShips",
            "/api/v1/ships"
        ]
        
        ship_urls = []
        
        # Setup session
        cookies = {}
        if self.auth_token:
            for pair in self.auth_token.split(';'):
                if '=' in pair:
                    key, value = pair.strip().split('=', 1)
                    cookies[key] = value
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json, text/html'
        }
        
        async with aiohttp.ClientSession(headers=headers, cookies=cookies) as session:
            
            for endpoint in api_endpoints:
                try:
                    url = f"{self.base_url}{endpoint}"
                    async with session.get(url) as response:
                        if response.status == 200:
                            try:
                                data = await response.json()
                                extracted_urls = self._extract_urls_from_api_response(data)
                                ship_urls.extend(extracted_urls)
                                logger.info(f"📡 Found {len(extracted_urls)} URLs from {endpoint}")
                            except:
                                # Try as text if JSON fails
                                text = await response.text()
                                extracted_urls = self._extract_urls_from_script(text)
                                ship_urls.extend(extracted_urls)
                
                except Exception as e:
                    logger.warning(f"⚠️ API endpoint {endpoint} failed: {e}")
                    continue
        
        return ship_urls
    
    def _extract_urls_from_api_response(self, data: Any) -> List[str]:
        """Extract ship URLs from API response data"""
        urls = []
        
        if isinstance(data, dict):
            for key, value in data.items():
                if key in ['url', 'link', 'href', 'path'] and isinstance(value, str):
                    if self._looks_like_ship_url(value):
                        urls.append(f"{self.base_url}{value}" if value.startswith('/') else value)
                elif isinstance(value, (dict, list)):
                    urls.extend(self._extract_urls_from_api_response(value))
        elif isinstance(data, list):
            for item in data:
                urls.extend(self._extract_urls_from_api_response(item))
        
        return urls
    
    async def _scrape_modern_ship(self, session, url: str) -> Optional[Dict[str, Any]]:
        """Scrape ship data using modern extraction methods"""
        try:
            async with session.get(url) as response:
                if response.status != 200:
                    logger.warning(f"HTTP {response.status} for {url}")
                    return None
                
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Modern extraction methods
                ship_data = {
                    'ship_id': self._extract_modern_ship_id(url, soup),
                    'name': self._extract_modern_ship_name(soup),
                    'manufacturer': self._extract_modern_manufacturer(soup, url),
                    'focus': self._extract_modern_focus(soup),
                    'role': self._extract_modern_role(soup),
                    'size': self._extract_modern_size(soup),
                    'type': self._extract_modern_type(soup),
                    'description': self._extract_modern_description(soup),
                    'short_description': self._extract_modern_short_description(soup),
                    'technical_overview': self._extract_modern_technical_overview(soup),
                    'price_usd': self._extract_modern_price(soup),
                    'original_price': self._extract_modern_original_price(soup),
                    'warbond_price': self._extract_modern_warbond_price(soup),
                    'availability': self._extract_modern_availability(soup),
                    'concept': self._extract_modern_concept_status(soup),
                    'flight_ready': self._extract_modern_flight_ready_status(soup),
                    'limited': self._extract_modern_limited_status(soup),
                    'lti_included': self._extract_modern_lti_status(soup),
                    'insurance_months': self._extract_modern_insurance_months(soup),
                    'length': self._extract_modern_dimension(soup, 'length'),
                    'beam': self._extract_modern_dimension(soup, 'beam'),
                    'height': self._extract_modern_dimension(soup, 'height'),
                    'mass': self._extract_modern_mass(soup),
                    'cargo_capacity': self._extract_modern_cargo_capacity(soup),
                    'fuel_capacity': self._extract_modern_fuel_capacity(soup),
                    'quantum_fuel_capacity': self._extract_modern_quantum_fuel_capacity(soup),
                    'crew_min': self._extract_modern_crew(soup, 'min'),
                    'crew_max': self._extract_modern_crew(soup, 'max'),
                    'max_speed': self._extract_modern_speed(soup, 'max'),
                    'scm_speed': self._extract_modern_speed(soup, 'scm'),
                    'afterburner_speed': self._extract_modern_speed(soup, 'afterburner'),
                    'pitch_max': self._extract_modern_maneuverability(soup, 'pitch'),
                    'yaw_max': self._extract_modern_maneuverability(soup, 'yaw'),
                    'roll_max': self._extract_modern_maneuverability(soup, 'roll'),
                    'shields_hp': self._extract_modern_shields(soup),
                    'hull_hp': self._extract_modern_hull_hp(soup),
                    'store_url': url,
                    'holoviewer_url': self._extract_modern_holoviewer_url(soup),
                    'primary_image_url': self._extract_modern_primary_image(soup),
                    'thumbnail_url': self._extract_modern_thumbnail(soup),
                    'images': await self._extract_modern_all_images(session, soup, url)
                }
                
                return ship_data
                
        except Exception as e:
            logger.error(f"❌ Error scraping modern ship {url}: {e}")
            return None
    
    # Modern extraction methods optimized for current RSI structure
    def _extract_modern_ship_id(self, url: str, soup: BeautifulSoup) -> str:
        """Extract ship ID from modern URL structure"""
        # Try to get from URL path
        path = urlparse(url).path
        parts = [p for p in path.split('/') if p]
        
        if len(parts) >= 2:
            return f"{parts[-2]}_{parts[-1]}"
        elif len(parts) >= 1:
            return parts[-1]
        
        # Fallback to soup-based extraction
        title = soup.find('title')
        if title:
            title_text = title.get_text()
            # Extract ship name from title for ID
            if ' - ' in title_text:
                ship_name = title_text.split(' - ')[0].strip()
                return re.sub(r'[^a-zA-Z0-9]+', '_', ship_name).lower()
        
        return "unknown_ship"
    
    def _extract_modern_ship_name(self, soup: BeautifulSoup) -> str:
        """Extract ship name using modern selectors"""
        # Try multiple modern selectors
        selectors = [
            'h1.title',
            'h1.ship-title', 
            'h1.product-title',
            '.ship-name h1',
            '.product-name h1',
            'h1',
            '.title',
            'h2.title'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                name = element.get_text(strip=True)
                # Filter out generic titles
                if name and 'Roberts Space Industries' not in name and 'Star Citizen' not in name:
                    return name
        
        # Try from page title
        title = soup.find('title')
        if title:
            title_text = title.get_text()
            if ' - ' in title_text:
                potential_name = title_text.split(' - ')[0].strip()
                if potential_name and 'Roberts Space Industries' not in potential_name:
                    return potential_name
        
        return "Unknown Ship"
    
    def _extract_modern_manufacturer(self, soup: BeautifulSoup, url: str) -> str:
        """Extract manufacturer using modern methods"""
        # Try from URL first
        url_lower = url.lower()
        manufacturer_map = {
            'aegis': 'Aegis Dynamics',
            'anvil': 'Anvil Aerospace', 
            'argo': 'Argo Astronautics',
            'crusader': 'Crusader Industries',
            'drake': 'Drake Interplanetary',
            'misc': 'Musashi Industrial and Starflight Concern',
            'origin': 'Origin Jumpworks',
            'rsi': 'Roberts Space Industries',
            'banu': 'Banu',
            'consolidated-outland': 'Consolidated Outland',
            'gatac': 'Gatac Manufacture',
            'kruger': 'Kruger Intergalactic',
            'esperia': 'Esperia',
            'aopoa': 'Aopoa'
        }
        
        for key, full_name in manufacturer_map.items():
            if key in url_lower:
                return full_name
        
        # Try from page content
        text = soup.get_text()
        for key, full_name in manufacturer_map.items():
            if key.lower() in text.lower() or full_name.lower() in text.lower():
                return full_name
        
        return "Unknown"