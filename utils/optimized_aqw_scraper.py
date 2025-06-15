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
    
    def _format_locations(self, location_text: str) -> str:
        """Format location text with proper line separation"""
        if not location_text:
            return "Unknown"
        
        # Clean up the text
        location_text = location_text.strip()
        
        # Split by common separators and format each location on its own line
        separators = [', ', '; ', ' and ', ' & ', ' or ', ' from ']
        locations = [location_text]
        
        for sep in separators:
            new_locations = []
            for loc in locations:
                if sep in loc:
                    new_locations.extend([l.strip() for l in loc.split(sep)])
                else:
                    new_locations.append(loc)
            locations = new_locations
        
        # Filter out empty locations and format
        valid_locations = [loc.strip() for loc in locations if loc.strip()]
        
        if len(valid_locations) > 1:
            return '\n'.join(valid_locations)
        else:
            return location_text
    
    def _extract_rarity_from_content(self, text: str) -> str:
        """Extract rarity information from page content"""
        if not text:
            return "Unknown"
        
        text_lower = text.lower()
        
        # Comprehensive rarity detection
        rarity_keywords = {
            'Legendary': ['legendary', 'legend', 'artifact', 'mythic'],
            'Doom': ['doom', 'doomwood', 'sepulchure', 'undead'],
            'Nulgath': ['nulgath', 'archfiend', 'void', 'nation'],
            'Chaos': ['chaos', 'chaorrupted', 'drakath', 'champion'],
            'Epic': ['epic', 'heroic', 'guardian', 'elite'],
            'Rare': ['rare', 'limited', 'exclusive', 'special edition'],
            'Seasonal': ['seasonal', 'event', 'holiday', 'limited time'],
            'Uncommon': ['uncommon', 'enhanced', 'improved'],
            'Common': ['common', 'basic', 'starter', 'default']
        }
        
        for rarity, keywords in rarity_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                return rarity
        
        return "Unknown"
        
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
        """Enhanced search for both specific and similar items"""
        logger.info(f"Optimized AQW search for: '{query}'")
        
        all_results = []
        
        # Strategy 1: Direct category search with enhanced matching
        direct_results = await self._search_categories_direct(query, limit * 2)  # Get more results for filtering
        all_results.extend(direct_results)
        
        # Strategy 2: Fuzzy search for variations and similar items
        fuzzy_results = await self._fuzzy_search_variations(query, limit)
        all_results.extend(fuzzy_results)
        
        # Strategy 3: Alternative wiki domains for comprehensive coverage
        alt_results = await self._search_fandom_wiki(query, limit)
        all_results.extend(alt_results)
        
        # Remove duplicates and sort by relevance
        seen_names = set()
        unique_results = []
        for item in all_results:
            name_key = item.get('name', '').lower()
            if name_key not in seen_names:
                seen_names.add(name_key)
                unique_results.append(item)
        
        # Sort by match score (highest first)
        unique_results.sort(key=lambda x: x.get('match_score', 0), reverse=True)
        
        if unique_results:
            logger.info(f"Combined search found {len(unique_results)} unique results")
            return unique_results[:limit]
        
        logger.warning(f"No authentic results found for '{query}'")
        return []
    
    async def _fuzzy_search_variations(self, query: str, limit: int) -> List[Dict]:
        """Search for variations and similar items"""
        variations = []
        query_lower = query.lower()
        
        # Generate search variations for better matching
        if ' ' in query:
            words = query.split()
            # Try different word combinations
            for i in range(len(words)):
                for j in range(i + 1, len(words) + 1):
                    variation = ' '.join(words[i:j])
                    if len(variation) > 3 and variation != query:
                        variations.append(variation)
            
            # Try individual important words
            important_words = [w for w in words if len(w) > 4]
            variations.extend(important_words)
        
        # Add common variations and exact term combinations
        if 'sword' in query_lower:
            variations.extend(['blade', 'katana', 'saber', 'weapon'])
            # For "golden star sword", try "golden sword", "star sword" 
            if 'golden' in query_lower and 'star' in query_lower:
                variations.extend(['golden sword', 'star sword', 'gold star'])
        if 'caster' in query_lower:
            variations.extend(['mage', 'wizard', 'staff', 'magic'])
            # For "dark caster", try "dark mage", "shadow caster"
            if 'dark' in query_lower:
                variations.extend(['dark mage', 'shadow caster', 'dark wizard'])
        if 'dark' in query_lower:
            variations.extend(['shadow', 'black', 'void', 'night'])
        if 'golden' in query_lower or 'gold' in query_lower:
            variations.extend(['golden', 'gold', 'gilded', 'aureate'])
        if 'star' in query_lower:
            variations.extend(['stellar', 'astral', 'cosmic'])
        
        # Add partial combinations for multi-word queries
        if len(query.split()) >= 3:
            words = query.split()
            # Try all 2-word combinations
            for i in range(len(words) - 1):
                combo = f"{words[i]} {words[i+1]}"
                if combo not in variations:
                    variations.append(combo)
        
        # Search for variations
        all_variation_results = []
        for variation in variations[:5]:  # Limit variations to prevent too many requests
            results = await self._search_categories_direct(variation, limit // 2)
            for result in results:
                # Mark as related and lower the score
                result['description'] = f"Similar to '{query}' - {result.get('description', '')}"
                result['match_score'] = result.get('match_score', 0) // 2
                all_variation_results.append(result)
        
        return all_variation_results

    async def _search_categories_direct(self, query: str, limit: int) -> List[Dict]:
        """Direct search through comprehensive category pages"""
        # Expanded categories for better coverage
        categories = [
            'weapons', 'swords', 'armors', 'staffs', 'helms', 'daggers',
            'bows', 'guns', 'maces', 'axes', 'spears', 'katanas',
            'cloaks', 'belts', 'necklaces', 'pets', 'classes'
        ]
        results = []
        
        # Use semaphore to limit concurrent requests
        semaphore = asyncio.Semaphore(5)  # Increased for better performance
        
        async def search_single_category(category):
            async with semaphore:
                try:
                    url = f"{self.base_url}/{category}"
                    async with self.session.get(url, timeout=aiohttp.ClientTimeout(total=8)) as response:
                        if response.status == 200:
                            html = await response.text()
                            return await self._extract_items_from_page(html, query, category)
                except Exception as e:
                    logger.debug(f"Category {category} failed: {e}")
                    return []
        
        # For specific searches like "golden star sword", prioritize relevant categories
        query_lower = query.lower()
        priority_categories = []
        
        if 'sword' in query_lower:
            priority_categories = ['swords', 'weapons', 'katanas']
        elif 'caster' in query_lower or 'class' in query_lower:
            priority_categories = ['classes', 'armors', 'weapons']
        elif 'armor' in query_lower or 'armour' in query_lower:
            priority_categories = ['armors', 'helms', 'cloaks']
        elif 'staff' in query_lower or 'wand' in query_lower:
            priority_categories = ['staffs', 'weapons']
        
        # Search priority categories first
        if priority_categories:
            priority_tasks = [search_single_category(cat) for cat in priority_categories]
            priority_results = await asyncio.gather(*priority_tasks, return_exceptions=True)
            
            for cat_results in priority_results:
                if isinstance(cat_results, list):
                    results.extend(cat_results)
        
        # If we still need more results, search remaining categories
        if len(results) < limit:
            remaining_categories = [cat for cat in categories if cat not in priority_categories]
            remaining_tasks = [search_single_category(cat) for cat in remaining_categories]
            remaining_results = await asyncio.gather(*remaining_tasks, return_exceptions=True)
            
            for cat_results in remaining_results:
                if isinstance(cat_results, list):
                    results.extend(cat_results)
                    if len(results) >= limit * 2:  # Get more results for better filtering
                        break
        
        return results[:limit]

    async def _extract_items_from_page(self, html: str, query: str, category: str) -> List[Dict]:
        """Extract items from category page HTML"""
        soup = BeautifulSoup(html, 'html.parser')
        results = []
        query_lower = query.lower()
        query_words = query_lower.split()
        
        # Find all links that might be items
        links = soup.find_all('a', href=True)
        
        for link in links:
            try:
                text = link.get_text(strip=True)
                href = str(link.get('href', ''))
                text_lower = text.lower()
                
                # Skip system links and category pages - only show individual items/locations/quests
                if not text or len(text) < 3 or not href:
                    continue
                if any(skip in href for skip in ['/system:', '/admin:', '/category:', '/tag:', '/talk:', '/help:']):
                    continue
                
                # Only allow individual item/location/quest pages, not general category listings
                if self._is_category_page(href, text):
                    continue
                
                # Enhanced matching logic for specific searches
                is_match = False
                match_score = 0
                
                # Exact phrase match (highest priority)
                if query_lower in text_lower:
                    is_match = True
                    match_score = 100
                
                # All words present in order (very high priority)
                elif len(query_words) >= 2:
                    # Check if all query words appear in the text in any order
                    words_found = [word for word in query_words if len(word) > 2 and word in text_lower]
                    if len(words_found) == len([w for w in query_words if len(w) > 2]):
                        is_match = True
                        match_score = 90
                    # Check for partial matches with important words
                    elif len(words_found) >= max(2, len(query_words) // 2):
                        is_match = True
                        match_score = 40 + (len(words_found) * 15)
                
                # Single word exact match
                elif len(query_words) == 1 and query_lower in text_lower:
                    is_match = True
                    match_score = 80
                
                # Fuzzy matching for close spellings
                elif len(query_words) == 1:
                    # Check for partial word matches (for typos or variations)
                    query_word = query_words[0]
                    if len(query_word) > 4:
                        # Allow one character difference for longer words
                        for word in text_lower.split():
                            if len(word) > 4 and abs(len(word) - len(query_word)) <= 2:
                                # Simple character difference check
                                diff_count = sum(1 for i, c in enumerate(query_word) if i < len(word) and word[i] != c)
                                if diff_count <= 2:  # Allow up to 2 character differences
                                    is_match = True
                                    match_score = 30
                                    break
                
                # Boost score for exact word boundaries
                if is_match:
                    # Check if query words appear as complete words (not just substrings)
                    import re
                    for word in query_words:
                        if len(word) > 2 and re.search(r'\b' + re.escape(word) + r'\b', text_lower):
                            match_score += 10
                
                if is_match:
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
                        'source': 'AQW Wiki Direct',
                        'match_score': match_score
                    }
                    
                    # Try to get additional details from the item page
                    item_data = await self._enhance_item_data(item_data)
                    results.append(item_data)
                    
                    if len(results) >= 15:  # Increased limit for better results
                        break
                        
            except Exception:
                continue
        
        # Sort by match score (highest first) and return top results
        results.sort(key=lambda x: x.get('match_score', 0), reverse=True)
        return results[:10]

    async def _enhance_item_data(self, item_data: Dict) -> Dict:
        """Enhance item data with additional details from the item page"""
        try:
            async with self.session.get(item_data['url'], timeout=aiohttp.ClientTimeout(total=4)) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    content = soup.get_text()
                    content_lower = content.lower()
                    
                    # Extract actual rarity from wiki page content using enhanced detection
                    extracted_rarity = self._extract_rarity_from_content(content)
                    if extracted_rarity != "Unknown":
                        item_data['rarity'] = extracted_rarity
                    
                    # Extract and format location information
                    location_patterns = [
                        r'location[:\s]*([^.\n]+)',
                        r'found in[:\s]*([^.\n]+)',
                        r'obtained from[:\s]*([^.\n]+)',
                        r'available at[:\s]*([^.\n]+)',
                        r'quest[:\s]*([^.\n]+)',
                        r'rare[:\s]*([a-zA-Z]+)',
                        r'type[:\s]*([a-zA-Z]+\s*rare)',
                        r'(legendary|artifact|rare|epic|common|seasonal|special)',
                        r'(doom|nulgath|chaos|evil|rare|common)',
                    ]
                    
                    found_rarity = None
                    for pattern in rarity_patterns:
                        match = re.search(pattern, content_lower, re.IGNORECASE)
                        if match:
                            found_rarity = match.group(1).strip().title()
                            # Clean up common rarity variations
                            if 'rare' in found_rarity.lower():
                                found_rarity = 'Rare'
                            elif 'legend' in found_rarity.lower():
                                found_rarity = 'Legendary'
                            elif 'artifact' in found_rarity.lower():
                                found_rarity = 'Artifact'
                            elif 'doom' in found_rarity.lower():
                                found_rarity = 'Doom'
                            elif 'nulgath' in found_rarity.lower():
                                found_rarity = 'Nulgath'
                            elif 'chaos' in found_rarity.lower():
                                found_rarity = 'Chaos'
                            break
                    
                    if found_rarity:
                        item_data['rarity'] = found_rarity
                    
                    # Extract location information with enhanced formatting
                    location_patterns = [
                        r'location[:\s]*([^.\n]{5,100})',
                        r'found\s+(?:in|at)[:\s]*([^.\n]{5,100})',
                        r'drops?\s+from[:\s]*([^.\n]{5,100})',
                        r'obtained?\s+(?:from|in|at)[:\s]*([^.\n]{5,100})',
                        r'quest[:\s]*([^.\n]{5,100})',
                        r'shop[:\s]*([^.\n]{5,100})',
                        r'available\s+(?:in|at|from)[:\s]*([^.\n]{5,100})',
                    ]
                    
                    locations = []
                    for pattern in location_patterns:
                        matches = re.findall(pattern, content_lower, re.IGNORECASE)
                        for match in matches:
                            location_text = match.strip()
                            if location_text and len(location_text) > 3:
                                locations.append(location_text)
                    
                    if locations:
                        # Format locations using the new formatting function
                        combined_locations = ', '.join(set(locations[:3]))  # Remove duplicates, limit to 3
                        formatted_location = self._format_locations(combined_locations)
                        item_data['location'] = formatted_location
                        matches = re.finditer(pattern, content_lower, re.IGNORECASE)
                        for match in matches:
                            location = match.group(1).strip()
                            # Clean up location text
                            location = re.sub(r'\s+', ' ', location)  # Remove extra whitespace
                            location = location.replace('\n', ' ').replace('\r', ' ')
                            if len(location) > 3 and location not in locations:
                                locations.append(location.title())
                    
                    # Format locations on separate lines
                    if locations:
                        item_data['location'] = '\n'.join(locations[:3])  # Max 3 locations
                    else:
                        item_data['location'] = 'See wiki page for details'
                    
                    # Extract description
                    if 'description' in content_lower:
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
                    
                    # Extract sellback price
                    sellback_patterns = [
                        r'sellback[:\s]*(\d+)\s*gold',
                        r'sells?\s+for[:\s]*(\d+)\s*gold',
                    ]
                    
                    for pattern in sellback_patterns:
                        match = re.search(pattern, content, re.IGNORECASE)
                        if match:
                            item_data['sellback'] = f"{match.group(1)} Gold"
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

    def _is_category_page(self, href: str, text: str) -> bool:
        """Check if this is a category page rather than individual item/location/quest"""
        href_lower = href.lower()
        text_lower = text.lower()
        
        # Block general category pages
        category_indicators = [
            '/weapons', '/armors', '/swords', '/staffs', '/helms', '/accessories',
            '/locations', '/worlds', '/quests', '/monsters', '/npcs',
            '/category:', '/tag:', '/list-of-', '/all-'
        ]
        
        # Block if it's a main category page
        if any(indicator in href_lower for indicator in category_indicators):
            return True
            
        # Block generic category names
        generic_names = [
            'weapons', 'armors', 'swords', 'staffs', 'helms', 'accessories',
            'locations', 'worlds', 'quests', 'monsters', 'npcs', 'items',
            'all weapons', 'all armors', 'weapon list', 'armor list',
            'location list', 'quest list', 'categories', 'browse'
        ]
        
        if text_lower in generic_names:
            return True
            
        # Allow specific named items, locations, and quests
        return False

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

    async def search_worlds_fast(self, query: str, limit: int = 10) -> List[Dict]:
        """Enhanced search for worlds/locations with fuzzy matching"""
        logger.info(f"Optimized AQW world search for: '{query}'")
        
        all_results = []
        
        # Strategy 1: Direct location/world category search
        world_results = await self._search_world_categories_direct(query, limit * 2)
        all_results.extend(world_results)
        
        # Strategy 2: Fuzzy search for location variations
        if len(all_results) < limit:
            fuzzy_results = await self._fuzzy_search_worlds(query, limit - len(all_results))
            all_results.extend(fuzzy_results)
        
        # Remove duplicates and sort by relevance
        seen_urls = set()
        unique_results = []
        
        for result in all_results:
            if result.get('url') not in seen_urls:
                seen_urls.add(result.get('url'))
                unique_results.append(result)
        
        # Score and sort results by relevance
        scored_results = self._score_world_relevance(unique_results, query)
        return scored_results[:limit]

    async def _search_world_categories_direct(self, query: str, limit: int = 20) -> List[Dict]:
        """Search specific world/location categories"""
        results = []
        
        # World/location specific categories
        world_categories = [
            'locations',
            'worlds',
            'towns',
            'maps',
            'dungeons'
        ]
        
        async def search_single_world_category(category):
            try:
                url = f"{self.base_url}/{category}"
                async with self.session.get(url, timeout=aiohttp.ClientTimeout(total=8)) as response:
                    if response.status == 200:
                        html = await response.text()
                        return await self._extract_worlds_from_page(html, query, category)
            except Exception as e:
                logger.debug(f"World category {category} failed: {e}")
                return []
        
        # Search all world categories in parallel
        world_tasks = [search_single_world_category(cat) for cat in world_categories]
        world_results = await asyncio.gather(*world_tasks, return_exceptions=True)
        
        for cat_results in world_results:
            if isinstance(cat_results, list):
                results.extend(cat_results)
                if len(results) >= limit:
                    break
        
        return results[:limit]

    async def _extract_worlds_from_page(self, html: str, query: str, category: str) -> List[Dict]:
        """Extract world/location items from category page HTML"""
        soup = BeautifulSoup(html, 'html.parser')
        results = []
        query_lower = query.lower()
        
        # Find all links that could be worlds/locations
        links = soup.find_all('a', href=True)
        
        for link in links:
            href = link.get('href', '')
            text = link.get_text(strip=True)
            
            if not text or len(text) < 2:
                continue
                
            # Skip category pages and navigation
            if self._is_category_page(href, text):
                continue
                
            # Check if this matches our world search
            if self._matches_world_query(text, query_lower):
                # Extract or construct full URL
                if href.startswith('http'):
                    full_url = href
                elif href.startswith('/'):
                    full_url = f"{self.base_url}{href}"
                else:
                    full_url = f"{self.base_url}/{href}"
                
                world_data = {
                    'name': text,
                    'url': full_url,
                    'category': 'Location',
                    'type': 'world',
                    'source': 'aqwwiki',
                    'match_score': self._calculate_world_match_score(text, query_lower)
                }
                
                results.append(world_data)
                
                if len(results) >= 20:  # Limit per category
                    break
        
        return results

    def _matches_world_query(self, text: str, query_lower: str) -> bool:
        """Check if text matches world search query"""
        text_lower = text.lower()
        
        # Exact match gets highest priority
        if query_lower in text_lower or text_lower in query_lower:
            return True
            
        # Word boundary matching
        query_words = query_lower.split()
        text_words = text_lower.split()
        
        # Check if any query words match text words
        for query_word in query_words:
            for text_word in text_words:
                if query_word in text_word or text_word in query_word:
                    return True
        
        return False

    def _calculate_world_match_score(self, text: str, query_lower: str) -> float:
        """Calculate relevance score for world search results"""
        text_lower = text.lower()
        score = 0.0
        
        # Exact match bonus
        if query_lower == text_lower:
            score += 100.0
        elif query_lower in text_lower:
            score += 80.0
        elif text_lower in query_lower:
            score += 70.0
        
        # Word matching bonus
        query_words = query_lower.split()
        text_words = text_lower.split()
        
        for query_word in query_words:
            for text_word in text_words:
                if query_word == text_word:
                    score += 20.0
                elif query_word in text_word or text_word in query_word:
                    score += 10.0
        
        # Length penalty for very long names (prefer concise location names)
        if len(text) > 30:
            score -= 5.0
        
        return score

    async def _fuzzy_search_worlds(self, query: str, limit: int = 10) -> List[Dict]:
        """Fuzzy search for world variations and similar locations"""
        results = []
        
        # Generate search variations for worlds
        query_variations = self._generate_world_variations(query)
        
        for variation in query_variations:
            if len(results) >= limit:
                break
                
            try:
                variation_results = await self._search_world_categories_direct(variation, 5)
                results.extend(variation_results)
            except Exception as e:
                logger.debug(f"Fuzzy world search for '{variation}' failed: {e}")
                
        return results[:limit]

    def _generate_world_variations(self, query: str) -> List[str]:
        """Generate search variations for world queries"""
        variations = [query]
        query_lower = query.lower()
        
        # Add common world/location suffixes and prefixes
        location_terms = ['town', 'city', 'village', 'castle', 'dungeon', 'map', 'area', 'zone']
        
        for term in location_terms:
            if term not in query_lower:
                variations.append(f"{query} {term}")
                variations.append(f"{term} {query}")
        
        # Add partial matches for compound names
        words = query.split()
        if len(words) > 1:
            for word in words:
                if len(word) > 3:  # Skip very short words
                    variations.append(word)
        
        return variations[:10]  # Limit variations

    def _score_world_relevance(self, results: List[Dict], query: str) -> List[Dict]:
        """Score and sort world results by relevance"""
        query_lower = query.lower()
        
        for result in results:
            name = result.get('name', '').lower()
            
            # Calculate comprehensive relevance score
            score = result.get('match_score', 0.0)
            
            # Boost score for exact matches
            if query_lower == name:
                score += 50.0
            elif query_lower in name:
                score += 30.0
                
            # Boost score for location-specific terms
            location_indicators = ['town', 'city', 'castle', 'dungeon', 'map', 'battleon', 'shadowfall']
            for indicator in location_indicators:
                if indicator in name:
                    score += 15.0
            
            result['relevance_score'] = score
        
        # Sort by relevance score (highest first)
        return sorted(results, key=lambda x: x.get('relevance_score', 0.0), reverse=True)

# Global instance
optimized_scraper = OptimizedAQWWikiScraper()

async def search_aqw_items_optimized(query: str, limit: int = 10) -> List[Dict]:
    """Optimized AQW item search with real-time data"""
    async with optimized_scraper as scraper:
        return await scraper.search_items_fast(query, limit)