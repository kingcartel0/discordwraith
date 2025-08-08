import requests
import aiohttp
import asyncio
import json
import re
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import trafilatura
import time

class DiscordStoreScraper:
    def __init__(self):
        self.session = None
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }

    async def init_session(self):
        """Initialize async session"""
        self.session = aiohttp.ClientSession(headers=self.headers)

    async def close_session(self):
        """Close async session"""
        if self.session:
            await self.session.close()

    async def scrape_discord_shop(self):
        """Scrape Discord Nitro shop for collectibles"""
        try:
            # Main Discord Nitro shop URL
            shop_url = "https://discord.com/shop"
            
            print(f"🛒 Scraping Discord Shop: {shop_url}")
            
            # Get the main shop page
            async with self.session.get(shop_url) as response:
                if response.status == 200:
                    html_content = await response.text()
                    
                    # Use trafilatura to extract clean content
                    clean_text = trafilatura.extract(html_content)
                    
                    # Parse HTML for structured data
                    soup = BeautifulSoup(html_content, 'html.parser')
                    
                    # Look for product cards, images, and metadata
                    products = self.extract_shop_products(soup)
                    
                    return {
                        'url': shop_url,
                        'status': 'success',
                        'products': products,
                        'raw_text': clean_text[:1000] if clean_text else None
                    }
                else:
                    print(f"❌ Failed to access shop: {response.status}")
                    return {'url': shop_url, 'status': 'failed', 'error': f"HTTP {response.status}"}
                    
        except Exception as e:
            print(f"❌ Error scraping Discord shop: {e}")
            return {'url': shop_url, 'status': 'error', 'error': str(e)}

    async def scrape_nitro_collectibles(self):
        """Scrape Discord Nitro collectibles page"""
        try:
            # Discord Nitro collectibles URL
            collectibles_url = "https://discord.com/nitro#collectibles"
            
            print(f"💎 Scraping Nitro Collectibles: {collectibles_url}")
            
            async with self.session.get(collectibles_url) as response:
                if response.status == 200:
                    html_content = await response.text()
                    
                    # Extract clean text content
                    clean_text = trafilatura.extract(html_content)
                    
                    # Parse for structured data
                    soup = BeautifulSoup(html_content, 'html.parser')
                    
                    # Extract collectible items
                    collectibles = self.extract_collectibles(soup)
                    
                    return {
                        'url': collectibles_url,
                        'status': 'success',
                        'collectibles': collectibles,
                        'raw_text': clean_text[:1000] if clean_text else None
                    }
                else:
                    print(f"❌ Failed to access collectibles: {response.status}")
                    return {'url': collectibles_url, 'status': 'failed', 'error': f"HTTP {response.status}"}
                    
        except Exception as e:
            print(f"❌ Error scraping collectibles: {e}")
            return {'url': collectibles_url, 'status': 'error', 'error': str(e)}

    async def scrape_discord_avatar_decorations(self):
        """Scrape Discord avatar decorations page"""
        try:
            # Try multiple potential URLs for avatar decorations
            decoration_urls = [
                "https://discord.com/avatar-decorations",
                "https://discord.com/nitro/avatar-decorations",
                "https://support.discord.com/hc/en-us/articles/13410113109911-Avatar-Decorations"
            ]
            
            results = []
            
            for url in decoration_urls:
                print(f"🎭 Scraping Avatar Decorations: {url}")
                
                try:
                    async with self.session.get(url) as response:
                        if response.status == 200:
                            html_content = await response.text()
                            clean_text = trafilatura.extract(html_content)
                            soup = BeautifulSoup(html_content, 'html.parser')
                            
                            decorations = self.extract_avatar_decorations(soup)
                            
                            results.append({
                                'url': url,
                                'status': 'success',
                                'decorations': decorations,
                                'raw_text': clean_text[:1000] if clean_text else None
                            })
                        else:
                            results.append({
                                'url': url,
                                'status': 'failed',
                                'error': f"HTTP {response.status}"
                            })
                            
                except Exception as e:
                    results.append({
                        'url': url,
                        'status': 'error',
                        'error': str(e)
                    })
                    
                # Small delay between requests
                await asyncio.sleep(1)
                
            return results
            
        except Exception as e:
            print(f"❌ Error scraping avatar decorations: {e}")
            return [{'status': 'error', 'error': str(e)}]

    def extract_shop_products(self, soup):
        """Extract products from shop page"""
        products = []
        
        # Look for common product selectors
        product_selectors = [
            '.product-card',
            '.shop-item',
            '.collectible-item',
            '[data-testid*="product"]',
            '.nitro-item'
        ]
        
        for selector in product_selectors:
            items = soup.select(selector)
            for item in items:
                product = self.extract_product_info(item)
                if product:
                    products.append(product)
        
        # Also look for images with specific patterns
        images = soup.find_all('img')
        for img in images:
            src = img.get('src', '')
            alt = img.get('alt', '')
            
            # Check if it's a product image
            if any(keyword in src.lower() or keyword in alt.lower() for keyword in 
                   ['nameplate', 'decoration', 'avatar', 'profile', 'badge', 'collectible']):
                products.append({
                    'type': 'image',
                    'url': src,
                    'alt': alt,
                    'description': alt
                })
        
        return products

    def extract_collectibles(self, soup):
        """Extract collectible items from page"""
        collectibles = []
        
        # Look for collectible-specific content
        collectible_selectors = [
            '.collectible',
            '.nameplate',
            '.avatar-decoration',
            '.profile-effect'
        ]
        
        for selector in collectible_selectors:
            items = soup.select(selector)
            for item in items:
                collectible = self.extract_product_info(item)
                if collectible:
                    collectibles.append(collectible)
        
        return collectibles

    def extract_avatar_decorations(self, soup):
        """Extract avatar decoration information"""
        decorations = []
        
        # Look for decoration images and descriptions
        images = soup.find_all('img')
        for img in images:
            src = img.get('src', '')
            alt = img.get('alt', '')
            
            if any(keyword in alt.lower() for keyword in ['decoration', 'avatar', 'frame']):
                decorations.append({
                    'type': 'avatar_decoration',
                    'image_url': src,
                    'description': alt,
                    'alt_text': alt
                })
        
        # Look for text describing decorations
        text_elements = soup.find_all(['p', 'div', 'span'], string=re.compile(r'decoration|nameplate|avatar', re.I))
        for element in text_elements:
            text = element.get_text().strip()
            if len(text) > 10 and len(text) < 200:  # Reasonable description length
                decorations.append({
                    'type': 'description',
                    'text': text
                })
        
        return decorations

    def extract_product_info(self, element):
        """Extract product information from an element"""
        try:
            # Get text content
            text = element.get_text().strip()
            
            # Get images
            images = element.find_all('img')
            image_urls = [img.get('src') for img in images if img.get('src')]
            
            # Get links
            links = element.find_all('a')
            link_urls = [link.get('href') for link in links if link.get('href')]
            
            if text or image_urls:
                return {
                    'text': text,
                    'images': image_urls,
                    'links': link_urls,
                    'html': str(element)[:500]  # First 500 chars of HTML
                }
                
        except Exception as e:
            print(f"Error extracting product info: {e}")
            
        return None

