#!/usr/bin/env python3
"""
Targeted RSI Ship Scraper - Get ALL ships using correct URL patterns
Based on the actual RSI URL structure: /en/pledge/ships/{manufacturer}/{ship-name}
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

sys.path.append('.')
from utils.database_connection import db_manager

load_dotenv()

class TargetedRSIShipScraper:
    def __init__(self):
        self.base_url = "https://robertsspaceindustries.com"
        self.auth_token = os.getenv('RSI_AUTH_TOKEN')
        self.session = None
        
        # Known manufacturers and their ships from RSI store
        self.manufacturer_ships = {
            'aegis': ['avenger', 'gladius', 'sabre', 'vanguard', 'redeemer', 'retaliator', 'hammerhead', 'eclipse', 'reclaimer'],
            'anvil': ['hornet', 'super-hornet', 'gladiator', 'hawk', 'hurricane', 'terrapin', 'valkyrie', 'arrow', 'pisces'],
            'argo': ['cargo', 'mole', 'mpuv', 'srv'],
            'banu': ['merchantman', 'defender'],
            'consolidated-outland': ['mustang', 'nomad'],
            'crusader': ['mercury', 'hercules', 'ares', 'msr', 'starlifter', 'spirit'],
            'drake': ['cutlass', 'caterpillar', 'herald', 'buccaneer', 'dragonfly', 'corsair', 'vulture'],
            'esperia': ['prowler', 'talon', 'blade', 'glaive', 'scythe'],
            'misc': ['freelancer', 'starfarer', 'prospector', 'razor', 'reliant', 'hull', 'endeavor', 'odyssey'],
            'origin': ['300i', '325a', '350r', '890-jump', '600i', 'x1', 'm50', '85x', '100i'],
            'roberts-space-industries': ['aurora', 'constellation', 'orion', 'polaris', 'perseus', 'scorpius'],
            'vanduul': ['scythe', 'glaive', 'blade'],
            'gatac-manufacture': ['railen', 'syulen']
        }
        
    async def get_authenticated_session(self):
        """Get authenticated aiohttp session"""
        if not self.session:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
            }
            
            if self.auth_token:
                headers['Cookie'] = f'Rsi-Token={self.auth_token}'
                print(f"Using RSI authentication token")
            
            timeout = aiohttp.ClientTimeout(total=60)
            self.session = aiohttp.ClientSession(headers=headers, timeout=timeout)
        
        return self.session
    
    async def discover_all_ships(self):
        """Discover all ships using multiple discovery methods"""
        print("🚀 Starting comprehensive ship discovery...")
        
        all_ships = {}
        
        # Method 1: Try known manufacturer/ship combinations
        for manufacturer, ships in self.manufacturer_ships.items():
            print(f"\n📂 Checking manufacturer: {manufacturer}")
            for ship in ships:
                ship_data = await self.scrape_ship_page(manufacturer, ship)
                if ship_data:
                    ship_id = f"{manufacturer}_{ship}"
                    all_ships[ship_id] = ship_data
                    print(f"  ✅ Found: {ship_data['name']}")
                await asyncio.sleep(0.5)  # Rate limiting
        
        # Method 2: Try to discover more ships from manufacturer pages
        for manufacturer in self.manufacturer_ships.keys():
            discovered_ships = await self.discover_manufacturer_ships(manufacturer)
            for ship_data in discovered_ships:
                ship_id = f"{manufacturer}_{ship_data['slug']}"
                if ship_id not in all_ships:
                    all_ships[ship_id] = ship_data
                    print(f"  🆕 Discovered: {ship_data['name']}")
        
        print(f"\n📊 Discovery complete: {len(all_ships)} ships found")
        return all_ships
    
    async def scrape_ship_page(self, manufacturer, ship_slug):
        """Scrape individual ship page"""
        session = await self.get_authenticated_session()
        
        # Try different URL patterns
        url_patterns = [
            f"/en/pledge/ships/{manufacturer}/{ship_slug}",
            f"/en/pledge/ships/{ship_slug}/{ship_slug}",
            f"/pledge/ships/{manufacturer}/{ship_slug}",
            f"/pledge/ships/{ship_slug}"
        ]
        
        for pattern in url_patterns:
            url = f"{self.base_url}{pattern}"
            try:
                async with session.get(url) as response:
                    if response.status == 200:
                        html = await response.text()
                        ship_data = self.parse_ship_page(html, url, manufacturer, ship_slug)
                        if ship_data:
                            return ship_data
                    elif response.status == 404:
                        continue
                    else:
                        print(f"    HTTP {response.status} for {pattern}")
            except Exception as e:
                print(f"    Error accessing {pattern}: {e}")
                continue
        
        return None
    
    def parse_ship_page(self, html, url, manufacturer, ship_slug):
        """Parse ship data from HTML page"""
        soup = BeautifulSoup(html, 'html.parser')
        
        # Extract ship name
        name_selectors = [
            'h1.heading',
            '.ship-title h1',
            '.pledge-title',
            '.item-title',
            'h1',
            '.title'
        ]
        
        name = None
        for selector in name_selectors:
            elem = soup.select_one(selector)
            if elem:
                name = elem.get_text(strip=True)
                if name and len(name) > 2:
                    break
        
        if not name:
            return None
        
        # Extract price
        price = 0
        price_selectors = [
            '.pledge-price',
            '.price',
            '.amount',
            '[data-value]'
        ]
        
        for selector in price_selectors:
            elem = soup.select_one(selector)
            if elem:
                price_text = elem.get_text(strip=True) or elem.get('data-value', '')
                price = self.extract_price(price_text)
                if price > 0:
                    break
        
        # Extract description
        description = ""
        desc_selectors = [
            '.ship-description',
            '.pledge-description', 
            '.description',
            '.overview',
            '.summary'
        ]
        
        for selector in desc_selectors:
            elem = soup.select_one(selector)
            if elem:
                description = elem.get_text(strip=True)
                if description:
                    break
        
        # Extract image
        image_url = None
        img_selectors = [
            '.ship-image img',
            '.pledge-image img',
            '.main-image img',
            '.hero-image img',
            'img[src*="ship"]',
            'img[src*="pledge"]'
        ]
        
        for selector in img_selectors:
            elem = soup.select_one(selector)
            if elem:
                src = elem.get('src')
                if src:
                    image_url = urljoin(url, src)
                    break
        
        # Extract specifications
        specs = self.extract_specifications(soup)
        
        return {
            'name': name,
            'slug': ship_slug,
            'manufacturer': manufacturer.replace('-', ' ').title(),
            'price': price,
            'description': description,
            'image_url': image_url,
            'source_url': url,
            'specifications': specs,
            'type': 'ship'
        }
    
    def extract_specifications(self, soup):
        """Extract ship specifications from the page"""
        specs = {}
        
        # Look for specification tables or lists
        spec_sections = soup.select('.specifications, .specs, .ship-stats, .stats')
        
        for section in spec_sections:
            rows = section.select('tr, .spec-row, .stat-row')
            for row in rows:
                cells = row.select('td, .label, .value')
                if len(cells) >= 2:
                    key = cells[0].get_text(strip=True).lower()
                    value = cells[1].get_text(strip=True)
                    if key and value:
                        specs[key] = value
        
        return specs
    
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
    
    async def discover_manufacturer_ships(self, manufacturer):
        """Try to discover ships from manufacturer page"""
        session = await self.get_authenticated_session()
        ships = []
        
        manufacturer_urls = [
            f"/en/pledge/ships/manufacturer/{manufacturer}",
            f"/pledge/ships/manufacturer/{manufacturer}",
            f"/en/pledge/{manufacturer}",
            f"/store/pledge/browse/extras/standalone-ships?manufacturer={manufacturer}"
        ]
        
        for url_path in manufacturer_urls:
            url = f"{self.base_url}{url_path}"
            try:
                async with session.get(url) as response:
                    if response.status == 200:
                        html = await response.text()
                        soup = BeautifulSoup(html, 'html.parser')
                        
                        # Look for ship links
                        ship_links = soup.select('a[href*="/pledge/ships/"]')
                        for link in ship_links:
                            href = link.get('href', '')
                            if manufacturer in href:
                                # Extract ship slug from URL
                                parts = href.split('/')
                                if len(parts) >= 4:
                                    ship_slug = parts[-1]
                                    ship_name = link.get_text(strip=True)
                                    if ship_slug and ship_name:
                                        ships.append({
                                            'name': ship_name,
                                            'slug': ship_slug,
                                            'manufacturer': manufacturer
                                        })
                        
                        if ships:
                            break  # Found ships, no need to try other URLs
                            
            except Exception as e:
                continue
        
        return ships
    
    async def save_ships_to_database(self, ships):
        """Save discovered ships to database"""
        saved_count = 0
        
        for ship_id, ship in ships.items():
            try:
                # Check if ship already exists
                existing = db_manager.execute_query(
                    "SELECT id FROM ships WHERE name = %s",
                    (ship['name'],),
                    fetch_one=True
                )
                
                if existing:
                    print(f"  ⚠️ Ship already exists: {ship['name']}")
                    continue
                
                # Insert new ship
                insert_query = """
                    INSERT INTO ships (
                        name, manufacturer, type, price_usd, description, 
                        store_url, primary_image_url, last_updated, is_active
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, NOW(), TRUE)
                """
                
                db_manager.execute_query(insert_query, (
                    ship['name'],
                    ship['manufacturer'],
                    ship['type'],
                    ship['price'],
                    ship['description'][:500] if ship['description'] else '',  # Limit description length
                    ship['source_url'],
                    ship['image_url']
                ))
                
                saved_count += 1
                print(f"  ✅ Saved: {ship['name']}")
                
            except Exception as e:
                print(f"  ❌ Error saving {ship['name']}: {e}")
                continue
        
        return saved_count
    
    async def close(self):
        """Close the session"""
        if self.session:
            await self.session.close()

async def main():
    scraper = TargetedRSIShipScraper()
    
    try:
        print("🎯 Targeted RSI Ship Scraping - Getting ALL ships")
        
        # Discover all ships
        ships = await scraper.discover_all_ships()
        
        # Save to database
        saved_count = await scraper.save_ships_to_database(ships)
        
        print(f"\n📊 FINAL RESULTS:")
        print(f"Ships discovered: {len(ships)}")
        print(f"Ships saved to database: {saved_count}")
        
        # Check final database count
        try:
            result = db_manager.execute_query("SELECT COUNT(*) as count FROM ships", fetch_one=True)
            total_ships = result['count'] if result else 0
            print(f"Total ships in database: {total_ships}")
            
            if total_ships >= 200:
                print("🎉 SUCCESS! We're getting close to the 254+ target!")
            else:
                print("📈 Progress made! We need to discover more ships.")
                
        except Exception as e:
            print(f"Error checking final count: {e}")
        
    finally:
        await scraper.close()

if __name__ == "__main__":
    asyncio.run(main())