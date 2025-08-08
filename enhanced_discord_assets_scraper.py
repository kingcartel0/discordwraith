import requests
import aiohttp
import asyncio
import json
import re
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import trafilatura
import time

class EnhancedDiscordAssetsScraper:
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
        self.found_assets = {
            'nameplates': [],
            'decorations': [],
            'profile_effects': [],
            'badges': [],
            'example_images': []
        }

    async def init_session(self):
        """Initialize async session"""
        self.session = aiohttp.ClientSession(headers=self.headers)

    async def close_session(self):
        """Close async session"""
        if self.session:
            await self.session.close()

    async def scrape_discord_media_sources(self):
        """Scrape Discord's official media and documentation for authentic assets"""
        
        sources = [
            # Discord branding and press kit
            {
                'url': 'https://discord.com/branding',
                'type': 'branding'
            },
            # Discord blog posts about features
            {
                'url': 'https://discord.com/blog',
                'type': 'blog'
            },
            # Discord newsroom
            {
                'url': 'https://discord.com/company',
                'type': 'company'
            },
            # Discord developer documentation
            {
                'url': 'https://discord.com/developers/docs',
                'type': 'developer_docs'
            },
            # Discord help center
            {
                'url': 'https://support.discord.com',
                'type': 'support'
            }
        ]

        results = []
        
        for source in sources:
            print(f"🔍 Scraping {source['type']}: {source['url']}")
            try:
                result = await self.scrape_source(source['url'], source['type'])
                results.append(result)
                await asyncio.sleep(2)  # Respectful delay
            except Exception as e:
                print(f"❌ Error scraping {source['url']}: {e}")
                results.append({'url': source['url'], 'type': source['type'], 'status': 'error', 'error': str(e)})
        
        return results

    async def scrape_source(self, url, source_type):
        """Scrape a specific source for Discord assets"""
        try:
            async with self.session.get(url) as response:
                if response.status == 200:
                    html_content = await response.text()
                    soup = BeautifulSoup(html_content, 'html.parser')
                    
                    # Extract clean text
                    clean_text = trafilatura.extract(html_content)
                    
                    # Find all images
                    images = self.extract_discord_images(soup, url)
                    
                    # Look for specific content about nameplates and decorations
                    content = self.extract_relevant_content(soup, clean_text)
                    
                    return {
                        'url': url,
                        'type': source_type,
                        'status': 'success',
                        'images': images,
                        'content': content,
                        'image_count': len(images)
                    }
                else:
                    return {
                        'url': url,
                        'type': source_type,
                        'status': 'failed',
                        'error': f"HTTP {response.status}"
                    }
        except Exception as e:
            return {
                'url': url,
                'type': source_type,
                'status': 'error',
                'error': str(e)
            }

    def extract_discord_images(self, soup, base_url):
        """Extract Discord-related images"""
        images = []
        
        # Find all img tags
        img_tags = soup.find_all('img')
        
        for img in img_tags:
            src = img.get('src', '')
            alt = img.get('alt', '')
            title = img.get('title', '')
            
            # Make URL absolute
            if src and not src.startswith('http'):
                src = urljoin(base_url, src)
            
            # Check if image might be relevant
            relevant_keywords = [
                'nameplate', 'decoration', 'avatar', 'profile', 'badge', 
                'collectible', 'nitro', 'premium', 'effect', 'frame',
                'discord', 'user', 'customization'
            ]
            
            if src and any(keyword in (src + alt + title).lower() for keyword in relevant_keywords):
                image_info = {
                    'url': src,
                    'alt': alt,
                    'title': title,
                    'type': self.categorize_image(src, alt, title)
                }
                images.append(image_info)
                
                # Add to specific categories
                img_type = image_info['type']
                if img_type in self.found_assets:
                    self.found_assets[img_type].append(image_info)
        
        return images

    def categorize_image(self, src, alt, title):
        """Categorize image based on URL and description"""
        combined_text = (src + alt + title).lower()
        
        if any(word in combined_text for word in ['nameplate', 'name-plate']):
            return 'nameplates'
        elif any(word in combined_text for word in ['decoration', 'decor', 'avatar-decoration']):
            return 'decorations'
        elif any(word in combined_text for word in ['profile-effect', 'effect']):
            return 'profile_effects'
        elif any(word in combined_text for word in ['badge', 'achievement']):
            return 'badges'
        else:
            return 'example_images'

    def extract_relevant_content(self, soup, clean_text):
        """Extract relevant content about Discord customization features"""
        content = []
        
        # Look for paragraphs or divs mentioning customization features
        relevant_keywords = [
            'nameplate', 'decoration', 'avatar', 'profile', 'customization',
            'collectible', 'premium', 'nitro', 'shop', 'purchase'
        ]
        
        # Search in paragraphs
        paragraphs = soup.find_all(['p', 'div', 'span', 'h1', 'h2', 'h3'])
        
        for element in paragraphs:
            text = element.get_text().strip()
            if any(keyword in text.lower() for keyword in relevant_keywords) and len(text) > 20:
                content.append({
                    'type': 'description',
                    'text': text[:500],  # Limit length
                    'tag': element.name
                })
        
        return content

    async def search_discord_asset_examples(self):
        """Search for specific Discord asset examples"""
        
        # Known Discord CDN patterns for different asset types
        cdn_patterns = [
            'https://cdn.discordapp.com/app-assets/',
            'https://cdn.discordapp.com/store-assets/',
            'https://cdn.discordapp.com/attachments/',
            'https://media.discordapp.net/',
        ]
        
        # Search for blog posts about new features
        feature_searches = [
            'discord nameplate announcement',
            'discord avatar decoration launch',
            'discord profile customization',
            'discord nitro collectibles',
            'discord shop items'
        ]
        
        print("🔍 Searching for Discord feature announcements...")
        
        search_results = []
        
        for search_term in feature_searches:
            try:
                # This would typically use a web search API
                # For now, let's simulate finding relevant URLs
                print(f"  Searching: {search_term}")
                
                # Common Discord blog post URLs about features
                potential_urls = [
                    f"https://discord.com/blog/{search_term.replace(' ', '-').replace('discord-', '')}",
                    f"https://support.discord.com/hc/en-us/search?query={search_term.replace(' ', '%20')}"
                ]
                
                for url in potential_urls:
                    try:
                        result = await self.scrape_source(url, 'feature_search')
                        search_results.append(result)
                        await asyncio.sleep(1)
                    except Exception as e:
                        print(f"    Failed to scrape {url}: {e}")
                        
            except Exception as e:
                print(f"❌ Search error for '{search_term}': {e}")
        
        return search_results

    async def find_authentic_discord_examples(self):
        """Find authentic examples from Discord's own sources"""
        
        # Known authentic Discord sources
        authentic_sources = [
            {
                'url': 'https://discord.com/nitro',
                'description': 'Discord Nitro page with feature examples'
            },
            {
                'url': 'https://discord.com/blog/server-shop',
                'description': 'Server Shop announcement'
            },
            {
                'url': 'https://discord.com/blog/avatar-decorations-disxcore',
                'description': 'Avatar decorations announcement'
            },
            {
                'url': 'https://discord.com/blog/profile-themes-remixes',
                'description': 'Profile themes and customization'
            }
        ]
        
        authentic_results = []
        
        for source in authentic_sources:
            print(f"📱 Checking authentic source: {source['description']}")
            try:
                result = await self.scrape_source(source['url'], 'authentic')
                authentic_results.append(result)
                await asyncio.sleep(2)
            except Exception as e:
                print(f"❌ Error with authentic source {source['url']}: {e}")
                authentic_results.append({
                    'url': source['url'],
                    'status': 'error',
                    'error': str(e),
                    'description': source['description']
                })
        
        return authentic_results