async def main():
    scraper = DiscordStoreScraper()
    await scraper.init_session()
    
    try:
        print("🔍 Starting Discord Store Scraping...")
        
        # Scrape different sections
        shop_data = await scraper.scrape_discord_shop()
        print(f"Shop data: {len(shop_data.get('products', []))} products found")
        
        collectibles_data = await scraper.scrape_nitro_collectibles()
        print(f"Collectibles data: {len(collectibles_data.get('collectibles', []))} items found")
        
        decorations_data = await scraper.scrape_discord_avatar_decorations()
        print(f"Decorations data: {len(decorations_data)} pages scraped")
        
        # Combine results
        all_data = {
            'timestamp': time.time(),
            'shop': shop_data,
            'collectibles': collectibles_data,
            'avatar_decorations': decorations_data
        }
        
        # Save to file
        with open('discord_store_data.json', 'w') as f:
            json.dump(all_data, f, indent=2)
        
        print("✅ Discord store scraping completed!")
        print("📁 Results saved to discord_store_data.json")
        
        # Print summary
        print("\n📊 Summary:")
        if shop_data.get('status') == 'success':
            print(f"  Shop products: {len(shop_data.get('products', []))}")
        if collectibles_data.get('status') == 'success':
            print(f"  Collectibles: {len(collectibles_data.get('collectibles', []))}")
        print(f"  Decoration pages: {len([d for d in decorations_data if d.get('status') == 'success'])}")
        
        return all_data
        
    finally:
        await scraper.close_session()

if __name__ == "__main__":
    asyncio.run(main())