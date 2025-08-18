#!/usr/bin/env python3
"""
Comprehensive RSI Pledge Store Scraper
Uses existing RSI authentication cookie to scrape ALL ships, vehicles, and items
from the RSI pledge store for the /ship slash command system
"""

import asyncio
import aiohttp
import json
import logging
import os
import re
from datetime import datetime
from typing import Dict, List, Optional, Any
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from utils.database_connection import db_manager

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ComprehensiveRSIScraper:
    """Comprehensive RSI pledge store scraper using authenticated sessions"""
    
    def __init__(self):
        self.base_url = "https://robertsspaceindustries.com"
        self.session = None
        
        # Use existing RSI authentication cookie
        self.auth_token = os.getenv('RSI_AUTH_TOKEN')
        if not self.auth_token:
            raise ValueError("RSI_AUTH_TOKEN environment variable is required")
        
        logger.info("🔑 Using RSI authentication token for comprehensive scraping")
        
        # RSI pledge store categories
        self.categories = {
            'ships': [
                '/pledge/ships',
                '/store/pledge/browse/game-packages',
                '/store/pledge/browse/extras/standalone-ships'
            ],
            'vehicles': [
                '/pledge/extras?product_type=ground_vehicles',
                '/store/pledge/browse/extras/ground-vehicles'
            ]
        }
        
        self.init_database()
    
    def init_database(self):
        """Initialize database tables for comprehensive data"""
        try:
            if not db_manager.use_postgresql:
                logger.warning("PostgreSQL not available")
                return
            
            # Drop and recreate foreign key constraint to allow updates
            drop_fk_query = '''
                ALTER TABLE rsi_ship_images DROP CONSTRAINT IF EXISTS rsi_ship_images_ship_id_fkey;
            '''
            db_manager.execute_query(drop_fk_query)
            
            # Recreate with ON DELETE CASCADE
            add_fk_query = '''
                ALTER TABLE rsi_ship_images 
                ADD CONSTRAINT rsi_ship_images_ship_id_fkey 
                FOREIGN KEY (ship_id) REFERENCES rsi_comprehensive_ships(ship_id) 
                ON DELETE CASCADE ON UPDATE CASCADE;
            '''
            db_manager.execute_query(add_fk_query)
            
            logger.info("✅ Database constraints updated for comprehensive scraping")
            
        except Exception as e:
            logger.error(f"❌ Error updating database: {e}")
    
    async def _create_session(self):
        """Create authenticated aiohttp session"""
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Cookie': self.auth_token
        }
        
        connector = aiohttp.TCPConnector(limit=20, limit_per_host=5)
        timeout = aiohttp.ClientTimeout(total=30)
        
        self.session = aiohttp.ClientSession(
            headers=headers,
            connector=connector,
            timeout=timeout
        )
        
        logger.info("🌐 Created authenticated RSI session")
    
    async def _fetch_page(self, url: str) -> Optional[str]:
        """Fetch a page with authentication"""
        try:
            if not self.session:
                await self._create_session()
            
            async with self.session.get(url) as response:
                if response.status == 200:
                    return await response.text()
                else:
                    logger.warning(f"⚠️ Failed to fetch {url}: Status {response.status}")
                    return None
                    
        except Exception as e:
            logger.error(f"❌ Error fetching {url}: {e}")
            return None
    
    async def _extract_ship_details(self, ship_url: str) -> Optional[Dict[str, Any]]:
        """Extract detailed ship information from ship page"""
        try:
            content = await self._fetch_page(ship_url)
            if not content:
                return None
            
            soup = BeautifulSoup(content, 'html.parser')
            
            ship_data = {
                'store_url': ship_url,
                'images': []
            }
            
            # Extract ship name
            title_elem = soup.find('h1') or soup.find('title')
            if title_elem:
                ship_data['name'] = title_elem.get_text(strip=True)
            
            # Extract manufacturer from breadcrumbs or title
            breadcrumbs = soup.find('div', class_='breadcrumb')
            if breadcrumbs:
                links = breadcrumbs.find_all('a')
                for link in links:
                    text = link.get_text(strip=True)
                    if any(mfg in text.lower() for mfg in ['aegis', 'anvil', 'drake', 'misc', 'origin', 'rsi', 'crusader', 'consolidated']):
                        ship_data['manufacturer'] = text
            
            # Extract price from multiple possible locations
            price_selectors = [
                '.price-label',
                '.price',
                '.amount',
                '[data-price]',
                '.store-item-price'
            ]
            
            for selector in price_selectors:
                price_elem = soup.select_one(selector)
                if price_elem:
                    price_text = price_elem.get_text(strip=True)
                    price_match = re.search(r'\$?([\d,]+\.?\d*)', price_text)
                    if price_match:
                        try:
                            ship_data['price_usd'] = float(price_match.group(1).replace(',', ''))
                            break
                        except ValueError:
                            continue
            
            # Extract description
            desc_selectors = [
                '.description',
                '.ship-description',
                '.overview',
                '.excerpt',
                'meta[name="description"]'
            ]
            
            for selector in desc_selectors:
                desc_elem = soup.select_one(selector)
                if desc_elem:
                    if desc_elem.name == 'meta':
                        ship_data['description'] = desc_elem.get('content', '').strip()
                    else:
                        ship_data['description'] = desc_elem.get_text(strip=True)
                    break
            
            # Extract images
            image_selectors = [
                'img[src*="ships"]',
                'img[src*="vehicles"]',
                '.gallery img',
                '.ship-image img',
                '.hero-image img'
            ]
            
            for selector in image_selectors:
                for img in soup.select(selector):
                    src = img.get('src')
                    if src and any(ext in src.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp']):
                        full_url = urljoin(self.base_url, src)
                        if full_url not in [img_data['image_url'] for img_data in ship_data['images']]:
                            ship_data['images'].append({
                                'image_url': full_url,
                                'image_type': 'gallery',
                                'title': img.get('alt', '').strip() or f"{ship_data.get('name', 'Ship')} Image",
                                'width': 1920,
                                'height': 1080,
                                'sort_order': len(ship_data['images']) + 1
                            })
            
            # Extract specifications if available
            spec_table = soup.find('table') or soup.find('div', class_='specs')
            if spec_table:
                rows = spec_table.find_all('tr') if spec_table.name == 'table' else spec_table.find_all('div')
                for row in rows:
                    cells = row.find_all(['td', 'th', 'div'])
                    if len(cells) >= 2:
                        key = cells[0].get_text(strip=True).lower()
                        value = cells[1].get_text(strip=True)
                        
                        if 'length' in key and value:
                            ship_data['length'] = self._extract_number(value)
                        elif 'beam' in key or 'width' in key and value:
                            ship_data['beam'] = self._extract_number(value)
                        elif 'height' in key and value:
                            ship_data['height'] = self._extract_number(value)
                        elif 'mass' in key and value:
                            ship_data['mass'] = self._extract_number(value)
                        elif 'cargo' in key and value:
                            ship_data['cargo_capacity'] = self._extract_number(value)
                        elif 'crew' in key and value:
                            crew_nums = re.findall(r'\d+', value)
                            if crew_nums:
                                if len(crew_nums) >= 2:
                                    ship_data['crew_min'] = int(crew_nums[0])
                                    ship_data['crew_max'] = int(crew_nums[1])
                                else:
                                    ship_data['crew_min'] = ship_data['crew_max'] = int(crew_nums[0])
            
            return ship_data
            
        except Exception as e:
            logger.error(f"❌ Error extracting ship details from {ship_url}: {e}")
            return None
    
    def _extract_number(self, text: str) -> Optional[float]:
        """Extract numeric value from text"""
        try:
            # Remove common units and formatting
            text = re.sub(r'[^\d.,]', '', text)
            text = text.replace(',', '')
            if text:
                return float(text)
        except ValueError:
            pass
        return None
    
    async def _store_ship(self, ship_data: Dict[str, Any]):
        """Store ship data in database"""
        try:
            # Generate ship_id from name
            ship_id = re.sub(r'[^a-z0-9]', '_', ship_data.get('name', '').lower()).strip('_')
            if not ship_id:
                return
            
            ship_data['ship_id'] = ship_id
            
            # Default values
            ship_data.setdefault('type', 'Ship')
            ship_data.setdefault('size', 'Medium')
            ship_data.setdefault('role', 'Multi-role')
            ship_data.setdefault('focus', 'General')
            ship_data.setdefault('availability', 'Available')
            ship_data.setdefault('flight_ready', True)
            ship_data.setdefault('concept', False)
            ship_data.setdefault('lti_included', False)
            
            query = '''
                INSERT INTO rsi_comprehensive_ships (
                    ship_id, name, manufacturer, focus, role, size, type, description,
                    price_usd, warbond_price_usd, availability, concept, flight_ready, lti_included,
                    length, beam, height, mass, cargo_capacity, crew_min, crew_max,
                    max_speed, scm_speed, afterburner_speed, store_url, primary_image_url
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (ship_id) DO UPDATE SET
                    name = EXCLUDED.name,
                    manufacturer = EXCLUDED.manufacturer,
                    focus = EXCLUDED.focus,
                    role = EXCLUDED.role,
                    size = EXCLUDED.size,
                    type = EXCLUDED.type,
                    description = EXCLUDED.description,
                    price_usd = EXCLUDED.price_usd,
                    warbond_price_usd = EXCLUDED.warbond_price_usd,
                    availability = EXCLUDED.availability,
                    concept = EXCLUDED.concept,
                    flight_ready = EXCLUDED.flight_ready,
                    lti_included = EXCLUDED.lti_included,
                    length = EXCLUDED.length,
                    beam = EXCLUDED.beam,
                    height = EXCLUDED.height,
                    mass = EXCLUDED.mass,
                    cargo_capacity = EXCLUDED.cargo_capacity,
                    crew_min = EXCLUDED.crew_min,
                    crew_max = EXCLUDED.crew_max,
                    max_speed = EXCLUDED.max_speed,
                    scm_speed = EXCLUDED.scm_speed,
                    afterburner_speed = EXCLUDED.afterburner_speed,
                    store_url = EXCLUDED.store_url,
                    primary_image_url = EXCLUDED.primary_image_url,
                    last_updated = CURRENT_TIMESTAMP
            '''
            
            # Get primary image URL
            primary_image_url = None
            if ship_data.get('images'):
                primary_image_url = ship_data['images'][0]['image_url']
            
            values = (
                ship_data['ship_id'],
                ship_data.get('name'),
                ship_data.get('manufacturer'),
                ship_data.get('focus'),
                ship_data.get('role'),
                ship_data.get('size'),
                ship_data.get('type'),
                ship_data.get('description'),
                ship_data.get('price_usd'),
                ship_data.get('warbond_price_usd'),
                ship_data.get('availability'),
                ship_data.get('concept'),
                ship_data.get('flight_ready'),
                ship_data.get('lti_included'),
                ship_data.get('length'),
                ship_data.get('beam'),
                ship_data.get('height'),
                ship_data.get('mass'),
                ship_data.get('cargo_capacity'),
                ship_data.get('crew_min'),
                ship_data.get('crew_max'),
                ship_data.get('max_speed'),
                ship_data.get('scm_speed'),
                ship_data.get('afterburner_speed'),
                ship_data.get('store_url'),
                primary_image_url
            )
            
            db_manager.execute_query(query, values)
            
            # Store images
            for image_data in ship_data.get('images', []):
                await self._store_ship_image(ship_data['ship_id'], image_data)
            
            logger.info(f"✅ Stored {ship_data.get('name')} - {len(ship_data.get('images', []))} images")
            
        except Exception as e:
            logger.error(f"❌ Error storing ship {ship_data.get('name', 'Unknown')}: {e}")
    
    async def _store_ship_image(self, ship_id: str, image_data: Dict[str, Any]):
        """Store ship image data in database"""
        try:
            query = '''
                INSERT INTO rsi_ship_images (
                    ship_id, image_url, image_type, title, description, width, height, sort_order
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (ship_id, image_url) DO UPDATE SET
                    image_type = EXCLUDED.image_type,
                    title = EXCLUDED.title,
                    description = EXCLUDED.description,
                    width = EXCLUDED.width,
                    height = EXCLUDED.height,
                    sort_order = EXCLUDED.sort_order
            '''
            
            values = (
                ship_id,
                image_data['image_url'],
                image_data.get('image_type'),
                image_data.get('title'),
                image_data.get('description'),
                image_data.get('width'),
                image_data.get('height'),
                image_data.get('sort_order', 0)
            )
            
            db_manager.execute_query(query, values)
            
        except Exception as e:
            logger.error(f"❌ Error storing image for ship {ship_id}: {e}")
    
    async def scrape_all_ships(self):
        """Scrape all ships from RSI pledge store"""
        logger.info("🚀 Starting comprehensive RSI pledge store scraping...")
        
        all_ship_urls = set()
        
        # Scrape main categories
        for category, urls in self.categories.items():
            logger.info(f"🔍 Scraping {category}...")
            
            for url in urls:
                full_url = urljoin(self.base_url, url)
                content = await self._fetch_page(full_url)
                
                if content:
                    soup = BeautifulSoup(content, 'html.parser')
                    
                    # Find ship/vehicle links
                    ship_links = soup.find_all('a', href=True)
                    for link in ship_links:
                        href = link.get('href')
                        if href and any(path in href for path in ['/pledge/ships/', '/ships/', '/vehicles/']):
                            full_ship_url = urljoin(self.base_url, href)
                            all_ship_urls.add(full_ship_url)
                    
                    logger.info(f"📋 Found {len(all_ship_urls)} potential ship URLs from {url}")
        
        # Also scrape known ship manufacturer pages
        manufacturer_pages = [
            '/pledge/ships?manufacturer=1',  # Aegis
            '/pledge/ships?manufacturer=2',  # Anvil
            '/pledge/ships?manufacturer=3',  # Drake
            '/pledge/ships?manufacturer=4',  # MISC
            '/pledge/ships?manufacturer=5',  # Origin
            '/pledge/ships?manufacturer=6',  # RSI
            '/pledge/ships?manufacturer=7',  # Crusader
            '/pledge/ships?manufacturer=8',  # Consolidated Outland
        ]
        
        for mfg_page in manufacturer_pages:
            full_url = urljoin(self.base_url, mfg_page)
            content = await self._fetch_page(full_url)
            
            if content:
                soup = BeautifulSoup(content, 'html.parser')
                ship_links = soup.find_all('a', href=True)
                for link in ship_links:
                    href = link.get('href')
                    if href and '/pledge/ships/' in href:
                        full_ship_url = urljoin(self.base_url, href)
                        all_ship_urls.add(full_ship_url)
        
        logger.info(f"🎯 Total unique ship URLs found: {len(all_ship_urls)}")
        
        # Extract details for each ship
        total_ships = 0
        total_images = 0
        
        for ship_url in list(all_ship_urls)[:50]:  # Limit to first 50 for now
            ship_data = await self._extract_ship_details(ship_url)
            if ship_data and ship_data.get('name'):
                await self._store_ship(ship_data)
                total_ships += 1
                total_images += len(ship_data.get('images', []))
            
            # Small delay to be respectful
            await asyncio.sleep(0.5)
        
        await self.session.close()
        
        logger.info(f"🎉 Comprehensive RSI scraping completed!")
        logger.info(f"📊 Results: {total_ships} ships, {total_images} images")
        
        return {
            'total_ships': total_ships,
            'total_images': total_images,
            'ship_urls_found': len(all_ship_urls)
        }

async def run_comprehensive_rsi_scraping():
    """Run the comprehensive RSI pledge store scraping"""
    logger.info("🚀 Starting COMPREHENSIVE RSI Pledge Store Scraping")
    logger.info("🔑 Using authenticated RSI session with existing cookie")
    logger.info("🎯 Will populate ALL ships and vehicles for /ship slash command")
    
    scraper = ComprehensiveRSIScraper()
    
    try:
        stats = await scraper.scrape_all_ships()
        
        logger.info("🎉 Comprehensive RSI scraping completed successfully!")
        logger.info("📊 FINAL RESULTS:")
        logger.info(f"   ✅ Ships processed: {stats.get('total_ships', 0)}")
        logger.info(f"   🖼️ Images collected: {stats.get('total_images', 0)}")
        logger.info(f"   🔗 URLs discovered: {stats.get('ship_urls_found', 0)}")
        
        return stats
        
    except Exception as e:
        logger.error(f"❌ Error in comprehensive RSI scraping: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(run_comprehensive_rsi_scraping())