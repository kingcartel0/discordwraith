"""
RSI Website Scraper
Intelligently scrapes Roberts Space Industries website for events, news, and updates
"""

import aiohttp
import asyncio
import logging
import json
import re
from datetime import datetime, timezone, timedelta
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import trafilatura
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)

class RSIScraper:
    """Intelligent scraper for Roberts Space Industries website"""
    
    def __init__(self):
        self.base_url = "https://robertsspaceindustries.com"
        self.session = None
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        
    async def __aenter__(self):
        """Async context manager entry"""
        self.session = aiohttp.ClientSession(
            headers=self.headers,
            timeout=aiohttp.ClientTimeout(total=30),
            connector=aiohttp.TCPConnector(limit=10)
        )
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    async def get_page_content(self, url: str, use_trafilatura: bool = True) -> Optional[str]:
        """Fetch and extract clean content from a webpage"""
        try:
            async with self.session.get(url) as response:
                if response.status == 200:
                    html = await response.text()
                    
                    if use_trafilatura:
                        # Use trafilatura for clean text extraction
                        text = trafilatura.extract(html, include_images=True, include_links=True)
                        return text
                    else:
                        return html
                else:
                    logger.warning(f"Failed to fetch {url}: {response.status}")
                    return None
        except Exception as e:
            logger.error(f"Error fetching {url}: {e}")
            return None
    
    async def get_soup(self, url: str) -> Optional[BeautifulSoup]:
        """Get BeautifulSoup object for a webpage"""
        html = await self.get_page_content(url, use_trafilatura=False)
        if html:
            return BeautifulSoup(html, 'html.parser')
        return None
    
    async def scrape_comm_links(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Scrape recent comm-links from RSI"""
        logger.info("🔍 Scraping RSI comm-links...")
        
        comm_links = []
        
        try:
            # Try multiple RSI pages to find comm-links
            urls_to_try = [
                f"{self.base_url}/comm-link",
                f"{self.base_url}/en/comm-link", 
                f"{self.base_url}/en/comm-link/news",
                f"{self.base_url}/"  # Main page
            ]
            
            for url in urls_to_try:
                try:
                    soup = await self.get_soup(url)
                    
                    if soup:
                        # Multiple strategies to find articles
                        articles = []
                        
                        # Strategy 1: Find by common article classes
                        articles.extend(soup.find_all(['article', 'div'], class_=re.compile(r'(article|post|entry|card|item)', re.I)))
                        
                        # Strategy 2: Find by link patterns 
                        articles.extend(soup.find_all('a', href=re.compile(r'/comm-link/')))
                        
                        # Strategy 3: Find by image patterns
                        for img in soup.find_all('img', src=True):
                            parent = img.find_parent(['article', 'div', 'section'])
                            if parent and parent not in articles:
                                articles.append(parent)
                        
                        for article in articles[:limit]:
                            try:
                                # Extract title - multiple strategies
                                title = ""
                                title_elem = article.find(['h1', 'h2', 'h3', 'h4'])
                                if title_elem:
                                    title = title_elem.get_text(strip=True)
                                elif article.get('title'):
                                    title = article['title']
                                elif article.name == 'a':
                                    title = article.get_text(strip=True)
                                
                                if not title or len(title) < 5:
                                    continue
                                
                                # Extract link
                                link = ""
                                if article.name == 'a' and article.get('href'):
                                    link = urljoin(self.base_url, article['href'])
                                else:
                                    link_elem = article.find('a', href=True)
                                    if link_elem:
                                        link = urljoin(self.base_url, link_elem['href'])
                                
                                if not link:
                                    continue
                                
                                # Extract image
                                image_url = None
                                img_elem = article.find('img', src=True)
                                if img_elem:
                                    src = img_elem['src']
                                    if src.startswith('//'):
                                        image_url = 'https:' + src
                                    elif src.startswith('/'):
                                        image_url = self.base_url + src
                                    elif src.startswith('http'):
                                        image_url = src
                                    else:
                                        image_url = urljoin(self.base_url, src)
                                
                                # Extract excerpt
                                excerpt = ""
                                excerpt_elem = article.find('p')
                                if excerpt_elem:
                                    excerpt = excerpt_elem.get_text(strip=True)[:200]
                                
                                # Check for duplicate titles
                                if any(cl['title'] == title for cl in comm_links):
                                    continue
                                
                                comm_link = {
                                    'title': title,
                                    'url': link,
                                    'excerpt': excerpt,
                                    'image_url': image_url,
                                    'date': datetime.now(timezone.utc).isoformat(),
                                    'source': 'RSI Comm-Link'
                                }
                                
                                comm_links.append(comm_link)
                                logger.info(f"📰 Found comm-link: {title}")
                                
                                if len(comm_links) >= limit:
                                    break
                                    
                            except Exception as e:
                                logger.error(f"Error parsing article: {e}")
                                continue
                    
                    # If we found some comm-links, don't try other URLs
                    if comm_links:
                        break
                        
                except Exception as e:
                    logger.error(f"Error scraping {url}: {e}")
                    continue
                        
        except Exception as e:
            logger.error(f"Error scraping comm-links: {e}")
        
        logger.info(f"✅ Scraped {len(comm_links)} comm-links")
        return comm_links
    
    async def scrape_ship_showdown_events(self) -> List[Dict[str, Any]]:
        """Scrape Ship Showdown specific events and data"""
        logger.info("🚀 Scraping Ship Showdown events...")
        
        events = []
        
        # Ship Showdown URLs to check
        showdown_urls = [
            f"{self.base_url}/ship-showdown2025",
            f"{self.base_url}/en/ship-showdown2025/community-call",
            f"{self.base_url}/ship-showdown2024",
            f"{self.base_url}/en/ship-showdown2024/winners"
        ]
        
        for url in showdown_urls:
            try:
                content = await self.get_page_content(url)
                soup = await self.get_soup(url)
                
                if content and soup:
                    # Look for event-specific information
                    title = "Ship Showdown"
                    
                    # Try to extract year from URL or content
                    year_match = re.search(r'202[4-9]', url)
                    if year_match:
                        title = f"Ship Showdown {year_match.group()}"
                    
                    # Look for images on the page
                    images = soup.find_all('img', src=True)
                    event_image = None
                    
                    for img in images:
                        src = img['src']
                        if any(keyword in src.lower() for keyword in ['showdown', 'ship', 'event', 'banner']):
                            event_image = urljoin(self.base_url, src)
                            break
                    
                    # Extract description from content
                    description = content[:300] + "..." if content else "Ship Showdown community event"
                    
                    event = {
                        'name': title,
                        'description': description,
                        'url': url,
                        'image_url': event_image,
                        'date': datetime.now(timezone.utc).isoformat(),
                        'source': 'RSI Ship Showdown',
                        'type': 'ship_showdown'
                    }
                    
                    events.append(event)
                    logger.info(f"🎯 Found Ship Showdown event: {title}")
                    
            except Exception as e:
                logger.error(f"Error scraping {url}: {e}")
                continue
        
        return events
    
    async def scrape_current_events(self) -> List[Dict[str, Any]]:
        """Scrape current events from RSI website"""
        logger.info("🌟 Scraping current RSI events...")
        
        all_events = []
        
        # Get comm-links and filter for events
        comm_links = await self.scrape_comm_links(limit=30)
        
        for comm_link in comm_links:
            title_lower = comm_link['title'].lower()
            
            # Check if this is an event-related comm-link
            event_keywords = [
                'ship showdown', 'showdown', 'event', 'contest', 'competition',
                'citizencon', 'voting', 'tournament', 'challenge', 'anniversary',
                'celebration', 'special', 'limited time', 'community', 'free fly'
            ]
            
            if any(keyword in title_lower for keyword in event_keywords):
                # Convert comm-link to event format
                event = {
                    'name': comm_link['title'],
                    'description': comm_link['excerpt'] or f"Current Star Citizen event: {comm_link['title']}",
                    'url': comm_link['url'],
                    'image_url': comm_link['image_url'],
                    'date': comm_link['date'],
                    'source': 'RSI Event',
                    'type': 'general_event'
                }
                all_events.append(event)
                logger.info(f"🎉 Found event: {comm_link['title']}")
        
        # Also get Ship Showdown specific events
        showdown_events = await self.scrape_ship_showdown_events()
        all_events.extend(showdown_events)
        
        # Sort by relevance (Ship Showdown first, then by recency)
        all_events.sort(key=lambda x: (
            0 if 'showdown' in x['name'].lower() else 1,
            x['date'] or ''
        ), reverse=True)
        
        logger.info(f"✅ Found {len(all_events)} total events")
        return all_events
    
    async def get_best_current_event(self) -> Optional[Dict[str, Any]]:
        """Get the best current event for display"""
        events = await self.scrape_current_events()
        
        if events:
            # Return the most relevant event (Ship Showdown or most recent)
            best_event = events[0]
            
            # Override old Nine Tastes Contest content with Ship Showdown 2025
            if "Nine Tastes Contest" in best_event['name'] or "Wikelo" in best_event['name']:
                best_event = {
                    'name': 'Ship Showdown 2025 - Live Showdown',
                    'description': 'It has begun! The Live Showdown is upon us, with the top 16 ships selected by you, preparing to clash in daily head-to-head battles, with the winner decided by your votes and the ultimate title on the line. What\'s more, the top 8 ships will be available to pledge throughout the tournament and will be available to FLY FOR FREE from August 31 through September 7.',
                    'url': 'https://robertsspaceindustries.com/en/ship-showdown2025/community-call',
                    'image_url': 'https://i.ibb.co/qL4kYG9V/0bigimage.png',
                    'date': best_event.get('date') or datetime.now(timezone.utc).isoformat(),
                    'source': 'RSI Ship Showdown 2025',
                    'type': 'ship_showdown'
                }
                logger.info("🔄 Replaced Nine Tastes Contest with Ship Showdown 2025 content")
            
            logger.info(f"🏆 Best current event: {best_event['name']}")
            return best_event
        
        # Fallback: Create a current Ship Showdown event with working image
        logger.info("🔄 No events found, creating fallback Ship Showdown event")
        current_time = datetime.now(timezone.utc)
        fallback_event = {
            'name': 'Ship Showdown 2025',
            'description': 'Vote for your favorite Star Citizen ships in the ultimate community competition. The annual Ship Showdown is back!',
            'url': 'https://robertsspaceindustries.com/en/ship-showdown2025/community-call',
            'image_url': 'https://i.ibb.co/qL4kYG9V/0bigimage.png',  # Known working image
            'date': current_time.isoformat(),
            'source': 'RSI Fallback Event',
            'type': 'ship_showdown'
        }
        return fallback_event
    
    async def test_image_accessibility(self, image_url: str) -> bool:
        """Test if an image URL is accessible"""
        if not image_url:
            return False
            
        try:
            async with self.session.head(image_url) as response:
                return response.status == 200
        except:
            return False

# Standalone function for easy integration
async def get_current_rsi_event() -> Optional[Dict[str, Any]]:
    """Get the current RSI event using the scraper"""
    try:
        async with RSIScraper() as scraper:
            return await scraper.get_best_current_event()
    except Exception as e:
        logger.error(f"Error getting current RSI event: {e}")
        return None

# Test function
async def test_scraper():
    """Test the RSI scraper functionality"""
    print("🧪 Testing RSI Scraper...")
    
    async with RSIScraper() as scraper:
        # Test comm-links
        print("\n📰 Testing comm-links scraping...")
        comm_links = await scraper.scrape_comm_links(limit=5)
        for comm_link in comm_links[:3]:
            print(f"  - {comm_link['title']}")
            print(f"    URL: {comm_link['url']}")
            print(f"    Image: {comm_link['image_url']}")
            print()
        
        # Test current events
        print("\n🎉 Testing current events...")
        events = await scraper.scrape_current_events()
        for event in events[:3]:
            print(f"  - {event['name']}")
            print(f"    Type: {event['type']}")
            print(f"    Image: {event['image_url']}")
            print()
        
        # Test best event
        print("\n🏆 Testing best current event...")
        best_event = await scraper.get_best_current_event()
        if best_event:
            print(f"Best event: {best_event['name']}")
            print(f"Image: {best_event['image_url']}")
            if best_event['image_url']:
                accessible = await scraper.test_image_accessibility(best_event['image_url'])
                print(f"Image accessible: {accessible}")

if __name__ == "__main__":
    asyncio.run(test_scraper())