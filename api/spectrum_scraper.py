"""
Spectrum Community Platform Scraper
Advanced scraper for Star Citizen Spectrum community content
"""

import aiohttp
import asyncio
import logging
from bs4 import BeautifulSoup
from typing import Dict, List, Optional, Any
import re
from datetime import datetime, timezone
import hashlib
import json
from urllib.parse import urljoin, quote

logger = logging.getLogger(__name__)

class SpectrumScraper:
    """Advanced Spectrum platform scraper"""
    
    def __init__(self):
        self.base_url = "https://robertsspaceindustries.com"
        self.spectrum_url = "https://robertsspaceindustries.com/spectrum/community"
        self.session = None
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'max-age=0'
        }
    
    async def __aenter__(self):
        timeout = aiohttp.ClientTimeout(total=45)
        connector = aiohttp.TCPConnector(limit=10, limit_per_host=5, ssl=False)
        self.session = aiohttp.ClientSession(
            headers=self.headers, 
            timeout=timeout,
            connector=connector
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def fetch_html(self, url: str, retries: int = 3) -> Optional[str]:
        """Fetch HTML with retries and error handling"""
        for attempt in range(retries):
            try:
                async with self.session.get(url) as response:
                    if response.status == 200:
                        content = await response.text()
                        logger.info(f"✅ Successfully fetched {url}")
                        return content
                    elif response.status == 429:
                        wait_time = 2 ** attempt
                        logger.warning(f"⏳ Rate limited on {url}, waiting {wait_time}s")
                        await asyncio.sleep(wait_time)
                    else:
                        logger.warning(f"❌ HTTP {response.status} for {url}")
                        
            except asyncio.TimeoutError:
                logger.warning(f"⏰ Timeout for {url} (attempt {attempt + 1})")
            except Exception as e:
                logger.error(f"❌ Error fetching {url}: {e}")
                
            if attempt < retries - 1:
                await asyncio.sleep(1)
                
        return None
    
    async def scrape_spectrum_posts(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Scrape Spectrum community posts"""
        posts = []
        
        # Multiple Spectrum sections to scrape
        spectrum_sections = [
            "general",
            "feedback", 
            "help",
            "trading",
            "organizations",
            "fan-art",
            "off-topic"
        ]
        
        for section in spectrum_sections:
            try:
                section_url = f"{self.spectrum_url}/{section}"
                html = await self.fetch_html(section_url)
                
                if html:
                    soup = BeautifulSoup(html, 'html.parser')
                    section_posts = await self._parse_spectrum_posts(soup, section)
                    posts.extend(section_posts)
                    
                    logger.info(f"📋 Found {len(section_posts)} posts in {section}")
                    
                    if len(posts) >= limit:
                        break
                        
                # Respectful delay between requests
                await asyncio.sleep(0.5)
                
            except Exception as e:
                logger.error(f"Error scraping Spectrum section {section}: {e}")
                continue
        
        return posts[:limit]
    
    async def _parse_spectrum_posts(self, soup: BeautifulSoup, section: str) -> List[Dict[str, Any]]:
        """Parse Spectrum posts from HTML"""
        posts = []
        
        # Multiple selectors for finding posts
        post_selectors = [
            '.thread-item',
            '.post-item', 
            '.forum-item',
            '[class*="thread"]',
            '[class*="post"]',
            'article',
            '.content-item'
        ]
        
        for selector in post_selectors:
            post_elements = soup.select(selector)
            
            for element in post_elements:
                try:
                    post_data = await self._extract_post_data(element, section)
                    if post_data and post_data not in posts:
                        posts.append(post_data)
                        
                except Exception as e:
                    logger.error(f"Error parsing post element: {e}")
                    continue
                    
        return posts
    
    async def _extract_post_data(self, element, section: str) -> Optional[Dict[str, Any]]:
        """Extract post data from HTML element"""
        try:
            # Extract title
            title_elem = element.find(['h1', 'h2', 'h3', 'h4', 'h5'])
            if not title_elem:
                title_elem = element.find('a', class_=re.compile(r'title|subject', re.I))
            
            if not title_elem:
                return None
                
            title = title_elem.get_text(strip=True)
            if len(title) < 3:
                return None
            
            # Extract URL
            link_elem = element.find('a', href=True)
            if not link_elem:
                return None
                
            url = urljoin(self.base_url, link_elem['href'])
            
            # Generate unique ID
            post_id = hashlib.md5(url.encode()).hexdigest()[:16]
            
            # Extract author
            author_elem = element.find(['span', 'div', 'a'], class_=re.compile(r'author|user|by', re.I))
            author = author_elem.get_text(strip=True) if author_elem else "Unknown"
            
            # Extract content preview
            content_elem = element.find(['p', 'div'], class_=re.compile(r'content|excerpt|preview', re.I))
            content = content_elem.get_text(strip=True)[:500] if content_elem else ""
            
            # Extract reply count
            reply_elem = element.find(['span', 'div'], class_=re.compile(r'repl(y|ies)|comment', re.I))
            replies_count = 0
            if reply_elem:
                reply_text = reply_elem.get_text(strip=True)
                reply_match = re.search(r'(\d+)', reply_text)
                if reply_match:
                    replies_count = int(reply_match.group(1))
            
            # Extract likes/upvotes
            like_elem = element.find(['span', 'div'], class_=re.compile(r'like|upvote|vote', re.I))
            likes_count = 0
            if like_elem:
                like_text = like_elem.get_text(strip=True)
                like_match = re.search(r'(\d+)', like_text)
                if like_match:
                    likes_count = int(like_match.group(1))
            
            # Extract timestamp
            time_elem = element.find(['time', 'span'], class_=re.compile(r'time|date', re.I))
            published_date = datetime.now(timezone.utc).isoformat()
            if time_elem:
                time_text = time_elem.get_text(strip=True)
                # Try to parse relative times like "2 hours ago"
                if 'ago' in time_text.lower():
                    published_date = self._parse_relative_time(time_text)
            
            # Extract tags from content and structure
            tags = self._extract_spectrum_tags(element, title, content, section)
            
            return {
                'id': post_id,
                'title': title,
                'content': content,
                'author': author,
                'category': section,
                'url': url,
                'replies_count': replies_count,
                'likes_count': likes_count,
                'published_date': published_date,
                'tags': tags,
                'created_at': datetime.now(timezone.utc).isoformat(),
                'updated_at': datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error extracting post data: {e}")
            return None
    
    def _parse_relative_time(self, time_text: str) -> str:
        """Parse relative time strings like '2 hours ago'"""
        try:
            time_text = time_text.lower().strip()
            now = datetime.now(timezone.utc)
            
            # Extract number and unit
            match = re.search(r'(\d+)\s*(second|minute|hour|day|week|month|year)s?\s*ago', time_text)
            if match:
                amount = int(match.group(1))
                unit = match.group(2)
                
                if unit == 'second':
                    delta = timedelta(seconds=amount)
                elif unit == 'minute':
                    delta = timedelta(minutes=amount)
                elif unit == 'hour':
                    delta = timedelta(hours=amount)
                elif unit == 'day':
                    delta = timedelta(days=amount)
                elif unit == 'week':
                    delta = timedelta(weeks=amount)
                elif unit == 'month':
                    delta = timedelta(days=amount * 30)  # Approximate
                elif unit == 'year':
                    delta = timedelta(days=amount * 365)  # Approximate
                else:
                    return now.isoformat()
                
                return (now - delta).isoformat()
                
        except Exception:
            pass
            
        return now.isoformat()
    
    def _extract_spectrum_tags(self, element, title: str, content: str, section: str) -> List[str]:
        """Extract relevant tags from Spectrum post"""
        tags = [section]  # Always include section as tag
        
        # Extract from CSS classes
        classes = element.get('class', [])
        for cls in classes:
            if isinstance(cls, str) and len(cls) > 2 and cls not in ['item', 'post', 'thread']:
                tags.append(cls.replace('-', '_'))
        
        # Extract from content keywords
        full_text = f"{title} {content}".lower()
        
        keyword_tags = {
            'bug': ['bug', 'glitch', 'error', 'crash', 'issue'],
            'feature_request': ['request', 'suggestion', 'feature', 'improvement'],
            'gameplay': ['gameplay', 'mechanic', 'balance', 'pvp', 'pve'],
            'ship': ['ship', 'vessel', 'spacecraft', 'fighter', 'hauler'],
            'trading': ['trading', 'cargo', 'profit', 'uec', 'credits'],
            'mining': ['mining', 'ore', 'quantanium', 'asteroid'],
            'exploration': ['exploration', 'discovery', 'planet', 'moon'],
            'combat': ['combat', 'weapon', 'shield', 'armor', 'fight'],
            'organization': ['org', 'organization', 'guild', 'group', 'crew'],
            'newbie': ['newbie', 'new', 'beginner', 'help', 'guide'],
            'meta': ['meta', 'discussion', 'community', 'feedback']
        }
        
        for tag, keywords in keyword_tags.items():
            if any(keyword in full_text for keyword in keywords):
                tags.append(tag)
        
        return list(set(tags))  # Remove duplicates
    
    async def scrape_community_hub(self) -> List[Dict[str, Any]]:
        """Scrape community hub content"""
        hub_content = []
        
        # Community hub sections
        hub_sections = [
            "community/deep-dive", 
            "community/galactic-guide",
            "community/engineering",
            "community/narrative"
        ]
        
        for section in hub_sections:
            try:
                section_url = f"{self.base_url}/{section}"
                html = await self.fetch_html(section_url)
                
                if html:
                    soup = BeautifulSoup(html, 'html.parser')
                    section_content = await self._parse_hub_content(soup, section)
                    hub_content.extend(section_content)
                    
                await asyncio.sleep(0.5)  # Rate limiting
                
            except Exception as e:
                logger.error(f"Error scraping hub section {section}: {e}")
                continue
        
        return hub_content
    
    async def _parse_hub_content(self, soup: BeautifulSoup, section: str) -> List[Dict[str, Any]]:
        """Parse community hub content"""
        content_items = []
        
        # Find content articles
        articles = soup.find_all(['article', 'div'], class_=re.compile(r'(hub|content|article)', re.I))
        
        for article in articles:
            try:
                title_elem = article.find(['h1', 'h2', 'h3'])
                if not title_elem:
                    continue
                    
                title = title_elem.get_text(strip=True)
                
                link_elem = article.find('a', href=True)
                if not link_elem:
                    continue
                    
                url = urljoin(self.base_url, link_elem['href'])
                hub_id = hashlib.md5(url.encode()).hexdigest()[:16]
                
                # Extract description
                desc_elem = article.find('p') or article.find(['div', 'span'], class_=re.compile(r'desc', re.I))
                description = desc_elem.get_text(strip=True)[:300] if desc_elem else ""
                
                # Extract image
                img_elem = article.find('img', src=True)
                image_url = None
                if img_elem:
                    image_url = urljoin(self.base_url, img_elem['src'])
                
                content_item = {
                    'id': hub_id,
                    'title': title,
                    'description': description,
                    'section': section.split('/')[-1],
                    'url': url,
                    'image_url': image_url,
                    'type': 'community_hub',
                    'created_at': datetime.now(timezone.utc).isoformat(),
                    'updated_at': datetime.now(timezone.utc).isoformat()
                }
                
                content_items.append(content_item)
                logger.info(f"🏛️ Found hub content: {title}")
                
            except Exception as e:
                logger.error(f"Error parsing hub content: {e}")
                continue
        
        return content_items

# Async helper functions for external use
async def get_spectrum_posts(limit: int = 50) -> List[Dict[str, Any]]:
    """Get Spectrum posts"""
    async with SpectrumScraper() as scraper:
        return await scraper.scrape_spectrum_posts(limit)

async def get_community_hub_content() -> List[Dict[str, Any]]:
    """Get community hub content"""
    async with SpectrumScraper() as scraper:
        return await scraper.scrape_community_hub()

# Test function
async def test_spectrum_scraper():
    """Test the Spectrum scraper"""
    logger.info("🧪 Testing Spectrum scraper...")
    
    try:
        posts = await get_spectrum_posts(10)
        logger.info(f"✅ Found {len(posts)} Spectrum posts")
        
        hub_content = await get_community_hub_content()
        logger.info(f"✅ Found {len(hub_content)} hub items")
        
        return posts, hub_content
        
    except Exception as e:
        logger.error(f"❌ Spectrum scraper test failed: {e}")
        return [], []

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(test_spectrum_scraper())