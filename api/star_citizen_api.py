"""
CARTEL Star Citizen API
A comprehensive API service for Star Citizen content including events, comm-links, spectrum, community hub, and more.
"""

from flask import Flask, jsonify, request, abort
from flask_cors import CORS
import aiohttp
import asyncio
import asyncpg
import os
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any
import re
from urllib.parse import urljoin, urlparse
import json
import time
from dataclasses import dataclass, asdict
import hashlib
import trafilatura
from bs4 import BeautifulSoup

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# Configuration
DATABASE_URL = os.getenv('DATABASE_URL')
RSI_BASE_URL = "https://robertsspaceindustries.com"
CACHE_DURATION = 300  # 5 minutes

@dataclass
class StarCitizenEvent:
    """Star Citizen event data structure"""
    id: str
    title: str
    description: str
    event_type: str
    start_date: Optional[str]
    end_date: Optional[str]
    url: str
    image_url: Optional[str]
    source: str
    tags: List[str]
    featured: bool
    created_at: str
    updated_at: str

@dataclass
class CommLink:
    """Comm-link data structure"""
    id: str
    title: str
    excerpt: str
    content: Optional[str]
    category: str
    url: str
    image_url: Optional[str]
    author: Optional[str]
    published_date: str
    tags: List[str]
    created_at: str
    updated_at: str

@dataclass
class SpectrumPost:
    """Spectrum post data structure"""
    id: str
    title: str
    content: str
    author: str
    category: str
    url: str
    replies_count: int
    likes_count: int
    published_date: str
    tags: List[str]
    created_at: str
    updated_at: str

