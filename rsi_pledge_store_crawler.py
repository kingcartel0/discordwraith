#!/usr/bin/env python3
"""
RSI Pledge Store Crawler
Comprehensive crawler for Star Citizen pledge store data including ships, images, and pricing
"""

import aiohttp
import asyncio
import json
import logging
from bs4 import BeautifulSoup
from typing import Dict, List, Optional, Any
import re
from urllib.parse import urljoin, urlparse
import time

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RSIPledgeStoreCrawler:
    """
    Advanced RSI Pledge Store Crawler
    Crawls the official RSI pledge store for ships, images, pricing, and specifications
    """
    
    def __init__(self):
        self.base_url = "https://robertsspaceindustries.com"
        self.pledge_store_url = f"{self.base_url}/en/pledge/ships?sale=true&sortField=name&sortDirection=asc"
        self.pledge_base_url = f"{self.base_url}/en/pledge/ships"
        self.session = None
        
        # Rate limiting
        self.request_delay = 2.0  # 2 seconds between requests to be respectful
        self.last_request_time = 0
        
        # Cache for frequently accessed data
        self.ships_cache = {}
        self.images_cache = {}
        
        logger.info("🚀 RSI Pledge Store Crawler initialized")

    async def _get_session(self):
        """Get or create aiohttp session"""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=30),
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                    'Accept-Language': 'en-US,en;q=0.9',
                    'Accept-Encoding': 'gzip, deflate, br',
                    'Cache-Control': 'no-cache',
                    'Pragma': 'no-cache',
                    'Sec-Fetch-Dest': 'document',
                    'Sec-Fetch-Mode': 'navigate',
                    'Sec-Fetch-Site': 'none',
                    'Upgrade-Insecure-Requests': '1'
                }
            )
        return self.session

    async def _rate_limit(self):
        """Implement rate limiting to be respectful to RSI servers"""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        if time_since_last < self.request_delay:
            await asyncio.sleep(self.request_delay - time_since_last)
        self.last_request_time = time.time()

    async def _fetch_page(self, url: str) -> Optional[str]:
        """Fetch a webpage with error handling and rate limiting"""
        await self._rate_limit()
        
        session = await self._get_session()
        
        try:
            async with session.get(url) as response:
                if response.status == 200:
                    logger.info(f"✅ Successfully fetched: {url}")
                    return await response.text()
                else:
                    logger.warning(f"⚠️ HTTP {response.status} for: {url}")
                    return None
        except Exception as e:
            logger.error(f"❌ Error fetching {url}: {e}")
            return None

    async def get_ship_categories(self) -> List[Dict]:
        """Get all ship categories from the pledge store"""
        categories = []
        
        try:
            html = await self._fetch_page(self.pledge_store_url)
            if not html:
                return categories
            
            soup = BeautifulSoup(html, 'html.parser')
            
            # Look for category links in the pledge store
            category_elements = soup.find_all(['a', 'div'], class_=re.compile(r'category|filter|nav'))
            
            for element in category_elements:
                href = element.get('href', '')
                text = element.get_text(strip=True)
                
                if href and 'ships' in href and text:
                    full_url = urljoin(self.base_url, href)
                    categories.append({
                        'name': text,
                        'url': full_url
                    })
            
            logger.info(f"✅ Found {len(categories)} ship categories")
            
        except Exception as e:
            logger.error(f"❌ Error getting ship categories: {e}")
        
        return categories

    async def crawl_ship_page(self, ship_url: str) -> Optional[Dict]:
        """Crawl individual ship page for detailed information"""
        try:
            html = await self._fetch_page(ship_url)
            if not html:
                return None
            
            soup = BeautifulSoup(html, 'html.parser')
            
            ship_data = {
                'url': ship_url,
                'images': [],
                'specifications': {},
                'pricing': {},
                'description': '',
                'name': '',
                'manufacturer': '',
                'key_points': []
            }
            
            # Extract ship name
            title_element = soup.find('h1') or soup.find('title')
            if title_element:
                ship_data['name'] = title_element.get_text(strip=True)
            
            # Extract description - enhanced for RSI structure
            description_selectors = [
                '.m-shipContentDescription__description',  # Main ship description
                '.m-shipContentDescription__descriptionContainer p',  # Description paragraph
                '.description',
                '.ship-description',
                '.content-description',
                'meta[name="description"]'
            ]
            
            for selector in description_selectors:
                desc_element = soup.select_one(selector)
                if desc_element:
                    if desc_element.name == 'meta':
                        ship_data['description'] = desc_element.get('content', '')
                    else:
                        # Get text and remove "Show less" button text
                        desc_text = desc_element.get_text(strip=True)
                        if 'Show less' in desc_text:
                            desc_text = desc_text.replace('Show less', '').strip()
                        ship_data['description'] = desc_text
                    break
            
            # Extract images - comprehensive image search including swiper slides
            image_selectors = [
                '.swiper-slide img',  # Swiper carousel images
                '.orion-c-slideShow_slide img',  # Slideshow images
                '.a-image__img',  # Image component images
                'img[src*="media"]',
                'img[src*="/i/"]',  # RSI image service paths
                '.gallery img',
                '.hero-image img',
                '.ship-image img',
                '.concept-image img',
                'img[data-src*="media"]',
                'img[class*="ship"]',
                'img[class*="gallery"]',
                'img[loading="lazy"]'  # Lazy loaded images
            ]
            
            found_images = set()
            
            for selector in image_selectors:
                images = soup.select(selector)
                for img in images:
                    src = img.get('src') or img.get('data-src') or img.get('data-original')
                    if src:
                        # Convert relative URLs to absolute
                        if src.startswith('/'):
                            src = urljoin(self.base_url, src)
                        
                        # Enhanced filtering - include resize service URLs
                        if (any(keyword in src.lower() for keyword in ['media', 'ship', 'concept', 'gallery', '/i/', 'pledge', 'resize(']) 
                            and not any(exclude in src.lower() for exclude in ['thumb', 'icon', 'logo', 'favicon'])
                            and any(ext in src.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp'])):
                            if src not in found_images:
                                found_images.add(src)
                                ship_data['images'].append(src)
            
            # Extract specifications - enhanced for RSI structure
            # First try the structured approach for RSI pages
            spec_containers = soup.select('.a-shipContentSpecification')
            for container in spec_containers:
                label_elem = container.select_one('.a-shipContentSpecification__label p')
                value_elem = container.select_one('.a-shipContentSpecification__values p')
                
                if label_elem and value_elem:
                    label = label_elem.get_text(strip=True).lower()
                    value = value_elem.get_text(strip=True)
                    if value and (any(char.isdigit() for char in value) or any(unit in value.lower() for unit in ['m', 'scu', 'kg', 's', 'mph', 'm/s', 'n/a'])):
                        ship_data['specifications'][label] = value
            
            # Fallback to keyword-based search
            spec_elements = soup.find_all(['div', 'span', 'td'], string=re.compile(r'Length|Width|Height|Mass|Crew|Cargo|Speed|Weapons|Missiles|Turrets', re.I))
            
            for element in spec_elements:
                text = element.get_text(strip=True)
                parent = element.parent
                
                if parent:
                    # Try to find the value in sibling or parent elements
                    next_sibling = element.find_next_sibling()
                    if next_sibling:
                        value = next_sibling.get_text(strip=True)
                        if any(char.isdigit() for char in value) or 'n/a' in value.lower():
                            ship_data['specifications'][text.lower()] = value
            
            # Extract pricing - enhanced for RSI structure
            price_selectors = [
                '.m-storeAction__priceNumber',  # Main price container
                '.a-priceUnit__value',  # Price value
                '[data-cy-id="price_unit__value"]',  # Cypress ID selector
                '.price',
                '.cost',
                '[class*="price"]',
                '[data-price]'
            ]
            
            for selector in price_selectors:
                price_elements = soup.select(selector)
                for price_elem in price_elements:
                    price_text = price_elem.get_text(strip=True)
                    price_data = price_elem.get('data-price')
                    
                    # Look for dollar amounts
                    price_match = re.search(r'\$(\d+(?:,\d{3})*(?:\.\d{2})?)', price_text or price_data or '')
                    if price_match:
                        ship_data['pricing']['usd'] = price_match.group(1).replace(',', '')
                        ship_data['pricing']['display'] = price_match.group(0)
                        break
            
            # Extract key points/features
            key_point_containers = soup.select('.m-storeKeyPoint__item')
            for item in key_point_containers:
                point_text = item.select_one('.m-storeKeyPoint__label')
                if point_text:
                    point = point_text.get_text(strip=True)
                    if point and len(point) > 10:  # Filter out very short text
                        ship_data['key_points'].append(point)
            
            # Extract manufacturer
            mfr_selectors = [
                '.manufacturer',
                '[class*="manufacturer"]',
                'meta[property*="manufacturer"]',
                '.m-shipContentInfo__brand'  # RSI brand selector
            ]
            
            for selector in mfr_selectors:
                mfr_element = soup.select_one(selector)
                if mfr_element:
                    if mfr_element.name == 'meta':
                        ship_data['manufacturer'] = mfr_element.get('content', '')
                    else:
                        ship_data['manufacturer'] = mfr_element.get_text(strip=True)
                    break
            
            logger.info(f"✅ Crawled ship data: {ship_data['name']} ({len(ship_data['images'])} images)")
            return ship_data
            
        except Exception as e:
            logger.error(f"❌ Error crawling ship page {ship_url}: {e}")
            return None

    async def crawl_all_ships(self) -> List[Dict]:
        """Crawl all ships from the pledge store"""
        all_ships = []
        
        try:
            # First get the main ships page
            html = await self._fetch_page(self.pledge_store_url)
            if not html:
                return all_ships
            
            soup = BeautifulSoup(html, 'html.parser')
            
            # Find all ship links
            ship_links = set()
            
            # Common selectors for ship links
            link_selectors = [
                'a[href*="/pledge/ships/"]',
                'a[href*="/ships/"]',
                '.ship-link',
                '.pledge-link'
            ]
            
            for selector in link_selectors:
                links = soup.select(selector)
                for link in links:
                    href = link.get('href')
                    if href and '/pledge/ships/' in href:
                        full_url = urljoin(self.base_url, href)
                        ship_links.add(full_url)
            
            logger.info(f"🔍 Found {len(ship_links)} potential ship pages to crawl")
            
            # Crawl each ship page
            for i, ship_url in enumerate(list(ship_links)[:50]):  # Limit to first 50 for initial run
                logger.info(f"🚀 Crawling ship {i+1}/{min(len(ship_links), 50)}: {ship_url}")
                
                ship_data = await self.crawl_ship_page(ship_url)
                if ship_data:
                    all_ships.append(ship_data)
                
                # Add a longer delay between ship pages to be extra respectful
                await asyncio.sleep(3)
            
            logger.info(f"✅ Successfully crawled {len(all_ships)} ships")
            
        except Exception as e:
            logger.error(f"❌ Error crawling all ships: {e}")
        
        return all_ships

    async def search_ship_by_name(self, ship_name: str) -> Optional[Dict]:
        """Search for a specific ship by name"""
        try:
            # Try direct URL construction first
            ship_slug = ship_name.lower().replace(' ', '-').replace("'", "")
            potential_urls = [
                f"{self.base_url}/pledge/ships/{ship_slug}",
                f"{self.base_url}/pledge/ships/{ship_slug}/{ship_slug}",
                f"{self.pledge_store_url}?search={ship_name.replace(' ', '+')}"
            ]
            
            for url in potential_urls:
                ship_data = await self.crawl_ship_page(url)
                if ship_data and ship_data.get('name'):
                    return ship_data
            
            logger.warning(f"⚠️ Could not find ship: {ship_name}")
            return None
            
        except Exception as e:
            logger.error(f"❌ Error searching for ship {ship_name}: {e}")
            return None

    async def close(self):
        """Close the aiohttp session"""
        if self.session and not self.session.closed:
            await self.session.close()

# Test function
async def test_crawler():
    """Test the RSI pledge store crawler"""
    crawler = RSIPledgeStoreCrawler()
    
    try:
        # Test searching for a specific ship
        logger.info("🧪 Testing ship search...")
        ship_data = await crawler.search_ship_by_name("Constellation Andromeda")
        if ship_data:
            logger.info(f"✅ Found ship: {ship_data['name']}")
            logger.info(f"📸 Images found: {len(ship_data['images'])}")
            logger.info(f"💰 Pricing: {ship_data['pricing']}")
        
        # Test getting categories
        logger.info("🧪 Testing category discovery...")
        categories = await crawler.get_ship_categories()
        logger.info(f"✅ Found {len(categories)} categories")
        
    finally:
        await crawler.close()

if __name__ == "__main__":
    asyncio.run(test_crawler())