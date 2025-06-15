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
import json
import os
from openai import OpenAI

logger = logging.getLogger(__name__)

class AQWWikiScraper:
    def __init__(self):
        self.base_url = "http://aqwwiki.wikidot.com"
        self.session = None
        self.openai_client = None
        self._init_openai()
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        )
        return self
        
    def _init_openai(self):
        """Initialize OpenAI client for intelligent content extraction"""
        try:
            openai_key = os.environ.get("OPENAI_API_KEY")
            if openai_key:
                self.openai_client = OpenAI(api_key=openai_key)
                logger.info("OpenAI client initialized for intelligent scraping")
            else:
                logger.warning("OpenAI API key not found - falling back to basic scraping")
        except Exception as e:
            logger.error(f"Failed to initialize OpenAI client: {e}")
            self.openai_client = None
    
    async def _extract_item_data_with_ai(self, html_content: str, item_name: str, item_url: str) -> Dict:
        """Use OpenAI to intelligently extract item data from HTML content"""
        if not self.openai_client:
            return self._extract_item_data_basic(html_content, item_name, item_url)
        
        try:
            # the newest OpenAI model is "gpt-4o" which was released May 13, 2024.
            # do not change this unless explicitly requested by the user
            response = self.openai_client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "system", 
                        "content": """You are an expert at extracting structured data from AQW Wiki HTML pages. 
                        Extract item information and return it as JSON with these exact fields:
                        - name: item name
                        - description: item description or lore
                        - location: where to get the item (shop, drop, quest, etc.)
                        - price: cost in gold/AC/etc (use "N/A" if not applicable)
                        - sellback: sellback price (use "N/A" if not applicable) 
                        - rarity: item rarity level
                        - type: item type/category (weapon, armor, etc.)
                        - special_notes: any special notes, requirements, or effects
                        - images: array of image URLs found on the page
                        - stats: any stat information (damage, defense, etc.)
                        
                        Return only valid JSON. If a field cannot be determined, use "Unknown" or "N/A" as appropriate."""
                    },
                    {
                        "role": "user", 
                        "content": f"Extract data for item '{item_name}' from this HTML:\n\n{html_content[:8000]}"
                    }
                ],
                response_format={"type": "json_object"},
                max_tokens=1000
            )
            
            result = json.loads(response.choices[0].message.content)
            
            # Add URL and ensure all required fields
            result['url'] = item_url
            result['category'] = result.get('type', 'Unknown')
            
            # Ensure images is a list
            if 'images' not in result or not isinstance(result['images'], list):
                result['images'] = []
                
            return result
            
        except Exception as e:
            logger.warning(f"AI extraction failed for {item_name}: {e}")
            return self._extract_item_data_basic(html_content, item_name, item_url)
    
    def _extract_item_data_basic(self, html_content: str, item_name: str, item_url: str) -> Dict:
        """Basic fallback extraction method"""
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Extract basic information
        data = {
            'name': item_name,
            'url': item_url,
            'category': 'Unknown',
            'description': 'N/A',
            'location': 'Unknown',
            'price': 'N/A',
            'sellback': 'N/A',
            'rarity': 'Unknown',
            'type': 'Unknown',
            'special_notes': 'N/A',
            'images': [],
            'stats': 'N/A'
        }
        
        # Try to extract images
        img_tags = soup.find_all('img')
        for img in img_tags:
            src = img.get('src', '')
            if src and 'http' in src:
                data['images'].append(src)
        
        return data

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def search_items(self, query: str, limit: int = 10) -> List[Dict]:
        """Search for items on AQW Wiki"""
        try:
            # Initialize session if not already done
            if not self.session:
                self.session = aiohttp.ClientSession(
                    timeout=aiohttp.ClientTimeout(total=30),
                    headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
                )
            
            all_items = []
            query_lower = query.lower()
            
            # Search through actual AQW Wiki category pages
            category_urls = [
                f"{self.base_url}/weapons",
                f"{self.base_url}/armors", 
                f"{self.base_url}/swords",
                f"{self.base_url}/staffs"
            ]
            
            for category_url in category_urls:
                if len(all_items) >= limit:
                    break
                    
                try:
                    async with self.session.get(category_url) as response:
                        if response.status != 200:
                            print(f"Error accessing {category_url}: HTTP {response.status}")
                            continue
                        
                        html = await response.text()
                        if not html:
                            print(f"Empty response from {category_url}")
                            continue
                            
                        soup = BeautifulSoup(html, 'html.parser')
                        if not soup:
                            print(f"Failed to parse HTML from {category_url}")
                            continue
                        
                        # Find all item links on the category page
                        links = soup.find_all('a', href=True)
                        
                        for link in links:
                            if len(all_items) >= limit:
                                break
                                
                            link_text = link.get_text(strip=True)
                            href = link.get('href', '')
                            
                            # Filter for items that match our query
                            if (href and link_text and len(link_text) > 2 and
                                query_lower in link_text.lower() and
                                not any(skip in href for skip in ['/category:', '/system:', '/admin:', 'wikidot.com'])):
                                
                                # Extract category from URL
                                category = category_url.split('/')[-1].title()
                                
                                item_url = urljoin(self.base_url, href) if not href.startswith('http') else href
                                item_data = await self._get_item_details(item_url, link_text, category)
                                if item_data:
                                    all_items.append(item_data)
                
                except Exception as e:
                    logger.error(f"Error searching category {category_url}: {e}")
                    continue
            
            return all_items[:limit]
            
        except Exception as e:
            logger.error(f"Error searching items: {e}")
            return []

    async def search_worlds(self, query: str, limit: int = 10) -> List[Dict]:
        """Search for worlds/maps on AQW Wiki"""
        try:
            all_worlds = []
            query_lower = query.lower()
            
            # Search the locations page for worlds/maps
            locations_url = f"{self.base_url}/locations"
            
            try:
                async with self.session.get(locations_url) as response:
                    if response.status == 200:
                        html = await response.text()
                        soup = BeautifulSoup(html, 'html.parser')
                        
                        # Find all location links
                        links = soup.find_all('a', href=True)
                        
                        for link in links:
                            if len(all_worlds) >= limit:
                                break
                                
                            link_text = link.get_text(strip=True)
                            href = link.get('href', '')
                            
                            # Filter for worlds that match our query
                            if (href and link_text and len(link_text) > 2 and
                                query_lower in link_text.lower() and
                                not any(skip in href for skip in ['/category:', '/system:', '/admin:', 'wikidot.com'])):
                                
                                world_url = urljoin(self.base_url, href) if not href.startswith('http') else href
                                world_data = await self._get_world_details(world_url, link_text)
                                if world_data:
                                    all_worlds.append(world_data)
            
            except Exception as e:
                logger.error(f"Error searching locations: {e}")
            
            return all_worlds[:limit]
                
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

    async def _search_category_enhanced(self, category: str, query: str, limit: int) -> List[Dict]:
        """Enhanced search within a specific item category with partial name matching"""
        try:
            # Use direct category page and search
            category_url = f"{self.base_url}/category:{category}"
            
            async with self.session.get(category_url) as response:
                if response.status != 200:
                    return []
                    
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                items = []
                query_lower = query.lower()
                query_words = query_lower.split()
                
                # Find all links that could be items
                all_links = soup.find_all('a', href=True)
                
                for link in all_links:
                    if len(items) >= limit:
                        break
                        
                    item_name = link.get_text(strip=True)
                    item_name_lower = item_name.lower()
                    
                    # Enhanced partial matching
                    match_found = False
                    
                    # Exact substring match
                    if query_lower in item_name_lower:
                        match_found = True
                    
                    # Word-based matching (any word in query matches any word in item name)
                    elif any(word in item_name_lower for word in query_words if len(word) > 2):
                        match_found = True
                    
                    # Starting letters match
                    elif item_name_lower.startswith(query_lower):
                        match_found = True
                    
                    if match_found and len(item_name) > 2:
                        href = link.get('href', '')
                        if href and not any(skip in href for skip in ['/category:', '/system:', '/admin:']):
                            item_url = urljoin(self.base_url, href)
                            item_data = await self._get_item_details(item_url, item_name, category)
                            if item_data:
                                items.append(item_data)
                
                return items
                
        except Exception as e:
            logger.error(f"Error in enhanced category search {category}: {e}")
            return []

    async def _search_site_wide(self, query: str, limit: int) -> List[Dict]:
        """Perform site-wide search using multiple strategies"""
        try:
            results = []
            
            # Strategy 1: Try the wiki's search function
            search_results = await self._wiki_search(query, limit)
            results.extend(search_results)
            
            # Strategy 2: Try browsing popular item pages directly
            if len(results) < limit:
                popular_pages = [
                    f"{self.base_url}/weapons",
                    f"{self.base_url}/armors", 
                    f"{self.base_url}/items",
                    f"{self.base_url}/helms",
                    f"{self.base_url}/cloaks"
                ]
                
                for page_url in popular_pages:
                    if len(results) >= limit:
                        break
                    page_results = await self._search_page_content(page_url, query, limit - len(results))
                    results.extend(page_results)
            
            return results[:limit]
            
        except Exception as e:
            logger.error(f"Error in site-wide search: {e}")
            return []

    async def _wiki_search(self, query: str, limit: int) -> List[Dict]:
        """Use the wiki's built-in search if available"""
        try:
            # Try wikidot search
            search_url = f"{self.base_url}/search/site"
            params = {'query': query}
            
            async with self.session.get(search_url, params=params) as response:
                if response.status != 200:
                    return []
                
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                results = []
                # Look for search result links
                result_links = soup.find_all('a', href=True)
                
                for link in result_links[:limit * 2]:  # Get extra to filter
                    if len(results) >= limit:
                        break
                        
                    href = link.get('href', '')
                    text = link.get_text(strip=True)
                    
                    if href and text and len(text) > 2:
                        if not any(skip in href for skip in ['/search', '/category:', '/system:']):
                            item_url = urljoin(self.base_url, href)
                            item_data = await self._get_item_details(item_url, text, "search")
                            if item_data:
                                results.append(item_data)
                
                return results
                
        except Exception as e:
            logger.error(f"Error in wiki search: {e}")
            return []

    async def _search_page_content(self, page_url: str, query: str, limit: int) -> List[Dict]:
        """Search for items within a specific page's content"""
        try:
            async with self.session.get(page_url) as response:
                if response.status != 200:
                    return []
                
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                results = []
                query_lower = query.lower()
                
                # Find all text that might contain item names
                all_links = soup.find_all('a', href=True)
                
                for link in all_links:
                    if len(results) >= limit:
                        break
                        
                    link_text = link.get_text(strip=True)
                    if query_lower in link_text.lower() and len(link_text) > 2:
                        href = link.get('href', '')
                        if href:
                            item_url = urljoin(self.base_url, href)
                            item_data = await self._get_item_details(item_url, link_text, "content")
                            if item_data:
                                results.append(item_data)
                
                return results
                
        except Exception as e:
            logger.error(f"Error searching page content: {e}")
            return []

    async def _search_main_site(self, query: str, limit: int) -> List[Dict]:
        """Search using the main site search functionality"""
        try:
            # Use the main search endpoint
            search_url = f"{self.base_url}/search:main"
            params = {'q': query}
            
            async with self.session.get(search_url, params=params) as response:
                if response.status != 200:
                    return []
                
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                results = []
                query_lower = query.lower()
                
                # Find all links that might be items
                all_links = soup.find_all('a', href=True)
                
                for link in all_links[:limit * 3]:  # Get more to filter
                    if len(results) >= limit:
                        break
                        
                    link_text = link.get_text(strip=True)
                    href = link.get('href', '')
                    
                    # Check if this looks like an item and matches our query
                    if (href and link_text and len(link_text) > 2 and 
                        query_lower in link_text.lower() and
                        not any(skip in href for skip in ['/search', '/category:', '/system:', '/admin:'])):
                        
                        item_url = urljoin(self.base_url, href)
                        item_data = await self._get_item_details(item_url, link_text, "search")
                        if item_data:
                            results.append(item_data)
                
                return results
                
        except Exception as e:
            logger.error(f"Error in main site search: {e}")
            return []

    async def _search_items_by_tag(self, query: str, limit: int) -> List[Dict]:
        """Search using the search-items-by-tag endpoint"""
        try:
            search_url = f"{self.base_url}/search-items-by-tag"
            
            async with self.session.get(search_url) as response:
                if response.status != 200:
                    return []
                
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                results = []
                query_lower = query.lower()
                query_words = query_lower.split()
                
                # Find all links that could be items
                all_links = soup.find_all('a', href=True)
                
                for link in all_links:
                    if len(results) >= limit:
                        break
                        
                    link_text = link.get_text(strip=True)
                    href = link.get('href', '')
                    
                    if not href or not link_text or len(link_text) < 3:
                        continue
                    
                    link_text_lower = link_text.lower()
                    
                    # Enhanced matching
                    match_found = False
                    
                    # Exact substring match
                    if query_lower in link_text_lower:
                        match_found = True
                    
                    # Word-based matching
                    elif any(word in link_text_lower for word in query_words if len(word) > 2):
                        match_found = True
                    
                    # Starting match
                    elif link_text_lower.startswith(query_lower):
                        match_found = True
                    
                    if match_found and not any(skip in href for skip in ['/search', '/category:', '/system:']):
                        item_url = urljoin(self.base_url, href)
                        item_data = await self._get_item_details(item_url, link_text, "items")
                        if item_data:
                            results.append(item_data)
                
                return results
                
        except Exception as e:
            logger.error(f"Error in items by tag search: {e}")
            return []

    async def _search_item_locations(self, query: str, limit: int) -> List[Dict]:
        """Search through known item locations and shops"""
        try:
            # Known item-rich locations from AQW Wiki
            location_urls = [
                f"{self.base_url}/shops",
                f"{self.base_url}/merge-shops", 
                f"{self.base_url}/hair-shops",
                f"{self.base_url}/locations"
            ]
            
            results = []
            query_lower = query.lower()
            
            for location_url in location_urls:
                if len(results) >= limit:
                    break
                    
                try:
                    async with self.session.get(location_url) as response:
                        if response.status != 200:
                            continue
                        
                        html = await response.text()
                        soup = BeautifulSoup(html, 'html.parser')
                        
                        # Find all links
                        links = soup.find_all('a', href=True)
                        
                        for link in links:
                            if len(results) >= limit:
                                break
                                
                            link_text = link.get_text(strip=True)
                            href = link.get('href', '')
                            
                            if (href and link_text and len(link_text) > 2 and
                                query_lower in link_text.lower() and
                                not any(skip in href for skip in ['/search', '/category:', '/system:'])):
                                
                                item_url = urljoin(self.base_url, href)
                                item_data = await self._get_item_details(item_url, link_text, "location")
                                if item_data:
                                    results.append(item_data)
                
                except Exception as e:
                    logger.error(f"Error searching location {location_url}: {e}")
                    continue
            
            return results
            
        except Exception as e:
            logger.error(f"Error in item location search: {e}")
            return []

    async def _get_item_details(self, item_url: str, item_name: str, category: str) -> Optional[Dict]:
        """Get detailed information about a specific item using AI-powered extraction"""
        try:
            async with self.session.get(item_url) as response:
                if response.status != 200:
                    return None
                    
                html = await response.text()
                
                # Use AI-powered extraction for better data quality
                item_data = await self._extract_item_data_with_ai(html, item_name, item_url)
                
                # Ensure category is set
                if 'category' not in item_data or not item_data['category']:
                    item_data['category'] = category.title()
                
                # Set type if not present
                if 'type' not in item_data:
                    item_data['type'] = 'item'
                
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