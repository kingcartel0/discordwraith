#!/usr/bin/env python3
"""
Comprehensive RSI Pledge Store Scraper
Scrapes ALL ships, vehicles, manufacturer data, and images from the official RSI pledge store
Saves everything to PostgreSQL database with proper relationships
"""

import asyncio
import aiohttp
import asyncpg
import json
import re
import os
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class RSIComprehensiveScraper:
    def __init__(self):
        self.session = None
        self.db_pool = None
        self.base_url = "https://robertsspaceindustries.com"
        self.pledge_ships_url = f"{self.base_url}/pledge/ships"
        
        # Headers to mimic real browser
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'max-age=0'
        }

    async def __aenter__(self):
        """Async context manager entry"""
        # Create HTTP session
        timeout = aiohttp.ClientTimeout(total=30, connect=10)
        self.session = aiohttp.ClientSession(
            timeout=timeout,
            headers=self.headers,
            connector=aiohttp.TCPConnector(limit=10, limit_per_host=5)
        )
        
        # Create database connection pool
        database_url = os.getenv('DATABASE_URL')
        if not database_url:
            raise ValueError("DATABASE_URL environment variable not set")
        
        self.db_pool = await asyncpg.create_pool(database_url, min_size=2, max_size=10)
        
        logger.info("🚀 RSI Comprehensive Scraper initialized")
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
        if self.db_pool:
            await self.db_pool.close()
        logger.info("🛑 RSI Comprehensive Scraper closed")

    async def fetch_page(self, url: str, retries: int = 3) -> Optional[str]:
        """Fetch a page with retries and error handling"""
        for attempt in range(retries):
            try:
                async with self.session.get(url) as response:
                    if response.status == 200:
                        content = await response.text()
                        logger.debug(f"✅ Fetched: {url}")
                        return content
                    elif response.status == 429:
                        # Rate limited, wait and retry
                        wait_time = 2 ** attempt
                        logger.warning(f"⚠️ Rate limited, waiting {wait_time}s before retry")
                        await asyncio.sleep(wait_time)
                    else:
                        logger.warning(f"⚠️ HTTP {response.status} for {url}")
                        
            except Exception as e:
                logger.error(f"❌ Error fetching {url}: {e}")
                if attempt < retries - 1:
                    await asyncio.sleep(1)
        
        return None

    async def get_all_ship_urls(self) -> List[Dict]:
        """Get all ship URLs from the pledge store"""
        logger.info("🔍 Discovering all ship URLs from pledge store...")
        
        ship_urls = []
        
        # Try the main pledge page first
        content = await self.fetch_page(self.pledge_ships_url)
        if content:
            soup = BeautifulSoup(content, 'html.parser')
            
            # Look for different possible ship link patterns
            ship_link_patterns = [
                r'/pledge/ships/[^/]+/[^/]+',
                r'/pledge/Standalone-Ship/[^/]+',
                r'/pledge/Game-Packages/[^/]+',
                r'/pledge/Combos/[^/]+',
                r'/pledge/[^/]+/[^/]+'
            ]
            
            for pattern in ship_link_patterns:
                links = soup.find_all('a', href=re.compile(pattern))
                logger.info(f"Found {len(links)} links matching pattern {pattern}")
                
                for link in links:
                    href = link.get('href')
                    if href and 'ships' in href.lower():
                        full_url = urljoin(self.base_url, href)
                        
                        # Extract ship info from link
                        ship_info = {
                            'url': full_url,
                            'name': link.get_text(strip=True) or 'Unknown',
                            'manufacturer': self.extract_manufacturer_from_url(href)
                        }
                        
                        # Avoid duplicates
                        if not any(s['url'] == full_url for s in ship_urls):
                            ship_urls.append(ship_info)
        
        # If no ships found, try direct manufacturer approach
        if not ship_urls:
            logger.info("🔍 No ships found on main page, trying manufacturer-specific approach...")
            
            # Known ship URLs to get us started
            known_ships = [
                "https://robertsspaceindustries.com/pledge/ships/aegis-avenger/Avenger-Titan",
                "https://robertsspaceindustries.com/pledge/ships/anvil-hornet/F7C-Hornet",
                "https://robertsspaceindustries.com/pledge/ships/origin-300/300i",
                "https://robertsspaceindustries.com/pledge/ships/rsi-aurora/Aurora-MR",
                "https://robertsspaceindustries.com/pledge/ships/misc-freelancer/Freelancer",
                "https://robertsspaceindustries.com/pledge/ships/consolidated-outland-mustang/Mustang-Alpha",
                "https://robertsspaceindustries.com/pledge/ships/drake-cutlass/Cutlass-Black",
                "https://robertsspaceindustries.com/pledge/ships/crusader-mercury-star-runner/Mercury-Star-Runner",
                "https://robertsspaceindustries.com/pledge/ships/argo-mpuv/MPUV-Cargo",
                "https://robertsspaceindustries.com/pledge/ships/argo-mole/Argo-MOLE",
                "https://robertsspaceindustries.com/pledge/ships/argo-raft/ARGO-RAFT",
                "https://robertsspaceindustries.com/pledge/ships/tumbril-cyclone/Cyclone",
                "https://robertsspaceindustries.com/pledge/ships/greycat-ptv/PTV",
                "https://robertsspaceindustries.com/pledge/ships/mirai-fury/Fury"
            ]
            
            for ship_url in known_ships:
                # Test if the ship page exists
                test_content = await self.fetch_page(ship_url)
                if test_content:
                    ship_info = {
                        'url': ship_url,
                        'name': ship_url.split('/')[-1].replace('-', ' '),
                        'manufacturer': self.extract_manufacturer_from_url(ship_url)
                    }
                    ship_urls.append(ship_info)
                    
                    # Try to find related ships on the same page
                    soup = BeautifulSoup(test_content, 'html.parser')
                    related_links = soup.find_all('a', href=re.compile(r'/pledge/ships/[^/]+/[^/]+'))
                    
                    for link in related_links:
                        href = link.get('href')
                        if href:
                            full_url = urljoin(self.base_url, href)
                            related_info = {
                                'url': full_url,
                                'name': link.get_text(strip=True) or href.split('/')[-1].replace('-', ' '),
                                'manufacturer': self.extract_manufacturer_from_url(href)
                            }
                            
                            if not any(s['url'] == full_url for s in ship_urls):
                                ship_urls.append(related_info)
        
        logger.info(f"🛸 Found {len(ship_urls)} unique ships/vehicles to scrape")
        return ship_urls

    def extract_manufacturer_from_url(self, url: str) -> str:
        """Extract manufacturer code from URL"""
        # URL pattern: /pledge/ships/manufacturer-name/ship-name
        parts = url.split('/')
        if len(parts) >= 4 and parts[2] in ['ships', 'ground-vehicles']:
            manufacturer_part = parts[3]
            
            # Map manufacturer names to codes
            manufacturer_mapping = {
                'aegis': 'AEGS',
                'anvil': 'ANVL', 
                'argo': 'ARGO',
                'banu': 'BANU',
                'consolidated-outland': 'CNOU',
                'crusader': 'CRSD',
                'drake': 'DRAK',
                'esperia': 'ESPR',
                'misc': 'MISC',
                'origin': 'ORIG',
                'rsi': 'RSI',
                'vanduul': 'VNDL',
                'aopoa': 'XNAA',
                'tumbril': 'TMBL',
                'greycat': 'GRIN',
                'mirai': 'MRAI'
            }
            
            for name, code in manufacturer_mapping.items():
                if name in manufacturer_part.lower():
                    return code
        
        return 'UNKN'

    async def scrape_ship_details(self, ship_url: str) -> Optional[Dict]:
        """Scrape comprehensive details from a ship's pledge page"""
        logger.info(f"🛸 Scraping ship details: {ship_url}")
        
        content = await self.fetch_page(ship_url)
        if not content:
            return None
            
        soup = BeautifulSoup(content, 'html.parser')
        
        ship_data = {
            'url': ship_url,
            'images': [],
            'specifications': {},
            'price': None,
            'concept': False,
            'name': '',
            'description': '',
            'manufacturer': ''
        }
        
        # Extract ship name
        title_element = soup.find('h1') or soup.find('title')
        if title_element:
            ship_data['name'] = title_element.get_text(strip=True)
        
        # Extract manufacturer from URL
        ship_data['manufacturer'] = self.extract_manufacturer_from_url(ship_url)
        
        # Extract price
        price_elements = soup.find_all(class_=re.compile(r'price|cost|pledge'))
        for price_elem in price_elements:
            price_text = price_elem.get_text(strip=True)
            price_match = re.search(r'\$[\d,]+', price_text)
            if price_match:
                price_str = price_match.group().replace('$', '').replace(',', '')
                try:
                    ship_data['price'] = float(price_str)
                    break
                except ValueError:
                    continue
        
        # Check if concept ship
        concept_indicators = ['concept', 'in development', 'coming soon', 'not flight ready']
        page_text = soup.get_text().lower()
        ship_data['concept'] = any(indicator in page_text for indicator in concept_indicators)
        
        # Extract description
        description_selectors = [
            '.ship-description',
            '.pledge-description',
            '.content-description',
            'meta[name="description"]',
            'p'
        ]
        
        for selector in description_selectors:
            if selector.startswith('meta'):
                desc_elem = soup.find('meta', attrs={'name': 'description'})
                if desc_elem:
                    ship_data['description'] = desc_elem.get('content', '')
                    break
            else:
                desc_elem = soup.select_one(selector)
                if desc_elem:
                    ship_data['description'] = desc_elem.get_text(strip=True)
                    if len(ship_data['description']) > 50:  # Prefer longer descriptions
                        break
        
        # Extract ALL images from swiper slides and other sources
        image_selectors = [
            'img[src*="swiper"]',
            '.swiper-slide img',
            '.ship-gallery img',
            '.pledge-gallery img',
            '.ship-image img',
            'img[src*="ship"]',
            'img[src*="vehicle"]',
            'img[src*="concept"]',
            'img[data-src]',  # Lazy loaded images
        ]
        
        found_images = set()
        
        for selector in image_selectors:
            images = soup.select(selector)
            for img in images:
                # Get image URL from src or data-src
                img_url = img.get('src') or img.get('data-src')
                if img_url:
                    # Make absolute URL
                    if img_url.startswith('//'):
                        img_url = 'https:' + img_url
                    elif img_url.startswith('/'):
                        img_url = urljoin(self.base_url, img_url)
                    
                    # Filter out small/icon images
                    if ('thumb' not in img_url.lower() and 
                        'icon' not in img_url.lower() and
                        'logo' not in img_url.lower() and
                        any(ext in img_url.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp'])):
                        found_images.add(img_url)
        
        ship_data['images'] = list(found_images)
        
        # Extract specifications from tables/lists
        spec_tables = soup.find_all(['table', 'dl', 'div'], class_=re.compile(r'spec|detail|info'))
        
        for table in spec_tables:
            if table.name == 'table':
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 2:
                        key = cells[0].get_text(strip=True)
                        value = cells[1].get_text(strip=True)
                        if key and value:
                            ship_data['specifications'][key] = value
            
            elif table.name == 'dl':
                terms = table.find_all('dt')
                definitions = table.find_all('dd')
                for term, definition in zip(terms, definitions):
                    key = term.get_text(strip=True)
                    value = definition.get_text(strip=True)
                    if key and value:
                        ship_data['specifications'][key] = value
        
        # Look for common specifications in text
        spec_patterns = {
            'Length': r'length[:\s]*(\d+(?:\.\d+)?)\s*m',
            'Beam': r'beam[:\s]*(\d+(?:\.\d+)?)\s*m',
            'Height': r'height[:\s]*(\d+(?:\.\d+)?)\s*m',
            'Crew': r'crew[:\s]*(\d+)',
            'Cargo': r'cargo[:\s]*(\d+)\s*scu',
            'Mass': r'mass[:\s]*(\d+(?:,\d+)?)\s*kg'
        }
        
        for spec_name, pattern in spec_patterns.items():
            if spec_name not in ship_data['specifications']:
                match = re.search(pattern, page_text, re.IGNORECASE)
                if match:
                    ship_data['specifications'][spec_name] = match.group(1)
        
        logger.info(f"✅ Scraped {ship_data['name']}: {len(ship_data['images'])} images, {len(ship_data['specifications'])} specs")
        return ship_data

    async def save_manufacturer(self, code: str, name: str, logo_url: str = None) -> None:
        """Save or update manufacturer in database"""
        async with self.db_pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO manufacturers (code, name, logo_url, updated_at)
                VALUES ($1, $2, $3, CURRENT_TIMESTAMP)
                ON CONFLICT (code) DO UPDATE SET
                    name = EXCLUDED.name,
                    logo_url = EXCLUDED.logo_url,
                    updated_at = CURRENT_TIMESTAMP
            """, code, name, logo_url)

    async def save_ship(self, ship_data: Dict) -> int:
        """Save ship to database and return ship ID"""
        async with self.db_pool.acquire() as conn:
            # Extract numeric values from specifications
            specs = ship_data.get('specifications', {})
            
            def extract_numeric(value: str) -> Optional[float]:
                if not value:
                    return None
                # Remove commas and extract first number
                clean_value = re.sub(r'[^\d.]', '', str(value))
                try:
                    return float(clean_value) if clean_value else None
                except ValueError:
                    return None
            
            length = extract_numeric(specs.get('Length'))
            beam = extract_numeric(specs.get('Beam'))
            height = extract_numeric(specs.get('Height'))
            crew = extract_numeric(specs.get('Crew'))
            cargo = extract_numeric(specs.get('Cargo'))
            
            # Insert or update ship
            ship_id = await conn.fetchval("""
                INSERT INTO ships (
                    name, manufacturer_code, ship_type, size, price, concept,
                    length, beam, height, crew, cargo_capacity, description,
                    pledge_url, updated_at
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, CURRENT_TIMESTAMP)
                ON CONFLICT (name, manufacturer_code) DO UPDATE SET
                    ship_type = EXCLUDED.ship_type,
                    size = EXCLUDED.size,
                    price = EXCLUDED.price,
                    concept = EXCLUDED.concept,
                    length = EXCLUDED.length,
                    beam = EXCLUDED.beam,
                    height = EXCLUDED.height,
                    crew = EXCLUDED.crew,
                    cargo_capacity = EXCLUDED.cargo_capacity,
                    description = EXCLUDED.description,
                    pledge_url = EXCLUDED.pledge_url,
                    updated_at = CURRENT_TIMESTAMP
                RETURNING id
            """, 
                ship_data.get('name', 'Unknown'),
                ship_data.get('manufacturer', 'UNKN'),
                specs.get('Type', specs.get('Role', 'Unknown')),
                specs.get('Size', 'Unknown'),
                ship_data.get('price'),
                ship_data.get('concept', False),
                length, beam, height, crew, cargo,
                ship_data.get('description', ''),
                ship_data.get('url')
            )
            
            if not ship_id:
                # Get existing ship ID
                ship_id = await conn.fetchval(
                    "SELECT id FROM ships WHERE name = $1 AND manufacturer_code = $2",
                    ship_data.get('name'), ship_data.get('manufacturer')
                )
            
            return ship_id

    async def save_ship_images(self, ship_id: int, images: List[str]) -> None:
        """Save ship images to database"""
        async with self.db_pool.acquire() as conn:
            # Clear existing images
            await conn.execute("DELETE FROM ship_images WHERE ship_id = $1", ship_id)
            
            # Insert new images
            for i, image_url in enumerate(images):
                await conn.execute("""
                    INSERT INTO ship_images (ship_id, image_url, order_index)
                    VALUES ($1, $2, $3)
                """, ship_id, image_url, i)

    async def save_ship_specifications(self, ship_id: int, specifications: Dict) -> None:
        """Save detailed specifications to database"""
        async with self.db_pool.acquire() as conn:
            # Clear existing specifications
            await conn.execute("DELETE FROM ship_specifications WHERE ship_id = $1", ship_id)
            
            # Insert new specifications
            for spec_name, spec_value in specifications.items():
                if spec_value:  # Only save non-empty values
                    await conn.execute("""
                        INSERT INTO ship_specifications (ship_id, spec_name, spec_value)
                        VALUES ($1, $2, $3)
                    """, ship_id, spec_name, str(spec_value))

    async def scrape_all_ships(self) -> None:
        """Main scraping function - scrape everything"""
        logger.info("🚀 Starting comprehensive RSI pledge store scraping...")
        
        # Step 1: Get all ship URLs
        ship_urls = await self.get_all_ship_urls()
        
        if not ship_urls:
            logger.error("❌ No ships found to scrape!")
            return
        
        # Step 2: Scrape each ship in parallel (with rate limiting)
        semaphore = asyncio.Semaphore(5)  # Limit concurrent requests
        
        async def scrape_single_ship(ship_info: Dict) -> None:
            async with semaphore:
                try:
                    ship_data = await self.scrape_ship_details(ship_info['url'])
                    if ship_data:
                        # Save to database
                        ship_id = await self.save_ship(ship_data)
                        if ship_id:
                            await self.save_ship_images(ship_id, ship_data['images'])
                            await self.save_ship_specifications(ship_id, ship_data['specifications'])
                            logger.info(f"✅ Saved {ship_data['name']} to database")
                        
                        # Small delay to be respectful
                        await asyncio.sleep(0.5)
                        
                except Exception as e:
                    logger.error(f"❌ Error scraping {ship_info['url']}: {e}")
        
        # Execute scraping tasks
        tasks = [scrape_single_ship(ship_info) for ship_info in ship_urls]
        await asyncio.gather(*tasks, return_exceptions=True)
        
        logger.info("🎉 Comprehensive RSI scraping completed!")

async def main():
    """Main function to run the scraper"""
    async with RSIComprehensiveScraper() as scraper:
        await scraper.scrape_all_ships()

if __name__ == "__main__":
    asyncio.run(main())