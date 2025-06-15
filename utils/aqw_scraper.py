"""
AQW Wiki Scraper for items and worlds
Scrapes http://aqwwiki.wikidot.com for item and world information
"""

import asyncio
import aiohttp
import re
from bs4 import BeautifulSoup
from typing import List, Dict, Optional, Tuple
import logging
from urllib.parse import urljoin, quote

logger = logging.getLogger(__name__)

class AQWWikiScraper:
    def __init__(self):
        self.base_url = "http://aqwwiki.wikidot.com"
        self.session = None
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        )
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def search_items(self, query: str, limit: int = 10) -> List[Dict]:
        """Search for items on AQW Wiki"""
        try:
            # Search through different item categories
            categories = [
                'weapons', 'armors', 'helms', 'cloaks', 'pets',
                'misc', 'houses', 'house-items'
            ]
            
            all_items = []
            
            for category in categories:
                if len(all_items) >= limit:
                    break
                    
                items = await self._search_category(category, query, limit - len(all_items))
                all_items.extend(items)
            
            return all_items[:limit]
            
        except Exception as e:
            logger.error(f"Error searching items: {e}")
            return []

    async def search_worlds(self, query: str, limit: int = 10) -> List[Dict]:
        """Search for worlds/maps on AQW Wiki"""
        try:
            worlds_url = f"{self.base_url}/category:locations"
            
            async with self.session.get(worlds_url) as response:
                if response.status != 200:
                    return []
                    
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                worlds = []
                # Find world links
                world_links = soup.find_all('a', href=re.compile(r'^/[^/]+$'))
                
                for link in world_links:
                    if len(worlds) >= limit:
                        break
                        
                    world_name = link.get_text(strip=True)
                    if query.lower() in world_name.lower():
                        world_url = urljoin(self.base_url, link['href'])
                        world_data = await self._get_world_details(world_url, world_name)
                        if world_data:
                            worlds.append(world_data)
                
                return worlds
                
        except Exception as e:
            logger.error(f"Error searching worlds: {e}")
            return []

    async def _search_category(self, category: str, query: str, limit: int) -> List[Dict]:
        """Search within a specific item category"""
        try:
            category_url = f"{self.base_url}/category:{category}"
            
            async with self.session.get(category_url) as response:
                if response.status != 200:
                    return []
                    
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                items = []
                # Find item links in the category
                item_links = soup.find_all('a', href=re.compile(r'^/[^/]+$'))
                
                for link in item_links:
                    if len(items) >= limit:
                        break
                        
                    item_name = link.get_text(strip=True)
                    if query.lower() in item_name.lower():
                        item_url = urljoin(self.base_url, link['href'])
                        item_data = await self._get_item_details(item_url, item_name, category)
                        if item_data:
                            items.append(item_data)
                
                return items
                
        except Exception as e:
            logger.error(f"Error searching category {category}: {e}")
            return []

    async def _get_item_details(self, item_url: str, item_name: str, category: str) -> Optional[Dict]:
        """Get detailed information about a specific item"""
        try:
            async with self.session.get(item_url) as response:
                if response.status != 200:
                    return None
                    
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Extract item information
                item_data = {
                    'name': item_name,
                    'url': item_url,
                    'category': category.title(),
                    'type': 'item',
                    'images': [],
                    'rarity': 'Unknown',
                    'description': '',
                    'stats': {},
                    'location': 'Unknown'
                }
                
                # Extract images
                images = soup.find_all('img')
                for img in images:
                    src = img.get('src')
                    if src and ('/local--files/' in src or '/local--resized-images/' in src):
                        full_url = urljoin(self.base_url, src)
                        item_data['images'].append(full_url)
                
                # Extract rarity
                rarity_patterns = [
                    r'rarity[:\s]*([^<\n]+)',
                    r'rare[:\s]*([^<\n]+)',
                    r'(legend|legendary|rare|common|uncommon|epic)',
                ]
                
                page_text = soup.get_text()
                for pattern in rarity_patterns:
                    match = re.search(pattern, page_text, re.IGNORECASE)
                    if match:
                        item_data['rarity'] = match.group(1).strip().title()
                        break
                
                # Extract description
                content_div = soup.find('div', {'id': 'page-content'})
                if content_div:
                    paragraphs = content_div.find_all('p')
                    if paragraphs:
                        item_data['description'] = paragraphs[0].get_text(strip=True)[:500]
                
                # Extract stats/requirements
                stats_patterns = [
                    r'level[:\s]*(\d+)',
                    r'damage[:\s]*([0-9\-\s]+)',
                    r'defense[:\s]*([0-9\-\s]+)',
                    r'required[:\s]*([^<\n]+)',
                ]
                
                for pattern in stats_patterns:
                    match = re.search(pattern, page_text, re.IGNORECASE)
                    if match:
                        key = pattern.split('[')[0].title()
                        item_data['stats'][key] = match.group(1).strip()
                
                # Extract location/how to get
                location_patterns = [
                    r'location[:\s]*([^<\n]+)',
                    r'dropped by[:\s]*([^<\n]+)',
                    r'shop[:\s]*([^<\n]+)',
                    r'quest[:\s]*([^<\n]+)',
                ]
                
                for pattern in location_patterns:
                    match = re.search(pattern, page_text, re.IGNORECASE)
                    if match:
                        item_data['location'] = match.group(1).strip()[:200]
                        break
                
                return item_data if item_data['images'] else None
                
        except Exception as e:
            logger.error(f"Error getting item details for {item_url}: {e}")
            return None

    async def _get_world_details(self, world_url: str, world_name: str) -> Optional[Dict]:
        """Get detailed information about a specific world/location"""
        try:
            async with self.session.get(world_url) as response:
                if response.status != 200:
                    return None
                    
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Extract world information
                world_data = {
                    'name': world_name,
                    'url': world_url,
                    'type': 'world',
                    'images': [],
                    'description': '',
                    'level_range': 'Unknown',
                    'npcs': [],
                    'monsters': [],
                    'shops': []
                }
                
                # Extract images
                images = soup.find_all('img')
                for img in images:
                    src = img.get('src')
                    if src and ('/local--files/' in src or '/local--resized-images/' in src):
                        full_url = urljoin(self.base_url, src)
                        world_data['images'].append(full_url)
                
                # Extract description
                content_div = soup.find('div', {'id': 'page-content'})
                if content_div:
                    paragraphs = content_div.find_all('p')
                    if paragraphs:
                        world_data['description'] = paragraphs[0].get_text(strip=True)[:500]
                
                # Extract level range
                page_text = soup.get_text()
                level_match = re.search(r'level[:\s]*(\d+[\-\s]*\d*)', page_text, re.IGNORECASE)
                if level_match:
                    world_data['level_range'] = level_match.group(1).strip()
                
                # Extract NPCs, monsters, shops from lists
                lists = soup.find_all(['ul', 'ol'])
                for list_elem in lists:
                    items = [li.get_text(strip=True) for li in list_elem.find_all('li')]
                    
                    # Categorize based on context
                    list_text = str(list_elem.get_previous_sibling())
                    if any(keyword in list_text.lower() for keyword in ['npc', 'character']):
                        world_data['npcs'].extend(items)
                    elif any(keyword in list_text.lower() for keyword in ['monster', 'enemy', 'mob']):
                        world_data['monsters'].extend(items)
                    elif any(keyword in list_text.lower() for keyword in ['shop', 'store']):
                        world_data['shops'].extend(items)
                
                return world_data if world_data['images'] else None
                
        except Exception as e:
            logger.error(f"Error getting world details for {world_url}: {e}")
            return None

    async def get_item_by_url(self, url: str) -> Optional[Dict]:
        """Get item details by direct URL"""
        item_name = url.split('/')[-1].replace('-', ' ').title()
        return await self._get_item_details(url, item_name, 'Direct')

    async def get_world_by_url(self, url: str) -> Optional[Dict]:
        """Get world details by direct URL"""
        world_name = url.split('/')[-1].replace('-', ' ').title()
        return await self._get_world_details(url, world_name)

# Utility functions for the bot
async def search_aqw_items(query: str, limit: int = 10) -> List[Dict]:
    """Search for AQW items"""
    async with AQWWikiScraper() as scraper:
        return await scraper.search_items(query, limit)

async def search_aqw_worlds(query: str, limit: int = 10) -> List[Dict]:
    """Search for AQW worlds"""
    async with AQWWikiScraper() as scraper:
        return await scraper.search_worlds(query, limit)

async def get_aqw_item_details(url: str) -> Optional[Dict]:
    """Get detailed AQW item information"""
    async with AQWWikiScraper() as scraper:
        return await scraper.get_item_by_url(url)

async def get_aqw_world_details(url: str) -> Optional[Dict]:
    """Get detailed AQW world information"""
    async with AQWWikiScraper() as scraper:
        return await scraper.get_world_by_url(url)