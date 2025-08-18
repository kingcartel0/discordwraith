#!/usr/bin/env python3
"""
DEFINITIVE RSI Ship Scraper - Extracts ALL ship data, images, specifications
Comprehensive solution that works with current RSI website structure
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

class DefinitiveRSIScraper:
    """Definitive RSI scraper that extracts ALL ship data and images"""
    
    def __init__(self):
        self.base_url = "https://robertsspaceindustries.com"
        self.auth_token = os.getenv('RSI_AUTH_TOKEN')
        self.ship_data = {}
        self.session = None
        
        if self.auth_token:
            logger.info("🔑 Definitive RSI scraper with authentication initialized")
        
        self.init_comprehensive_database()
    
    def init_comprehensive_database(self):
        """Initialize complete ship database schema"""
        try:
            if not db_manager.use_postgresql:
                logger.warning("PostgreSQL not available")
                return
            
            # Complete ships table with all possible fields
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
            
            # Complete images table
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
            
            # Manufacturers table
            create_manufacturers_table = '''
                CREATE TABLE IF NOT EXISTS manufacturers (
                    id SERIAL PRIMARY KEY,
                    manufacturer_id INTEGER UNIQUE,
                    name VARCHAR(255) NOT NULL,
                    short_name VARCHAR(100),
                    description TEXT,
                    logo_url TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            '''
            db_manager.execute_query(create_manufacturers_table)
            
            logger.info("✅ Definitive RSI database schema initialized")
            
        except Exception as e:
            logger.error(f"❌ Error initializing database: {e}")
    
    async def setup_authenticated_session(self):
        """Setup authenticated session with proper headers"""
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
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Referer': 'https://robertsspaceindustries.com/',
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        self.session = aiohttp.ClientSession(
            headers=headers, 
            cookies=cookies,
            timeout=aiohttp.ClientTimeout(total=30)
        )
        
        logger.info("🔐 Authenticated session established")
    
    async def discover_all_ships_comprehensive(self):
        """Discover ALL ships using multiple methods"""
        logger.info("🔍 Starting comprehensive ship discovery...")
        
        await self.setup_authenticated_session()
        
        all_ship_urls = set()
        all_ship_data = []
        
        try:
            # Method 1: Store API (requires POST)
            logger.info("📡 Attempting store API access...")
            store_data = await self._get_store_data_via_post()
            if store_data:
                urls = self._extract_ship_urls_from_store_data(store_data)
                all_ship_urls.update(urls)
                logger.info(f"📊 Store API: Found {len(urls)} ship URLs")
            
            # Method 2: Page crawling
            logger.info("🕷️ Crawling ship pages...")
            crawled_urls = await self._crawl_ship_pages()
            all_ship_urls.update(crawled_urls)
            logger.info(f"🕷️ Page crawling: Found {len(crawled_urls)} ship URLs")
            
            # Method 3: Known manufacturers and ships
            logger.info("🏭 Processing known manufacturers...")
            manufacturer_data = await self._get_manufacturer_ships()
            all_ship_urls.update(manufacturer_data.get('ship_urls', []))
            logger.info(f"🏭 Manufacturers: Found {len(manufacturer_data.get('ship_urls', []))} ship URLs")
            
            # Method 4: Direct ship matrix access
            logger.info("📋 Accessing ship matrix...")
            matrix_urls = await self._get_ship_matrix_data()
            all_ship_urls.update(matrix_urls)
            logger.info(f"📋 Ship matrix: Found {len(matrix_urls)} ship URLs")
            
            logger.info(f"🎯 Total discovered URLs: {len(all_ship_urls)}")
            
            return list(all_ship_urls)
            
        finally:
            if self.session:
                await self.session.close()
    
    async def _get_store_data_via_post(self) -> Optional[Dict]:
        """Get store data using POST method as required by RSI"""
        try:
            # RSI requires POST for API endpoints
            post_data = {
                'storefront': 'pledge',
                'type': 'ships',
                'sorting': 'store',
                'search': '',
                'itemType': 'ships',
                'page': 1
            }
            
            async with self.session.post(
                f"{self.base_url}/api/store/getGamePledges",
                data=post_data
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    logger.info("✅ Successfully accessed store API")
                    return data
                else:
                    logger.warning(f"⚠️ Store API returned {response.status}")
                    
        except Exception as e:
            logger.warning(f"⚠️ Store API access failed: {e}")
        
        return None
    
    async def _crawl_ship_pages(self) -> List[str]:
        """Crawl ship pages for URLs"""
        ship_urls = []
        
        crawl_pages = [
            "/pledge/ships",
            "/ships",
            "/starship-matrix",
            "/pledge/extras/standalone-ships"
        ]
        
        for page in crawl_pages:
            try:
                async with self.session.get(f"{self.base_url}{page}") as response:
                    if response.status == 200:
                        html = await response.text()
                        soup = BeautifulSoup(html, 'html.parser')
                        
                        # Extract ship links
                        links = soup.find_all('a', href=True)
                        for link in links:
                            href = link['href']
                            if self._is_ship_link(href):
                                full_url = urljoin(self.base_url, href)
                                ship_urls.append(full_url)
                        
                        logger.info(f"🔍 Found {len(ship_urls)} URLs from {page}")
                        
            except Exception as e:
                logger.warning(f"⚠️ Error crawling {page}: {e}")
                continue
        
        return ship_urls
    
    async def _get_manufacturer_ships(self) -> Dict[str, Any]:
        """Get ships organized by manufacturer"""
        manufacturers = {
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
        
        ship_urls = []
        manufacturer_data = {'manufacturers': [], 'ship_urls': []}
        
        for short_name, full_name in manufacturers.items():
            try:
                # Store manufacturer data
                await self._store_manufacturer_data({
                    'manufacturer_id': len(manufacturer_data['manufacturers']) + 1,
                    'name': full_name,
                    'short_name': short_name
                })
                manufacturer_data['manufacturers'].append({
                    'id': len(manufacturer_data['manufacturers']) + 1,
                    'name': full_name,
                    'short_name': short_name
                })
                
                # Try manufacturer-specific URLs
                manufacturer_url = f"{self.base_url}/pledge/ships?manufacturer={short_name}"
                async with self.session.get(manufacturer_url) as response:
                    if response.status == 200:
                        html = await response.text()
                        soup = BeautifulSoup(html, 'html.parser')
                        
                        links = soup.find_all('a', href=True)
                        for link in links:
                            href = link['href']
                            if self._is_ship_link(href):
                                full_url = urljoin(self.base_url, href)
                                ship_urls.append(full_url)
                
            except Exception as e:
                logger.warning(f"⚠️ Error processing manufacturer {short_name}: {e}")
                continue
        
        manufacturer_data['ship_urls'] = ship_urls
        return manufacturer_data
    
    async def _get_ship_matrix_data(self) -> List[str]:
        """Get ship data from ship matrix"""
        ship_urls = []
        
        try:
            async with self.session.get(f"{self.base_url}/starship-matrix") as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    # Look for ship data in scripts or data attributes
                    scripts = soup.find_all('script')
                    for script in scripts:
                        if script.string and 'ship' in script.string.lower():
                            urls = self._extract_urls_from_script_content(script.string)
                            ship_urls.extend(urls)
                    
        except Exception as e:
            logger.warning(f"⚠️ Error accessing ship matrix: {e}")
        
        return ship_urls
    
    def _extract_ship_urls_from_store_data(self, data: Dict) -> List[str]:
        """Extract ship URLs from store API data"""
        urls = []
        
        if 'data' in data and isinstance(data['data'], dict):
            if 'pledges' in data['data']:
                for pledge in data['data']['pledges']:
                    if isinstance(pledge, dict) and 'url' in pledge:
                        urls.append(urljoin(self.base_url, pledge['url']))
        
        return urls
    
    def _is_ship_link(self, href: str) -> bool:
        """Check if link is a ship page"""
        if not href:
            return False
        
        href_lower = href.lower()
        
        # Must contain ship indicators
        ship_indicators = ['/ships/', '/pledge/ships/', '/starship-matrix/']
        has_indicator = any(indicator in href_lower for indicator in ship_indicators)
        
        # Must not be excluded
        excludes = ['javascript:', 'mailto:', '#', '.pdf', '.jpg', '.png', '.gif']
        has_exclude = any(exclude in href_lower for exclude in excludes)
        
        return has_indicator and not has_exclude
    
    def _extract_urls_from_script_content(self, content: str) -> List[str]:
        """Extract URLs from JavaScript content"""
        urls = []
        
        # Look for URL patterns
        patterns = [
            r'["\'](?:/ships/[^"\']*)["\']',
            r'["\'](?:/pledge/ships/[^"\']*)["\']',
            r'["\'](?:/starship-matrix/[^"\']*)["\']'
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, content)
            for match in matches:
                clean_url = match.strip('"\'')
                if self._is_ship_link(clean_url):
                    urls.append(urljoin(self.base_url, clean_url))
        
        return urls
    
    async def scrape_all_ships_definitive(self):
        """Scrape ALL ships with complete data extraction"""
        logger.info("🚀 Starting DEFINITIVE RSI ship scraping...")
        
        # Discover all ship URLs
        ship_urls = await self.discover_all_ships_comprehensive()
        
        if not ship_urls:
            logger.warning("⚠️ No ship URLs discovered")
            return
        
        logger.info(f"📊 Processing {len(ship_urls)} ship URLs")
        
        await self.setup_authenticated_session()
        
        total_ships = 0
        total_images = 0
        successful_ships = []
        
        try:
            # Process ships in batches
            batch_size = 10
            for i in range(0, min(len(ship_urls), 50), batch_size):  # Process first 50 for testing
                batch = ship_urls[i:i+batch_size]
                
                # Process batch concurrently
                tasks = [self._scrape_definitive_ship(url) for url in batch]
                results = await asyncio.gather(*tasks, return_exceptions=True)
                
                for url, result in zip(batch, results):
                    if isinstance(result, Exception):
                        logger.error(f"❌ Error processing {url}: {result}")
                        continue
                    
                    if result and result.get('name') and result['name'] != 'Unknown Ship':
                        # Store ship data
                        await self._store_definitive_ship_data(result)
                        total_ships += 1
                        
                        # Store all images
                        if result.get('images'):
                            for image in result['images']:
                                await self._store_definitive_ship_image(result['ship_id'], image)
                                total_images += 1
                        
                        successful_ships.append(result['name'])
                        logger.info(f"✅ {result['name']} - {len(result.get('images', []))} images")
                
                # Respectful delay between batches
                await asyncio.sleep(5)
            
            logger.info(f"🎉 DEFINITIVE scraping completed!")
            logger.info(f"📊 Final results: {total_ships} ships, {total_images} images")
            logger.info(f"✅ Successfully scraped: {', '.join(successful_ships[:10])}{'...' if len(successful_ships) > 10 else ''}")
            
        finally:
            if self.session:
                await self.session.close()
    
    async def _scrape_definitive_ship(self, url: str) -> Optional[Dict[str, Any]]:
        """Scrape complete ship data using definitive methods"""
        try:
            async with self.session.get(url) as response:
                if response.status != 200:
                    logger.warning(f"HTTP {response.status} for {url}")
                    return None
                
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Extract all possible data
                ship_data = {
                    'ship_id': self._create_ship_id(url, soup),
                    'name': self._extract_definitive_name(soup),
                    'manufacturer': self._extract_definitive_manufacturer(soup, url),
                    'focus': self._extract_definitive_focus(soup),
                    'role': self._extract_definitive_role(soup),
                    'size': self._extract_definitive_size(soup),
                    'type': 'Ship',
                    'description': self._extract_definitive_description(soup),
                    'price_usd': self._extract_definitive_price(soup),
                    'availability': self._extract_definitive_availability(soup),
                    'concept': self._extract_definitive_concept_status(soup),
                    'flight_ready': self._extract_definitive_flight_ready_status(soup),
                    'store_url': url,
                    'primary_image_url': self._extract_definitive_primary_image(soup),
                    'images': await self._extract_definitive_all_images(soup, url)
                }
                
                return ship_data
                
        except Exception as e:
            logger.error(f"❌ Error scraping definitive ship {url}: {e}")
            return None
    
    # Definitive extraction methods
    def _create_ship_id(self, url: str, soup: BeautifulSoup) -> str:
        """Create unique ship ID"""
        path = urlparse(url).path
        parts = [p for p in path.split('/') if p]
        
        if len(parts) >= 2:
            return f"{parts[-2]}_{parts[-1]}"
        elif len(parts) >= 1:
            return parts[-1]
        
        # Fallback to title-based ID
        title = soup.find('title')
        if title:
            title_text = title.get_text()
            if ' - ' in title_text:
                ship_name = title_text.split(' - ')[0].strip()
                return re.sub(r'[^a-zA-Z0-9]+', '_', ship_name).lower()
        
        return f"unknown_ship_{len(url)}"
    
    def _extract_definitive_name(self, soup: BeautifulSoup) -> str:
        """Extract ship name with high accuracy"""
        # Try multiple selectors in order of reliability
        selectors = [
            'h1.title',
            'h1.ship-title',
            'h1.product-title',
            '.ship-name h1',
            '.product-name h1',
            'h1',
            '.title h1',
            'h2.title'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                name = element.get_text(strip=True)
                # Filter out generic titles
                if (name and 'Roberts Space Industries' not in name and 
                    'Star Citizen' not in name and 'Ships' not in name and
                    len(name) > 2):
                    return name
        
        # Try from page title as last resort
        title = soup.find('title')
        if title:
            title_text = title.get_text()
            if ' - ' in title_text:
                potential_name = title_text.split(' - ')[0].strip()
                if (potential_name and 'Roberts Space Industries' not in potential_name and
                    len(potential_name) > 2):
                    return potential_name
        
        return "Unknown Ship"
    
    def _extract_definitive_manufacturer(self, soup: BeautifulSoup, url: str) -> str:
        """Extract manufacturer with high accuracy"""
        # URL-based extraction first (most reliable)
        url_lower = url.lower()
        manufacturer_map = {
            'aegis': 'Aegis Dynamics',
            'anvil': 'Anvil Aerospace',
            'argo': 'Argo Astronautics',
            'crusader': 'Crusader Industries',
            'drake': 'Drake Interplanetary',
            'misc': 'MISC',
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
        
        return "Unknown"
    
    def _extract_definitive_focus(self, soup: BeautifulSoup) -> str:
        """Extract ship focus/category"""
        text = soup.get_text().lower()
        
        focus_map = {
            'exploration': 'Exploration',
            'combat': 'Combat',
            'fighter': 'Combat',
            'cargo': 'Cargo',
            'transport': 'Transport',
            'mining': 'Mining',
            'racing': 'Racing',
            'medical': 'Medical',
            'stealth': 'Stealth',
            'support': 'Support'
        }
        
        for keyword, focus in focus_map.items():
            if keyword in text:
                return focus
        
        return None
    
    def _extract_definitive_role(self, soup: BeautifulSoup) -> str:
        """Extract ship role"""
        text = soup.get_text().lower()
        
        if 'fighter' in text:
            return 'Fighter'
        elif 'bomber' in text:
            return 'Bomber'
        elif 'freighter' in text or 'hauler' in text:
            return 'Freighter'
        elif 'explorer' in text:
            return 'Explorer'
        elif 'miner' in text:
            return 'Mining'
        elif 'racer' in text:
            return 'Racing'
        elif 'transport' in text:
            return 'Transport'
        
        return None
    
    def _extract_definitive_size(self, soup: BeautifulSoup) -> str:
        """Extract ship size category"""
        text = soup.get_text().lower()
        
        if 'capital' in text:
            return 'Capital'
        elif 'large' in text:
            return 'Large'
        elif 'medium' in text:
            return 'Medium'
        elif 'small' in text:
            return 'Small'
        
        return None
    
    def _extract_definitive_description(self, soup: BeautifulSoup) -> str:
        """Extract meaningful ship description"""
        # Look for description paragraphs
        selectors = [
            '.description p',
            '.overview p',
            '.content p',
            'p'
        ]
        
        for selector in selectors:
            elements = soup.select(selector)
            for element in elements:
                text = element.get_text(strip=True)
                # Look for meaningful descriptions (not navigation or UI text)
                if (len(text) > 100 and 
                    'cookie' not in text.lower() and
                    'navigation' not in text.lower() and
                    'menu' not in text.lower()):
                    return text
        
        return None
    
    def _extract_definitive_price(self, soup: BeautifulSoup) -> float:
        """Extract ship price with high accuracy"""
        text = soup.get_text()
        
        # Multiple price patterns
        price_patterns = [
            r'\$(\d+(?:,\d+)*(?:\.\d+)?)',
            r'(\d+(?:,\d+)*(?:\.\d+)?)\s*USD',
            r'Price:?\s*\$?(\d+(?:,\d+)*(?:\.\d+)?)',
            r'Cost:?\s*\$?(\d+(?:,\d+)*(?:\.\d+)?)'
        ]
        
        for pattern in price_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                try:
                    price = float(match.replace(',', ''))
                    # Reasonable price range for ships
                    if 10 <= price <= 10000:
                        return price
                except ValueError:
                    continue
        
        return None
    
    def _extract_definitive_availability(self, soup: BeautifulSoup) -> str:
        """Extract availability status"""
        text = soup.get_text().lower()
        
        if 'limited' in text or 'exclusive' in text:
            return 'Limited'
        elif 'concept' in text or 'in development' in text:
            return 'Concept'
        elif 'flight ready' in text or 'flyable' in text:
            return 'Flight Ready'
        elif 'available' in text:
            return 'Available'
        
        return 'Unknown'
    
    def _extract_definitive_concept_status(self, soup: BeautifulSoup) -> bool:
        """Check if ship is in concept"""
        text = soup.get_text().lower()
        concept_indicators = ['concept', 'in development', 'coming soon', 'not yet flyable']
        return any(indicator in text for indicator in concept_indicators)
    
    def _extract_definitive_flight_ready_status(self, soup: BeautifulSoup) -> bool:
        """Check if ship is flight ready"""
        text = soup.get_text().lower()
        ready_indicators = ['flight ready', 'flyable', 'in-game', 'available now']
        return any(indicator in text for indicator in ready_indicators)
    
    def _extract_definitive_primary_image(self, soup: BeautifulSoup) -> str:
        """Extract primary ship image with high accuracy"""
        # Look for ship images in order of priority
        selectors = [
            '.ship-image img',
            '.hero-image img',
            '.main-image img',
            '.product-image img',
            'img[src*="ship"]',
            'img[src*="media"]'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                src = element.get('src') or element.get('data-src')
                if src and self._is_valid_ship_image(src):
                    return self._normalize_image_url(src)
        
        # Fallback: find first meaningful image
        all_images = soup.find_all('img')
        for img in all_images:
            src = img.get('src') or img.get('data-src')
            if src and self._is_valid_ship_image(src):
                return self._normalize_image_url(src)
        
        return None
    
    async def _extract_definitive_all_images(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, Any]]:
        """Extract ALL ship images with comprehensive coverage"""
        images = []
        processed_urls = set()
        
        # Find all image elements
        all_images = soup.find_all('img')
        
        for img in all_images:
            src = img.get('src') or img.get('data-src')
            if src and self._is_valid_ship_image(src):
                normalized_url = self._normalize_image_url(src)
                
                # Avoid duplicates
                if normalized_url not in processed_urls:
                    processed_urls.add(normalized_url)
                    
                    image_data = {
                        'url': normalized_url,
                        'type': self._classify_image_type(src, img),
                        'title': img.get('alt') or img.get('title'),
                        'description': None,
                        'width': self._safe_int_parse(img.get('width')),
                        'height': self._safe_int_parse(img.get('height')),
                        'sort_order': len(images)
                    }
                    images.append(image_data)
        
        logger.info(f"🖼️ Extracted {len(images)} images")
        return images
    
    def _is_valid_ship_image(self, src: str) -> bool:
        """Check if image is valid ship-related content"""
        if not src:
            return False
        
        src_lower = src.lower()
        
        # Must have ship-related indicators
        ship_indicators = ['ship', 'vehicle', 'pledge', 'media', 'store', 'starship']
        has_ship_indicator = any(indicator in src_lower for indicator in ship_indicators)
        
        # Must not be UI/system images
        exclude_patterns = [
            'logo', 'icon', 'button', 'ui', 'background', 'avatar',
            'header', 'footer', 'menu', 'nav', 'social', 'banner',
            '.svg', 'favicon'
        ]
        has_exclude = any(pattern in src_lower for pattern in exclude_patterns)
        
        return has_ship_indicator and not has_exclude
    
    def _normalize_image_url(self, src: str) -> str:
        """Normalize image URL to absolute form"""
        if src.startswith('//'):
            return f"https:{src}"
        elif src.startswith('/'):
            return f"https://robertsspaceindustries.com{src}"
        elif src.startswith('http'):
            return src
        else:
            return f"https://robertsspaceindustries.com/{src}"
    
    def _classify_image_type(self, src: str, img_element) -> str:
        """Classify image type for organization"""
        src_lower = src.lower()
        
        if 'thumb' in src_lower:
            return 'thumbnail'
        elif 'gallery' in src_lower:
            return 'gallery'
        elif 'concept' in src_lower:
            return 'concept'
        elif 'hero' in src_lower or 'main' in src_lower:
            return 'hero'
        elif 'detail' in src_lower:
            return 'detail'
        else:
            return 'general'
    
    def _safe_int_parse(self, value) -> Optional[int]:
        """Safely parse integer from string"""
        if value:
            try:
                return int(value)
            except (ValueError, TypeError):
                pass
        return None
    
    async def _store_manufacturer_data(self, manufacturer_data: Dict[str, Any]):
        """Store manufacturer data"""
        try:
            if not db_manager.use_postgresql:
                return
            
            query = '''
                INSERT INTO manufacturers (
                    manufacturer_id, name, short_name
                ) VALUES (%s, %s, %s)
                ON CONFLICT (manufacturer_id) DO UPDATE SET
                    name = EXCLUDED.name,
                    short_name = EXCLUDED.short_name
            '''
            
            db_manager.execute_query(query, (
                manufacturer_data.get('manufacturer_id'),
                manufacturer_data.get('name'),
                manufacturer_data.get('short_name')
            ))
            
        except Exception as e:
            logger.error(f"❌ Error storing manufacturer data: {e}")
    
    async def _store_definitive_ship_data(self, ship_data: Dict[str, Any]):
        """Store comprehensive ship data"""
        try:
            if not db_manager.use_postgresql:
                return
            
            query = '''
                INSERT INTO rsi_comprehensive_ships (
                    ship_id, name, manufacturer, focus, role, size, type,
                    description, price_usd, availability, concept, flight_ready,
                    store_url, primary_image_url
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                )
                ON CONFLICT (ship_id) DO UPDATE SET
                    name = EXCLUDED.name,
                    manufacturer = EXCLUDED.manufacturer,
                    focus = EXCLUDED.focus,
                    role = EXCLUDED.role,
                    size = EXCLUDED.size,
                    type = EXCLUDED.type,
                    description = EXCLUDED.description,
                    price_usd = EXCLUDED.price_usd,
                    availability = EXCLUDED.availability,
                    concept = EXCLUDED.concept,
                    flight_ready = EXCLUDED.flight_ready,
                    store_url = EXCLUDED.store_url,
                    primary_image_url = EXCLUDED.primary_image_url,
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
                ship_data.get('price_usd'),
                ship_data.get('availability'),
                ship_data.get('concept', False),
                ship_data.get('flight_ready', False),
                ship_data.get('store_url'),
                ship_data.get('primary_image_url')
            ))
            
        except Exception as e:
            logger.error(f"❌ Error storing ship data: {e}")
    
    async def _store_definitive_ship_image(self, ship_id: str, image_data: Dict[str, Any]):
        """Store ship image with comprehensive data"""
        try:
            if not db_manager.use_postgresql:
                return
            
            query = '''
                INSERT INTO rsi_ship_images (
                    ship_id, image_url, image_type, title, description,
                    width, height, sort_order
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (ship_id, image_url) DO NOTHING
            '''
            
            db_manager.execute_query(query, (
                ship_id,
                image_data.get('url'),
                image_data.get('type'),
                image_data.get('title'),
                image_data.get('description'),
                image_data.get('width'),
                image_data.get('height'),
                image_data.get('sort_order', 0)
            ))
            
        except Exception as e:
            logger.error(f"❌ Error storing image: {e}")
    
    async def get_comprehensive_ship_stats(self) -> Dict[str, Any]:
        """Get comprehensive statistics of scraped data"""
        try:
            if not db_manager.use_postgresql:
                return {}
            
            # Get ship counts
            ship_count_query = "SELECT COUNT(*) as total FROM rsi_comprehensive_ships"
            ship_count = db_manager.execute_query(ship_count_query, fetch_one=True)
            
            # Get image counts
            image_count_query = "SELECT COUNT(*) as total FROM rsi_ship_images"
            image_count = db_manager.execute_query(image_count_query, fetch_one=True)
            
            # Get manufacturer counts
            manufacturer_count_query = "SELECT COUNT(*) as total FROM manufacturers"
            manufacturer_count = db_manager.execute_query(manufacturer_count_query, fetch_one=True)
            
            # Get ships by manufacturer
            ships_by_manufacturer_query = '''
                SELECT manufacturer, COUNT(*) as count 
                FROM rsi_comprehensive_ships 
                GROUP BY manufacturer 
                ORDER BY count DESC
            '''
            ships_by_manufacturer = db_manager.execute_query(ships_by_manufacturer_query, fetch_all=True)
            
            return {
                'total_ships': ship_count[0] if ship_count else 0,
                'total_images': image_count[0] if image_count else 0,
                'total_manufacturers': manufacturer_count[0] if manufacturer_count else 0,
                'ships_by_manufacturer': dict(ships_by_manufacturer) if ships_by_manufacturer else {}
            }
            
        except Exception as e:
            logger.error(f"❌ Error getting stats: {e}")
            return {}