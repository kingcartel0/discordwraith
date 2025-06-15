"""
Continuous AQW Wiki Indexer - Background scraper for building searchable database
Runs independently to index all AQW items without affecting the optimized search
"""
import asyncio
import aiohttp
import logging
import time
import sqlite3
import json
from typing import List, Dict, Optional
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AQWIndexer:
    """Continuous background indexer for AQW Wiki content"""
    
    def __init__(self, db_path: str = "aqw_index.db", index_interval: int = 3600):
        self.db_path = db_path
        self.index_interval = index_interval  # seconds between full reindex
        self.session = None
        self.base_url = "https://aqwwiki.wikidot.com"
        self.categories = [
            'weapons', 'swords', 'armors', 'staffs', 'helms', 'capes',
            'pets', 'classes', 'locations', 'npcs', 'monsters', 'quests'
        ]
        self.running = False
        
    async def __aenter__(self):
        """Initialize async session"""
        connector = aiohttp.TCPConnector(
            limit=10,
            limit_per_host=5,
            force_close=True,
            enable_cleanup_closed=True
        )
        
        timeout = aiohttp.ClientTimeout(total=30, connect=10)
        self.session = aiohttp.ClientSession(
            connector=connector,
            timeout=timeout,
            headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
        )
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Close session"""
        if self.session:
            await self.session.close()
            
    def init_database(self):
        """Initialize SQLite database for indexed content"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create items table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS aqw_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                url TEXT UNIQUE NOT NULL,
                description TEXT,
                location TEXT,
                price TEXT,
                sellback TEXT,
                rarity TEXT,
                images TEXT,  -- JSON array of image URLs
                content TEXT,  -- Full page content for search
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(url)
            )
        ''')
        
        # Create search index
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_name_search ON aqw_items(name)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_category ON aqw_items(category)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_content_search ON aqw_items(content)
        ''')
        
        # Create indexing status table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS indexing_status (
                id INTEGER PRIMARY KEY,
                category TEXT UNIQUE,
                last_indexed TIMESTAMP,
                items_count INTEGER DEFAULT 0,
                status TEXT DEFAULT 'pending'
            )
        ''')
        
        conn.commit()
        conn.close()
        logger.info(f"Database initialized: {self.db_path}")
        
    async def scrape_category_page(self, category: str) -> List[Dict]:
        """Scrape a category page for all item links"""
        url = f"{self.base_url}/{category}"
        items = []
        
        try:
            async with self.session.get(url) as response:
                if response.status != 200:
                    logger.warning(f"Failed to fetch {category}: {response.status}")
                    return items
                    
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Find all item links
                links = soup.find_all('a', href=True)
                for link in links:
                    href = link.get('href', '')
                    text = link.get_text(strip=True)
                    
                    # Filter valid item links and skip category navigation items
                    if (href and text and len(text) > 2 and 
                        not any(skip in href for skip in ['/system:', '/admin:', '/category:', '/tag:', '/forum:', '/user:']) and
                        not href.startswith('javascript:') and
                        not href.startswith('mailto:') and
                        not any(nav_item in text.lower() for nav_item in ['sort by level', 'misc. items', 'misc items', 'categories', 'all items', 'view all'])):
                        
                        full_url = urljoin(self.base_url, href)
                        items.append({
                            'name': text,
                            'url': full_url,
                            'category': category,
                            'href': href
                        })
                        
                logger.info(f"Found {len(items)} items in {category}")
                return items[:200]  # Limit per category to prevent overwhelming
                
        except Exception as e:
            logger.error(f"Error scraping {category}: {e}")
            return items
            
    async def scrape_item_details(self, item: Dict) -> Optional[Dict]:
        """Scrape detailed information for a specific item"""
        try:
            async with self.session.get(item['url']) as response:
                if response.status != 200:
                    return None
                    
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Extract item details
                details = {
                    'name': item['name'],
                    'category': item['category'],
                    'url': item['url'],
                    'description': '',
                    'location': '',
                    'price': '',
                    'sellback': '',
                    'rarity': '',
                    'images': [],
                    'content': soup.get_text()
                }
                
                # Extract images
                images = []
                for img in soup.find_all('img', src=True):
                    src = img.get('src', '')
                    if src:
                        img_url = urljoin(item['url'], src)
                        if any(domain in img_url for domain in ['imgur.com', 'aqwwiki']):
                            images.append(img_url)
                            
                details['images'] = json.dumps(images[:10])  # Limit images
                
                # Extract metadata from page content
                content_text = soup.get_text().lower()
                
                # Try to find price information
                if 'gold' in content_text:
                    price_match = self._extract_price(content_text)
                    if price_match:
                        details['price'] = price_match
                        
                # Try to find location
                if 'location' in content_text or 'found' in content_text:
                    location_match = self._extract_location(soup)
                    if location_match:
                        details['location'] = location_match
                        
                # Determine rarity
                details['rarity'] = self._determine_rarity(item['name'], content_text)
                
                return details
                
        except Exception as e:
            logger.error(f"Error scraping item {item['name']}: {e}")
            return None
            
    def _extract_price(self, content: str) -> str:
        """Extract price information from content"""
        import re
        
        # Look for gold prices
        gold_pattern = r'(\d+(?:,\d+)*)\s*gold'
        match = re.search(gold_pattern, content, re.IGNORECASE)
        if match:
            return f"{match.group(1)} Gold"
            
        # Look for AC prices
        ac_pattern = r'(\d+(?:,\d+)*)\s*ac'
        match = re.search(ac_pattern, content, re.IGNORECASE)
        if match:
            return f"{match.group(1)} AC"
            
        return "Unknown"
        
    def _extract_location(self, soup) -> str:
        """Extract location information from soup"""
        # Look for common location indicators
        location_keywords = ['location:', 'found:', 'dropped by:', 'shop:', 'merge:']
        
        text = soup.get_text()
        for keyword in location_keywords:
            idx = text.lower().find(keyword)
            if idx != -1:
                # Extract next 100 characters after keyword
                location_text = text[idx:idx+100].strip()
                return location_text.split('\n')[0][:50]  # First line, max 50 chars
                
        return "Unknown"
        
    def _determine_rarity(self, name: str, content: str) -> str:
        """Determine item rarity"""
        name_lower = name.lower()
        content_lower = content.lower()
        
        if any(word in name_lower for word in ['legendary', 'heroic', 'rare']):
            return 'Rare'
        elif any(word in content_lower for word in ['legendary', 'heroic']):
            return 'Rare'
        elif 'ac' in content_lower or 'adventure coin' in content_lower:
            return 'AC'
        else:
            return 'Common'
            
    def save_items_to_db(self, items: List[Dict], category: str):
        """Save scraped items to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        saved_count = 0
        for item in items:
            try:
                cursor.execute('''
                    INSERT OR REPLACE INTO aqw_items 
                    (name, category, url, description, location, price, sellback, rarity, images, content)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    item['name'], item['category'], item['url'],
                    item.get('description', ''), item.get('location', ''),
                    item.get('price', ''), item.get('sellback', ''),
                    item.get('rarity', ''), item.get('images', '[]'),
                    item.get('content', '')
                ))
                saved_count += 1
            except sqlite3.Error as e:
                logger.error(f"Database error saving item {item['name']}: {e}")
                
        # Update indexing status
        cursor.execute('''
            INSERT OR REPLACE INTO indexing_status (category, last_indexed, items_count, status)
            VALUES (?, CURRENT_TIMESTAMP, ?, 'completed')
        ''', (category, saved_count))
        
        conn.commit()
        conn.close()
        
        logger.info(f"Saved {saved_count} items for category {category}")
        
    async def index_category(self, category: str):
        """Index all items in a category"""
        logger.info(f"Starting indexing for category: {category}")
        
        # Update status to in-progress
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO indexing_status (category, last_indexed, status)
            VALUES (?, CURRENT_TIMESTAMP, 'in_progress')
        ''', (category,))
        conn.commit()
        conn.close()
        
        try:
            # Scrape category page for item links
            items = await self.scrape_category_page(category)
            
            if not items:
                logger.warning(f"No items found for category {category}")
                return
                
            # Scrape details for each item (with rate limiting)
            detailed_items = []
            for i, item in enumerate(items):
                if not self.running:
                    break
                    
                details = await self.scrape_item_details(item)
                if details:
                    detailed_items.append(details)
                    
                # Rate limiting - wait between requests
                if i % 10 == 0:
                    await asyncio.sleep(2)
                else:
                    await asyncio.sleep(0.5)
                    
                # Progress logging
                if i % 20 == 0:
                    logger.info(f"Processed {i}/{len(items)} items in {category}")
                    
            # Save to database
            self.save_items_to_db(detailed_items, category)
            
        except Exception as e:
            logger.error(f"Error indexing category {category}: {e}")
            # Update status to error
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE indexing_status 
                SET status = 'error', last_indexed = CURRENT_TIMESTAMP
                WHERE category = ?
            ''', (category,))
            conn.commit()
            conn.close()
            
    async def full_reindex(self):
        """Perform a full reindex of all categories"""
        logger.info("Starting full reindex of AQW Wiki")
        start_time = time.time()
        
        for category in self.categories:
            if not self.running:
                break
                
            await self.index_category(category)
            
            # Longer pause between categories
            await asyncio.sleep(5)
            
        duration = time.time() - start_time
        logger.info(f"Full reindex completed in {duration:.1f} seconds")
        
    def search_indexed_items(self, query: str, limit: int = 10) -> List[Dict]:
        """Search through indexed items (for testing)"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Search by name first
        cursor.execute('''
            SELECT name, category, url, description, location, price, rarity, images
            FROM aqw_items 
            WHERE name LIKE ? OR content LIKE ?
            ORDER BY 
                CASE WHEN name LIKE ? THEN 1 ELSE 2 END,
                name
            LIMIT ?
        ''', (f'%{query}%', f'%{query}%', f'%{query}%', limit))
        
        results = []
        for row in cursor.fetchall():
            results.append({
                'name': row[0],
                'category': row[1],
                'url': row[2],
                'description': row[3],
                'location': row[4],
                'price': row[5],
                'rarity': row[6],
                'images': json.loads(row[7]) if row[7] else []
            })
            
        conn.close()
        return results
        
    def get_indexing_status(self) -> Dict:
        """Get current indexing status"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT category, last_indexed, items_count, status
            FROM indexing_status
            ORDER BY last_indexed DESC
        ''')
        
        status = {
            'categories': [],
            'total_items': 0
        }
        
        for row in cursor.fetchall():
            status['categories'].append({
                'category': row[0],
                'last_indexed': row[1],
                'items_count': row[2],
                'status': row[3]
            })
            status['total_items'] += row[2] or 0
            
        conn.close()
        return status
        
    async def start_continuous_indexing(self):
        """Start continuous background indexing"""
        self.running = True
        logger.info(f"Starting continuous AQW indexing (interval: {self.index_interval}s)")
        
        while self.running:
            try:
                await self.full_reindex()
                
                # Wait for next cycle
                if self.running:
                    logger.info(f"Waiting {self.index_interval} seconds until next reindex")
                    await asyncio.sleep(self.index_interval)
                    
            except Exception as e:
                logger.error(f"Error in continuous indexing: {e}")
                if self.running:
                    await asyncio.sleep(300)  # Wait 5 minutes on error
                    
    def stop_indexing(self):
        """Stop continuous indexing"""
        self.running = False
        logger.info("Stopping continuous indexing")

# Global indexer instance
indexer = None

async def start_aqw_indexer():
    """Start the AQW indexer service"""
    global indexer
    
    indexer = AQWIndexer(
        db_path="aqw_index.db",
        index_interval=7200  # 2 hours between full reindex
    )
    
    indexer.init_database()
    
    async with indexer:
        await indexer.start_continuous_indexing()
        
def get_indexer_status():
    """Get current indexer status"""
    global indexer
    if indexer:
        return indexer.get_indexing_status()
    return {'status': 'not_running'}
    
def search_indexed_content(query: str, limit: int = 10):
    """Search indexed content"""
    global indexer
    if indexer:
        return indexer.search_indexed_items(query, limit)
    return []

if __name__ == "__main__":
    # Run indexer standalone
    asyncio.run(start_aqw_indexer())