class StarCitizenAPIScraper:
    """Advanced RSI website scraper for comprehensive data collection"""
    
    def __init__(self):
        self.session = None
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        
    async def __aenter__(self):
        timeout = aiohttp.ClientTimeout(total=30)
        self.session = aiohttp.ClientSession(headers=self.headers, timeout=timeout)
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def fetch_html(self, url: str) -> Optional[str]:
        """Fetch HTML content from URL"""
        try:
            async with self.session.get(url) as response:
                if response.status == 200:
                    return await response.text()
                else:
                    logger.warning(f"Failed to fetch {url}: {response.status}")
                    return None
        except Exception as e:
            logger.error(f"Error fetching {url}: {e}")
            return None

    async def scrape_events(self) -> List[StarCitizenEvent]:
        """Scrape Star Citizen events from multiple sources"""
        events = []
        
        # Event sources to scrape
        event_sources = [
            f"{RSI_BASE_URL}/comm-link/spectrum-dispatch",
            f"{RSI_BASE_URL}/comm-link/transmission",
            f"{RSI_BASE_URL}/",  # Main page for featured events
            f"{RSI_BASE_URL}/roadmap/release-view",  # Roadmap events
        ]
        
        for source_url in event_sources:
            try:
                html = await self.fetch_html(source_url)
                if html:
                    soup = BeautifulSoup(html, 'html.parser')
                    source_events = await self._parse_events_from_page(soup, source_url)
                    events.extend(source_events)
            except Exception as e:
                logger.error(f"Error scraping events from {source_url}: {e}")
                
        return self._deduplicate_events(events)

    async def _parse_events_from_page(self, soup: BeautifulSoup, source_url: str) -> List[StarCitizenEvent]:
        """Parse events from a page's HTML"""
        events = []
        
        # Multiple strategies to find event content
        event_selectors = [
            'article',
            '.hub-item',
            '.comm-link-item',
            '.event-card',
            '.news-item',
            '[class*="event"]',
            '[class*="article"]'
        ]
        
        for selector in event_selectors:
            articles = soup.select(selector)
            
            for article in articles:
                try:
                    # Extract title
                    title_elem = article.find(['h1', 'h2', 'h3', 'h4'])
                    if not title_elem:
                        continue
                    title = title_elem.get_text(strip=True)
                    
                    if len(title) < 5:
                        continue
                    
                    # Extract URL
                    link_elem = article.find('a', href=True)
                    if not link_elem:
                        continue
                    url = urljoin(RSI_BASE_URL, link_elem['href'])
                    
                    # Generate unique ID
                    event_id = hashlib.md5(url.encode()).hexdigest()[:16]
                    
                    # Extract description
                    desc_elem = article.find('p') or article.find(['div', 'span'], class_=re.compile(r'(excerpt|description|summary)', re.I))
                    description = desc_elem.get_text(strip=True)[:500] if desc_elem else ""
                    
                    # Extract image
                    img_elem = article.find('img', src=True)
                    image_url = None
                    if img_elem:
                        src = img_elem['src']
                        if src.startswith('//'):
                            image_url = 'https:' + src
                        elif src.startswith('/'):
                            image_url = RSI_BASE_URL + src
                        elif src.startswith('http'):
                            image_url = src
                        else:
                            image_url = urljoin(RSI_BASE_URL, src)
                    
                    # Determine event type
                    event_type = self._determine_event_type(title, description, url)
                    
                    # Extract tags
                    tags = self._extract_tags(article, title, description)
                    
                    # Check if featured
                    featured = 'featured' in article.get('class', []) or 'highlight' in article.get('class', [])
                    
                    current_time = datetime.now(timezone.utc).isoformat()
                    
                    event = StarCitizenEvent(
                        id=event_id,
                        title=title,
                        description=description,
                        event_type=event_type,
                        start_date=None,  # Will be enhanced later
                        end_date=None,
                        url=url,
                        image_url=image_url,
                        source=f"RSI Website - {urlparse(source_url).path}",
                        tags=tags,
                        featured=featured,
                        created_at=current_time,
                        updated_at=current_time
                    )
                    
                    events.append(event)
                    logger.info(f"📅 Found event: {title}")
                    
                except Exception as e:
                    logger.error(f"Error parsing event article: {e}")
                    continue
                    
        return events

    async def scrape_comm_links(self, limit: int = 50) -> List[CommLink]:
        """Scrape comm-links from RSI"""
        comm_links = []
        
        comm_link_urls = [
            f"{RSI_BASE_URL}/comm-link",
            f"{RSI_BASE_URL}/comm-link/transmission",
            f"{RSI_BASE_URL}/comm-link/spectrum-dispatch",
            f"{RSI_BASE_URL}/comm-link/engineering",
        ]
        
        for url in comm_link_urls:
            try:
                html = await self.fetch_html(url)
                if html:
                    soup = BeautifulSoup(html, 'html.parser')
                    page_comm_links = await self._parse_comm_links_from_page(soup, url)
                    comm_links.extend(page_comm_links)
                    
                    if len(comm_links) >= limit:
                        break
                        
            except Exception as e:
                logger.error(f"Error scraping comm-links from {url}: {e}")
                
        return self._deduplicate_comm_links(comm_links[:limit])

    async def _parse_comm_links_from_page(self, soup: BeautifulSoup, source_url: str) -> List[CommLink]:
        """Parse comm-links from a page"""
        comm_links = []
        
        # Find comm-link articles
        articles = soup.find_all(['article', 'div'], class_=re.compile(r'(hub-item|comm-link|article)', re.I))
        
        for article in articles:
            try:
                # Extract title
                title_elem = article.find(['h1', 'h2', 'h3', 'h4'])
                if not title_elem:
                    continue
                title = title_elem.get_text(strip=True)
                
                # Extract URL
                link_elem = article.find('a', href=True)
                if not link_elem:
                    continue
                url = urljoin(RSI_BASE_URL, link_elem['href'])
                
                # Generate unique ID
                comm_link_id = hashlib.md5(url.encode()).hexdigest()[:16]
                
                # Extract excerpt
                excerpt_elem = article.find('p') or article.find(['div', 'span'], class_=re.compile(r'excerpt', re.I))
                excerpt = excerpt_elem.get_text(strip=True)[:300] if excerpt_elem else ""
                
                # Extract image
                img_elem = article.find('img', src=True)
                image_url = None
                if img_elem:
                    src = img_elem['src']
                    image_url = urljoin(RSI_BASE_URL, src)
                
                # Determine category
                category = self._determine_comm_link_category(title, excerpt, url)
                
                # Extract tags
                tags = self._extract_tags(article, title, excerpt)
                
                current_time = datetime.now(timezone.utc).isoformat()
                
                comm_link = CommLink(
                    id=comm_link_id,
                    title=title,
                    excerpt=excerpt,
                    content=None,  # Will be fetched separately if needed
                    category=category,
                    url=url,
                    image_url=image_url,
                    author=None,  # Will be extracted from full content
                    published_date=current_time,
                    tags=tags,
                    created_at=current_time,
                    updated_at=current_time
                )
                
                comm_links.append(comm_link)
                logger.info(f"📰 Found comm-link: {title}")
                
            except Exception as e:
                logger.error(f"Error parsing comm-link: {e}")
                continue
                
        return comm_links

    def _determine_event_type(self, title: str, description: str, url: str) -> str:
        """Determine event type based on content"""
        title_lower = title.lower()
        desc_lower = description.lower()
        url_lower = url.lower()
        
        if any(keyword in title_lower for keyword in ['showdown', 'competition', 'contest']):
            return 'competition'
        elif any(keyword in title_lower for keyword in ['free', 'week', 'fly']):
            return 'free_fly'
        elif any(keyword in title_lower for keyword in ['sale', 'concept', 'ship']):
            return 'ship_sale'
        elif any(keyword in title_lower for keyword in ['patch', 'update', 'ptu']):
            return 'game_update'
        elif any(keyword in title_lower for keyword in ['bar', 'citizen', 'around']):
            return 'community'
        elif 'roadmap' in url_lower:
            return 'roadmap'
        else:
            return 'general'

    def _determine_comm_link_category(self, title: str, excerpt: str, url: str) -> str:
        """Determine comm-link category"""
        url_lower = url.lower()
        
        if 'transmission' in url_lower:
            return 'transmission'
        elif 'spectrum-dispatch' in url_lower:
            return 'spectrum_dispatch'
        elif 'engineering' in url_lower:
            return 'engineering'
        elif any(keyword in title.lower() for keyword in ['lore', 'galactic', 'guide']):
            return 'lore'
        else:
            return 'general'

    def _extract_tags(self, article, title: str, description: str) -> List[str]:
        """Extract relevant tags from content"""
        tags = []
        
        # Extract from CSS classes
        classes = article.get('class', [])
        for cls in classes:
            if isinstance(cls, str) and len(cls) > 2:
                tags.append(cls.replace('-', '_'))
        
        # Extract from content keywords
        content = f"{title} {description}".lower()
        keyword_tags = {
            'ship': ['ship', 'vessel', 'craft'],
            'combat': ['combat', 'fight', 'battle', 'war'],
            'exploration': ['exploration', 'discover', 'journey'],
            'trade': ['trade', 'cargo', 'commerce'],
            'mining': ['mining', 'ore', 'resources'],
            'racing': ['racing', 'speed', 'track'],
            'alien': ['alien', 'xenothreat', 'vanduul'],
            'citcon': ['citcon', 'citizen con', 'convention']
        }
        
        for tag, keywords in keyword_tags.items():
            if any(keyword in content for keyword in keywords):
                tags.append(tag)
        
        return list(set(tags))  # Remove duplicates

    def _deduplicate_events(self, events: List[StarCitizenEvent]) -> List[StarCitizenEvent]:
        """Remove duplicate events based on URL"""
        seen_urls = set()
        unique_events = []
        
        for event in events:
            if event.url not in seen_urls:
                seen_urls.add(event.url)
                unique_events.append(event)
                
        return unique_events

    def _deduplicate_comm_links(self, comm_links: List[CommLink]) -> List[CommLink]:
        """Remove duplicate comm-links based on URL"""
        seen_urls = set()
        unique_comm_links = []
        
        for comm_link in comm_links:
            if comm_link.url not in seen_urls:
                seen_urls.add(comm_link.url)
                unique_comm_links.append(comm_link)
                
        return unique_comm_links

