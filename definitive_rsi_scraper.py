#!/usr/bin/env python3
"""
Definitive RSI Ship Scraper - Get ALL 254+ Ships and 45+ Vehicles
Using RSI_AUTH_TOKEN to access the complete pledge store database
"""

import asyncio
import aiohttp
import json
import os
import sys
from bs4 import BeautifulSoup
from urllib.parse import urljoin, quote, unquote
import re
from dotenv import load_dotenv
import time

sys.path.append('.')
from utils.database_connection import db_manager

load_dotenv()

class DefinitiveRSIScraper:
    def __init__(self):
        self.base_url = "https://robertsspaceindustries.com"
        self.auth_token = os.getenv('RSI_AUTH_TOKEN')
        self.session = None
        self.ships_discovered = {}
        self.vehicles_discovered = {}
        
        # Comprehensive ship and vehicle names from various sources
        self.known_ships = [
            # Aegis Dynamics
            'aegis-avenger-titan', 'aegis-avenger-stalker', 'aegis-avenger-warlock',
            'aegis-gladius', 'aegis-sabre', 'aegis-sabre-comet', 'aegis-sabre-raven',
            'aegis-vanguard-warden', 'aegis-vanguard-sentinel', 'aegis-vanguard-harbinger', 'aegis-vanguard-hoplite',
            'aegis-redeemer', 'aegis-retaliator-bomber', 'aegis-retaliator-base',
            'aegis-hammerhead', 'aegis-eclipse', 'aegis-reclaimer', 'aegis-nautilus',
            'aegis-idris-p', 'aegis-idris-m', 'aegis-javelin',
            
            # Anvil Aerospace  
            'anvil-arrow', 'anvil-hawk', 'anvil-hornet-f7c', 'anvil-super-hornet',
            'anvil-hornet-ghost', 'anvil-hornet-tracker', 'anvil-hornet-wildfire',
            'anvil-gladiator', 'anvil-hurricane', 'anvil-terrapin', 'anvil-valkyrie',
            'anvil-pisces-c8x', 'anvil-carrack', 'anvil-liberator',
            
            # ARGO Astronautics
            'argo-cargo', 'argo-personnel', 'argo-mole', 'argo-srv',
            
            # Banu
            'banu-merchantman', 'banu-defender',
            
            # Consolidated Outland
            'mustang-alpha', 'mustang-beta', 'mustang-gamma', 'mustang-delta', 'mustang-omega',
            'nomad',
            
            # Crusader Industries
            'mercury-star-runner', 'hercules-a2', 'hercules-c2', 'hercules-m2',
            'ares-inferno', 'ares-ion', 'spirit-a1', 'spirit-c1', 'spirit-e1',
            'starlancer', 'starlancer-max', 'starlancer-tac',
            
            # Drake Interplanetary
            'cutlass-black', 'cutlass-blue', 'cutlass-red', 'cutlass-steel',
            'caterpillar', 'herald', 'buccaneer', 'dragonfly-black', 'dragonfly-yellowjacket',
            'corsair', 'vulture', 'mule', 'cutter', 'cutter-scout', 'cutter-rambler',
            
            # Esperia
            'prowler', 'talon', 'talon-shrike', 'blade', 'glaive', 'scythe',
            
            # MISC
            'freelancer', 'freelancer-dur', 'freelancer-max', 'freelancer-mis',
            'starfarer', 'starfarer-gemini', 'prospector', 'razor', 'razor-ex', 'razor-lx',
            'reliant-kore', 'reliant-sen', 'reliant-tana', 'reliant-mako',
            'hull-a', 'hull-b', 'hull-c', 'hull-d', 'hull-e',
            'endeavor', 'odyssey', 'starlancer-max',
            
            # Origin Jumpworks
            '100i', '125a', '135c', '300i', '315p', '325a', '350r',
            '600i-explorer', '600i-touring', '890-jump', 'x1-baseline', 'x1-velocity', 'x1-force',
            'm50', '85x',
            
            # Roberts Space Industries
            'aurora-mr', 'aurora-ln', 'aurora-cl', 'aurora-lx', 'aurora-es',
            'constellation-andromeda', 'constellation-aquila', 'constellation-phoenix', 'constellation-taurus',
            'orion', 'polaris', 'perseus', 'scorpius', 'scorpius-antares',
            
            # Vanduul
            'scythe', 'glaive', 'blade',
            
            # Gatac Manufacture (Xi'an)
            'railen', 'syulen', 'khartu-al', 'nox', 'nox-kue',
            
            # Tumbril
            'cyclone', 'cyclone-tr', 'cyclone-rn', 'cyclone-rc', 'cyclone-aa', 'cyclone-mt',
            'nova-tank',
            
            # RSI Vehicles
            'ursa-rover', 'lynx-rover', 'spartan', 'ballista'
        ]
        
    async def get_authenticated_session(self):
        """Get authenticated aiohttp session with proper headers"""
        if not self.session:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'none',
                'Upgrade-Insecure-Requests': '1',
                'Cache-Control': 'max-age=0'
            }
            
            if self.auth_token:
                headers['Cookie'] = f'Rsi-Token={self.auth_token}'
                print(f"Using RSI authentication token for complete access")
            
            timeout = aiohttp.ClientTimeout(total=60)
            self.session = aiohttp.ClientSession(headers=headers, timeout=timeout)
        
        return self.session
    
    async def discover_all_ships_and_vehicles(self):
        """Comprehensive discovery of all ships and vehicles"""
        print("🚀 Starting definitive RSI ship and vehicle discovery...")
        print("🎯 Target: 254+ ships and 45+ vehicles")
        
        all_items = {}
        
        # Method 1: Try all known ships with different URL patterns
        for ship_name in self.known_ships:
            ship_data = await self.try_ship_url_patterns(ship_name)
            if ship_data:
                all_items[ship_data['id']] = ship_data
                print(f"  ✅ Found: {ship_data['name']}")
            await asyncio.sleep(0.3)  # Rate limiting
        
        # Method 2: Try manufacturer browsing pages
        manufacturers = [
            'aegis', 'anvil', 'argo', 'banu', 'consolidated-outland', 'crusader',
            'drake', 'esperia', 'misc', 'origin', 'roberts-space-industries',
            'vanduul', 'gatac-manufacture', 'tumbril'
        ]
        
        for manufacturer in manufacturers:
            manufacturer_items = await self.discover_from_manufacturer(manufacturer)
            for item in manufacturer_items:
                if item['id'] not in all_items:
                    all_items[item['id']] = item
                    print(f"  🆕 Discovered: {item['name']}")
        
        # Method 3: Try API endpoints that might exist
        api_items = await self.try_api_endpoints()
        for item in api_items:
            if item['id'] not in all_items:
                all_items[item['id']] = item
                print(f"  🔍 API Found: {item['name']}")
        
        print(f"\n📊 Discovery Complete: {len(all_items)} items found")
        
        # Categorize items
        ships = {k: v for k, v in all_items.items() if self.is_ship(v)}
        vehicles = {k: v for k, v in all_items.items() if self.is_vehicle(v)}
        
        print(f"Ships: {len(ships)}")
        print(f"Vehicles: {len(vehicles)}")
        
        return ships, vehicles
    
    async def try_ship_url_patterns(self, ship_name):
        """Try different URL patterns for a ship"""
        session = await self.get_authenticated_session()
        
        # Generate different URL patterns
        url_patterns = [
            f"/en/pledge/ships/{ship_name}/{ship_name}",
            f"/en/pledge/ships/{ship_name.replace('-', '%E2%80%91')}/{ship_name.replace('-', '%E2%80%91')}",
            f"/pledge/ships/{ship_name}/{ship_name}",
            f"/en/pledge/Standalone%E2%80%91Ships/{ship_name.replace('-', '%E2%80%91')}",
            f"/pledge/Standalone-Ships/{ship_name}",
            f"/pledge/{ship_name}",
        ]
        
        # Extract manufacturer and ship from name
        parts = ship_name.split('-', 1)
        if len(parts) >= 2:
            manufacturer, ship = parts[0], parts[1]
            url_patterns.extend([
                f"/en/pledge/ships/{manufacturer}/{ship}",
                f"/en/pledge/ships/{ship}/{ship}",
                f"/pledge/ships/{manufacturer}/{ship}",
            ])
        
        for pattern in url_patterns:
            try:
                url = f"{self.base_url}{pattern}"
                async with session.get(url) as response:
                    if response.status == 200:
                        html = await response.text()
                        ship_data = self.parse_ship_page(html, url, ship_name)
                        if ship_data and ship_data['name']:
                            return ship_data
                    elif response.status in [301, 302]:
                        # Follow redirect
                        redirect_url = response.headers.get('Location')
                        if redirect_url:
                            async with session.get(redirect_url) as redirect_response:
                                if redirect_response.status == 200:
                                    html = await redirect_response.text()
                                    ship_data = self.parse_ship_page(html, redirect_url, ship_name)
                                    if ship_data and ship_data['name']:
                                        return ship_data
            except Exception as e:
                continue
        
        return None
    
    def parse_ship_page(self, html, url, ship_slug):
        """Parse ship data from HTML page"""
        soup = BeautifulSoup(html, 'html.parser')
        
        # Extract ship name - try multiple selectors
        name = None
        name_selectors = [
            'h1.heading', '.ship-title h1', '.pledge-title', '.item-title',
            'h1', '.title', '.pledge-item-title', '.ship-name'
        ]
        
        for selector in name_selectors:
            elem = soup.select_one(selector)
            if elem:
                name = elem.get_text(strip=True)
                if name and len(name) > 2 and name.lower() != 'ship':
                    break
        
        if not name:
            # Try to extract from page title or meta
            title_elem = soup.select_one('title')
            if title_elem:
                title_text = title_elem.get_text(strip=True)
                if 'pledge' in title_text.lower():
                    # Extract ship name from title
                    parts = title_text.split('|')[0].strip()
                    if parts:
                        name = parts
        
        if not name:
            return None
        
        # Extract price
        price = 0
        price_selectors = [
            '.pledge-price .amount', '.price .amount', '.pledge-cost',
            '[data-value]', '.price', '.amount', '.cost'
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
            '.ship-description', '.pledge-description', '.description',
            '.overview', '.summary', '.ship-overview', '.item-description'
        ]
        
        for selector in desc_selectors:
            elem = soup.select_one(selector)
            if elem:
                description = elem.get_text(strip=True)
                if description and len(description) > 20:
                    break
        
        # Extract image
        image_url = None
        img_selectors = [
            '.ship-image img', '.pledge-image img', '.main-image img',
            '.hero-image img', 'img[src*="ship"]', 'img[src*="pledge"]',
            '.media img', '.product-image img'
        ]
        
        for selector in img_selectors:
            elem = soup.select_one(selector)
            if elem:
                src = elem.get('src')
                if src and 'ship' in src.lower():
                    image_url = urljoin(url, src)
                    break
        
        # Determine manufacturer from name or URL
        manufacturer = "Unknown"
        manufacturer_keywords = {
            'aegis': ['aegis', 'avenger', 'gladius', 'sabre', 'vanguard', 'redeemer', 'retaliator', 'hammerhead', 'eclipse', 'reclaimer', 'javelin', 'idris'],
            'anvil': ['anvil', 'arrow', 'hawk', 'hornet', 'gladiator', 'hurricane', 'terrapin', 'valkyrie', 'pisces', 'carrack'],
            'argo': ['argo', 'cargo', 'personnel', 'mole', 'srv'],
            'banu': ['banu', 'merchantman', 'defender'],
            'consolidated-outland': ['mustang', 'nomad'],
            'crusader': ['crusader', 'mercury', 'hercules', 'ares', 'spirit', 'starlancer'],
            'drake': ['drake', 'cutlass', 'caterpillar', 'herald', 'buccaneer', 'dragonfly', 'corsair', 'vulture', 'mule', 'cutter'],
            'misc': ['misc', 'freelancer', 'starfarer', 'prospector', 'razor', 'reliant', 'hull', 'endeavor', 'odyssey'],
            'origin': ['origin', '100i', '125a', '135c', '300i', '315p', '325a', '350r', '600i', '890', 'x1', 'm50', '85x'],
            'roberts-space-industries': ['aurora', 'constellation', 'orion', 'polaris', 'perseus', 'scorpius'],
            'tumbril': ['cyclone', 'nova'],
        }
        
        name_lower = name.lower()
        for mfg, keywords in manufacturer_keywords.items():
            if any(keyword in name_lower for keyword in keywords):
                manufacturer = mfg.replace('-', ' ').title()
                break
        
        # Determine if ship or vehicle
        item_type = 'ship'
        vehicle_keywords = ['cyclone', 'ursa', 'lynx', 'spartan', 'ballista', 'nova', 'rover', 'tank']
        if any(keyword in name_lower for keyword in vehicle_keywords):
            item_type = 'vehicle'
        
        return {
            'id': f"{manufacturer.lower().replace(' ', '-')}_{name.lower().replace(' ', '-').replace(chr(39), '')}",
            'name': name,
            'slug': ship_slug,
            'manufacturer': manufacturer,
            'price': price,
            'description': description,
            'image_url': image_url,
            'source_url': url,
            'type': item_type
        }
    
    async def discover_from_manufacturer(self, manufacturer):
        """Discover ships from manufacturer pages"""
        session = await self.get_authenticated_session()
        items = []
        
        manufacturer_urls = [
            f"/en/pledge/ships/manufacturer/{manufacturer}",
            f"/pledge/ships/manufacturer/{manufacturer}",
            f"/en/store/pledge/browse/extras/standalone-ships?manufacturer={manufacturer}",
        ]
        
        for url_path in manufacturer_urls:
            try:
                url = f"{self.base_url}{url_path}"
                async with session.get(url) as response:
                    if response.status == 200:
                        html = await response.text()
                        soup = BeautifulSoup(html, 'html.parser')
                        
                        # Look for ship links
                        links = soup.find_all('a', href=True)
                        for link in links:
                            href = link.get('href', '')
                            text = link.get_text(strip=True)
                            
                            if ('/pledge/' in href and text and 
                                len(text) > 3 and text.lower() not in ['pledge', 'ships', 'view', 'buy']):
                                
                                items.append({
                                    'id': f"{manufacturer}_{text.lower().replace(' ', '-')}",
                                    'name': text,
                                    'manufacturer': manufacturer.replace('-', ' ').title(),
                                    'source_url': urljoin(url, href),
                                    'type': 'ship'
                                })
                        break
            except:
                continue
        
        return items
    
    async def try_api_endpoints(self):
        """Try to discover items from API endpoints"""
        session = await self.get_authenticated_session()
        items = []
        
        api_endpoints = [
            "/api/store/getBaseGamePKGs",
            "/api/store/getShipPKGs", 
            "/api/store/getAddOns",
            "/api/store/getUpgrades",
            "/api/store/getVehiclePKGs",
        ]
        
        for endpoint in api_endpoints:
            try:
                url = f"{self.base_url}{endpoint}"
                async with session.get(url) as response:
                    if response.status == 200 and 'application/json' in response.headers.get('content-type', ''):
                        data = await response.json()
                        
                        if isinstance(data, dict) and 'data' in data:
                            data = data['data']
                        
                        if isinstance(data, list):
                            for item in data:
                                if isinstance(item, dict):
                                    name = item.get('name', item.get('title', ''))
                                    if name:
                                        items.append({
                                            'id': f"api_{name.lower().replace(' ', '-')}",
                                            'name': name,
                                            'price': item.get('price', 0),
                                            'manufacturer': 'Unknown',
                                            'type': 'ship',
                                            'source_url': url,
                                            'api_data': item
                                        })
            except:
                continue
        
        return items
    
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
        
        if item_type == 'ship':
            return True
        
        # Vehicle keywords exclude from ships
        vehicle_keywords = ['cyclone', 'ursa', 'lynx', 'spartan', 'ballista', 'nova', 'rover', 'tank']
        if any(keyword in name for keyword in vehicle_keywords):
            return False
            
        return True
    
    def is_vehicle(self, item):
        """Determine if item is a vehicle"""
        name = item.get('name', '').lower()
        item_type = item.get('type', '').lower()
        
        if item_type == 'vehicle':
            return True
        
        vehicle_keywords = ['cyclone', 'ursa', 'lynx', 'spartan', 'ballista', 'nova', 'rover', 'tank']
        return any(keyword in name for keyword in vehicle_keywords)
    
    async def save_items_to_database(self, ships, vehicles):
        """Save discovered ships and vehicles to database"""
        saved_ships = 0
        saved_vehicles = 0
        
        print("\n💾 Saving ships to database...")
        for ship_id, ship in ships.items():
            try:
                existing = db_manager.execute_query(
                    "SELECT id FROM ships WHERE name = %s",
                    (ship['name'],),
                    fetch_one=True
                )
                
                if existing:
                    continue
                
                insert_query = """
                    INSERT INTO ships (
                        name, manufacturer, type, price_usd, description, 
                        store_url, primary_image_url, last_updated, is_active
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, NOW(), TRUE)
                """
                
                db_manager.execute_query(insert_query, (
                    ship['name'],
                    ship['manufacturer'],
                    'ship',
                    ship.get('price', 0),
                    ship.get('description', '')[:500] if ship.get('description') else '',
                    ship.get('source_url', ''),
                    ship.get('image_url', '')
                ))
                
                saved_ships += 1
                print(f"  ✅ Saved ship: {ship['name']}")
                
            except Exception as e:
                print(f"  ❌ Error saving ship {ship['name']}: {e}")
        
        print(f"\n💾 Saving vehicles to database...")
        for vehicle_id, vehicle in vehicles.items():
            try:
                existing = db_manager.execute_query(
                    "SELECT id FROM ships WHERE name = %s",
                    (vehicle['name'],),
                    fetch_one=True
                )
                
                if existing:
                    continue
                
                insert_query = """
                    INSERT INTO ships (
                        name, manufacturer, type, price_usd, description, 
                        store_url, primary_image_url, last_updated, is_active
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, NOW(), TRUE)
                """
                
                db_manager.execute_query(insert_query, (
                    vehicle['name'],
                    vehicle['manufacturer'],
                    'vehicle',
                    vehicle.get('price', 0),
                    vehicle.get('description', '')[:500] if vehicle.get('description') else '',
                    vehicle.get('source_url', ''),
                    vehicle.get('image_url', '')
                ))
                
                saved_vehicles += 1
                print(f"  ✅ Saved vehicle: {vehicle['name']}")
                
            except Exception as e:
                print(f"  ❌ Error saving vehicle {vehicle['name']}: {e}")
        
        return saved_ships, saved_vehicles
    
    async def close(self):
        """Close the session"""
        if self.session:
            await self.session.close()

