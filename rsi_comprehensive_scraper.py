#!/usr/bin/env python3
"""
Comprehensive RSI Pledge Store Scraper
Uses discovered manufacturer IDs and URL patterns to scrape all pledge store content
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

class ComprehensiveRSIScraper:
    def __init__(self):
        self.base_url = "https://robertsspaceindustries.com"
        
        # All active manufacturer IDs discovered (1-19 all have content)
        self.manufacturer_ids = list(range(1, 20))
        
        # Known ship URL patterns
        self.discovered_ship_urls = [
            "https://robertsspaceindustries.com/en/pledge/ships/aegis-avenger/Avenger-Stalker",
            "https://robertsspaceindustries.com/en/pledge/ships/aegis-avenger/Avenger-Titan",
            "https://robertsspaceindustries.com/en/pledge/ships/aegis-avenger/Avenger-Warlock",
            "https://robertsspaceindustries.com/en/pledge/ships/aegis-eclipse/Eclipse",
            "https://robertsspaceindustries.com/en/pledge/ships/aegis-hammerhead/Hammerhead",
            "https://robertsspaceindustries.com/en/pledge/ships/aegis-reclaimer/Reclaimer",
            "https://robertsspaceindustries.com/en/pledge/ships/aegis-redeemer/Redeemer",
            "https://robertsspaceindustries.com/en/pledge/ships/aegis-sabre/Sabre",
            "https://robertsspaceindustries.com/en/pledge/ships/aegis-sabre/Sabre-Comet",
            "https://robertsspaceindustries.com/en/pledge/ships/aegis-sabre/Sabre-Raven",
            "https://robertsspaceindustries.com/en/pledge/ships/aegis-vanguard/Vanguard-Harbinger",
            "https://robertsspaceindustries.com/en/pledge/ships/aegis-vanguard/Vanguard-Sentinel",
            "https://robertsspaceindustries.com/en/pledge/ships/aegis-vanguard/Vanguard-Warden",
            "https://robertsspaceindustries.com/en/pledge/ships/anvil-carrack/Carrack",
            "https://robertsspaceindustries.com/en/pledge/ships/anvil-gladiator/Gladiator",
            "https://robertsspaceindustries.com/en/pledge/ships/anvil-hawk/Hawk",
            "https://robertsspaceindustries.com/en/pledge/ships/anvil-hornet/F7A-Hornet",
            "https://robertsspaceindustries.com/en/pledge/ships/anvil-hornet/F7C-Hornet",
            "https://robertsspaceindustries.com/en/pledge/ships/anvil-hornet/F7C-R-Hornet-Tracker",
            "https://robertsspaceindustries.com/en/pledge/ships/anvil-hornet/F7C-S-Hornet-Ghost",
            "https://robertsspaceindustries.com/en/pledge/ships/anvil-hornet/Super-Hornet",
            "https://robertsspaceindustries.com/en/pledge/ships/anvil-hurricane/Hurricane",
            "https://robertsspaceindustries.com/en/pledge/ships/anvil-valkyrie/Valkyrie",
            "https://robertsspaceindustries.com/en/pledge/ships/crusader-ares/Ares-Inferno",
            "https://robertsspaceindustries.com/en/pledge/ships/crusader-ares/Ares-Ion",
            "https://robertsspaceindustries.com/en/pledge/ships/crusader-hercules/A2-Hercules",
            "https://robertsspaceindustries.com/en/pledge/ships/crusader-hercules/C2-Hercules",
            "https://robertsspaceindustries.com/en/pledge/ships/crusader-hercules/M2-Hercules",
            "https://robertsspaceindustries.com/en/pledge/ships/crusader-mercury/Mercury-Star-Runner",
            "https://robertsspaceindustries.com/en/pledge/ships/drake-buccaneer/Buccaneer",
            "https://robertsspaceindustries.com/en/pledge/ships/drake-caterpillar/Caterpillar",
            "https://robertsspaceindustries.com/en/pledge/ships/drake-corsair/Corsair",
            "https://robertsspaceindustries.com/en/pledge/ships/drake-cutlass/Cutlass-Black",
            "https://robertsspaceindustries.com/en/pledge/ships/drake-cutlass/Cutlass-Blue",
            "https://robertsspaceindustries.com/en/pledge/ships/drake-cutlass/Cutlass-Red",
            "https://robertsspaceindustries.com/en/pledge/ships/drake-dragonfly/Dragonfly-Black",
            "https://robertsspaceindustries.com/en/pledge/ships/drake-dragonfly/Dragonfly-Yellow",
            "https://robertsspaceindustries.com/en/pledge/ships/drake-herald/Herald",
            "https://robertsspaceindustries.com/en/pledge/ships/misc-freelancer/Freelancer",
            "https://robertsspaceindustries.com/en/pledge/ships/misc-freelancer/Freelancer-DUR",
            "https://robertsspaceindustries.com/en/pledge/ships/misc-freelancer/Freelancer-MAX",
            "https://robertsspaceindustries.com/en/pledge/ships/misc-freelancer/Freelancer-MIS",
            "https://robertsspaceindustries.com/en/pledge/ships/misc-hull/Hull-A",
            "https://robertsspaceindustries.com/en/pledge/ships/misc-hull/Hull-B",
            "https://robertsspaceindustries.com/en/pledge/ships/misc-hull/Hull-C",
            "https://robertsspaceindustries.com/en/pledge/ships/misc-hull/Hull-D",
            "https://robertsspaceindustries.com/en/pledge/ships/misc-hull/Hull-E",
            "https://robertsspaceindustries.com/en/pledge/ships/misc-prospector/Prospector",
            "https://robertsspaceindustries.com/en/pledge/ships/misc-razor/Razor",
            "https://robertsspaceindustries.com/en/pledge/ships/misc-razor/Razor-EX",
            "https://robertsspaceindustries.com/en/pledge/ships/misc-razor/Razor-LX",
            "https://robertsspaceindustries.com/en/pledge/ships/misc-starfarer/Starfarer",
            "https://robertsspaceindustries.com/en/pledge/ships/misc-starfarer/Starfarer-Gemini",
            "https://robertsspaceindustries.com/en/pledge/ships/origin-100i/100i",
            "https://robertsspaceindustries.com/en/pledge/ships/origin-125a/125a",
            "https://robertsspaceindustries.com/en/pledge/ships/origin-135c/135c",
            "https://robertsspaceindustries.com/en/pledge/ships/origin-300i/300i",
            "https://robertsspaceindustries.com/en/pledge/ships/origin-315p/315p",
            "https://robertsspaceindustries.com/en/pledge/ships/origin-325a/325a",
            "https://robertsspaceindustries.com/en/pledge/ships/origin-350r/350r",
            "https://robertsspaceindustries.com/en/pledge/ships/origin-400i/400i",
            "https://robertsspaceindustries.com/en/pledge/ships/origin-600i/600i-Explorer",
            "https://robertsspaceindustries.com/en/pledge/ships/origin-600i/600i-Touring",
            "https://robertsspaceindustries.com/en/pledge/ships/origin-890-jump/890-Jump",
            "https://robertsspaceindustries.com/en/pledge/ships/rsi-aurora/Aurora-CL",
            "https://robertsspaceindustries.com/en/pledge/ships/rsi-aurora/Aurora-ES",
            "https://robertsspaceindustries.com/en/pledge/ships/rsi-aurora/Aurora-LN",
            "https://robertsspaceindustries.com/en/pledge/ships/rsi-aurora/Aurora-MR",
            "https://robertsspaceindustries.com/en/pledge/ships/rsi-constellation/Constellation-Andromeda",
            "https://robertsspaceindustries.com/en/pledge/ships/rsi-constellation/Constellation-Aquila",
            "https://robertsspaceindustries.com/en/pledge/ships/rsi-constellation/Constellation-Phoenix",
            "https://robertsspaceindustries.com/en/pledge/ships/rsi-constellation/Constellation-Taurus",
            "https://robertsspaceindustries.com/en/pledge/ships/rsi-mantis/Mantis"
        ]
        
        # Results storage
        self.ship_data = {}
        self.manufacturer_data = {}
        self.discovered_urls = set()
        self.working_urls = []
        
    async def fetch_with_retry(self, session, url, retries=3, delay=1):
        """Fetch a URL with retry logic"""
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        
        for attempt in range(retries):
            try:
                async with session.get(url, headers=headers, timeout=30) as response:
                    if response.status == 200:
                        html = await response.text()
                        return html, response.status
                    elif response.status == 404:
                        return None, 404
                    else:
                        print(f"⚠️ HTTP {response.status} for {url}")
                        return None, response.status
            except Exception as e:
                if attempt < retries - 1:
                    print(f"⚠️ Attempt {attempt + 1} failed for {url}: {e}")
                    await asyncio.sleep(delay * (2 ** attempt))  # Exponential backoff
                else:
                    print(f"❌ Failed to fetch {url}: {e}")
                    return None, 0
        
        return None, 0
    
    def extract_ship_data(self, html, url):
        """Extract comprehensive ship data from HTML"""
        soup = BeautifulSoup(html, 'html.parser')
        
        ship_data = {
            "url": url,
            "name": "",
            "manufacturer": "",
            "price": "",
            "images": [],
            "description": "",
            "specifications": {},
            "gallery_urls": [],
            "variant": ""
        }
        
        # Extract ship name
        title_elem = soup.find('h1') or soup.find('title')
        if title_elem:
            ship_data["name"] = title_elem.get_text().strip()
        
        # Extract price
        price_selectors = [
            '.price', '.pledge-price', '[class*="price"]', 
            '[data-price]', '.cost', '.amount'
        ]
        for selector in price_selectors:
            price_elem = soup.select_one(selector)
            if price_elem:
                price_text = price_elem.get_text().strip()
                if '$' in price_text or 'USD' in price_text:
                    ship_data["price"] = price_text
                    break
        
        # Extract description
        desc_selectors = [
            '.description', '.ship-description', '[class*="description"]',
            '.overview', '.summary', 'p'
        ]
        for selector in desc_selectors:
            desc_elem = soup.select_one(selector)
            if desc_elem and len(desc_elem.get_text().strip()) > 50:
                ship_data["description"] = desc_elem.get_text().strip()[:500] + "..."
                break
        
        # Extract images
        img_tags = soup.find_all('img')
        for img in img_tags:
            src = img.get('src') or img.get('data-src') or img.get('data-lazy-src')
            if src:
                if src.startswith('/'):
                    src = urljoin(self.base_url, src)
                
                # Filter for ship-related images
                if any(keyword in src.lower() for keyword in ['ship', 'pledge', 'holoview', 'gallery']):
                    ship_data["images"].append(src)
        
        # Remove duplicates
        ship_data["images"] = list(set(ship_data["images"]))
        
        # Extract manufacturer and variant from URL
        url_parts = url.split('/')
        if len(url_parts) >= 6:
            manufacturer_ship = url_parts[5]  # e.g., "drake-dragonfly"
            variant = url_parts[6] if len(url_parts) > 6 else ""  # e.g., "Dragonfly-Black"
            
            if '-' in manufacturer_ship:
                manufacturer, ship_family = manufacturer_ship.split('-', 1)
                ship_data["manufacturer"] = manufacturer.title()
                ship_data["variant"] = variant
        
        return ship_data
    
    def extract_manufacturer_data(self, html, manufacturer_id):
        """Extract manufacturer information and ship links"""
        soup = BeautifulSoup(html, 'html.parser')
        
        manufacturer_data = {
            "manufacturer_id": manufacturer_id,
            "ships": [],
            "ship_urls": []
        }
        
        # Find all links to individual ships
        ship_links = soup.find_all('a', href=True)
        for link in ship_links:
            href = link.get('href')
            if href and '/pledge/ships/' in href:
                full_url = urljoin(self.base_url, href)
                manufacturer_data["ship_urls"].append(full_url)
        
        # Remove duplicates
        manufacturer_data["ship_urls"] = list(set(manufacturer_data["ship_urls"]))
        
        return manufacturer_data
    
    async def scrape_manufacturer_pages(self):
        """Scrape all manufacturer pages to discover ships"""
        print("🏭 Scraping manufacturer pages...")
        
        async with aiohttp.ClientSession() as session:
            tasks = []
            
            for manufacturer_id in self.manufacturer_ids:
                url = f"{self.base_url}/en/pledge/ships?sale=true&manufacturerId={manufacturer_id}&sortField=name&sortDirection=asc"
                task = self.scrape_manufacturer_page(session, url, manufacturer_id)
                tasks.append(task)
            
            # Run all manufacturer scraping in parallel
            manufacturer_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for result in manufacturer_results:
                if isinstance(result, dict):
                    manufacturer_id = result["manufacturer_id"]
                    self.manufacturer_data[manufacturer_id] = result
                    
                    # Add discovered URLs to our collection
                    self.discovered_urls.update(result["ship_urls"])
    
    async def scrape_manufacturer_page(self, session, url, manufacturer_id):
        """Scrape a single manufacturer page"""
        print(f"🔍 Scraping manufacturer {manufacturer_id}...")
        
        html, status = await self.fetch_with_retry(session, url)
        
        if html and status == 200:
            manufacturer_data = self.extract_manufacturer_data(html, manufacturer_id)
            print(f"✅ Manufacturer {manufacturer_id}: {len(manufacturer_data['ship_urls'])} ships")
            return manufacturer_data
        else:
            print(f"❌ Failed to scrape manufacturer {manufacturer_id}: HTTP {status}")
            return None
    
    async def scrape_individual_ships(self):
        """Scrape individual ship pages for detailed data"""
        print(f"\n🚀 Scraping individual ship pages...")
        
        # Combine discovered URLs with known working URLs
        all_ship_urls = list(self.discovered_urls) + self.discovered_ship_urls
        all_ship_urls = list(set(all_ship_urls))  # Remove duplicates
        
        print(f"📊 Total ship URLs to scrape: {len(all_ship_urls)}")
        
        async with aiohttp.ClientSession() as session:
            # Process ships in batches to avoid overwhelming the server
            batch_size = 10
            successful_ships = 0
            
            for i in range(0, len(all_ship_urls), batch_size):
                batch = all_ship_urls[i:i+batch_size]
                print(f"🔄 Processing batch {i//batch_size + 1} ({len(batch)} ships)...")
                
                tasks = []
                for url in batch:
                    task = self.scrape_ship_page(session, url)
                    tasks.append(task)
                
                # Process batch
                batch_results = await asyncio.gather(*tasks, return_exceptions=True)
                
                for result in batch_results:
                    if isinstance(result, dict) and result.get("name"):
                        successful_ships += 1
                        ship_key = f"{result.get('manufacturer', 'Unknown')}-{result.get('variant', 'Unknown')}"
                        self.ship_data[ship_key] = result
                
                # Rate limiting - wait between batches
                if i + batch_size < len(all_ship_urls):
                    print(f"⏳ Waiting 2 seconds before next batch...")
                    await asyncio.sleep(2)
        
        print(f"✅ Successfully scraped {successful_ships} ships")
    
    async def scrape_ship_page(self, session, url):
        """Scrape a single ship page"""
        html, status = await self.fetch_with_retry(session, url)
        
        if html and status == 200:
            ship_data = self.extract_ship_data(html, url)
            if ship_data["name"]:
                print(f"✅ {ship_data['name']} - {ship_data.get('price', 'No price')}")
                return ship_data
            else:
                print(f"⚠️ No data extracted from {url}")
                return None
        elif status == 404:
            print(f"❌ Ship not found: {url}")
            return None
        else:
            print(f"❌ Failed to fetch {url}: HTTP {status}")
            return None
    
    def save_results(self):
        """Save all scraped data"""
        print("\n💾 Saving results...")
        
        # Save comprehensive ship data
        with open('rsi_ship_database.json', 'w') as f:
            json.dump({
                "ships": self.ship_data,
                "manufacturers": self.manufacturer_data,
                "discovered_urls": list(self.discovered_urls),
                "scrape_timestamp": int(time.time()),
                "total_ships": len(self.ship_data),
                "total_manufacturers": len(self.manufacturer_data)
            }, f, indent=2)
        
        # Save ship URLs for bot usage
        working_ship_urls = []
        for ship_data in self.ship_data.values():
            working_ship_urls.append(ship_data["url"])
        
        with open('working_ship_urls.txt', 'w') as f:
            for url in sorted(working_ship_urls):
                f.write(url + '\n')
        
        # Save manufacturer data
        with open('manufacturer_ship_urls.txt', 'w') as f:
            for manufacturer_id, data in self.manufacturer_data.items():
                f.write(f"# Manufacturer {manufacturer_id}\n")
                for url in data["ship_urls"]:
                    f.write(url + '\n')
                f.write('\n')
        
        print(f"✅ Saved {len(self.ship_data)} ships to rsi_ship_database.json")
        print(f"✅ Saved {len(working_ship_urls)} working URLs to working_ship_urls.txt")
        print(f"✅ Saved manufacturer data to manufacturer_ship_urls.txt")
    
    async def run_comprehensive_scrape(self):
        """Run the complete scraping process"""
        print("🚀 Starting comprehensive RSI pledge store scrape...")
        start_time = time.time()
        
        # Step 1: Scrape manufacturer pages to discover ships
        await self.scrape_manufacturer_pages()
        
        # Step 2: Scrape individual ship pages for detailed data
        await self.scrape_individual_ships()
        
        # Step 3: Save all results
        self.save_results()
        
        duration = time.time() - start_time
        print(f"\n🎯 Comprehensive scrape complete!")
        print(f"⏱️ Duration: {duration:.1f} seconds")
        print(f"📊 Results: {len(self.ship_data)} ships, {len(self.manufacturer_data)} manufacturers")
        print(f"🔗 Total URLs discovered: {len(self.discovered_urls)}")
        
        return self.ship_data

async def main():
    scraper = ComprehensiveRSIScraper()
    await scraper.run_comprehensive_scrape()

if __name__ == "__main__":
    asyncio.run(main())