class DatabaseManager:
    """Database operations for the Star Citizen API"""
    
    def __init__(self):
        self.db_pool = None
        
    async def init_db(self):
        """Initialize database connection pool"""
        self.db_pool = await asyncpg.create_pool(DATABASE_URL)
        await self.create_tables()
        
    async def create_tables(self):
        """Create necessary database tables"""
        async with self.db_pool.acquire() as conn:
            # Events table
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS sc_events (
                    id VARCHAR(16) PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT,
                    event_type VARCHAR(50),
                    start_date TIMESTAMP,
                    end_date TIMESTAMP,
                    url TEXT UNIQUE,
                    image_url TEXT,
                    source TEXT,
                    tags TEXT[], -- PostgreSQL array
                    featured BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT NOW(),
                    updated_at TIMESTAMP DEFAULT NOW()
                );
            """)
            
            # Comm-links table
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS sc_comm_links (
                    id VARCHAR(16) PRIMARY KEY,
                    title TEXT NOT NULL,
                    excerpt TEXT,
                    content TEXT,
                    category VARCHAR(50),
                    url TEXT UNIQUE,
                    image_url TEXT,
                    author TEXT,
                    published_date TIMESTAMP,
                    tags TEXT[],
                    created_at TIMESTAMP DEFAULT NOW(),
                    updated_at TIMESTAMP DEFAULT NOW()
                );
            """)
            
            # API Cache table
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS api_cache (
                    key VARCHAR(255) PRIMARY KEY,
                    data JSONB,
                    expires_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT NOW()
                );
            """)
            
    async def upsert_events(self, events: List[StarCitizenEvent]):
        """Insert or update events in database"""
        async with self.db_pool.acquire() as conn:
            for event in events:
                await conn.execute("""
                    INSERT INTO sc_events (
                        id, title, description, event_type, start_date, end_date,
                        url, image_url, source, tags, featured, updated_at
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, NOW())
                    ON CONFLICT (id) DO UPDATE SET
                        title = EXCLUDED.title,
                        description = EXCLUDED.description,
                        event_type = EXCLUDED.event_type,
                        start_date = EXCLUDED.start_date,
                        end_date = EXCLUDED.end_date,
                        image_url = EXCLUDED.image_url,
                        source = EXCLUDED.source,
                        tags = EXCLUDED.tags,
                        featured = EXCLUDED.featured,
                        updated_at = NOW()
                """, event.id, event.title, event.description, event.event_type,
                    None, None, event.url, event.image_url, event.source,
                    event.tags, event.featured)
                    
    async def upsert_comm_links(self, comm_links: List[CommLink]):
        """Insert or update comm-links in database"""
        async with self.db_pool.acquire() as conn:
            for comm_link in comm_links:
                await conn.execute("""
                    INSERT INTO sc_comm_links (
                        id, title, excerpt, content, category, url, image_url,
                        author, published_date, tags, updated_at
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, NOW())
                    ON CONFLICT (id) DO UPDATE SET
                        title = EXCLUDED.title,
                        excerpt = EXCLUDED.excerpt,
                        content = EXCLUDED.content,
                        category = EXCLUDED.category,
                        image_url = EXCLUDED.image_url,
                        author = EXCLUDED.author,
                        published_date = EXCLUDED.published_date,
                        tags = EXCLUDED.tags,
                        updated_at = NOW()
                """, comm_link.id, comm_link.title, comm_link.excerpt,
                    comm_link.content, comm_link.category, comm_link.url,
                    comm_link.image_url, comm_link.author, datetime.now(timezone.utc),
                    comm_link.tags)

    async def get_events(self, limit: int = 20, event_type: str = None, featured_only: bool = False) -> List[Dict]:
        """Get events from database"""
        async with self.db_pool.acquire() as conn:
            where_clauses = []
            params = []
            param_count = 0
            
            if event_type:
                param_count += 1
                where_clauses.append(f"event_type = ${param_count}")
                params.append(event_type)
                
            if featured_only:
                where_clauses.append("featured = TRUE")
                
            where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
            param_count += 1
            
            query = f"""
                SELECT * FROM sc_events 
                {where_sql}
                ORDER BY created_at DESC 
                LIMIT ${param_count}
            """
            params.append(limit)
            
            rows = await conn.fetch(query, *params)
            return [dict(row) for row in rows]

    async def get_comm_links(self, limit: int = 20, category: str = None) -> List[Dict]:
        """Get comm-links from database"""
        async with self.db_pool.acquire() as conn:
            where_sql = f"WHERE category = $1" if category else ""
            params = [category] if category else []
            param_limit = len(params) + 1
            params.append(limit)
            
            query = f"""
                SELECT * FROM sc_comm_links 
                {where_sql}
                ORDER BY created_at DESC 
                LIMIT ${param_limit}
            """
            
            rows = await conn.fetch(query, *params)
            return [dict(row) for row in rows]

# Global instances
db_manager = DatabaseManager()
scraper = None

# API Routes

@app.route('/api/v1/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'version': '1.0.0'
    })

@app.route('/api/v1/events', methods=['GET'])
def get_events():
    """Get Star Citizen events"""
    try:
        # Parse query parameters
        limit = min(int(request.args.get('limit', 20)), 100)
        event_type = request.args.get('type')
        featured_only = request.args.get('featured', '').lower() == 'true'
        
        # Get events from database
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        events = loop.run_until_complete(
            db_manager.get_events(limit=limit, event_type=event_type, featured_only=featured_only)
        )
        loop.close()
        
        return jsonify({
            'success': True,
            'data': events,
            'meta': {
                'count': len(events),
                'limit': limit,
                'filters': {
                    'type': event_type,
                    'featured_only': featured_only
                }
            }
        })
        
    except Exception as e:
        logger.error(f"Error in get_events: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/v1/comm-links', methods=['GET'])
def get_comm_links():
    """Get Star Citizen comm-links"""
    try:
        # Parse query parameters
        limit = min(int(request.args.get('limit', 20)), 100)
        category = request.args.get('category')
        
        # Get comm-links from database
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        comm_links = loop.run_until_complete(
            db_manager.get_comm_links(limit=limit, category=category)
        )
        loop.close()
        
        return jsonify({
            'success': True,
            'data': comm_links,
            'meta': {
                'count': len(comm_links),
                'limit': limit,
                'filters': {
                    'category': category
                }
            }
        })
        
    except Exception as e:
        logger.error(f"Error in get_comm_links: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/v1/refresh', methods=['POST'])
def refresh_data():
    """Manually refresh data from RSI website"""
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        async def _refresh():
            async with StarCitizenAPIScraper() as scraper:
                # Scrape events and comm-links
                events = await scraper.scrape_events()
                comm_links = await scraper.scrape_comm_links()
                
                # Store in database
                if events:
                    await db_manager.upsert_events(events)
                if comm_links:
                    await db_manager.upsert_comm_links(comm_links)
                
                return len(events), len(comm_links)
        
        events_count, comm_links_count = loop.run_until_complete(_refresh())
        loop.close()
        
        return jsonify({
            'success': True,
            'message': 'Data refreshed successfully',
            'data': {
                'events_updated': events_count,
                'comm_links_updated': comm_links_count
            }
        })
        
    except Exception as e:
        logger.error(f"Error in refresh_data: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/v1/stats', methods=['GET'])
def get_stats():
    """Get API statistics"""
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        async def _get_stats():
            async with db_manager.db_pool.acquire() as conn:
                # Get counts
                events_count = await conn.fetchval("SELECT COUNT(*) FROM sc_events")
                comm_links_count = await conn.fetchval("SELECT COUNT(*) FROM sc_comm_links")
                
                # Get latest updates
                latest_event = await conn.fetchval(
                    "SELECT updated_at FROM sc_events ORDER BY updated_at DESC LIMIT 1"
                )
                latest_comm_link = await conn.fetchval(
                    "SELECT updated_at FROM sc_comm_links ORDER BY updated_at DESC LIMIT 1"
                )
                
                return {
                    'events_count': events_count,
                    'comm_links_count': comm_links_count,
                    'latest_event_update': latest_event.isoformat() if latest_event else None,
                    'latest_comm_link_update': latest_comm_link.isoformat() if latest_comm_link else None
                }
        
        stats = loop.run_until_complete(_get_stats())
        loop.close()
        
        return jsonify({
            'success': True,
            'data': stats,
            'timestamp': datetime.now(timezone.utc).isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error in get_stats: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# Event types endpoint
@app.route('/api/v1/event-types', methods=['GET'])
def get_event_types():
    """Get available event types"""
    event_types = [
        'competition',
        'free_fly',
        'ship_sale',
        'game_update',
        'community',
        'roadmap',
        'general'
    ]
    
    return jsonify({
        'success': True,
        'data': event_types
    })

# Categories endpoint
@app.route('/api/v1/categories', methods=['GET'])
def get_categories():
    """Get available comm-link categories"""
    categories = [
        'transmission',
        'spectrum_dispatch',
        'engineering',
        'lore',
        'general'
    ]
    
    return jsonify({
        'success': True,
        'data': categories
    })

async def init_app():
    """Initialize the application"""
    await db_manager.init_db()
    logger.info("🚀 Star Citizen API initialized")

if __name__ == '__main__':
    # Initialize database on startup
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(init_app())
    loop.close()
    
    # Run the Flask app
    port = int(os.getenv('PORT', 8000))
    app.run(host='0.0.0.0', port=port, debug=False)