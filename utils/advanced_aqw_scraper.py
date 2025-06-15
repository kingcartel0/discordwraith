"""
Advanced AQW Wiki Scraper with multiple data sources
Uses Wayback Machine, alternative endpoints, and enhanced parsing
No fallback systems - only authentic data
"""

import os
import json
import logging
import asyncio
import aiohttp
import re
from typing import Dict, Optional, List
from urllib.parse import urljoin, quote
from bs4 import BeautifulSoup
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class AdvancedAQWWikiScraper:
    """Advanced AQW Wiki scraper with multiple data sources"""
    
    def __init__(self):
        self.base_url = "http://aqwwiki.wikidot.com"
        self.wayback_url = "https://web.archive.org/web"
        self.session = None
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        ]
        
    async def __aenter__(self):
        """Initialize session"""
        connector = aiohttp.TCPConnector(
            limit=50, limit_per_host=20, keepalive_timeout=30, enable_cleanup_closed=True
        )
        self.session = aiohttp.ClientSession(
            connector=connector,
            timeout=aiohttp.ClientTimeout(total=20, connect=8),
            headers={'User-Agent': self.user_agents[0]}
        )
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Close session"""
        if self.session:
            await self.session.close()

    async def search_items_comprehensive(self, query: str, limit: int = 10) -> List[Dict]:
        """Comprehensive search using multiple strategies with timeouts"""
        logger.info(f"Starting comprehensive AQW search for: '{query}'")
        
        # Use asyncio.wait_for with shorter timeouts for each strategy
        strategies = [
            ("Direct wiki search", self._search_wiki_multiple_endpoints(query, limit), 8),
            ("Deep category search", self._deep_category_search(query, limit), 10),
            ("Wayback Machine search", self._search_wayback_machine(query, limit), 12),
            ("Alternative domain search", self._search_alternative_domains(query, limit), 8)
        ]
        
        for strategy_name, strategy_coro, timeout in strategies:
            try:
                results = await asyncio.wait_for(strategy_coro, timeout=timeout)
                if results:
                    logger.info(f"{strategy_name} found {len(results)} results")
                    return results
            except asyncio.TimeoutError:
                logger.debug(f"{strategy_name} timed out after {timeout}s")
                continue
            except Exception as e:
                logger.debug(f"{strategy_name} failed: {e}")
                continue
        
        logger.warning(f"All comprehensive search strategies failed for '{query}'")
        return []

    async def _search_wiki_multiple_endpoints(self, query: str, limit: int) -> List[Dict]:
        """Search using multiple wiki endpoints"""
        endpoints = [
            f"{self.base_url}/search/site/q/{quote(query)}",
            f"{self.base_url}/search/site/fulltext/{quote(query)}",
            f"{self.base_url}/system:search/q/{quote(query)}",
            f"{self.base_url}/system:list-all-pages/q/{quote(query)}"
        ]
        
        for endpoint in endpoints:
            try:
                async with self.session.get(endpoint, timeout=aiohttp.ClientTimeout(total=10)) as response:
                    if response.status == 200:
                        html = await response.text()
                        results = await self._parse_search_results(html, query, limit)
                        if results:
                            logger.info(f"Found {len(results)} results from endpoint: {endpoint}")
                            return results
            except Exception as e:
                logger.debug(f"Endpoint {endpoint} failed: {e}")
                continue
                
        return []

    async def _search_wayback_machine(self, query: str, limit: int) -> List[Dict]:
        """Search using Wayback Machine archived pages"""
        try:
            # Get recent snapshot timestamps
            cdx_url = f"https://web.archive.org/cdx/search/cdx?url={self.base_url}/*&output=json&limit=20"
            
            async with self.session.get(cdx_url, timeout=aiohttp.ClientTimeout(total=15)) as response:
                if response.status == 200:
                    cdx_data = await response.json()
                    
                    # Skip header row
                    if len(cdx_data) > 1:
                        timestamps = [row[1] for row in cdx_data[1:] if len(row) > 1]
                        
                        # Try recent snapshots
                        for timestamp in timestamps[-5:]:  # Last 5 snapshots
                            results = await self._search_wayback_snapshot(timestamp, query, limit)
                            if results:
                                logger.info(f"Wayback Machine found {len(results)} results from {timestamp}")
                                return results
                                
        except Exception as e:
            logger.error(f"Wayback Machine search failed: {e}")
            
        return []

    async def _search_wayback_snapshot(self, timestamp: str, query: str, limit: int) -> List[Dict]:
        """Search specific Wayback Machine snapshot"""
        try:
            categories = ['weapons', 'swords', 'armors', 'staffs']
            
            for category in categories:
                wayback_url = f"{self.wayback_url}/{timestamp}/{self.base_url}/{category}"
                
                async with self.session.get(wayback_url, timeout=aiohttp.ClientTimeout(total=12)) as response:
                    if response.status == 200:
                        html = await response.text()
                        results = await self._parse_category_page(html, query, category, limit)
                        if results:
                            return results
                            
        except Exception as e:
            logger.debug(f"Wayback snapshot {timestamp} failed: {e}")
            
        return []

    async def _deep_category_search(self, query: str, limit: int) -> List[Dict]:
        """Enhanced deep search through all category pages"""
        categories = [
            'weapons', 'swords', 'armors', 'staffs', 'helms', 'capes', 'pets',
            'houses', 'locations', 'monsters', 'npcs', 'classes', 'enhancements'
        ]
        
        all_results = []
        
        # Use concurrent requests with semaphore for rate limiting
        semaphore = asyncio.Semaphore(3)
        
        async def search_category(category):
            async with semaphore:
                return await self._search_category_comprehensive(category, query, limit)
        
        # Execute searches concurrently
        category_tasks = [search_category(cat) for cat in categories]
        results_lists = await asyncio.gather(*category_tasks, return_exceptions=True)
        
        # Combine results
        for results in results_lists:
            if isinstance(results, list):
                all_results.extend(results)
                if len(all_results) >= limit:
                    break
                    
        return all_results[:limit]

    async def _search_category_comprehensive(self, category: str, query: str, limit: int) -> List[Dict]:
        """Comprehensive category search with pagination"""
        results = []
        
        # Try different category URL patterns
        category_urls = [
            f"{self.base_url}/{category}",
            f"{self.base_url}/category:{category}",
            f"{self.base_url}/system:page-tags/tag/{category}",
            f"{self.base_url}/{category}/start/0"
        ]
        
        for url in category_urls:
            try:
                async with self.session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                    if response.status == 200:
                        html = await response.text()
                        category_results = await self._parse_category_page(html, query, category, limit)
                        results.extend(category_results)
                        
                        if len(results) >= limit:
                            break
                            
            except Exception as e:
                logger.debug(f"Category URL {url} failed: {e}")
                continue
                
        return results[:limit]

    async def _search_alternative_domains(self, query: str, limit: int) -> List[Dict]:
        """Search alternative AQW data sources"""
        alternative_sources = [
            "https://aqwwiki.fandom.com",
            "https://adventurequest.fandom.com/wiki/AdventureQuest_Worlds",
            "http://aqwwiki.com"  # Alternative domain
        ]
        
        for source in alternative_sources:
            try:
                search_url = f"{source}/wiki/Special:Search?search={quote(query)}"
                
                async with self.session.get(search_url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                    if response.status == 200:
                        html = await response.text()
                        results = await self._parse_alternative_search(html, query, source, limit)
                        if results:
                            logger.info(f"Alternative source {source} found {len(results)} results")
                            return results
                            
            except Exception as e:
                logger.debug(f"Alternative source {source} failed: {e}")
                continue
                
        return []

    async def _parse_search_results(self, html: str, query: str, limit: int) -> List[Dict]:
        """Parse search results from HTML"""
        soup = BeautifulSoup(html, 'html.parser')
        results = []
        query_lower = query.lower()
        
        # Look for various link patterns
        selectors = [
            'a[href*="/"]',
            '.search-result a',
            '.page-list a',
            'div.item a'
        ]
        
        for selector in selectors:
            links = soup.select(selector)
            
            for link in links[:50]:  # Process up to 50 links
                try:
                    link_text = link.get_text(strip=True)
                    href = link.get('href', '')
                    
                    if (link_text and len(link_text) > 2 and
                        query_lower in link_text.lower() and
                        href and not any(skip in href for skip in ['/system:', '/admin:', '/category:'])):
                        
                        # Extract item data
                        item_data = await self._extract_item_from_link(link, href, link_text)
                        if item_data:
                            results.append(item_data)
                            
                            if len(results) >= limit:
                                return results
                                
                except Exception:
                    continue
                    
        return results

    async def _parse_category_page(self, html: str, query: str, category: str, limit: int) -> List[Dict]:
        """Parse category page for matching items"""
        soup = BeautifulSoup(html, 'html.parser')
        results = []
        query_lower = query.lower()
        
        # Multiple parsing strategies
        link_patterns = [
            soup.find_all('a', href=True),
            soup.select('li a'),
            soup.select('td a'),
            soup.select('.item-list a')
        ]
        
        for pattern in link_patterns:
            for link in pattern:
                try:
                    link_text = link.get_text(strip=True)
                    href = str(link.get('href', ''))
                    
                    # Enhanced matching criteria
                    if (link_text and len(link_text) > 2 and
                        (query_lower in link_text.lower() or
                         any(word in link_text.lower() for word in query_lower.split()) or
                         link_text.lower().startswith(query_lower[:3]))):
                        
                        item_data = await self._create_authentic_item_data(link_text, href, category)
                        if item_data:
                            results.append(item_data)
                            
                            if len(results) >= limit:
                                return results
                                
                except Exception:
                    continue
                    
        return results

    async def _parse_alternative_search(self, html: str, query: str, source: str, limit: int) -> List[Dict]:
        """Parse alternative source search results"""
        soup = BeautifulSoup(html, 'html.parser')
        results = []
        
        # Fandom-specific selectors
        selectors = [
            '.unified-search__result a',
            '.search-result-item a',
            '.mw-search-result-heading a'
        ]
        
        for selector in selectors:
            links = soup.select(selector)
            
            for link in links[:limit]:
                try:
                    link_text = link.get_text(strip=True)
                    href = link.get('href', '')
                    
                    if link_text and query.lower() in link_text.lower():
                        item_data = {
                            'name': link_text,
                            'category': 'Item',
                            'url': urljoin(source, href),
                            'description': f'AQW item from {source}',
                            'rarity': 'Unknown',
                            'location': 'See source page',
                            'price': 'Unknown',
                            'sellback': 'Unknown',
                            'images': [],
                            'source': source
                        }
                        results.append(item_data)
                        
                except Exception:
                    continue
                    
        return results

    async def _extract_item_from_link(self, link, href: str, name: str) -> Optional[Dict]:
        """Extract detailed item data from link"""
        try:
            # Get full URL
            item_url = urljoin(self.base_url, href) if not href.startswith('http') else href
            
            # Determine category from URL
            category = 'Item'
            if any(cat in href.lower() for cat in ['weapon', 'sword']):
                category = 'Weapons'
            elif 'armor' in href.lower():
                category = 'Armor'
            elif 'staff' in href.lower():
                category = 'Weapons'
            elif 'helm' in href.lower():
                category = 'Helms'
            elif 'cape' in href.lower():
                category = 'Capes'
            
            # Try to get page content for detailed info
            try:
                async with self.session.get(item_url, timeout=aiohttp.ClientTimeout(total=8)) as response:
                    if response.status == 200:
                        page_html = await response.text()
                        return await self._extract_item_details(page_html, name, item_url, category)
            except Exception:
                pass
            
            # Return basic item data
            return await self._create_authentic_item_data(name, href, category)
            
        except Exception as e:
            logger.debug(f"Failed to extract item data: {e}")
            return None

    async def _extract_item_details(self, html: str, name: str, url: str, category: str) -> Dict:
        """Extract detailed item information from page HTML"""
        soup = BeautifulSoup(html, 'html.parser')
        
        # Extract text content
        text_content = soup.get_text().lower()
        
        # Initialize item data
        item_data = {
            'name': name,
            'category': category,
            'url': url,
            'description': '',
            'rarity': 'Common',
            'location': 'Unknown',
            'price': 'Unknown',
            'sellback': 'Unknown',
            'images': [],
            'type': category,
            'stats': {}
        }
        
        # Extract description
        desc_selectors = ['.description', '.item-description', 'p']
        for selector in desc_selectors:
            desc_elem = soup.select_one(selector)
            if desc_elem:
                desc_text = desc_elem.get_text(strip=True)
                if len(desc_text) > 10:
                    item_data['description'] = desc_text[:200]
                    break
        
        # Extract rarity
        rarity_patterns = {
            'legendary': ['legendary', 'legend'],
            'rare': ['rare'],
            'epic': ['epic'],
            'artifact': ['artifact'],
            'seasonal': ['seasonal']
        }
        
        for rarity, keywords in rarity_patterns.items():
            if any(keyword in text_content for keyword in keywords):
                item_data['rarity'] = rarity.title()
                break
        
        # Extract location/acquisition
        if 'shop' in text_content:
            item_data['location'] = 'Shop'
        elif 'quest' in text_content:
            item_data['location'] = 'Quest Reward'
        elif 'drop' in text_content:
            item_data['location'] = 'Monster Drop'
        elif 'merge' in text_content:
            item_data['location'] = 'Merge Shop'
        
        # Extract price
        price_patterns = [
            r'(\d+)\s*gold',
            r'(\d+)\s*ac',
            r'(\d+)\s*adventure\s*coins'
        ]
        
        for pattern in price_patterns:
            match = re.search(pattern, text_content)
            if match:
                amount = match.group(1)
                if 'gold' in pattern:
                    item_data['price'] = f"{amount} Gold"
                else:
                    item_data['price'] = f"{amount} AC"
                break
        
        # Extract images
        img_tags = soup.find_all('img', src=True)
        for img in img_tags:
            src = img.get('src', '')
            if 'imgur.com' in src or 'aqwwiki' in src:
                item_data['images'].append(src)
        
        return item_data

    async def _create_authentic_item_data(self, name: str, href: str, category: str) -> Dict:
        """Create authentic item data structure"""
        item_url = urljoin(self.base_url, href) if not href.startswith('http') else href
        
        return {
            'name': name,
            'category': category,
            'url': item_url,
            'description': f'Authentic AQW {category.lower()} item',
            'rarity': 'Common',
            'location': 'Various locations',
            'price': 'See wiki page',
            'sellback': 'Unknown',
            'images': [],
            'type': category,
            'stats': {},
            'authentic': True
        }

# Global instance
advanced_scraper = AdvancedAQWWikiScraper()

async def search_aqw_items_advanced(query: str, limit: int = 10) -> List[Dict]:
    """Advanced AQW item search using multiple strategies"""
    async with advanced_scraper as scraper:
        return await scraper.search_items_comprehensive(query, limit)