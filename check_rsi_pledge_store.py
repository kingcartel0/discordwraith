#!/usr/bin/env python3
"""
RSI Pledge Store Checker
Check how many ships are actually available in the RSI pledge store
"""

import aiohttp
import asyncio
import json
import os
from bs4 import BeautifulSoup
import re
from dotenv import load_dotenv

load_dotenv()

class RSIPledgeStoreChecker:
    def __init__(self):
        self.base_url = "https://robertsspaceindustries.com"
        self.auth_token = os.getenv('RSI_AUTH_TOKEN')
        self.session = None
        
    async def get_session(self):
        """Get authenticated session"""
        if not self.session:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
            }
            
            if self.auth_token:
                headers['Cookie'] = f'Rsi-Token={self.auth_token}'
            
            timeout = aiohttp.ClientTimeout(total=30)
            self.session = aiohttp.ClientSession(headers=headers, timeout=timeout)
        
        return self.session
    
    async def scrape_pledge_store_page(self, url):
        """Scrape a specific pledge store page"""
        session = await self.get_session()
        
        try:
            async with session.get(url) as response:
                if response.status == 200:
                    content = await response.text()
                    soup = BeautifulSoup(content, 'html.parser')
                    
                    print(f"Page title: {soup.title.string if soup.title else 'No title'}")
                    
                    # Look for ship items on the page with various selectors
                    ship_items = []
                    
                    # Debug: Show some basic page structure
                    print(f"Page has {len(soup.find_all('div'))} div elements")
                    print(f"Page has {len(soup.find_all('a'))} links")
                    
                    # More comprehensive selectors for RSI store
                    selectors = [
                        '.store-item',
                        '.pledge-item', 
                        '.shop-item',
                        '.item-card',
                        '.pledge-card',
                        '[data-pledge-id]',
                        '.js-pledge-item',
                        '.product-item',
                        '.product-card',
                        '.ship-item',
                        '.vehicle-item',
                        '.listing-item',
                        '.grid-item'
                    ]
                    
                    for selector in selectors:
                        items = soup.select(selector)
                        if items:
                            print(f"Found {len(items)} items with selector: {selector}")
                            for item in items:
                                # Try multiple selectors for ship names
                                name_selectors = [
                                    '.pledge-title', '.item-title', '.ship-name', '.product-name',
                                    'h1', 'h2', 'h3', 'h4', 'h5', '.title', '.name'
                                ]
                                
                                ship_name = None
                                for name_sel in name_selectors:
                                    name_elem = item.select_one(name_sel)
                                    if name_elem:
                                        ship_name = name_elem.get_text(strip=True)
                                        if ship_name and len(ship_name) > 2:
                                            break
                                
                                if ship_name:
                                    ship_items.append({
                                        'name': ship_name,
                                        'url': url,
                                        'selector': selector
                                    })
                            
                            if ship_items:
                                break  # Use first selector that finds valid items
                    
                    # Check if we can find any text that looks like ship names
                    all_text = soup.get_text()
                    ship_keywords = ['hornet', 'carrack', 'constellation', 'cutlass', 'freelancer', 'aurora', 'avenger', 'gladius', 'sabre', 'vanguard']
                    found_keywords = []
                    for keyword in ship_keywords:
                        if keyword.lower() in all_text.lower():
                            found_keywords.append(keyword)
                    
                    if found_keywords:
                        print(f"Found ship keywords on page: {', '.join(found_keywords)}")
                    
                    # Check for specific RSI pledge store patterns
                    pledge_links = soup.find_all('a', href=re.compile(r'/pledge/.*'))
                    if pledge_links:
                        print(f"Found {len(pledge_links)} pledge-related links")
                        for link in pledge_links[:5]:  # Show first 5
                            href = link.get('href', '')
                            text = link.get_text(strip=True)
                            print(f"  Link: {text} -> {href}")
                    
                    return ship_items
                else:
                    print(f"Failed to fetch {url}: HTTP {response.status}")
                    print(f"Response headers: {dict(response.headers)}")
                    return []
        except Exception as e:
            print(f"Error scraping {url}: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    async def check_all_pledge_pages(self):
        """Check multiple pledge store pages for ships using comprehensive URLs"""
        urls_to_check = [
            f"{self.base_url}/pledge",
            f"{self.base_url}/pledge/ships", 
            f"{self.base_url}/store/pledge/browse/game-packages",
            f"{self.base_url}/store/pledge/browse/extras/standalone-ships",
            f"{self.base_url}/store/pledge/browse/extras/ship-upgrades", 
            f"{self.base_url}/store/pledge/browse/extras/add-ons",
            f"{self.base_url}/store/pledge/browse/extras/gear",
            f"{self.base_url}/store/pledge/browse/extras/packs",
            f"{self.base_url}/store/pledge/browse/extras/united-earth-credits",
            f"{self.base_url}/store/pledge/browse/extras/gift-cards",
            # Try the actual RSI pledge store API endpoints
            f"{self.base_url}/api/store/getBaseGamePKGs",
            f"{self.base_url}/api/store/getShipPKGs", 
            f"{self.base_url}/api/store/getAddOns",
            f"{self.base_url}/api/store/getUECPKGs",
            f"{self.base_url}/api/store/getUpgrades",
        ]
        
        all_ships = {}
        total_found = 0
        
        for url in urls_to_check:
            print(f"\n🔍 Checking: {url}")
            ships = await self.scrape_pledge_store_page(url)
            
            for ship in ships:
                ship_name = ship['name']
                if ship_name not in all_ships:
                    all_ships[ship_name] = ship
                    total_found += 1
        
        print(f"\n📊 SUMMARY:")
        print(f"Total unique ships found: {total_found}")
        print(f"URLs checked: {len(urls_to_check)}")
        
        # Show first 20 ships found
        ship_names = list(all_ships.keys())[:20]
        print(f"\nFirst 20 ships found:")
        for i, name in enumerate(ship_names, 1):
            print(f"{i:2d}. {name}")
        
        if len(all_ships) > 20:
            print(f"... and {len(all_ships) - 20} more ships")
        
        return all_ships
    
    async def close(self):
        """Close session"""
        if self.session:
            await self.session.close()

async def main():
    checker = RSIPledgeStoreChecker()
    
    try:
        print("🚀 Checking RSI Pledge Store for ships...")
        print(f"Using auth token: {'YES' if checker.auth_token else 'NO'}")
        
        ships = await checker.check_all_pledge_pages()
        
        print(f"\n✅ Found {len(ships)} unique ships in RSI pledge store")
        print(f"Current database has: 78 ships")
        
        if len(ships) > 78:
            print(f"🔥 FOUND MORE SHIPS! We're missing {len(ships) - 78} ships from the database")
        else:
            print("Database seems to have the correct amount of ships")
            
    finally:
        await checker.close()

if __name__ == "__main__":
    asyncio.run(main())