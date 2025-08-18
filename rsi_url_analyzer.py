#!/usr/bin/env python3
"""
RSI Pledge Store URL Analysis Tool
Uses AI to comprehensively analyze RSI pledge store structure and find all working URLs.
"""

import os
import sys
import asyncio
import aiohttp
import json
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import anthropic
from openai import OpenAI

# Initialize AI clients
anthropic_client = anthropic.Anthropic(api_key=os.environ.get('ANTHROPIC_API_KEY'))
openai_client = OpenAI(api_key=os.environ.get('OPENAI_API_KEY'))

class RSIURLAnalyzer:
    def __init__(self):
        self.base_url = "https://robertsspaceindustries.com"
        self.discovered_urls = set()
        self.working_urls = []
        self.ship_urls = []
        self.vehicle_urls = []
        self.paint_urls = []
        
    async def analyze_with_ai(self, html_content, url):
        """Use AI to analyze HTML and find all pledge store URLs"""
        try:
            # Use Anthropic to analyze the HTML structure
            prompt = f"""
            Analyze this HTML content from {url} and extract:
            1. ALL ship pledge URLs (individual ship pages)
            2. ALL vehicle pledge URLs
            3. ALL paint/skin URLs
            4. ALL manufacturer/category URLs
            5. ALL pagination URLs
            6. The complete URL structure pattern for RSI pledge store
            
            Look for:
            - <a> tags with href containing "pledge", "ships", "vehicles", "paints", "skins"
            - Data attributes that might contain URLs
            - JavaScript variables with URL patterns
            - Any hidden or dynamic URL patterns
            
            Return a JSON response with:
            {{
                "ship_urls": ["url1", "url2", ...],
                "vehicle_urls": ["url1", "url2", ...],
                "paint_urls": ["url1", "url2", ...],
                "category_urls": ["url1", "url2", ...],
                "pagination_urls": ["url1", "url2", ...],
                "url_patterns": ["pattern1", "pattern2", ...],
                "analysis": "detailed analysis of URL structure"
            }}
            
            HTML Content:
            {html_content[:50000]}...
            """
            
            response = anthropic_client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=4000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            # Try to parse JSON response
            try:
                result = json.loads(response.content[0].text)
                return result
            except json.JSONDecodeError:
                # If not JSON, extract URLs manually
                return self._extract_urls_from_text(response.content[0].text)
                
        except Exception as e:
            print(f"❌ AI analysis failed: {e}")
            return None
    
    def _extract_urls_from_text(self, text):
        """Extract URLs from AI response text"""
        import re
        
        urls = re.findall(r'https?://[^\s<>"]+', text)
        
        result = {
            "ship_urls": [url for url in urls if any(keyword in url.lower() for keyword in ['ship', 'pledge', 'standalone'])],
            "vehicle_urls": [url for url in urls if 'vehicle' in url.lower()],
            "paint_urls": [url for url in urls if any(keyword in url.lower() for keyword in ['paint', 'skin', 'livery'])],
            "category_urls": [],
            "pagination_urls": [],
            "url_patterns": [],
            "analysis": "Extracted URLs from text response"
        }
        
        return result
    
    async def fetch_and_analyze_page(self, url):
        """Fetch a page and analyze it with AI"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=30) as response:
                    if response.status == 200:
                        html = await response.text()
                        print(f"✅ Fetched {url} ({len(html)} bytes)")
                        
                        # Analyze with AI
                        ai_result = await self.analyze_with_ai(html, url)
                        
                        # Also do manual parsing
                        manual_result = self._manual_url_extraction(html, url)
                        
                        # Combine results
                        combined = self._combine_results(ai_result, manual_result)
                        return combined
                    else:
                        print(f"❌ Failed to fetch {url}: {response.status}")
                        return None
        except Exception as e:
            print(f"❌ Error fetching {url}: {e}")
            return None
    
    def _manual_url_extraction(self, html, base_url):
        """Manual URL extraction using BeautifulSoup"""
        soup = BeautifulSoup(html, 'html.parser')
        
        # Find all links
        links = soup.find_all('a', href=True)
        
        ship_urls = []
        vehicle_urls = []
        paint_urls = []
        category_urls = []
        
        for link in links:
            href = link.get('href')
            if href:
                full_url = urljoin(base_url, href)
                
                # Categorize URLs
                href_lower = href.lower()
                if any(keyword in href_lower for keyword in ['ship', 'pledge', 'skus']):
                    if 'standalone' in href_lower or '/pledge/' in href_lower:
                        ship_urls.append(full_url)
                elif 'vehicle' in href_lower:
                    vehicle_urls.append(full_url)
                elif any(keyword in href_lower for keyword in ['paint', 'skin', 'livery']):
                    paint_urls.append(full_url)
                elif any(keyword in href_lower for keyword in ['browse', 'category', 'manufacturer']):
                    category_urls.append(full_url)
        
        # Look for data attributes and script tags
        script_urls = self._extract_urls_from_scripts(soup)
        
        return {
            "ship_urls": list(set(ship_urls)),
            "vehicle_urls": list(set(vehicle_urls)),
            "paint_urls": list(set(paint_urls)),
            "category_urls": list(set(category_urls)),
            "script_urls": script_urls,
            "total_links": len(links)
        }
    
    def _extract_urls_from_scripts(self, soup):
        """Extract URLs from JavaScript in script tags"""
        urls = []
        scripts = soup.find_all('script')
        
        for script in scripts:
            if script.string:
                # Look for URL patterns in JavaScript
                import re
                js_urls = re.findall(r'["\']([^"\']*(?:pledge|ship|vehicle|paint)[^"\']*)["\']', script.string)
                for url in js_urls:
                    if url.startswith('/') or url.startswith('http'):
                        urls.append(url)
        
        return urls
    
    def _combine_results(self, ai_result, manual_result):
        """Combine AI and manual extraction results"""
        if not ai_result:
            return manual_result
        
        combined = {
            "ship_urls": list(set((ai_result.get("ship_urls", []) + manual_result.get("ship_urls", [])))),
            "vehicle_urls": list(set((ai_result.get("vehicle_urls", []) + manual_result.get("vehicle_urls", [])))),
            "paint_urls": list(set((ai_result.get("paint_urls", []) + manual_result.get("paint_urls", [])))),
            "category_urls": list(set((ai_result.get("category_urls", []) + manual_result.get("category_urls", [])))),
            "ai_analysis": ai_result.get("analysis", ""),
            "manual_stats": manual_result
        }
        
        return combined
    
    async def comprehensive_analysis(self):
        """Perform comprehensive analysis of RSI pledge store"""
        print("🚀 Starting comprehensive RSI pledge store analysis...")
        
        # Primary URLs to analyze
        primary_urls = [
            "https://robertsspaceindustries.com/en/pledge/ships",
            "https://robertsspaceindustries.com/en/store/pledge/browse/extras/standalone-ships",
            "https://robertsspaceindustries.com/en/pledge",
            "https://robertsspaceindustries.com/en/store/pledge/browse",
            "https://robertsspaceindustries.com/en/store/pledge/browse/merchandise"
        ]
        
        all_results = {}
        
        # Analyze each primary URL
        for url in primary_urls:
            print(f"\n📋 Analyzing: {url}")
            result = await self.fetch_and_analyze_page(url)
            if result:
                all_results[url] = result
                
                # Add discovered URLs to our sets
                self.ship_urls.extend(result.get("ship_urls", []))
                self.vehicle_urls.extend(result.get("vehicle_urls", []))
                self.paint_urls.extend(result.get("paint_urls", []))
        
        # Remove duplicates
        self.ship_urls = list(set(self.ship_urls))
        self.vehicle_urls = list(set(self.vehicle_urls))
        self.paint_urls = list(set(self.paint_urls))
        
        print(f"\n✅ Analysis complete!")
        print(f"📊 Found {len(self.ship_urls)} ship URLs")
        print(f"📊 Found {len(self.vehicle_urls)} vehicle URLs")
        print(f"📊 Found {len(self.paint_urls)} paint URLs")
        
        # Save results
        self._save_results(all_results)
        
        return all_results
    
    def _save_results(self, results):
        """Save analysis results to files"""
        # Save comprehensive results
        with open('rsi_url_analysis.json', 'w') as f:
            json.dump({
                "ship_urls": self.ship_urls,
                "vehicle_urls": self.vehicle_urls,
                "paint_urls": self.paint_urls,
                "detailed_analysis": results
            }, f, indent=2)
        
        # Save individual URL lists
        with open('ship_urls.txt', 'w') as f:
            for url in self.ship_urls:
                f.write(url + '\n')
        
        with open('vehicle_urls.txt', 'w') as f:
            for url in self.vehicle_urls:
                f.write(url + '\n')
        
        with open('paint_urls.txt', 'w') as f:
            for url in self.paint_urls:
                f.write(url + '\n')
        
        print("💾 Results saved to rsi_url_analysis.json, ship_urls.txt, vehicle_urls.txt, paint_urls.txt")

async def main():
    analyzer = RSIURLAnalyzer()
    await analyzer.comprehensive_analysis()

if __name__ == "__main__":
    asyncio.run(main())