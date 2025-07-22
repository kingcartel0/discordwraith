#!/usr/bin/env python3
"""
Star Citizen Tools Wiki Integration
Scrapes authentic images, ship data, and game information from starcitizen.tools
"""

import asyncio
import aiohttp
import logging
import psycopg2
from psycopg2.extras import RealDictCursor
from bs4 import BeautifulSoup
import json
import os
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
import re

logger = logging.getLogger(__name__)

class StarCitizenToolsIntegration:
    """Integration with starcitizen.tools wiki for authentic game data and imagery"""
    
    def __init__(self):
        self.database_url = os.environ.get('DATABASE_URL')
        self.session = None
        self.base_url = "https://starcitizen.tools"
        self.api_url = "https://starcitizen.tools/api.php"
        
        # Cache for frequently accessed data
        self.image_cache = {}
        self.ship_data_cache = {}
        
    async def initialize(self):
        """Initialize the integration system"""
        try:
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=30),
                headers={'User-Agent': 'CARTEL-Bot-SCTools-Integration/1.0'}
            )
            
            await self.create_database_tables()
            logger.info("✅ Star Citizen Tools integration initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize SC Tools integration: {e}")
            return False
    
    async def create_database_tables(self):
        """Create database tables for storing SC Tools data"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Ships table with authentic data from starcitizen.tools
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sc_tools_ships (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(255) UNIQUE NOT NULL,
                    manufacturer VARCHAR(100),
                    role VARCHAR(100),
                    size VARCHAR(50),
                    price_auec BIGINT,
                    price_usd DECIMAL(10,2),
                    image_url TEXT,
                    thumbnail_url TEXT,
                    wiki_url TEXT,
                    specifications JSONB,
                    description TEXT,
                    variants JSONB,
                    last_updated TIMESTAMP DEFAULT NOW()
                )
            """)
            
            # Manufacturers table with authentic logos
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sc_tools_manufacturers (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(100) UNIQUE NOT NULL,
                    code VARCHAR(10),
                    logo_url TEXT,
                    description TEXT,
                    founded VARCHAR(50),
                    headquarters VARCHAR(100),
                    wiki_url TEXT,
                    last_updated TIMESTAMP DEFAULT NOW()
                )
            """)
            
            # Locations table for planets, moons, stations
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sc_tools_locations (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(255) UNIQUE NOT NULL,
                    type VARCHAR(50),
                    system VARCHAR(100),
                    parent_body VARCHAR(255),
                    image_url TEXT,
                    description TEXT,
                    coordinates JSONB,
                    services JSONB,
                    wiki_url TEXT,
                    last_updated TIMESTAMP DEFAULT NOW()
                )
            """)
            
            # Items/Equipment table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sc_tools_items (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(255) UNIQUE NOT NULL,
                    category VARCHAR(100),
                    subcategory VARCHAR(100),
                    manufacturer VARCHAR(100),
                    price_auec BIGINT,
                    image_url TEXT,
                    specifications JSONB,
                    description TEXT,
                    wiki_url TEXT,
                    last_updated TIMESTAMP DEFAULT NOW()
                )
            """)
            
            # Images cache table for quick access
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sc_tools_images (
                    id SERIAL PRIMARY KEY,
                    item_name VARCHAR(255),
                    item_type VARCHAR(50),
                    image_url TEXT,
                    thumbnail_url TEXT,
                    alt_text TEXT,
                    file_size INTEGER,
                    dimensions VARCHAR(20),
                    last_verified TIMESTAMP DEFAULT NOW(),
                    UNIQUE(item_name, item_type)
                )
            """)
            
            conn.commit()
            cur.close()
            conn.close()
            logger.info("📊 SC Tools database tables created successfully")
            
        except Exception as e:
            logger.error(f"Error creating SC Tools database tables: {e}")
    
    async def scrape_ship_data(self, ship_name: str) -> Optional[Dict[str, Any]]:
        """Scrape comprehensive ship data from starcitizen.tools"""
        try:
            # First check cache
            if ship_name in self.ship_data_cache:
                return self.ship_data_cache[ship_name]
            
            # Search for the ship page
            search_url = f"{self.api_url}?action=query&format=json&list=search&srsearch={ship_name}&srlimit=1"
            
            async with self.session.get(search_url) as response:
                if response.status != 200:
                    return None
                
                search_data = await response.json()
                if not search_data.get('query', {}).get('search'):
                    return None
                
                page_title = search_data['query']['search'][0]['title']
                
                # Get page content
                content_url = f"{self.api_url}?action=parse&format=json&page={page_title}&prop=text|images"
                
                async with self.session.get(content_url) as content_response:
                    if content_response.status != 200:
                        return None
                    
                    content_data = await content_response.json()
                    
                    if 'parse' not in content_data:
                        return None
                    
                    html_content = content_data['parse']['text']['*']
                    soup = BeautifulSoup(html_content, 'html.parser')
                    
                    # Extract ship data
                    ship_data = await self.extract_ship_data_from_html(soup, page_title)
                    
                    # Get images
                    images = content_data['parse'].get('images', [])
                    ship_data['images'] = await self.process_ship_images(images, ship_name)
                    
                    # Cache the result
                    self.ship_data_cache[ship_name] = ship_data
                    
                    # Store in database
                    await self.store_ship_data(ship_data)
                    
                    return ship_data
                    
        except Exception as e:
            logger.error(f"Error scraping ship data for {ship_name}: {e}")
            return None
    
    async def extract_ship_data_from_html(self, soup: BeautifulSoup, page_title: str) -> Dict[str, Any]:
        """Extract ship data from HTML content"""
        try:
            ship_data = {
                'name': page_title,
                'wiki_url': f"{self.base_url}/wiki/{page_title.replace(' ', '_')}",
                'specifications': {},
                'description': '',
                'manufacturer': '',
                'role': '',
                'price_auec': 0,
                'price_usd': 0
            }
            
            # Look for infobox data
            infobox = soup.find('table', class_='infobox')
            if infobox:
                rows = infobox.find_all('tr')
                for row in rows:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 2:
                        key = cells[0].get_text(strip=True).lower()
                        value = cells[1].get_text(strip=True)
                        
                        if 'manufacturer' in key:
                            ship_data['manufacturer'] = value
                        elif 'role' in key or 'focus' in key:
                            ship_data['role'] = value
                        elif 'price' in key and 'auec' in key.lower():
                            # Extract numeric value
                            price_match = re.search(r'[\d,]+', value.replace(',', ''))
                            if price_match:
                                ship_data['price_auec'] = int(price_match.group())
                        elif 'price' in key and ('$' in value or 'usd' in key.lower()):
                            price_match = re.search(r'[\d,.]+', value.replace(',', ''))
                            if price_match:
                                ship_data['price_usd'] = float(price_match.group())
                        else:
                            ship_data['specifications'][key] = value
            
            # Get description from first paragraph
            content_div = soup.find('div', class_='mw-parser-output')
            if content_div:
                first_p = content_div.find('p')
                if first_p:
                    ship_data['description'] = first_p.get_text(strip=True)
            
            return ship_data
            
        except Exception as e:
            logger.error(f"Error extracting ship data from HTML: {e}")
            return {}
    
    async def process_ship_images(self, image_list: List[str], ship_name: str) -> List[Dict[str, str]]:
        """Process and get high-quality ship images"""
        try:
            processed_images = []
            
            for image_name in image_list[:5]:  # Limit to first 5 images
                # Get image info
                image_info_url = f"{self.api_url}?action=query&format=json&titles=File:{image_name}&prop=imageinfo&iiprop=url|size"
                
                try:
                    async with self.session.get(image_info_url) as response:
                        if response.status == 200:
                            image_data = await response.json()
                            pages = image_data.get('query', {}).get('pages', {})
                            
                            for page_id, page_data in pages.items():
                                if 'imageinfo' in page_data:
                                    image_info = page_data['imageinfo'][0]
                                    processed_images.append({
                                        'url': image_info.get('url', ''),
                                        'size': f"{image_info.get('width', 0)}x{image_info.get('height', 0)}",
                                        'filename': image_name
                                    })
                                    
                except Exception as img_error:
                    logger.error(f"Error processing image {image_name}: {img_error}")
                    continue
            
            return processed_images
            
        except Exception as e:
            logger.error(f"Error processing ship images: {e}")
            return []
    
    async def store_ship_data(self, ship_data: Dict[str, Any]):
        """Store ship data in database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Store main ship data
            cur.execute("""
                INSERT INTO sc_tools_ships (
                    name, manufacturer, role, price_auec, price_usd,
                    image_url, wiki_url, specifications, description
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (name) DO UPDATE SET
                manufacturer = EXCLUDED.manufacturer,
                role = EXCLUDED.role,
                price_auec = EXCLUDED.price_auec,
                price_usd = EXCLUDED.price_usd,
                image_url = EXCLUDED.image_url,
                specifications = EXCLUDED.specifications,
                description = EXCLUDED.description,
                last_updated = NOW()
            """, (
                ship_data['name'],
                ship_data.get('manufacturer', ''),
                ship_data.get('role', ''),
                ship_data.get('price_auec', 0),
                ship_data.get('price_usd', 0),
                ship_data.get('images', [{}])[0].get('url', '') if ship_data.get('images') else '',
                ship_data.get('wiki_url', ''),
                json.dumps(ship_data.get('specifications', {})),
                ship_data.get('description', '')
            ))
            
            # Store images
            for image in ship_data.get('images', []):
                cur.execute("""
                    INSERT INTO sc_tools_images (
                        item_name, item_type, image_url, dimensions, alt_text
                    ) VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (item_name, item_type) DO UPDATE SET
                    image_url = EXCLUDED.image_url,
                    dimensions = EXCLUDED.dimensions,
                    last_verified = NOW()
                """, (
                    ship_data['name'],
                    'ship',
                    image.get('url', ''),
                    image.get('size', ''),
                    f"{ship_data['name']} - Star Citizen Ship"
                ))
            
            conn.commit()
            cur.close()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error storing ship data: {e}")
    
    async def get_ship_image(self, ship_name: str) -> Optional[str]:
        """Get the best ship image URL from database or scrape if needed"""
        try:
            # First check database
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            cur.execute("""
                SELECT image_url FROM sc_tools_images 
                WHERE item_name ILIKE %s AND item_type = 'ship'
                ORDER BY last_verified DESC LIMIT 1
            """, (f"%{ship_name}%",))
            
            result = cur.fetchone()
            cur.close()
            conn.close()
            
            if result and result['image_url']:
                return result['image_url']
            
            # If not in database, scrape it
            ship_data = await self.scrape_ship_data(ship_name)
            if ship_data and ship_data.get('images'):
                return ship_data['images'][0].get('url')
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting ship image for {ship_name}: {e}")
            return None
    
    async def scrape_manufacturer_data(self) -> List[Dict[str, Any]]:
        """Scrape all manufacturer data and logos"""
        try:
            manufacturers_url = f"{self.base_url}/wiki/Category:Ship_manufacturers"
            
            async with self.session.get(manufacturers_url) as response:
                if response.status != 200:
                    return []
                
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                manufacturers = []
                
                # Find manufacturer links
                category_content = soup.find('div', id='mw-pages')
                if category_content:
                    links = category_content.find_all('a')
                    
                    for link in links:
                        if link.get('title') and 'manufacturer' not in link.get('title', '').lower():
                            continue
                        
                        manufacturer_name = link.get_text(strip=True)
                        manufacturer_url = f"{self.base_url}{link.get('href')}"
                        
                        # Scrape individual manufacturer page
                        manufacturer_data = await self.scrape_individual_manufacturer(manufacturer_name, manufacturer_url)
                        if manufacturer_data:
                            manufacturers.append(manufacturer_data)
                
                return manufacturers
                
        except Exception as e:
            logger.error(f"Error scraping manufacturer data: {e}")
            return []
    
    async def scrape_individual_manufacturer(self, name: str, url: str) -> Optional[Dict[str, Any]]:
        """Scrape individual manufacturer page for logo and details"""
        try:
            async with self.session.get(url) as response:
                if response.status != 200:
                    return None
                
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                manufacturer_data = {
                    'name': name,
                    'wiki_url': url,
                    'logo_url': '',
                    'description': '',
                    'code': ''
                }
                
                # Look for logo in infobox
                infobox = soup.find('table', class_='infobox')
                if infobox:
                    logo_img = infobox.find('img')
                    if logo_img:
                        logo_src = logo_img.get('src')
                        if logo_src:
                            if logo_src.startswith('//'):
                                manufacturer_data['logo_url'] = f"https:{logo_src}"
                            elif logo_src.startswith('/'):
                                manufacturer_data['logo_url'] = f"{self.base_url}{logo_src}"
                            else:
                                manufacturer_data['logo_url'] = logo_src
                
                # Get description
                content_div = soup.find('div', class_='mw-parser-output')
                if content_div:
                    first_p = content_div.find('p')
                    if first_p:
                        manufacturer_data['description'] = first_p.get_text(strip=True)
                
                return manufacturer_data
                
        except Exception as e:
            logger.error(f"Error scraping manufacturer {name}: {e}")
            return None
    
    async def get_authentic_ship_data(self, ship_name: str) -> Optional[Dict[str, Any]]:
        """Get comprehensive authentic ship data including images"""
        try:
            # Check database first
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            cur.execute("""
                SELECT s.*, i.image_url as main_image
                FROM sc_tools_ships s
                LEFT JOIN sc_tools_images i ON s.name = i.item_name AND i.item_type = 'ship'
                WHERE s.name ILIKE %s
                ORDER BY s.last_updated DESC LIMIT 1
            """, (f"%{ship_name}%",))
            
            result = cur.fetchone()
            cur.close()
            conn.close()
            
            if result:
                return dict(result)
            
            # If not in database, scrape it
            return await self.scrape_ship_data(ship_name)
            
        except Exception as e:
            logger.error(f"Error getting authentic ship data for {ship_name}: {e}")
            return None

# Global instance
sc_tools_integration = StarCitizenToolsIntegration()