#!/usr/bin/env python3
"""
Comprehensive RSI Pledge Store Analysis using OpenAI and GitHub resources
"""

import os
import sys
import asyncio
import aiohttp
import json
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import openai
import re

class ComprehensiveRSIAnalyzer:
    def __init__(self):
        self.base_url = "https://robertsspaceindustries.com"
        self.openai_client = openai.OpenAI(api_key=os.environ.get('OPENAI_API_KEY'))
        
        # Known working URL patterns from research
        self.known_urls = [
            "https://robertsspaceindustries.com/en/pledge/ships",
            "https://robertsspaceindustries.com/en/pledge/ships?sale=true&manufacturerId=5&sortField=name&sortDirection=asc",
            "https://robertsspaceindustries.com/en/store/pledge/browse/extras/standalone-ships", 
            "https://robertsspaceindustries.com/en/pledge",
            "https://robertsspaceindustries.com/en/store/pledge/browse",
            "https://robertsspaceindustries.com/en/store/pledge/browse/merchandise"
        ]
        
        # Known manufacturer IDs to iterate through
        self.manufacturer_ids = list(range(1, 20))  # Test IDs 1-19
        
        # Known individual ship URL pattern
        self.ship_url_pattern = "https://robertsspaceindustries.com/en/pledge/ships/{manufacturer}-{ship}/{variant}"
        
        # Known ship/vehicle URLs from community sources
        self.community_ship_data = []
        self.discovered_urls = set()
        
    async def use_openai_for_analysis(self, html_content, url):
        """Use OpenAI to analyze HTML and extract pledge store URLs"""
        try:
            # the newest OpenAI model is "gpt-4o" which was released May 13, 2024.
            # do not change this unless explicitly requested by the user
            prompt = f"""
            You are analyzing the HTML from RSI pledge store page: {url}
            
            Extract ALL URLs related to:
            1. Individual ship pledge pages
            2. Vehicle pledge pages  
            3. Paint/skin URLs
            4. Manufacturer categories
            5. Any SKU or product URLs
            
            Look for patterns like:
            - /pledge/ships/[ship-name]
            - /store/pledge/[anything]
            - /pledge/[anything]
            - Any URLs containing "sku", "ship", "vehicle", "paint", "standalone"
            
            Return JSON with categorized URLs. Include the complete URL structure you can find.
            
            HTML (first 30000 chars):
            {html_content[:30000]}
            """
            
            response = self.openai_client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "You are an expert web scraper analyzing RSI pledge store structure."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"},
                max_tokens=4000,
                temperature=0.1
            )
            
            result = json.loads(response.choices[0].message.content)
            return result
            
        except Exception as e:
            print(f"❌ OpenAI analysis failed: {e}")
            return None
    
    async def fetch_page(self, url):
        """Fetch a page with proper headers"""
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as session:
                async with session.get(url, headers=headers) as response:
                    if response.status == 200:
                        html = await response.text()
                        print(f"✅ Fetched {url} ({len(html)} chars)")
                        return html
                    else:
                        print(f"❌ HTTP {response.status} for {url}")
                        return None
        except Exception as e:
            print(f"❌ Error fetching {url}: {e}")
            return None
    
    def extract_urls_from_html(self, html, base_url):
        """Manual URL extraction from HTML"""
        soup = BeautifulSoup(html, 'html.parser')
        urls = {
            "ship_urls": [],
            "vehicle_urls": [],
            "paint_urls": [],
            "category_urls": [],
            "sku_urls": []
        }
        
        # Find all links
        for link in soup.find_all('a', href=True):
            href = link.get('href')
            if href:
                full_url = urljoin(base_url, href)
                href_lower = href.lower()
                
                # Categorize URLs
                if any(pattern in href_lower for pattern in ['/pledge/ships/', '/store/pledge/', '/pledge/']):
                    if any(ship_word in href_lower for ship_word in ['ship', 'vehicle', 'standalone']):
                        urls["ship_urls"].append(full_url)
                    elif 'paint' in href_lower or 'skin' in href_lower or 'livery' in href_lower:
                        urls["paint_urls"].append(full_url)
                    elif 'sku' in href_lower:
                        urls["sku_urls"].append(full_url)
                    elif any(cat in href_lower for cat in ['browse', 'category', 'manufacturer']):
                        urls["category_urls"].append(full_url)
        
        # Look for JavaScript URLs
        for script in soup.find_all('script'):
            if script.string:
                # Extract URLs from JavaScript
                js_urls = re.findall(r'["\']([^"\']*(?:pledge|ship|vehicle|sku)[^"\']*)["\']', script.string)
                for js_url in js_urls:
                    if js_url.startswith('/') or js_url.startswith('http'):
                        full_js_url = urljoin(base_url, js_url)
                        if 'ship' in js_url.lower() or 'vehicle' in js_url.lower():
                            urls["ship_urls"].append(full_js_url)
        
        # Remove duplicates
        for key in urls:
            urls[key] = list(set(urls[key]))
        
        return urls
    
    def load_community_ship_list(self):
        """Load known ship list from community sources with proper URL patterns"""
        # Known ship data with manufacturer and variants
        known_ships = [
            # Drake ships (manufacturerId likely 5 based on user input)
            ("drake", "dragonfly", ["Dragonfly-Black", "Dragonfly-Yellow"]),
            ("drake", "cutlass", ["Cutlass-Black", "Cutlass-Blue", "Cutlass-Red"]),
            ("drake", "caterpillar", ["Caterpillar"]),
            ("drake", "buccaneer", ["Buccaneer"]),
            ("drake", "herald", ["Herald"]),
            ("drake", "corsair", ["Corsair"]),
            
            # Origin ships
            ("origin", "100i", ["100i"]),
            ("origin", "125a", ["125a"]),
            ("origin", "135c", ["135c"]),
            ("origin", "300i", ["300i"]),
            ("origin", "315p", ["315p"]),
            ("origin", "325a", ["325a"]),
            ("origin", "350r", ["350r"]),
            ("origin", "400i", ["400i"]),
            ("origin", "600i", ["600i-Explorer", "600i-Touring"]),
            ("origin", "890-jump", ["890-Jump"]),
            
            # RSI ships
            ("rsi", "aurora", ["Aurora-CL", "Aurora-ES", "Aurora-LN", "Aurora-MR"]),
            ("rsi", "constellation", ["Constellation-Andromeda", "Constellation-Aquila", "Constellation-Phoenix", "Constellation-Taurus"]),
            ("rsi", "mantis", ["Mantis"]),
            
            # Anvil ships
            ("anvil", "hornet", ["F7C-Hornet", "F7C-S-Hornet-Ghost", "F7C-R-Hornet-Tracker", "F7A-Hornet", "Super-Hornet"]),
            ("anvil", "gladiator", ["Gladiator"]),
            ("anvil", "hawk", ["Hawk"]),
            ("anvil", "hurricane", ["Hurricane"]),
            ("anvil", "valkyrie", ["Valkyrie"]),
            ("anvil", "carrack", ["Carrack"]),
            
            # Aegis ships
            ("aegis", "avenger", ["Avenger-Stalker", "Avenger-Titan", "Avenger-Warlock"]),
            ("aegis", "sabre", ["Sabre", "Sabre-Comet", "Sabre-Raven"]),
            ("aegis", "vanguard", ["Vanguard-Harbinger", "Vanguard-Sentinel", "Vanguard-Warden"]),
            ("aegis", "eclipse", ["Eclipse"]),
            ("aegis", "hammerhead", ["Hammerhead"]),
            ("aegis", "reclaimer", ["Reclaimer"]),
            ("aegis", "redeemer", ["Redeemer"]),
            
            # Misc ships
            ("misc", "freelancer", ["Freelancer", "Freelancer-DUR", "Freelancer-MAX", "Freelancer-MIS"]),
            ("misc", "prospector", ["Prospector"]),
            ("misc", "starfarer", ["Starfarer", "Starfarer-Gemini"]),
            ("misc", "hull", ["Hull-A", "Hull-B", "Hull-C", "Hull-D", "Hull-E"]),
            ("misc", "razor", ["Razor", "Razor-EX", "Razor-LX"]),
            
            # Crusader ships
            ("crusader", "hercules", ["A2-Hercules", "C2-Hercules", "M2-Hercules"]),
            ("crusader", "mercury", ["Mercury-Star-Runner"]),
            ("crusader", "ares", ["Ares-Inferno", "Ares-Ion"]),
        ]
        
        # Generate URLs using the discovered pattern
        ship_urls = []
        for manufacturer, ship_family, variants in known_ships:
            for variant in variants:
                # Use the pattern from user input: /en/pledge/ships/{manufacturer}-{ship}/{variant}
                url = f"https://robertsspaceindustries.com/en/pledge/ships/{manufacturer}-{ship_family}/{variant}"
                ship_urls.append(url)
        
        return ship_urls
    
    async def test_manufacturer_ids(self):
        """Test different manufacturer IDs to find all manufacturers"""
        manufacturer_data = {}
        
        for manufacturer_id in self.manufacturer_ids:
            url = f"https://robertsspaceindustries.com/en/pledge/ships?sale=true&manufacturerId={manufacturer_id}&sortField=name&sortDirection=asc"
            print(f"🔍 Testing manufacturer ID {manufacturer_id}...")
            
            html = await self.fetch_page(url)
            if html and "no ships found" not in html.lower() and len(html) > 10000:  # Basic check for content
                print(f"✅ Manufacturer ID {manufacturer_id} has content")
                
                # Extract manufacturer info using AI
                ai_result = await self.use_openai_for_analysis(html, url)
                manual_result = self.extract_urls_from_html(html, url)
                
                manufacturer_data[manufacturer_id] = {
                    "url": url,
                    "ai_analysis": ai_result,
                    "manual_extraction": manual_result,
                    "html_size": len(html)
                }
            else:
                print(f"❌ Manufacturer ID {manufacturer_id} - no content")
        
        return manufacturer_data
    
    async def comprehensive_analysis(self):
        """Perform comprehensive analysis"""
        print("🚀 Starting comprehensive RSI pledge store analysis...")
        
        all_results = {}
        combined_urls = {
            "ship_urls": set(),
            "vehicle_urls": set(), 
            "paint_urls": set(),
            "category_urls": set(),
            "sku_urls": set()
        }
        
        # Step 1: Test manufacturer IDs to find all active manufacturers
        print("\n🏭 Testing manufacturer IDs...")
        manufacturer_data = await self.test_manufacturer_ids()
        all_results["manufacturer_analysis"] = manufacturer_data
        
        # Step 2: Analyze known working URLs
        for url in self.known_urls:
            print(f"\n📋 Analyzing: {url}")
            html = await self.fetch_page(url)
            
            if html:
                # OpenAI analysis
                ai_result = await self.use_openai_for_analysis(html, url)
                
                # Manual extraction
                manual_result = self.extract_urls_from_html(html, url)
                
                # Combine results
                page_result = {
                    "ai_analysis": ai_result,
                    "manual_extraction": manual_result,
                    "html_size": len(html)
                }
                
                all_results[url] = page_result
                
                # Add URLs to combined set
                if ai_result:
                    for key in combined_urls:
                        if key in ai_result:
                            combined_urls[key].update(ai_result[key])
                
                for key in combined_urls:
                    if key in manual_result:
                        combined_urls[key].update(manual_result[key])
        
        # Step 3: Add manufacturer-specific URLs from successful manufacturer IDs
        for manufacturer_id, data in manufacturer_data.items():
            if data.get("ai_analysis"):
                for key in combined_urls:
                    if key in data["ai_analysis"]:
                        combined_urls[key].update(data["ai_analysis"][key])
            
            for key in combined_urls:
                if key in data["manual_extraction"]:
                    combined_urls[key].update(data["manual_extraction"][key])
        
        # Step 4: Add community-known ship URLs
        community_ships = self.load_community_ship_list()
        combined_urls["ship_urls"].update(community_ships)
        
        print(f"\n✅ Analysis complete!")
        print(f"📊 Found {len(combined_urls['ship_urls'])} ship URLs")
        print(f"📊 Found {len(combined_urls['vehicle_urls'])} vehicle URLs")
        print(f"📊 Found {len(combined_urls['paint_urls'])} paint URLs")
        print(f"📊 Found {len(combined_urls['category_urls'])} category URLs")
        print(f"📊 Found {len(combined_urls['sku_urls'])} SKU URLs")
        
        # Convert sets to lists for JSON serialization
        final_urls = {}
        for key, url_set in combined_urls.items():
            final_urls[key] = list(url_set)
        
        # Save comprehensive results
        comprehensive_results = {
            "summary": final_urls,
            "detailed_analysis": all_results,
            "total_unique_urls": sum(len(urls) for urls in final_urls.values())
        }
        
        with open('comprehensive_rsi_analysis.json', 'w') as f:
            json.dump(comprehensive_results, f, indent=2)
        
        # Save individual URL files
        for category, urls in final_urls.items():
            filename = f"{category}.txt"
            with open(filename, 'w') as f:
                for url in sorted(urls):
                    f.write(url + '\n')
            print(f"💾 Saved {len(urls)} URLs to {filename}")
        
        return comprehensive_results

async def main():
    analyzer = ComprehensiveRSIAnalyzer()
    results = await analyzer.comprehensive_analysis()
    
    print(f"\n🎯 Total analysis complete:")
    print(f"📈 {results['total_unique_urls']} unique URLs discovered")
    print(f"💾 Results saved to comprehensive_rsi_analysis.json")

if __name__ == "__main__":
    asyncio.run(main())