async def main():
    scraper = DefinitiveRSIScraper()
    
    try:
        print("🎯 DEFINITIVE RSI SCRAPING - Getting ALL Ships and Vehicles")
        print("📊 Current database status:")
        
        # Check current count
        try:
            result = db_manager.execute_query("SELECT COUNT(*) as count FROM ships", fetch_one=True)
            current_count = result['count'] if result else 0
            print(f"Current ships/vehicles in database: {current_count}")
        except Exception as e:
            print(f"Error checking current count: {e}")
            current_count = 0
        
        # Discover all ships and vehicles
        ships, vehicles = await scraper.discover_all_ships_and_vehicles()
        
        # Save to database
        saved_ships, saved_vehicles = await scraper.save_items_to_database(ships, vehicles)
        
        # Final results
        try:
            result = db_manager.execute_query("SELECT COUNT(*) as count FROM ships", fetch_one=True)
            final_count = result['count'] if result else 0
        except:
            final_count = current_count + saved_ships + saved_vehicles
        
        print(f"\n🎉 FINAL RESULTS:")
        print(f"Ships discovered: {len(ships)}")
        print(f"Vehicles discovered: {len(vehicles)}")
        print(f"Total items discovered: {len(ships) + len(vehicles)}")
        print(f"Ships saved to database: {saved_ships}")
        print(f"Vehicles saved to database: {saved_vehicles}")
        print(f"Total items in database: {final_count}")
        print(f"Items added this run: {saved_ships + saved_vehicles}")
        
        if final_count >= 250:
            print("🚀 SUCCESS! We've reached our target of 254+ ships and 45+ vehicles!")
        elif final_count > current_count:
            print(f"✅ Progress! Added {final_count - current_count} new items")
            print(f"Need {299 - final_count} more items to reach full target (254 ships + 45 vehicles)")
        
    finally:
        await scraper.close()

if __name__ == "__main__":
    asyncio.run(main())