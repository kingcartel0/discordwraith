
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
            'themes': [],
            'example_images': []
        }

    async def init_session(self):
        """Initialize async session"""
        self.session = aiohttp.ClientSession(headers=self.headers)

    async def close_session(self):
        """Close async session"""
        if self.session:
            await self.session.close()

    async def scrape_comprehensive_discord_sources(self):
        """Scrape comprehensive Discord sources for all collectibles"""
        
        sources = [
            # Official Discord sources
            {
                'url': 'https://discord.com/branding',
                'type': 'branding'
            },
            {
                'url': 'https://discord.com/blog',
                'type': 'blog'
            },
            {
                'url': 'https://discord.com/nitro',
                'type': 'nitro'
            },
            {
                'url': 'https://support.discord.com/hc/en-us/categories/200404378-Server-Setup',
                'type': 'support_setup'
            },
            {
                'url': 'https://support.discord.com/hc/en-us/articles/13410113109911-Avatar-Decorations',
                'type': 'avatar_decorations_help'
            },
            {
                'url': 'https://support.discord.com/hc/en-us/articles/4403205878423-Nitro-Subscriptions',
                'type': 'nitro_help'
            },
            # Specific nameplate and effect searches
            {
                'url': 'https://discord.com/blog/server-shop',
                'type': 'server_shop'
            },
            {
                'url': 'https://discord.com/blog/avatar-decorations-disxcore',
                'type': 'avatar_decorations'
            },
            {
                'url': 'https://discord.com/blog/profile-themes-remixes',
                'type': 'profile_themes'
            },
            {
                'url': 'https://discord.com/blog/worthy-of-a-plaque-nameplates-land-in-the-shop',
                'type': 'nameplates_blog'
            },
            # Discord developer and community resources
            {
                'url': 'https://discord.com/developers/docs',
                'type': 'developer_docs'
            },
            {
                'url': 'https://discord.com/developers/docs/resources/user',
                'type': 'user_resources'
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
                    clean_text = trafilatura.extract(html_content) or ""
                    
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
        """Extract Discord-related images with enhanced categorization"""
        images = []
        
        # Find all img tags and background images
        img_tags = soup.find_all('img')
        
        # Also search for CSS background images
        style_tags = soup.find_all(['div', 'span', 'section'], style=True)
        
        for img in img_tags:
            src = img.get('src', '')
            alt = img.get('alt', '')
            title = img.get('title', '')
            
            # Make URL absolute
            if src and not src.startswith('http'):
                src = urljoin(base_url, src)
            
            if src and self.is_relevant_discord_asset(src, alt, title):
                image_info = {
                    'url': src,
                    'alt': alt,
                    'title': title,
                    'type': self.categorize_image(src, alt, title),
                    'source': base_url
                }
                images.append(image_info)
                
                # Add to specific categories
                img_type = image_info['type']
                if img_type in self.found_assets:
                    self.found_assets[img_type].append(image_info)
        
        # Check for background images in style attributes
        for element in style_tags:
            style = element.get('style', '')
            bg_matches = re.findall(r'background(?:-image)?:\s*url\([\'"]?([^\'")]+)[\'"]?\)', style)
            for bg_url in bg_matches:
                if not bg_url.startswith('http'):
                    bg_url = urljoin(base_url, bg_url)
                
                if self.is_relevant_discord_asset(bg_url, '', ''):
                    image_info = {
                        'url': bg_url,
                        'alt': '',
                        'title': '',
                        'type': self.categorize_image(bg_url, '', ''),
                        'source': base_url
                    }
                    images.append(image_info)
                    
                    img_type = image_info['type']
                    if img_type in self.found_assets:
                        self.found_assets[img_type].append(image_info)
        
        return images

    def is_relevant_discord_asset(self, src, alt, title):
        """Enhanced relevance checking for Discord assets"""
        combined_text = (src + alt + title).lower()
        
        # Key Discord asset indicators
        discord_indicators = [
            'nameplate', 'name-plate', 'decoration', 'avatar-decoration',
            'profile-effect', 'profile_effect', 'badge', 'nitro', 'premium',
            'collectible', 'customization', 'theme', 'shop', 'discord',
            'effect', 'frame', 'border', 'glow', 'sparkle', 'animated'
        ]
        
        # Discord CDN URLs are always relevant
        discord_domains = [
            'cdn.discordapp.com', 'media.discordapp.net', 
            'cdn.prod.website-files.com'
        ]
        
        # Check for Discord domains
        if any(domain in src for domain in discord_domains):
            return True
            
        # Check for relevant keywords
        return any(indicator in combined_text for indicator in discord_indicators)

    def categorize_image(self, src, alt, title):
        """Enhanced categorization of Discord images"""
        combined_text = (src + alt + title).lower()
        
        # Nameplate indicators
        if any(word in combined_text for word in ['nameplate', 'name-plate', 'plaque']):
            return 'nameplates'
            
        # Avatar decoration indicators
        elif any(word in combined_text for word in ['decoration', 'decor', 'avatar-decoration', 'frame', 'border']):
            return 'decorations'
            
        # Profile effect indicators
        elif any(word in combined_text for word in ['profile-effect', 'effect', 'glow', 'sparkle', 'animated', 'particle']):
            return 'profile_effects'
            
        # Badge indicators
        elif any(word in combined_text for word in ['badge', 'achievement', 'trophy', 'medal']):
            return 'badges'
            
        # Theme indicators
        elif any(word in combined_text for word in ['theme', 'background', 'wallpaper', 'banner']):
            return 'themes'
            
        # Default to example images
        else:
            return 'example_images'

    def extract_relevant_content(self, soup, clean_text):
        """Extract relevant content about Discord customization features"""
        content = []
        
        # Enhanced keyword search
        relevant_keywords = [
            'nameplate', 'decoration', 'avatar', 'profile', 'customization',
            'collectible', 'premium', 'nitro', 'shop', 'purchase', 'effect',
            'theme', 'badge', 'frame', 'border', 'glow', 'animated'
        ]
        
        # Search in various HTML elements
        elements = soup.find_all([
            'p', 'div', 'span', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
            'article', 'section', 'li', 'td', 'th'
        ])
        
        for element in elements:
            text = element.get_text().strip()
            if any(keyword in text.lower() for keyword in relevant_keywords) and len(text) > 20:
                content.append({
                    'type': 'description',
                    'text': text[:500],  # Limit length
                    'tag': element.name,
                    'has_images': len(element.find_all('img')) > 0
                })
        
        return content

    async def search_specific_discord_features(self):
        """Search for specific Discord feature pages"""
        
        feature_urls = [
            # Specific feature pages that might exist
            'https://discord.com/shop',
            'https://discord.com/collectibles',
            'https://discord.com/customization',
            'https://discord.com/blog/tags/product-features',
            'https://discord.com/blog/tags/nitro',
            'https://support.discord.com/hc/en-us/search?query=nameplate',
            'https://support.discord.com/hc/en-us/search?query=avatar+decoration',
            'https://support.discord.com/hc/en-us/search?query=profile+effect',
        ]
        
        results = []
        
        for url in feature_urls:
            print(f"🔍 Checking feature URL: {url}")
            try:
                result = await self.scrape_source(url, 'feature_page')
                results.append(result)
                await asyncio.sleep(1)
            except Exception as e:
                print(f"❌ Error with feature URL {url}: {e}")
                results.append({
                    'url': url,
                    'status': 'error',
                    'error': str(e)
                })
        
        return results

    async def extract_cdn_assets(self):
        """Try to extract more assets from Discord CDN patterns"""
        
        print("🔍 Analyzing found CDN URLs for patterns...")
        
        cdn_assets = []
        
        # Analyze existing URLs for patterns
        for category, assets in self.found_assets.items():
            for asset in assets:
                url = asset['url']
                if 'cdn.discordapp.com' in url or 'media.discordapp.net' in url:
                    # Extract potential asset IDs and patterns
                    cdn_assets.append({
                        'url': url,
                        'category': category,
                        'pattern_analysis': self.analyze_cdn_pattern(url)
                    })
        
        return cdn_assets

    def analyze_cdn_pattern(self, url):
        """Analyze CDN URL patterns to potentially find more assets"""
        
        # Extract asset ID patterns
        asset_id_match = re.search(r'/([0-9a-f]{18,32})', url)
        file_extension = url.split('.')[-1] if '.' in url else None
        
        return {
            'asset_id': asset_id_match.group(1) if asset_id_match else None,
            'extension': file_extension,
            'path_segments': url.split('/')[3:] if len(url.split('/')) > 3 else []
        }

async def main():
    scraper = EnhancedDiscordAssetsScraper()
    await scraper.init_session()
    
    try:
        print("🚀 Starting Comprehensive Discord Assets Scraping...")
        
        # Scrape comprehensive sources
        comprehensive_results = await scraper.scrape_comprehensive_discord_sources()
        
        # Search specific feature pages
        feature_results = await scraper.search_specific_discord_features()
        
        # Extract CDN asset patterns
        cdn_analysis = await scraper.extract_cdn_assets()
        
        # Combine all results
        all_results = {
            'timestamp': time.time(),
            'summary': {
                'total_sources': len(comprehensive_results) + len(feature_results),
                'successful_scrapes': len([r for r in comprehensive_results + feature_results if r.get('status') == 'success']),
                'total_images_found': sum(r.get('image_count', 0) for r in comprehensive_results + feature_results if r.get('image_count')),
                'assets_by_category': {k: len(v) for k, v in scraper.found_assets.items()}
            },
            'comprehensive_sources': comprehensive_results,
            'feature_sources': feature_results,
            'cdn_analysis': cdn_analysis,
            'categorized_assets': scraper.found_assets,
            'asset_statistics': {
                'nameplates': len(scraper.found_assets['nameplates']),
                'decorations': len(scraper.found_assets['decorations']),
                'profile_effects': len(scraper.found_assets['profile_effects']),
                'badges': len(scraper.found_assets['badges']),
                'themes': len(scraper.found_assets['themes']),
                'example_images': len(scraper.found_assets['example_images'])
            }
        }
        
        # Save comprehensive results
        with open('comprehensive_discord_assets.json', 'w') as f:
            json.dump(all_results, f, indent=2)
        
        print("✅ Comprehensive Discord assets scraping completed!")
        print("📁 Results saved to comprehensive_discord_assets.json")
        
        # Print detailed summary
        print("\n📊 Comprehensive Asset Summary:")
        print(f"  Total sources scraped: {all_results['summary']['total_sources']}")
        print(f"  Successful scrapes: {all_results['summary']['successful_scrapes']}")
        print(f"  Total images found: {all_results['summary']['total_images_found']}")
        print("\n🎭 Assets by category:")
        for category, count in all_results['asset_statistics'].items():
            if count > 0:
                print(f"  {category}: {count} items")
                
        # Show some example URLs for each category
        print("\n🔗 Example URLs found:")
        for category, assets in scraper.found_assets.items():
            if assets and category in ['nameplates', 'decorations', 'profile_effects']:
                print(f"\n{category.upper()}:")
                for asset in assets[:3]:  # Show first 3 examples
                    print(f"  • {asset['url']}")
                    if asset['alt']:
                        print(f"    Alt: {asset['alt']}")
        
        return all_results
        
    finally:
        await scraper.close_session()

if __name__ == "__main__":
    asyncio.run(main())
