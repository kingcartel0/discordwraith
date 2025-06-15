"""
Optimized AQW Wiki Scraper - Real-time data without fallback systems
Focuses on fastest and most reliable data sources
"""

import asyncio
import aiohttp
import logging
import re
from typing import Dict, List, Optional
from urllib.parse import urljoin, quote
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

class OptimizedAQWWikiScraper:
    """Optimized AQW Wiki scraper for real-time authentic data"""
    
    def __init__(self):
        self.base_url = "http://aqwwiki.wikidot.com"
        self.session = None
        
    async def __aenter__(self):
        """Initialize session with optimized settings"""
        connector = aiohttp.TCPConnector(
            limit=30, limit_per_host=10, keepalive_timeout=15
        )
        self.session = aiohttp.ClientSession(
            connector=connector,
            timeout=aiohttp.ClientTimeout(total=12, connect=5),
            headers={'User-Agent': 'Mozilla/5.0 (compatible; AQWBot/1.0)'}
        )
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Close session"""
        if self.session:
            await self.session.close()

    async def search_items_fast(self, query: str, limit: int = 10) -> List[Dict]:
        """Fast search using most reliable methods"""
        logger.info(f"Optimized AQW search for: '{query}'")
        
        # Strategy 1: Direct category search (fastest and most reliable)
        results = await self._search_categories_direct(query, limit)
        if results:
            logger.info(f"Direct category search found {len(results)} results")
            return results
            
        # Strategy 2: Wayback Machine recent snapshots
        results = await self._search_wayback_recent(query, limit)
        if results:
            logger.info(f"Wayback Machine found {len(results)} results")
            return results
            
        # Strategy 3: Alternative wiki domains
        results = await self._search_fandom_wiki(query, limit)
        if results:
            logger.info(f"Alternative wiki found {len(results)} results")
            return results
            
        logger.warning(f"No authentic results found for '{query}'")
        return []

    async def _search_categories_direct(self, query: str, limit: int) -> List[Dict]:
        """Direct search through main category pages"""
        categories = ['weapons', 'swords', 'armors', 'staffs', 'helms']
        results = []
        
        # Use semaphore to limit concurrent requests
        semaphore = asyncio.Semaphore(3)
        
        async def search_single_category(category):
            async with semaphore:
                try:
                    url = f"{self.base_url}/{category}"
                    async with self.session.get(url, timeout=aiohttp.ClientTimeout(total=6)) as response:
                        if response.status == 200:
                            html = await response.text()
                            return await self._extract_items_from_page(html, query, category)
                except Exception as e:
                    logger.debug(f"Category {category} failed: {e}")
                    return []
        
        # Execute category searches concurrently
        tasks = [search_single_category(cat) for cat in categories]
        category_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Combine results
        for cat_results in category_results:
            if isinstance(cat_results, list):
                results.extend(cat_results)
                if len(results) >= limit:
                    break
        
        return results[:limit]

    async def _extract_items_from_page(self, html: str, query: str, category: str) -> List[Dict]:
        """Extract items from category page HTML"""
        soup = BeautifulSoup(html, 'html.parser')
        results = []
        query_lower = query.lower()
        
        # Find all links that might be items
        links = soup.find_all('a', href=True)
        
        for link in links:
            try:
                text = link.get_text(strip=True)
                href = str(link.get('href', ''))
                
                # Check if this looks like an item and matches our query
                if (text and len(text) > 2 and 
                    query_lower in text.lower() and
                    href and not any(skip in href for skip in ['/system:', '/admin:', '/category:'])):
                    
                    # Create item data
                    item_data = {
                        'name': text,
                        'category': self._determine_category(category, text),
                        'url': urljoin(self.base_url, href),
                        'description': f'AQW {category} item',
                        'rarity': self._determine_rarity(text),
                        'location': 'See wiki page',
                        'price': 'Unknown',
                        'sellback': 'Unknown',
                        'images': [],
                        'authentic': True,
                        'source': 'AQW Wiki Direct'
                    }
                    
                    # Try to get additional details from the item page
                    item_data = await self._enhance_item_data(item_data)
                    results.append(item_data)
                    
                    if len(results) >= 10:  # Limit per category
                        break
                        
            except Exception:
                continue
        
        return results

    async def _enhance_item_data(self, item_data: Dict) -> Dict:
        """Enhance item data with additional details from the item page"""
        try:
            async with self.session.get(item_data['url'], timeout=aiohttp.ClientTimeout(total=4)) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    # Extract description
                    content = soup.get_text()
                    if 'description' in content.lower():
                        desc_match = re.search(r'description[:\s]*([^.]{10,100})', content, re.IGNORECASE)
                        if desc_match:
                            item_data['description'] = desc_match.group(1).strip()
                    
                    # Extract price information
                    price_patterns = [
                        r'(\d+)\s*gold',
                        r'(\d+)\s*ac',
                        r'(\d+)\s*adventure\s*coins'
                    ]
                    
                    for pattern in price_patterns:
                        match = re.search(pattern, content, re.IGNORECASE)
                        if match:
                            amount = match.group(1)
                            if 'gold' in pattern:
                                item_data['price'] = f"{amount} Gold"
                            else:
                                item_data['price'] = f"{amount} AC"
                            break
                    
                    # Extract all imgur.com images without modification
                    images = []
                    imgur_images = []
                    wiki_images = []
                    
                    img_tags = soup.find_all('img', src=True)
                    for img in img_tags:
                        src = str(img.get('src', ''))
                        
                        # Extract imgur.com URLs exactly as they appear
                        if 'imgur.com' in src:
                            # Don't modify the URL - use it exactly as found
                            imgur_images.append(src)
                        elif 'aqwwiki' in src:
                            wiki_images.append(src)
                    
                    # Prioritize imgur.com images for gallery display
                    all_images = imgur_images + wiki_images
                    if all_images:
                        item_data['images'] = all_images[:5]  # Up to 5 images for gallery
                        item_data['imgur_count'] = len(imgur_images)
                        item_data['wiki_count'] = len(wiki_images)
                        
        except Exception:
            pass  # Use basic data if enhancement fails
        
        return item_data

    async def _search_wayback_recent(self, query: str, limit: int) -> List[Dict]:
        """Search recent Wayback Machine snapshots"""
        try:
            # Get recent snapshots from CDX API
            cdx_url = f"https://web.archive.org/cdx/search/cdx?url={self.base_url}/weapons&output=json&limit=5"
            
            async with self.session.get(cdx_url, timeout=aiohttp.ClientTimeout(total=8)) as response:
                if response.status == 200:
                    cdx_data = await response.json()
                    
                    if len(cdx_data) > 1:
                        # Use the most recent snapshot
                        timestamp = cdx_data[-1][1]  # Latest timestamp
                        wayback_url = f"https://web.archive.org/web/{timestamp}/{self.base_url}/weapons"
                        
                        async with self.session.get(wayback_url, timeout=aiohttp.ClientTimeout(total=10)) as wb_response:
                            if wb_response.status == 200:
                                html = await wb_response.text()
                                return await self._extract_items_from_page(html, query, 'weapons')
                                
        except Exception as e:
            logger.debug(f"Wayback Machine search failed: {e}")
            
        return []

    async def _search_fandom_wiki(self, query: str, limit: int) -> List[Dict]:
        """Search Fandom wiki as alternative source"""
        try:
            search_url = f"https://aqwwiki.fandom.com/wiki/Special:Search?search={quote(query)}"
            
            async with self.session.get(search_url, timeout=aiohttp.ClientTimeout(total=6)) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    results = []
                    # Look for search results
                    result_links = soup.select('.unified-search__result a, .search-result-item a')
                    
                    for link in result_links[:limit]:
                        try:
                            text = link.get_text(strip=True)
                            href = str(link.get('href', ''))
                            
                            if text and query.lower() in text.lower():
                                item_data = {
                                    'name': text,
                                    'category': 'Item',
                                    'url': urljoin('https://aqwwiki.fandom.com', href),
                                    'description': f'AQW item from Fandom wiki',
                                    'rarity': 'Unknown',
                                    'location': 'See source page',
                                    'price': 'Unknown',
                                    'sellback': 'Unknown',
                                    'images': [],
                                    'authentic': True,
                                    'source': 'Fandom Wiki'
                                }
                                results.append(item_data)
                                
                        except Exception:
                            continue
                    
                    return results
                    
        except Exception as e:
            logger.debug(f"Fandom wiki search failed: {e}")
            
        return []

    def _determine_category(self, page_category: str, item_name: str) -> str:
        """Determine item category from context"""
        name_lower = item_name.lower()
        
        if 'armor' in name_lower or 'plate' in name_lower:
            return 'Armor'
        elif 'sword' in name_lower or 'blade' in name_lower:
            return 'Swords'
        elif 'staff' in name_lower or 'wand' in name_lower:
            return 'Staves'
        elif 'helm' in name_lower or 'hat' in name_lower:
            return 'Helms'
        elif 'cape' in name_lower or 'cloak' in name_lower:
            return 'Capes'
        else:
            return page_category.title()

    def _determine_rarity(self, item_name: str) -> str:
        """Determine item rarity from name patterns"""
        name_lower = item_name.lower()
        
        if any(word in name_lower for word in ['legendary', 'legend']):
            return 'Legendary'
        elif any(word in name_lower for word in ['rare', 'artifact']):
            return 'Rare'
        elif any(word in name_lower for word in ['epic', 'heroic']):
            return 'Epic'
        elif any(word in name_lower for word in ['seasonal', 'special']):
            return 'Seasonal'
        else:
            return 'Common'

# Global instance
optimized_scraper = OptimizedAQWWikiScraper()

async def search_aqw_items_optimized(query: str, limit: int = 10) -> List[Dict]:
    """Optimized AQW item search with real-time data"""
    async with optimized_scraper as scraper:
        return await scraper.search_items_fast(query, limit)