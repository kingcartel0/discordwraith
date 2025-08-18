#!/usr/bin/env python3
"""
Comprehensive RSI Ship/Vehicle Scraper
Extracts ALL ship data, images, specifications, and details from RSI
"""

import os
import asyncio
import aiohttp
import json
import re
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from .database_connection import db_manager

logger = logging.getLogger(__name__)

class ComprehensiveRSIScraper:
    """Comprehensive RSI ship and vehicle scraper"""
    
    def __init__(self):
        self.base_url = "https://robertsspaceindustries.com"
        self.auth_token = os.getenv('RSI_AUTH_TOKEN')
        self.ship_data = {}
        self.all_images = {}
        self.manufacturer_data = {}
        
        if self.auth_token:
            logger.info("🔑 RSI authentication loaded for comprehensive scraping")
        
        self.init_database()
    
    def init_database(self):
        """Initialize comprehensive ship database"""
        try:
            if not db_manager.use_postgresql:
                logger.warning("PostgreSQL not available, using limited functionality")
                return
            
            # Comprehensive ships table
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
                    FOREIGN KEY (ship_id) REFERENCES rsi_comprehensive_ships(ship_id) ON DELETE CASCADE
                )
            '''
            db_manager.execute_query(create_images_table)
            
            # Ship hardpoints/weapons
            create_hardpoints_table = '''
                CREATE TABLE IF NOT EXISTS rsi_ship_hardpoints (
                    id SERIAL PRIMARY KEY,
                    ship_id VARCHAR(255) NOT NULL,
                    hardpoint_name VARCHAR(255),
                    hardpoint_type VARCHAR(100),
                    size VARCHAR(50),
                    quantity INTEGER,
                    location VARCHAR(255),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (ship_id) REFERENCES rsi_comprehensive_ships(ship_id) ON DELETE CASCADE
                )
            '''
            db_manager.execute_query(create_hardpoints_table)
            
            # Ship variants
            create_variants_table = '''
                CREATE TABLE IF NOT EXISTS rsi_ship_variants (
                    id SERIAL PRIMARY KEY,
                    parent_ship_id VARCHAR(255) NOT NULL,
                    variant_ship_id VARCHAR(255) NOT NULL,
                    variant_name VARCHAR(255),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (parent_ship_id) REFERENCES rsi_comprehensive_ships(ship_id) ON DELETE CASCADE,
                    FOREIGN KEY (variant_ship_id) REFERENCES rsi_comprehensive_ships(ship_id) ON DELETE CASCADE
                )
            '''
            db_manager.execute_query(create_variants_table)
            
            logger.info("✅ Comprehensive RSI database initialized")
            
        except Exception as e:
            logger.error(f"❌ Error initializing comprehensive database: {e}")
    
    async def scrape_all_ships_comprehensive(self):
        """Scrape ALL ships with full details, images, and specifications"""
        logger.info("🚀 Starting comprehensive RSI ship scraping...")
        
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
        
        async with aiohttp.ClientSession(headers=headers, cookies=cookies) as session:
            
            # First, get ship list from multiple sources
            ship_urls = await self._discover_all_ship_urls(session)
            logger.info(f"🔍 Discovered {len(ship_urls)} ship URLs to scrape")
            
            total_ships = 0
            total_images = 0
            
            for url in ship_urls:
                try:
                    ship_data = await self._scrape_comprehensive_ship(session, url)
                    if ship_data:
                        # Store ship data
                        await self._store_ship_data(ship_data)
                        total_ships += 1
                        
                        # Store all images
                        if ship_data.get('images'):
                            for image in ship_data['images']:
                                await self._store_ship_image(ship_data['ship_id'], image)
                                total_images += 1
                        
                        logger.info(f"✅ Processed ship: {ship_data.get('name', 'Unknown')}")
                    
                    # Respectful delay
                    await asyncio.sleep(2)
                    
                except Exception as e:
                    logger.error(f"❌ Error processing {url}: {e}")
                    continue
            
            logger.info(f"🎉 Comprehensive scraping completed: {total_ships} ships, {total_images} images")
    
    async def _discover_all_ship_urls(self, session) -> List[str]:
        """Discover ALL ship URLs from multiple sources"""
        ship_urls = set()
        
        # Known ship listing pages
        listing_urls = [
            "/pledge/ships",
            "/pledge/game-packages", 
            "/store/pledge/browse/extras/standalone-ships",
            "/store/pledge/browse/game-packages"
        ]
        
        # Scrape ship listing pages
        for listing_url in listing_urls:
            try:
                full_url = f"{self.base_url}{listing_url}"
                async with session.get(full_url) as response:
                    if response.status == 200:
                        html = await response.text()
                        urls = self._extract_ship_urls_from_html(html)
                        ship_urls.update(urls)
                        logger.info(f"📋 Found {len(urls)} URLs from {listing_url}")
            except Exception as e:
                logger.error(f"❌ Error scraping {listing_url}: {e}")
        
        # Try API endpoints if they exist
        try:
            api_ships = await self._get_ships_from_api(session)
            ship_urls.update(api_ships)
        except Exception as e:
            logger.warning(f"⚠️ API scraping failed: {e}")
        
        # Known manufacturer pages
        manufacturers = [
            "aegis", "anvil", "argo", "banu", "crusader", "drake", 
            "esperia", "gatac", "kruger", "misc", "origin", "rsi",
            "vanduul", "xian", "consolidated-outland", "roberts-space-industries"
        ]
        
        for manufacturer in manufacturers:
            try:
                man_url = f"{self.base_url}/pledge/ships?manufacturer={manufacturer}"
                async with session.get(man_url) as response:
                    if response.status == 200:
                        html = await response.text()
                        urls = self._extract_ship_urls_from_html(html)
                        ship_urls.update(urls)
            except Exception as e:
                logger.warning(f"⚠️ Error scraping manufacturer {manufacturer}: {e}")
        
        # Convert to list and ensure full URLs
        result = []
        for url in ship_urls:
            if url.startswith('/'):
                result.append(f"{self.base_url}{url}")
            elif not url.startswith('http'):
                result.append(f"{self.base_url}/{url}")
            else:
                result.append(url)
        
        return list(set(result))  # Remove duplicates
    
    def _extract_ship_urls_from_html(self, html: str) -> List[str]:
        """Extract ship URLs from HTML content"""
        urls = set()
        soup = BeautifulSoup(html, 'html.parser')
        
        # Look for all links that might be ships
        selectors = [
            'a[href*="/ships/"]',
            'a[href*="/pledge/ships/"]',
            'a[href*="/store/pledge/"]',
            'a[href*="/skus/"]'
        ]
        
        for selector in selectors:
            links = soup.select(selector)
            for link in links:
                href = link.get('href')
                if href and self._is_valid_ship_url(href):
                    urls.add(href)
        
        # Also look in JavaScript/JSON for ship data
        scripts = soup.find_all('script')
        for script in scripts:
            if script.string:
                # Look for ship URLs in JSON data
                url_pattern = r'["\'](?:/ships/[^"\']*|/pledge/ships/[^"\']*)["\']'
                matches = re.findall(url_pattern, script.string)
                for match in matches:
                    clean_url = match.strip('"\'')
                    if self._is_valid_ship_url(clean_url):
                        urls.add(clean_url)
        
        return list(urls)
    
    def _is_valid_ship_url(self, url: str) -> bool:
        """Check if URL is a valid ship page"""
        if not url:
            return False
        
        # Must contain ship/vehicle indicators
        ship_indicators = ['/ships/', '/pledge/ships/', '/skus/']
        if not any(indicator in url for indicator in ship_indicators):
            return False
        
        # Exclude non-ship pages
        exclude_patterns = [
            'javascript:', 'mailto:', '#', '.pdf', '.jpg', '.png', '.gif',
            '/search', '/compare', '/manufacturer', '/category'
        ]
        
        return not any(pattern in url.lower() for pattern in exclude_patterns)
    
    async def _get_ships_from_api(self, session) -> List[str]:
        """Try to get ship data from API endpoints"""
        api_urls = []
        
        # Try various API endpoints
        endpoints = [
            "/api/store/getGamePledges",
            "/api/store/getShips", 
            "/api/pledge/ships",
            "/graphql"  # If they use GraphQL
        ]
        
        for endpoint in endpoints:
            try:
                async with session.get(f"{self.base_url}{endpoint}") as response:
                    if response.status == 200:
                        data = await response.json()
                        # Extract URLs from API response
                        urls = self._extract_urls_from_api_data(data)
                        api_urls.extend(urls)
            except Exception:
                continue  # Skip failed API calls
        
        return api_urls
    
    def _extract_urls_from_api_data(self, data: Any) -> List[str]:
        """Extract ship URLs from API data"""
        urls = []
        
        if isinstance(data, dict):
            for key, value in data.items():
                if key in ['url', 'href', 'link'] and isinstance(value, str):
                    if self._is_valid_ship_url(value):
                        urls.append(value)
                elif isinstance(value, (dict, list)):
                    urls.extend(self._extract_urls_from_api_data(value))
        elif isinstance(data, list):
            for item in data:
                urls.extend(self._extract_urls_from_api_data(item))
        
        return urls
    
    async def _scrape_comprehensive_ship(self, session, url: str) -> Optional[Dict[str, Any]]:
        """Scrape comprehensive ship data from a ship page"""
        try:
            async with session.get(url) as response:
                if response.status != 200:
                    return None
                
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Extract comprehensive ship data
                ship_data = {
                    'ship_id': self._extract_ship_id(url),
                    'name': self._extract_ship_name(soup),
                    'manufacturer': self._extract_manufacturer(soup),
                    'focus': self._extract_focus(soup),
                    'role': self._extract_role(soup),
                    'size': self._extract_size(soup),
                    'type': self._extract_type(soup),
                    'description': self._extract_description(soup),
                    'short_description': self._extract_short_description(soup),
                    'technical_overview': self._extract_technical_overview(soup),
                    'price_usd': self._extract_price(soup),
                    'original_price': self._extract_original_price(soup),
                    'warbond_price': self._extract_warbond_price(soup),
                    'availability': self._extract_availability(soup),
                    'concept': self._extract_concept_status(soup),
                    'flight_ready': self._extract_flight_ready_status(soup),
                    'limited': self._extract_limited_status(soup),
                    'lti_included': self._extract_lti_status(soup),
                    'insurance_months': self._extract_insurance_months(soup),
                    'length': self._extract_dimension(soup, 'length'),
                    'beam': self._extract_dimension(soup, 'beam'),
                    'height': self._extract_dimension(soup, 'height'),
                    'mass': self._extract_mass(soup),
                    'cargo_capacity': self._extract_cargo_capacity(soup),
                    'fuel_capacity': self._extract_fuel_capacity(soup),
                    'quantum_fuel_capacity': self._extract_quantum_fuel_capacity(soup),
                    'crew_min': self._extract_crew(soup, 'min'),
                    'crew_max': self._extract_crew(soup, 'max'),
                    'max_speed': self._extract_speed(soup, 'max'),
                    'scm_speed': self._extract_speed(soup, 'scm'),
                    'afterburner_speed': self._extract_speed(soup, 'afterburner'),
                    'pitch_max': self._extract_maneuverability(soup, 'pitch'),
                    'yaw_max': self._extract_maneuverability(soup, 'yaw'), 
                    'roll_max': self._extract_maneuverability(soup, 'roll'),
                    'shields_hp': self._extract_shields(soup),
                    'hull_hp': self._extract_hull_hp(soup),
                    'store_url': url,
                    'holoviewer_url': self._extract_holoviewer_url(soup),
                    'primary_image_url': self._extract_primary_image(soup),
                    'thumbnail_url': self._extract_thumbnail(soup),
                    'images': await self._extract_all_images(session, soup, url),
                    'hardpoints': self._extract_hardpoints(soup),
                    'variants': self._extract_variants(soup)
                }
                
                return ship_data
                
        except Exception as e:
            logger.error(f"❌ Error scraping ship {url}: {e}")
            return None
    
    # Include all extraction methods from the methods file
    from .comprehensive_rsi_scraper_methods import RSIDataExtractorMethods
    
    # Inherit all extraction methods
    def __getattr__(self, name):
        if hasattr(RSIDataExtractorMethods, name):
            method = getattr(RSIDataExtractorMethods, name)
            return method.__get__(self, type(self))
        raise AttributeError(f"'{type(self).__name__}' object has no attribute '{name}'")
    
    async def _store_ship_data(self, ship_data: Dict[str, Any]):
        """Store ship data in database"""
        try:
            if not db_manager.use_postgresql:
                return
            
            query = '''
                INSERT INTO rsi_comprehensive_ships (
                    ship_id, name, manufacturer, focus, role, size, type,
                    description, short_description, technical_overview,
                    price_usd, original_price, warbond_price, availability,
                    concept, flight_ready, limited, lti_included, insurance_months,
                    length, beam, height, mass, cargo_capacity, fuel_capacity,
                    quantum_fuel_capacity, crew_min, crew_max, max_speed,
                    scm_speed, afterburner_speed, pitch_max, yaw_max, roll_max,
                    shields_hp, hull_hp, store_url, holoviewer_url,
                    primary_image_url, thumbnail_url
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s, %s, %s
                )
                ON CONFLICT (ship_id) DO UPDATE SET
                    name = EXCLUDED.name,
                    manufacturer = EXCLUDED.manufacturer,
                    focus = EXCLUDED.focus,
                    role = EXCLUDED.role,
                    size = EXCLUDED.size,
                    type = EXCLUDED.type,
                    description = EXCLUDED.description,
                    short_description = EXCLUDED.short_description,
                    technical_overview = EXCLUDED.technical_overview,
                    price_usd = EXCLUDED.price_usd,
                    original_price = EXCLUDED.original_price,
                    warbond_price = EXCLUDED.warbond_price,
                    availability = EXCLUDED.availability,
                    concept = EXCLUDED.concept,
                    flight_ready = EXCLUDED.flight_ready,
                    limited = EXCLUDED.limited,
                    lti_included = EXCLUDED.lti_included,
                    insurance_months = EXCLUDED.insurance_months,
                    length = EXCLUDED.length,
                    beam = EXCLUDED.beam,
                    height = EXCLUDED.height,
                    mass = EXCLUDED.mass,
                    cargo_capacity = EXCLUDED.cargo_capacity,
                    fuel_capacity = EXCLUDED.fuel_capacity,
                    quantum_fuel_capacity = EXCLUDED.quantum_fuel_capacity,
                    crew_min = EXCLUDED.crew_min,
                    crew_max = EXCLUDED.crew_max,
                    max_speed = EXCLUDED.max_speed,
                    scm_speed = EXCLUDED.scm_speed,
                    afterburner_speed = EXCLUDED.afterburner_speed,
                    pitch_max = EXCLUDED.pitch_max,
                    yaw_max = EXCLUDED.yaw_max,
                    roll_max = EXCLUDED.roll_max,
                    shields_hp = EXCLUDED.shields_hp,
                    hull_hp = EXCLUDED.hull_hp,
                    store_url = EXCLUDED.store_url,
                    holoviewer_url = EXCLUDED.holoviewer_url,
                    primary_image_url = EXCLUDED.primary_image_url,
                    thumbnail_url = EXCLUDED.thumbnail_url,
                    last_updated = CURRENT_TIMESTAMP
            '''
            
            db_manager.execute_query(query, (
                ship_data.get('ship_id'),
                ship_data.get('name'),
                ship_data.get('manufacturer'),
                ship_data.get('focus'),
                ship_data.get('role'),
                ship_data.get('size'),
                ship_data.get('type'),
                ship_data.get('description'),
                ship_data.get('short_description'),
                ship_data.get('technical_overview'),
                ship_data.get('price_usd'),
                ship_data.get('original_price'),
                ship_data.get('warbond_price'),
                ship_data.get('availability'),
                ship_data.get('concept', False),
                ship_data.get('flight_ready', False),
                ship_data.get('limited', False),
                ship_data.get('lti_included', False),
                ship_data.get('insurance_months'),
                ship_data.get('length'),
                ship_data.get('beam'),
                ship_data.get('height'),
                ship_data.get('mass'),
                ship_data.get('cargo_capacity'),
                ship_data.get('fuel_capacity'),
                ship_data.get('quantum_fuel_capacity'),
                ship_data.get('crew_min'),
                ship_data.get('crew_max'),
                ship_data.get('max_speed'),
                ship_data.get('scm_speed'),
                ship_data.get('afterburner_speed'),
                ship_data.get('pitch_max'),
                ship_data.get('yaw_max'),
                ship_data.get('roll_max'),
                ship_data.get('shields_hp'),
                ship_data.get('hull_hp'),
                ship_data.get('store_url'),
                ship_data.get('holoviewer_url'),
                ship_data.get('primary_image_url'),
                ship_data.get('thumbnail_url')
            ))
            
        except Exception as e:
            logger.error(f"❌ Error storing ship data: {e}")
    
    async def _store_ship_image(self, ship_id: str, image_data: Dict[str, Any]):
        """Store ship image in database"""
        try:
            if not db_manager.use_postgresql:
                return
            
            query = '''
                INSERT INTO rsi_ship_images (
                    ship_id, image_url, image_type, title, width, height
                ) VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (ship_id, image_url) DO NOTHING
            '''
            
            db_manager.execute_query(query, (
                ship_id,
                image_data.get('url'),
                image_data.get('type'),
                image_data.get('title'),
                image_data.get('width'),
                image_data.get('height')
            ))
            
        except Exception as e:
            logger.error(f"❌ Error storing image: {e}")
    
    async def search_ships(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Search ships in the comprehensive database"""
        try:
            if not db_manager.use_postgresql:
                return []
            
            search_query = '''
                SELECT * FROM rsi_comprehensive_ships 
                WHERE name ILIKE %s OR manufacturer ILIKE %s OR description ILIKE %s
                ORDER BY 
                    CASE 
                        WHEN name ILIKE %s THEN 1
                        WHEN manufacturer ILIKE %s THEN 2
                        ELSE 3
                    END,
                    name
                LIMIT %s
            '''
            
            search_term = f"%{query}%"
            exact_term = f"{query}%"
            
            results = db_manager.execute_query(
                search_query, 
                (search_term, search_term, search_term, exact_term, exact_term, limit),
                fetch_all=True
            )
            
            return [dict(row) for row in results] if results else []
            
        except Exception as e:
            logger.error(f"❌ Error searching ships: {e}")
            return []
    
    async def get_ship_images(self, ship_id: str) -> List[Dict[str, Any]]:
        """Get all images for a ship"""
        try:
            if not db_manager.use_postgresql:
                return []
            
            query = '''
                SELECT * FROM rsi_ship_images 
                WHERE ship_id = %s 
                ORDER BY sort_order, image_type, id
            '''
            
            results = db_manager.execute_query(query, (ship_id,), fetch_all=True)
            return [dict(row) for row in results] if results else []
            
        except Exception as e:
            logger.error(f"❌ Error getting ship images: {e}")
            return []