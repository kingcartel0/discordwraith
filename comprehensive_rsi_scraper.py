#!/usr/bin/env python3
"""
Comprehensive RSI Scraper - Get ALL 254+ Ships and 45+ Vehicles
Direct scraping using authenticated RSI session to get complete database
"""

import asyncio
import aiohttp
import json
import os
import sys
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import re
from dotenv import load_dotenv

# Add current directory to path to import our modules
sys.path.append('.')
from utils.database_connection import db_manager

load_dotenv()

class ComprehensiveRSIScraper:
    def __init__(self):
        self.base_url = "https://robertsspaceindustries.com"
        self.auth_token = os.getenv('RSI_AUTH_TOKEN')
        self.session = None
        self.ships_found = {}
        self.vehicles_found = {}
        
    async def get_authenticated_session(self):
        """Get authenticated aiohttp session"""
        if not self.session:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'none',
                'Cache-Control': 'max-age=0'
            }
            
            if self.auth_token:
                headers['Cookie'] = f'Rsi-Token={self.auth_token}'
                print(f"🔑 Using RSI authentication token")
            
            timeout = aiohttp.ClientTimeout(total=60)
            self.session = aiohttp.ClientSession(headers=headers, timeout=timeout)
        
        return self.session
    
    async def scrape_comprehensive_pledge_store(self):
        """Scrape all possible RSI pledge store endpoints"""
        session = await self.get_authenticated_session()
        
        print("🚀 Starting comprehensive RSI pledge store scraping...")
        print("🎯 Target: 254+ ships and 45+ vehicles (299+ total)")
        
        # Comprehensive list of RSI store endpoints to scrape
        endpoints = [
            # Main pledge pages
            "/pledge/ships",
            "/pledge",
            "/store/pledge",
            "/store/pledge/browse/game-packages",
            "/store/pledge/browse/extras/standalone-ships",
            "/store/pledge/browse/extras/ship-upgrades",
            "/store/pledge/browse/extras/add-ons",
            "/store/pledge/browse/extras/gear",
            "/store/pledge/browse/extras/packs",
            
            # Try API endpoints (might be JSON)
            "/api/store/getBaseGamePKGs",
            "/api/store/getShipPKGs",
            "/api/store/getAddOns",
            "/api/store/getUpgrades",
            "/api/store/getUECPKGs",
            
            # Manufacturer pages
            "/pledge/ships/manufacturer/aegis",
            "/pledge/ships/manufacturer/anvil", 
            "/pledge/ships/manufacturer/argo",
            "/pledge/ships/manufacturer/banu",
            "/pledge/ships/manufacturer/consolidated-outland",
            "/pledge/ships/manufacturer/crusader",
            "/pledge/ships/manufacturer/drake",
            "/pledge/ships/manufacturer/esperia",
            "/pledge/ships/manufacturer/gatac-manufacture",
            "/pledge/ships/manufacturer/misc",
            "/pledge/ships/manufacturer/origin",
            "/pledge/ships/manufacturer/roberts-space-industries",
            "/pledge/ships/manufacturer/vanduul",
            "/pledge/ships/manufacturer/xi-an",
            
            # Vehicle-specific endpoints
            "/pledge/vehicles",
            "/store/pledge/browse/extras/ground-vehicles",
            "/store/pledge/browse/extras/vehicles",
        ]
        
        all_items = {}
        
        for endpoint in endpoints:
            url = f"{self.base_url}{endpoint}"
            print(f"\n🔍 Scraping: {endpoint}")
            
            try:
                items = await self.scrape_endpoint(url)
                for item_id, item_data in items.items():
                    if item_id not in all_items:
                        all_items[item_id] = item_data
                        print(f"  ✅ Found: {item_data.get('name', 'Unknown')}")
                    
                print(f"  📊 Endpoint total: {len(items)} items")
                
                # Rate limiting
                await asyncio.sleep(1)
                
            except Exception as e:
                print(f"  ❌ Error: {e}")
                continue
        
        print(f"\n📊 SCRAPING COMPLETE:")
        print(f"Total unique items found: {len(all_items)}")
        
        # Categorize items
        ships = {k: v for k, v in all_items.items() if self.is_ship(v)}
        vehicles = {k: v for k, v in all_items.items() if self.is_vehicle(v)}
        other = {k: v for k, v in all_items.items() if not self.is_ship(v) and not self.is_vehicle(v)}
        
        print(f"Ships found: {len(ships)}")
        print(f"Vehicles found: {len(vehicles)}")  
        print(f"Other items: {len(other)}")
        
        # Save to database
        saved_ships = await self.save_items_to_database(ships, 'ship')
        saved_vehicles = await self.save_items_to_database(vehicles, 'vehicle')
        
        print(f"\n✅ DATABASE RESULTS:")
        print(f"Ships saved: {saved_ships}")
        print(f"Vehicles saved: {saved_vehicles}")
        print(f"Total saved: {saved_ships + saved_vehicles}")
        
        return all_items
    
    async def scrape_endpoint(self, url):
        """Scrape a specific endpoint for items"""
        session = await self.get_authenticated_session()
        items = {}
        
        try:
            async with session.get(url) as response:
                if response.status != 200:
                    return items
                
                content_type = response.headers.get('content-type', '')
                
                if 'application/json' in content_type:
                    # Handle JSON API responses
                    data = await response.json()
                    items = self.parse_json_items(data)
                else:
                    # Handle HTML responses
                    html = await response.text()
                    items = self.parse_html_items(html, url)
                
        except Exception as e:
            print(f"Error scraping {url}: {e}")
        
        return items
    
    def parse_json_items(self, data):
        """Parse items from JSON API response"""
        items = {}
        
        if isinstance(data, dict):
            if 'data' in data:
                data = data['data']
            
            # Handle different JSON structures
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict) and 'id' in item:
                        item_id = str(item['id'])
                        items[item_id] = {
                            'id': item_id,
                            'name': item.get('name', item.get('title', 'Unknown')),
                            'price': item.get('price', item.get('amount', 0)),
                            'type': item.get('type', 'unknown'),
                            'manufacturer': item.get('manufacturer', 'Unknown'),
                            'description': item.get('description', ''),
                            'image_url': item.get('media', {}).get('thumbnail') if isinstance(item.get('media'), dict) else None,
                            'source_url': item.get('url', ''),
                            'raw_data': item
                        }
        
        return items
    
    def parse_html_items(self, html, base_url):
        """Parse items from HTML page"""
        items = {}
        soup = BeautifulSoup(html, 'html.parser')
        
        # Multiple selectors to find items
        item_selectors = [
            '.pledge-item',
            '.ship-item', 
            '.vehicle-item',
            '.product-item',
            '.store-item',
            '.item-card',
            '.pledge-card',
            '.product-card',
            '[data-pledge-id]',
            '[data-product-id]',
            '[data-item-id]'
        ]
        
        for selector in item_selectors:
            elements = soup.select(selector)
            if elements:
                print(f"    Found {len(elements)} items with selector: {selector}")
                
                for element in elements:
                    item_data = self.extract_item_from_element(element, base_url)
                    if item_data and item_data['id']:
                        items[item_data['id']] = item_data
                
                if items:
                    break  # Use first selector that finds items
        
        # If no items found with selectors, look for links
        if not items:
            links = soup.find_all('a', href=True)
            pledge_links = [link for link in links if '/pledge/' in link.get('href', '')]
            
            if pledge_links:
                print(f"    Found {len(pledge_links)} pledge links to explore")
                # Extract basic info from links
                for i, link in enumerate(pledge_links[:20]):  # Limit to prevent overwhelming
                    href = link.get('href', '')
                    text = link.get_text(strip=True)
                    if text and len(text) > 3:
                        item_id = f"link_{i}_{hash(href) % 10000}"
                        items[item_id] = {
                            'id': item_id,
                            'name': text,
                            'source_url': urljoin(base_url, href),
                            'type': 'unknown',
                            'raw_data': {'href': href, 'text': text}
                        }
        
        return items
    
    def extract_item_from_element(self, element, base_url):
        """Extract item data from HTML element"""
        # Get item ID
        item_id = (element.get('data-pledge-id') or 
                  element.get('data-product-id') or 
                  element.get('data-item-id') or 
                  element.get('id'))
        
        if not item_id:
            # Generate ID from text content
            text = element.get_text(strip=True)
            if text:
                item_id = f"extracted_{hash(text) % 100000}"
        
        # Get name
        name_elem = (element.select_one('.name, .title, .pledge-title, .item-title, h1, h2, h3, h4') or
                    element.select_one('a'))
        name = name_elem.get_text(strip=True) if name_elem else 'Unknown'
        
        # Get price
        price_elem = element.select_one('.price, .amount, .cost')
        price_text = price_elem.get_text(strip=True) if price_elem else '0'
        price = self.extract_price(price_text)
        
        # Get image
        img_elem = element.select_one('img')
        image_url = img_elem.get('src') if img_elem else None
        if image_url:
            image_url = urljoin(base_url, image_url)
        
        # Get link
        link_elem = element.select_one('a')
        source_url = link_elem.get('href') if link_elem else ''
        if source_url:
            source_url = urljoin(base_url, source_url)
        
        return {
            'id': item_id,
            'name': name,
            'price': price,
            'image_url': image_url,
            'source_url': source_url,
            'type': 'unknown',
            'raw_data': str(element)[:500]  # Store snippet of HTML
        }
    
    def extract_price(self, price_text):
        """Extract numeric price from text"""
        if not price_text:
            return 0
        
        # Remove currency symbols and extract numbers
        numbers = re.findall(r'[\d,]+\.?\d*', price_text.replace(',', ''))
        if numbers:
            try:
                return float(numbers[0])
            except:
                return 0
        return 0
    
    def is_ship(self, item):
        """Determine if item is a ship"""
        name = item.get('name', '').lower()
        item_type = item.get('type', '').lower()
        
        # Ship keywords
        ship_keywords = [
            'hornet', 'constellation', 'carrack', 'cutlass', 'freelancer', 
            'aurora', 'avenger', 'gladius', 'sabre', 'vanguard', 'redeemer',
            'caterpillar', 'herald', 'buccaneer', 'dragonfly', 'prospector',
            'reclaimer', 'starfarer', 'crucible', 'endeavor', 'hull', 'orion',
            'pioneer', 'polaris', 'javelin', 'idris', 'bengal', 'retaliator',
            'gladiator', 'khartu', 'scythe', 'glaive', 'blade', 'prowler'
        ]
        
        # Check if it's explicitly a ship
        if 'ship' in item_type or any(keyword in name for keyword in ship_keywords):
            return True
            
        # Exclude ground vehicles
        vehicle_keywords = ['cyclone', 'ursa', 'lynx', 'spartan', 'ballista', 'nova']
        if any(keyword in name for keyword in vehicle_keywords):
            return False
            
        return 'vehicle' not in item_type and 'ground' not in item_type
    
    def is_vehicle(self, item):
        """Determine if item is a ground vehicle"""
        name = item.get('name', '').lower()
        item_type = item.get('type', '').lower()
        
        vehicle_keywords = [
            'cyclone', 'ursa', 'lynx', 'spartan', 'ballista', 'nova',
            'rover', 'buggy', 'tank', 'bike', 'hoverbike'
        ]
        
        return ('vehicle' in item_type or 'ground' in item_type or 
                any(keyword in name for keyword in vehicle_keywords))
    
    async def save_items_to_database(self, items, item_type):
        """Save items to the ships database table"""
        saved_count = 0
        
        for item_id, item in items.items():
            try:
                # Check if already exists
                existing = db_manager.execute_query(
                    "SELECT id FROM ships WHERE name = %s",
                    (item['name'],),
                    fetch_one=True
                )
                
                if existing:
                    continue  # Skip if already exists
                
                # Insert new ship/vehicle
                insert_query = """
                    INSERT INTO ships (
                        name, manufacturer, type, price_usd, description, 
                        store_url, primary_image_url, last_updated, is_active
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, NOW(), TRUE)
                """
                
                db_manager.execute_query(insert_query, (
                    item['name'],
                    item.get('manufacturer', 'Unknown'),
                    item_type,
                    item.get('price', 0),
                    item.get('description', ''),
                    item.get('source_url', ''),
                    item.get('image_url', '')
                ))
                
                saved_count += 1
                
            except Exception as e:
                print(f"Error saving {item['name']}: {e}")
                continue
        
        return saved_count
    
    async def close(self):
        """Close the session"""
        if self.session:
            await self.session.close()

async def main():
    scraper = ComprehensiveRSIScraper()
    
    try:
        await scraper.scrape_comprehensive_pledge_store()
    finally:
        await scraper.close()

if __name__ == "__main__":
    asyncio.run(main())