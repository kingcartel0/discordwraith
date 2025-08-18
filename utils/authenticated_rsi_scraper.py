#!/usr/bin/env python3
"""
Authenticated RSI Pledge Store Scraper
Uses authentication tokens to access the full RSI pledge store
"""

import os
import sys
import asyncio
import aiohttp
import json
import time
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import re
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

class AuthenticatedRSIScraper:
    def __init__(self, auth_token=None):
        self.base_url = "https://robertsspaceindustries.com"
        self.auth_token = auth_token
        self.session_cookies = {}
        
        # All active manufacturer IDs discovered (1-19)
        self.manufacturer_ids = list(range(1, 20))
        
        # Results storage
        self.ship_data = {}
        self.manufacturer_data = {}
        self.discovered_urls = set()
        self.working_urls = []
        
        logger.info(f"🔑 Initialized authenticated scraper with token: {'Yes' if auth_token else 'No'}")
    
    def set_auth_token(self, token: str):
        """Set authentication token"""
        self.auth_token = token
        logger.info("🔑 Authentication token updated")
    
    def parse_auth_token(self, token_string: str) -> dict:
        """Parse authentication token from browser developer tools"""
        cookies = {}
        
        # Handle different token formats
        if 'Cookie:' in token_string:
            # Full cookie header format
            cookie_header = token_string.split('Cookie:')[1].strip()
            cookie_pairs = cookie_header.split(';')
        elif ';' in token_string:
            # Cookie string format
            cookie_pairs = token_string.split(';')
        else:
            # Single cookie format
            cookie_pairs = [token_string]
        
        for pair in cookie_pairs:
            if '=' in pair:
                key, value = pair.strip().split('=', 1)
                cookies[key] = value
        
        logger.info(f"🍪 Parsed {len(cookies)} cookies from token")
        return cookies
    
    async def fetch_with_auth(self, session, url, retries=3, delay=1):
        """Fetch a URL with authentication"""
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Referer': 'https://robertsspaceindustries.com/',
            'Cache-Control': 'no-cache',
            'Pragma': 'no-cache'
        }
        
        # Add authentication headers if token is available
        if self.auth_token:
            if self.auth_token.startswith('Bearer '):
                headers['Authorization'] = self.auth_token
            else:
                # Parse as cookies
                self.session_cookies = self.parse_auth_token(self.auth_token)
        
        for attempt in range(retries):
            try:
                async with session.get(url, headers=headers, cookies=self.session_cookies, timeout=30) as response:
                    if response.status == 200:
                        html = await response.text()
                        logger.info(f"✅ Successfully fetched {url} (authenticated)")
                        return html, response.status
                    elif response.status == 404:
                        logger.warning(f"❌ Not found: {url}")
                        return None, 404
                    elif response.status == 403:
                        logger.warning(f"🔒 Forbidden (auth required): {url}")
                        return None, 403
                    elif response.status == 401:
                        logger.warning(f"🔑 Unauthorized (invalid token): {url}")
                        return None, 401
                    else:
                        logger.warning(f"⚠️ HTTP {response.status} for {url}")
                        return None, response.status
            except Exception as e:
                if attempt < retries - 1:
                    logger.warning(f"⚠️ Attempt {attempt + 1} failed for {url}: {e}")
                    await asyncio.sleep(delay * (2 ** attempt))  # Exponential backoff
                else:
                    logger.error(f"❌ Failed to fetch {url}: {e}")
                    return None, 0
        
        return None, 0
    
    def extract_comprehensive_ship_data(self, html, url):
        """Extract comprehensive ship data from authenticated HTML"""
        soup = BeautifulSoup(html, 'html.parser')
        
        ship_data = {
            "url": url,
            "name": "",
            "manufacturer": "",
            "price": "",
            "price_usd": "",
            "images": [],
            "gallery_images": [],
            "description": "",
            "specifications": {},
            "variant": "",
            "ship_family": "",
            "size": "",
            "role": "",
            "crew": {},
            "dimensions": {},
            "performance": {},
            "store_page_html": html[:1000] + "..." if len(html) > 1000 else html
        }
        
        # Extract ship name from multiple sources
        name_selectors = [
            'h1.title', 'h1', '.ship-title', '.ship-name', 
            '[data-ship-name]', '.pledge-title', 'title'
        ]
        for selector in name_selectors:
            elem = soup.select_one(selector)
            if elem and elem.get_text().strip():
                ship_name = elem.get_text().strip()
                # Clean up common title formats
                ship_name = re.sub(r' - Roberts Space Industries.*', '', ship_name)
                ship_name = re.sub(r'Ships - Roberts Space Industries.*', '', ship_name)
                if len(ship_name) > 5 and 'Roberts Space Industries' not in ship_name:
                    ship_data["name"] = ship_name
                    break
        
        # Extract price information
        price_selectors = [
            '.price-value', '.pledge-price', '.cost', '.amount', 
            '[class*="price"]', '[data-price]', '.currency'
        ]
        for selector in price_selectors:
            price_elem = soup.select_one(selector)
            if price_elem:
                price_text = price_elem.get_text().strip()
                if '$' in price_text or 'USD' in price_text:
                    ship_data["price"] = price_text
                    # Extract numeric value
                    price_match = re.search(r'[\$]?([\d,]+)', price_text)
                    if price_match:
                        ship_data["price_usd"] = price_match.group(1).replace(',', '')
                    break
        
        # Extract description
        desc_selectors = [
            '.ship-description', '.description', '.overview', '.summary',
            '.pledge-description', '[class*="description"]', '.content p'
        ]
        for selector in desc_selectors:
            desc_elem = soup.select_one(selector)
            if desc_elem and len(desc_elem.get_text().strip()) > 50:
                description = desc_elem.get_text().strip()
                # Clean up description
                description = re.sub(r'\s+', ' ', description)
                ship_data["description"] = description[:1000] + ("..." if len(description) > 1000 else "")
                break
        
        # Extract all images with enhanced filtering
        img_tags = soup.find_all('img')
        all_images = []
        gallery_images = []
        
        for img in img_tags:
            src = img.get('src') or img.get('data-src') or img.get('data-lazy-src') or img.get('data-original')
            if src:
                if src.startswith('/'):
                    src = urljoin(self.base_url, src)
                
                # Filter for ship-related images
                ship_image_keywords = [
                    'ship', 'pledge', 'holoview', 'gallery', 'hangar', 
                    'cockpit', 'exterior', 'interior', 'flight'
                ]
                
                if any(keyword in src.lower() for keyword in ship_image_keywords):
                    all_images.append(src)
                    
                    # Identify high-quality gallery images
                    if any(gallery_keyword in src.lower() for gallery_keyword in ['holoview', 'gallery', 'large']):
                        gallery_images.append(src)
        
        # Remove duplicates and sort by quality
        ship_data["images"] = list(dict.fromkeys(all_images))  # Preserves order, removes duplicates
        ship_data["gallery_images"] = list(dict.fromkeys(gallery_images))
        
        # Extract specifications
        spec_containers = soup.find_all(['div', 'section'], class_=re.compile(r'spec|detail|info'))
        for container in spec_containers:
            # Look for specification tables or lists
            spec_rows = container.find_all(['tr', 'li', 'div'])
            for row in spec_rows:
                text = row.get_text().strip()
                if ':' in text:
                    key, value = text.split(':', 1)
                    key = key.strip().lower().replace(' ', '_')
                    value = value.strip()
                    if len(key) > 2 and len(value) > 0:
                        ship_data["specifications"][key] = value
        
        # Extract manufacturer and variant from URL structure
        url_parts = url.split('/')
        if len(url_parts) >= 6:
            manufacturer_ship = url_parts[5]  # e.g., "drake-cutlass"
            variant = url_parts[6] if len(url_parts) > 6 else ""  # e.g., "Cutlass-Black"
            
            if '-' in manufacturer_ship:
                manufacturer, ship_family = manufacturer_ship.split('-', 1)
                ship_data["manufacturer"] = manufacturer.replace('-', ' ').title()
                ship_data["ship_family"] = ship_family.replace('-', ' ').title()
                ship_data["variant"] = variant.replace('-', ' ')
        
        # Additional data extraction
        ship_data["size"] = self.extract_ship_size(soup)
        ship_data["role"] = self.extract_ship_role(soup)
        ship_data["crew"] = self.extract_crew_info(soup)
        ship_data["dimensions"] = self.extract_dimensions(soup)
        
        return ship_data
    
    def extract_ship_size(self, soup):
        """Extract ship size classification"""
        size_keywords = ['small', 'medium', 'large', 'capital', 'fighter', 'corvette', 'frigate']
        text = soup.get_text().lower()
        for size in size_keywords:
            if f'{size} ship' in text or f'{size}-class' in text:
                return size.title()
        return ""
    
    def extract_ship_role(self, soup):
        """Extract ship role/purpose"""
        role_keywords = ['fighter', 'cargo', 'exploration', 'mining', 'transport', 'military', 'civilian']
        text = soup.get_text().lower()
        for role in role_keywords:
            if role in text:
                return role.title()
        return ""
    
    def extract_crew_info(self, soup):
        """Extract crew information"""
        crew_info = {}
        text = soup.get_text()
        
        # Look for crew numbers
        crew_patterns = [
            r'crew[:\s]+(\d+)',
            r'(\d+)\s+crew',
            r'min crew[:\s]+(\d+)',
            r'max crew[:\s]+(\d+)'
        ]
        
        for pattern in crew_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                crew_info['crew'] = match.group(1)
                break
        
        return crew_info
    
    def extract_dimensions(self, soup):
        """Extract ship dimensions"""
        dimensions = {}
        text = soup.get_text()
        
        # Look for dimensions
        dim_patterns = [
            r'length[:\s]+([\d.]+)',
            r'width[:\s]+([\d.]+)',
            r'height[:\s]+([\d.]+)',
            r'beam[:\s]+([\d.]+)'
        ]
        
        for pattern in dim_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                dimension_name = pattern.split('[')[0]
                dimensions[dimension_name] = match.group(1)
        
        return dimensions
    
    async def scrape_with_authentication(self, urls_to_scrape=None):
        """Run authenticated scraping of RSI pledge store"""
        if not self.auth_token:
            logger.error("❌ No authentication token provided")
            return {}
        
        logger.info("🚀 Starting authenticated RSI pledge store scrape...")
        start_time = time.time()
        
        # Use provided URLs or default known ship URLs
        if not urls_to_scrape:
            urls_to_scrape = [
                "https://robertsspaceindustries.com/en/pledge/ships/drake-cutlass/Cutlass-Black",
                "https://robertsspaceindustries.com/en/pledge/ships/aegis-avenger/Avenger-Titan",
                "https://robertsspaceindustries.com/en/pledge/ships/misc-prospector/Prospector",
                "https://robertsspaceindustries.com/en/pledge/ships/origin-300i/300i",
                "https://robertsspaceindustries.com/en/pledge/ships/rsi-aurora/Aurora-MR"
            ]
        
        logger.info(f"📊 Scraping {len(urls_to_scrape)} ship URLs with authentication...")
        
        async with aiohttp.ClientSession() as session:
            successful_ships = 0
            
            # Process ships in smaller batches for authenticated requests
            batch_size = 5
            
            for i in range(0, len(urls_to_scrape), batch_size):
                batch = urls_to_scrape[i:i+batch_size]
                logger.info(f"🔄 Processing authenticated batch {i//batch_size + 1} ({len(batch)} ships)...")
                
                tasks = []
                for url in batch:
                    task = self.scrape_authenticated_ship(session, url)
                    tasks.append(task)
                
                # Process batch
                batch_results = await asyncio.gather(*tasks, return_exceptions=True)
                
                for result in batch_results:
                    if isinstance(result, dict) and result.get("name") and len(result["name"]) > 5:
                        successful_ships += 1
                        ship_key = f"{result.get('manufacturer', 'Unknown')}-{result.get('variant', 'Unknown')}"
                        self.ship_data[ship_key] = result
                        logger.info(f"✅ {result['name']} - {result.get('price', 'No price')} - {len(result.get('images', []))} images")
                
                # Rate limiting for authenticated requests
                if i + batch_size < len(urls_to_scrape):
                    logger.info(f"⏳ Waiting 3 seconds before next authenticated batch...")
                    await asyncio.sleep(3)
        
        duration = time.time() - start_time
        logger.info(f"🎯 Authenticated scrape complete!")
        logger.info(f"⏱️ Duration: {duration:.1f} seconds")
        logger.info(f"📊 Results: {successful_ships} ships successfully scraped")
        
        # Save results
        await self.save_authenticated_results()
        
        return self.ship_data
    
    async def scrape_authenticated_ship(self, session, url):
        """Scrape a single ship page with authentication"""
        html, status = await self.fetch_with_auth(session, url)
        
        if html and status == 200:
            ship_data = self.extract_comprehensive_ship_data(html, url)
            if ship_data["name"] and len(ship_data["name"]) > 5:
                return ship_data
            else:
                logger.warning(f"⚠️ Insufficient data extracted from {url}")
                return None
        elif status == 401 or status == 403:
            logger.error(f"🔑 Authentication failed for {url} - check your token")
            return None
        elif status == 404:
            logger.warning(f"❌ Ship not found: {url}")
            return None
        else:
            logger.error(f"❌ Failed to fetch {url}: HTTP {status}")
            return None
    
    async def save_authenticated_results(self):
        """Save authenticated scraping results"""
        logger.info("💾 Saving authenticated scraping results...")
        
        # Save comprehensive ship database
        authenticated_db = {
            "ships": self.ship_data,
            "scrape_timestamp": int(time.time()),
            "total_ships": len(self.ship_data),
            "authentication_used": bool(self.auth_token),
            "scrape_type": "authenticated"
        }
        
        with open('authenticated_rsi_database.json', 'w') as f:
            json.dump(authenticated_db, f, indent=2)
        
        # Save working URLs for integration
        working_urls = [ship_data["url"] for ship_data in self.ship_data.values()]
        
        with open('authenticated_ship_urls.txt', 'w') as f:
            for url in sorted(working_urls):
                f.write(url + '\n')
        
        logger.info(f"✅ Saved {len(self.ship_data)} ships to authenticated_rsi_database.json")
        logger.info(f"✅ Saved {len(working_urls)} working URLs to authenticated_ship_urls.txt")

async def main():
    """Main function for testing authenticated scraper"""
    print("🔑 RSI Authenticated Scraper")
    print("Please provide your authentication token from browser developer tools")
    print("(Copy the entire Cookie header or individual session cookies)")
    
    auth_token = input("Enter authentication token: ").strip()
    
    if not auth_token:
        print("❌ No authentication token provided")
        return
    
    scraper = AuthenticatedRSIScraper(auth_token)
    
    # Test with a few known URLs
    test_urls = [
        "https://robertsspaceindustries.com/en/pledge/ships/drake-cutlass/Cutlass-Black",
        "https://robertsspaceindustries.com/en/pledge/ships/aegis-avenger/Avenger-Titan",
        "https://robertsspaceindustries.com/en/pledge/ships/misc-prospector/Prospector"
    ]
    
    results = await scraper.scrape_with_authentication(test_urls)
    
    print(f"\n🎯 Scraping complete! Found {len(results)} ships")
    for ship_key, ship_data in results.items():
        print(f"• {ship_data['name']} - {len(ship_data.get('images', []))} images")

if __name__ == "__main__":
    asyncio.run(main())