async def main():
    scraper = EnhancedDiscordAssetsScraper()
    await scraper.init_session()
    
    try:
        print("🚀 Starting Enhanced Discord Assets Scraping...")
        
        # Scrape multiple sources
        media_results = await scraper.scrape_discord_media_sources()
        search_results = await scraper.search_discord_asset_examples()
        authentic_results = await scraper.find_authentic_discord_examples()
        
        # Combine all results
        all_results = {
            'timestamp': time.time(),
            'summary': {
                'total_sources': len(media_results) + len(search_results) + len(authentic_results),
                'successful_scrapes': len([r for r in media_results + search_results + authentic_results if r.get('status') == 'success']),
                'total_images_found': sum(r.get('image_count', 0) for r in media_results + search_results + authentic_results if r.get('image_count')),
                'assets_by_category': {k: len(v) for k, v in scraper.found_assets.items()}
            },
            'media_sources': media_results,
            'search_results': search_results,
            'authentic_sources': authentic_results,
            'categorized_assets': scraper.found_assets
        }
        
        # Save comprehensive results
        with open('enhanced_discord_assets.json', 'w') as f:
            json.dump(all_results, f, indent=2)
        
        print("✅ Enhanced Discord assets scraping completed!")
        print("📁 Results saved to enhanced_discord_assets.json")
        
        # Print detailed summary
        print("\n📊 Detailed Summary:")
        print(f"  Total sources scraped: {all_results['summary']['total_sources']}")
        print(f"  Successful scrapes: {all_results['summary']['successful_scrapes']}")
        print(f"  Total images found: {all_results['summary']['total_images_found']}")
        print("\n📂 Assets by category:")
        for category, items in all_results['summary']['assets_by_category'].items():
            if items > 0:
                print(f"  {category}: {items} items")
        
        return all_results
        
    finally:
        await scraper.close_session()

if __name__ == "__main__":
    asyncio.run(main())