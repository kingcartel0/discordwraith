#!/usr/bin/env python3
"""
Comprehensive RSI Pledge Store Scraper
Scrapes ALL ships, vehicles, paints, and items from the RSI pledge store
Runs continuous updates every 10 minutes and saves to database
"""

import asyncio
import aiohttp
import logging
import json
import re
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Set
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse, parse_qs
from .database_connection import db_manager

logger = logging.getLogger(__name__)

class RSIPledgeScraper:
    """Comprehensive RSI Pledge Store Scraper"""
    
    def __init__(self):
        self.base_url = "https://robertsspaceindustries.com"
        self.pledge_store_url = f"{self.base_url}/pledge"
        self.session = None
        self.running = False
        self.scraper_task = None
        self.update_interval = 600  # 10 minutes
        
        # Authentication setup
        import os
        self.auth_token = os.getenv('RSI_AUTH_TOKEN')
        if self.auth_token:
            logger.info("🔑 RSI authentication token loaded")
        else:
            logger.warning("⚠️ No RSI authentication token found")
        
        # Categories to scrape (updated URLs for new RSI store structure)
        self.categories = {
            'ships': [
                '/store/pledge/browse/extras/standalone-ships',
                '/store/pledge/browse/game-packages',
                '/pledge'  # Fallback to main pledge page
            ],
            'vehicles': [
                '/store/pledge/browse/extras/standalone-ships',
                '/pledge'
            ],
            'paints': [
                '/store/pledge/browse/extras/add-ons',
                '/pledge'
            ],
            'extras': [
                '/store/pledge/browse/extras/add-ons',
                '/store/pledge/browse/extras/gear',
                '/store/pledge/browse/extras/packs',
                '/store/pledge/browse/extras/united-earth-credits',
                '/store/pledge/browse/extras/gift-cards',
                '/pledge'
            ]
        }
        
        self.init_database()
    
    def init_database(self):
        """Initialize comprehensive pledge store database tables"""
        try:
            if not db_manager.use_postgresql:
                logger.warning("PostgreSQL not available, scraper will use limited functionality")
                return
            
            # Main pledge items table
            create_items_table = '''
                CREATE TABLE IF NOT EXISTS rsi_pledge_items (
                    id SERIAL PRIMARY KEY,
                    item_id VARCHAR(255) UNIQUE NOT NULL,
                    name VARCHAR(500) NOT NULL,
                    slug VARCHAR(500),
                    type VARCHAR(100),
                    category VARCHAR(100),
                    subcategory VARCHAR(100),
                    manufacturer VARCHAR(255),
                    price_usd DECIMAL(10,2),
                    original_price_usd DECIMAL(10,2),
                    warbond_price_usd DECIMAL(10,2),
                    availability VARCHAR(100),
                    lti_included BOOLEAN DEFAULT FALSE,
                    insurance_months INTEGER,
                    flight_ready BOOLEAN DEFAULT FALSE,
                    concept BOOLEAN DEFAULT FALSE,
                    limited BOOLEAN DEFAULT FALSE,
                    description TEXT,
                    short_description TEXT,
                    technical_overview TEXT,
                    focus VARCHAR(255),
                    role VARCHAR(255),
                    size VARCHAR(50),
                    length DECIMAL(8,2),
                    beam DECIMAL(8,2),
                    height DECIMAL(8,2),
                    mass DECIMAL(12,2),
                    cargo_capacity INTEGER,
                    crew_min INTEGER,
                    crew_max INTEGER,
                    max_speed INTEGER,
                    scm_speed INTEGER,
                    afterburner_speed INTEGER,
                    store_url TEXT,
                    primary_image_url TEXT,
                    thumbnail_url TEXT,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_active BOOLEAN DEFAULT TRUE
                )
            '''
            db_manager.execute_query(create_items_table)
            
            # Images table for all item images
            create_images_table = '''
                CREATE TABLE IF NOT EXISTS rsi_pledge_images (
                    id SERIAL PRIMARY KEY,
                    item_id VARCHAR(255) NOT NULL,
                    image_url TEXT NOT NULL,
                    image_type VARCHAR(100),
                    description TEXT,
                    sort_order INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (item_id) REFERENCES rsi_pledge_items(item_id) ON DELETE CASCADE
                )
            '''
            db_manager.execute_query(create_images_table)
            
            # Variants table for ship variants
            create_variants_table = '''
                CREATE TABLE IF NOT EXISTS rsi_pledge_variants (
                    id SERIAL PRIMARY KEY,
                    parent_item_id VARCHAR(255) NOT NULL,
                    variant_item_id VARCHAR(255) NOT NULL,
                    variant_name VARCHAR(255),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (parent_item_id) REFERENCES rsi_pledge_items(item_id) ON DELETE CASCADE,
                    FOREIGN KEY (variant_item_id) REFERENCES rsi_pledge_items(item_id) ON DELETE CASCADE
                )
            '''
            db_manager.execute_query(create_variants_table)
            
            # Scraping log table
            create_log_table = '''
                CREATE TABLE IF NOT EXISTS rsi_scraping_log (
                    id SERIAL PRIMARY KEY,
                    scrape_start TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    scrape_end TIMESTAMP,
                    items_processed INTEGER DEFAULT 0,
                    items_added INTEGER DEFAULT 0,
                    items_updated INTEGER DEFAULT 0,
                    errors_count INTEGER DEFAULT 0,
                    status VARCHAR(50) DEFAULT 'running',
                    error_details TEXT
                )
            '''
            db_manager.execute_query(create_log_table)
            
            # Create indexes for performance
            indexes = [
                'CREATE INDEX IF NOT EXISTS idx_pledge_items_name ON rsi_pledge_items USING gin(to_tsvector(\'english\', name))',
                'CREATE INDEX IF NOT EXISTS idx_pledge_items_manufacturer ON rsi_pledge_items(manufacturer)',
                'CREATE INDEX IF NOT EXISTS idx_pledge_items_type ON rsi_pledge_items(type)',
                'CREATE INDEX IF NOT EXISTS idx_pledge_items_category ON rsi_pledge_items(category)',
                'CREATE INDEX IF NOT EXISTS idx_pledge_items_active ON rsi_pledge_items(is_active)',
                'CREATE INDEX IF NOT EXISTS idx_pledge_images_item_id ON rsi_pledge_images(item_id)'
            ]
            
            for index_query in indexes:
                db_manager.execute_query(index_query)
            
            logger.info("✅ RSI Pledge Store database tables initialized")
            
        except Exception as e:
            logger.error(f"❌ Error initializing pledge store database: {e}")
    
    async def start_continuous_scraping(self):
        """Start continuous scraping every 10 minutes"""
        if self.running:
            logger.warning("Scraper already running")
            return
        
        self.running = True
        self.scraper_task = asyncio.create_task(self._scraping_loop())
        logger.info("🚀 Started RSI Pledge Store continuous scraper (10-minute intervals)")
    
    async def stop_continuous_scraping(self):
        """Stop continuous scraping"""
        self.running = False
        if self.scraper_task:
            self.scraper_task.cancel()
            try:
                await self.scraper_task
            except asyncio.CancelledError:
                pass
        logger.info("🛑 Stopped RSI Pledge Store scraper")
    
    async def _scraping_loop(self):
        """Main scraping loop"""
        while self.running:
            try:
                logger.info("🔄 Starting RSI Pledge Store scraping cycle...")
                await self.scrape_all_categories()
                logger.info(f"✅ Scraping cycle completed, next run in {self.update_interval} seconds")
                
                await asyncio.sleep(self.update_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"❌ Error in scraping loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute before retry
    
    async def scrape_all_categories(self):
        """Scrape all pledge store categories"""
        scrape_id = self._log_scrape_start()
        total_processed = 0
        total_added = 0
        total_updated = 0
        errors = 0
        
        try:
            # Setup headers with authentication
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Referer': 'https://robertsspaceindustries.com/',
                'Cache-Control': 'no-cache',
                'Pragma': 'no-cache'
            }
            
            # Parse cookies from auth token
            cookies = {}
            if self.auth_token:
                cookie_pairs = self.auth_token.split(';')
                for pair in cookie_pairs:
                    if '=' in pair:
                        key, value = pair.strip().split('=', 1)
                        cookies[key] = value
                logger.info(f"🍪 Using {len(cookies)} authentication cookies")
            
            async with aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=30),
                headers=headers,
                cookies=cookies
            ) as session:
                self.session = session
                
                # Scrape each category
                for category_name, urls in self.categories.items():
                    logger.info(f"🔍 Scraping {category_name}...")
                    
                    for url in urls:
                        try:
                            full_url = f"{self.base_url}{url}"
                            processed, added, updated = await self._scrape_category_page(full_url, category_name)
                            
                            total_processed += processed
                            total_added += added
                            total_updated += updated
                            
                            # Add delay between requests
                            await asyncio.sleep(1)
                            
                        except Exception as e:
                            logger.error(f"❌ Error scraping {url}: {e}")
                            errors += 1
                            continue
                
                # Mark inactive items that weren't seen in this scrape
                self._mark_inactive_items(scrape_id)
                
        except Exception as e:
            logger.error(f"❌ Error in scrape_all_categories: {e}")
            errors += 1
        
        finally:
            self._log_scrape_end(scrape_id, total_processed, total_added, total_updated, errors)
    
    async def _scrape_category_page(self, url: str, category: str) -> tuple:
        """Scrape a single category page"""
        processed = 0
        added = 0
        updated = 0
        
        try:
            async with self.session.get(url) as response:
                if response.status != 200:
                    logger.warning(f"⚠️ HTTP {response.status} for {url}")
                    return processed, added, updated
                
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Find all pledge item links
                item_links = self._extract_item_links(soup, url)
                
                logger.info(f"📋 Found {len(item_links)} items in {category}")
                
                # Process each item
                for item_link in item_links:
                    try:
                        item_url = urljoin(self.base_url, item_link)
                        item_data = await self._scrape_item_page(item_url, category)
                        
                        if item_data:
                            is_new = self._save_item_data(item_data)
                            if is_new:
                                added += 1
                            else:
                                updated += 1
                            processed += 1
                        
                        # Rate limiting
                        await asyncio.sleep(0.5)
                        
                    except Exception as e:
                        logger.error(f"❌ Error processing item {item_link}: {e}")
                        continue
                
        except Exception as e:
            logger.error(f"❌ Error scraping category page {url}: {e}")
        
        return processed, added, updated
    
    def _extract_item_links(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        """Extract all pledge item links from a category page"""
        links = set()
        
        # Updated selectors for new RSI store structure
        selectors = [
            # New store structure
            'a[href*="/store/pledge/browse/"]',
            'a[href*="/pledge/ships/"]',
            'a[href*="/pledge/vehicles/"]', 
            'a[href*="/pledge/paints/"]',
            'a[href*="/pledge/extras/"]',
            'a[href*="/pledge/add-ons/"]',
            'a[href*="/pledge/upgrades/"]',
            'a[href*="/pledge/packages/"]',
            # Generic item selectors
            '.pledge-item a',
            '.ship-item a',
            '.vehicle-item a',
            '.product-item a',
            '.item-card a',
            '.pledge-card a',
            '.store-item a',
            '.product-card a',
            # React-based store selectors
            '[data-testid*="product"] a',
            '[data-testid*="item"] a',
            'a[href*="/skus/"]'
        ]
        
        for selector in selectors:
            elements = soup.select(selector)
            for element in elements:
                href = element.get('href')
                if href and self._is_valid_item_link(href):
                    links.add(href)
        
        return list(links)
    
    def _is_valid_item_link(self, href: str) -> bool:
        """Check if link is a valid pledge item"""
        if not href:
            return False
        
        # Must contain pledge path
        if '/pledge/' not in href:
            return False
        
        # Exclude certain paths
        exclude_patterns = [
            '/pledge/game-packages',
            '/pledge/squadron-42',
            '/pledge/merchandise',
            '/pledge/digital-extras',
            '/search',
            '/compare',
            '#',
            'javascript:',
            'mailto:',
            '.pdf',
            '.jpg',
            '.png'
        ]
        
        for pattern in exclude_patterns:
            if pattern in href.lower():
                return False
        
        return True
    
    async def _scrape_item_page(self, url: str, category: str) -> Optional[Dict[str, Any]]:
        """Scrape detailed information from an item page"""
        try:
            async with self.session.get(url) as response:
                if response.status != 200:
                    return None
                
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Extract item data
                item_data = {
                    'item_id': self._extract_item_id(url),
                    'name': self._extract_name(soup),
                    'slug': self._extract_slug(url),
                    'type': self._extract_type(soup, category),
                    'category': category,
                    'subcategory': self._extract_subcategory(soup),
                    'manufacturer': self._extract_manufacturer(soup),
                    'price_usd': self._extract_price(soup),
                    'original_price_usd': self._extract_original_price(soup),
                    'warbond_price_usd': self._extract_warbond_price(soup),
                    'availability': self._extract_availability(soup),
                    'lti_included': self._extract_lti_status(soup),
                    'insurance_months': self._extract_insurance_months(soup),
                    'flight_ready': self._extract_flight_ready_status(soup),
                    'concept': self._extract_concept_status(soup),
                    'limited': self._extract_limited_status(soup),
                    'description': self._extract_description(soup),
                    'short_description': self._extract_short_description(soup),
                    'technical_overview': self._extract_technical_overview(soup),
                    'focus': self._extract_focus(soup),
                    'role': self._extract_role(soup),
                    'size': self._extract_size(soup),
                    'length': self._extract_dimension(soup, 'length'),
                    'beam': self._extract_dimension(soup, 'beam'),
                    'height': self._extract_dimension(soup, 'height'),
                    'mass': self._extract_mass(soup),
                    'cargo_capacity': self._extract_cargo_capacity(soup),
                    'crew_min': self._extract_crew(soup, 'min'),
                    'crew_max': self._extract_crew(soup, 'max'),
                    'max_speed': self._extract_speed(soup, 'max'),
                    'scm_speed': self._extract_speed(soup, 'scm'),
                    'afterburner_speed': self._extract_speed(soup, 'afterburner'),
                    'store_url': url,
                    'primary_image_url': self._extract_primary_image(soup),
                    'thumbnail_url': self._extract_thumbnail(soup),
                    'images': self._extract_all_images(soup, url)
                }
                
                return item_data
                
        except Exception as e:
            logger.error(f"❌ Error scraping item page {url}: {e}")
            return None
    
    def _extract_item_id(self, url: str) -> str:
        """Extract unique item ID from URL"""
        # Use URL path as ID
        parsed = urlparse(url)
        return parsed.path.strip('/').replace('/', '_')
    
    def _extract_name(self, soup: BeautifulSoup) -> str:
        """Extract item name"""
        selectors = [
            'h1.item-title',
            'h1.pledge-title', 
            'h1.product-title',
            '.item-name',
            '.pledge-name',
            'h1',
            '.title'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        
        return "Unknown Item"
    
    def _extract_slug(self, url: str) -> str:
        """Extract slug from URL"""
        parsed = urlparse(url)
        parts = parsed.path.strip('/').split('/')
        return parts[-1] if parts else ""
    
    def _extract_type(self, soup: BeautifulSoup, category: str) -> str:
        """Extract item type"""
        # Try to find specific type indicators
        type_indicators = soup.select('.type, .item-type, .category')
        for indicator in type_indicators:
            text = indicator.get_text(strip=True)
            if text:
                return text
        
        # Fallback to category
        return category.title()
    
    def _extract_subcategory(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract subcategory"""
        subcategory_selectors = [
            '.subcategory',
            '.item-subcategory',
            '.breadcrumb a:last-child'
        ]
        
        for selector in subcategory_selectors:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        
        return None
    
    def _extract_manufacturer(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract manufacturer"""
        manufacturer_selectors = [
            '.manufacturer',
            '.brand',
            '.maker',
            '[data-manufacturer]'
        ]
        
        for selector in manufacturer_selectors:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        
        # Try to extract from description or title
        text = soup.get_text()
        manufacturers = [
            'Aegis', 'Anvil', 'ARGO', 'Banu', 'Consolidated Outland', 'Crusader', 
            'Drake', 'Esperia', 'Gatac', 'Hull', 'Kruger', 'MISC', 'Origin', 
            'RSI', 'Tumbril', 'Vanduul', 'Xi\'an', 'Aopoa'
        ]
        
        for manufacturer in manufacturers:
            if manufacturer.lower() in text.lower():
                return manufacturer
        
        return None
    
    def _extract_price(self, soup: BeautifulSoup) -> Optional[float]:
        """Extract current price"""
        price_selectors = [
            '.price .amount',
            '.current-price',
            '.pledge-price',
            '.price-usd',
            '.price'
        ]
        
        for selector in price_selectors:
            element = soup.select_one(selector)
            if element:
                price_text = element.get_text(strip=True)
                price = self._parse_price(price_text)
                if price:
                    return price
        
        return None
    
    def _extract_original_price(self, soup: BeautifulSoup) -> Optional[float]:
        """Extract original price"""
        original_price_selectors = [
            '.original-price',
            '.msrp',
            '.regular-price',
            '.was-price'
        ]
        
        for selector in original_price_selectors:
            element = soup.select_one(selector)
            if element:
                price_text = element.get_text(strip=True)
                price = self._parse_price(price_text)
                if price:
                    return price
        
        return None
    
    def _extract_warbond_price(self, soup: BeautifulSoup) -> Optional[float]:
        """Extract warbond price"""
        warbond_selectors = [
            '.warbond-price',
            '.fresh-money',
            '.new-money-price'
        ]
        
        for selector in warbond_selectors:
            element = soup.select_one(selector)
            if element:
                price_text = element.get_text(strip=True)
                price = self._parse_price(price_text)
                if price:
                    return price
        
        return None
    
    def _parse_price(self, price_text: str) -> Optional[float]:
        """Parse price from text"""
        if not price_text:
            return None
        
        # Remove currency symbols and extract numbers
        price_match = re.search(r'\$?([\d,]+\.?\d*)', price_text.replace(',', ''))
        if price_match:
            try:
                return float(price_match.group(1))
            except ValueError:
                pass
        
        return None
    
    def _extract_availability(self, soup: BeautifulSoup) -> str:
        """Extract availability status"""
        availability_indicators = [
            '.availability',
            '.stock-status',
            '.item-status'
        ]
        
        for selector in availability_indicators:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        
        # Check for common availability indicators
        text = soup.get_text().lower()
        if 'sold out' in text:
            return 'Sold Out'
        elif 'limited' in text:
            return 'Limited'
        elif 'concept' in text:
            return 'Concept'
        elif 'flight ready' in text:
            return 'Flight Ready'
        
        return 'Available'
    
    def _extract_lti_status(self, soup: BeautifulSoup) -> bool:
        """Extract LTI (Lifetime Insurance) status"""
        text = soup.get_text().lower()
        lti_indicators = ['lifetime insurance', 'lti', 'lifetime warranty']
        
        return any(indicator in text for indicator in lti_indicators)
    
    def _extract_insurance_months(self, soup: BeautifulSoup) -> Optional[int]:
        """Extract insurance months"""
        text = soup.get_text()
        
        # Look for insurance period patterns
        insurance_patterns = [
            r'(\d+)\s*months?\s*insurance',
            r'(\d+)\s*month\s*insurance',
            r'insurance:\s*(\d+)\s*months?'
        ]
        
        for pattern in insurance_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    return int(match.group(1))
                except ValueError:
                    pass
        
        return None
    
    def _extract_flight_ready_status(self, soup: BeautifulSoup) -> bool:
        """Extract flight ready status"""
        text = soup.get_text().lower()
        return 'flight ready' in text
    
    def _extract_concept_status(self, soup: BeautifulSoup) -> bool:
        """Extract concept status"""
        text = soup.get_text().lower()
        return 'concept' in text or 'in concept' in text
    
    def _extract_limited_status(self, soup: BeautifulSoup) -> bool:
        """Extract limited availability status"""
        text = soup.get_text().lower()
        limited_indicators = ['limited', 'exclusive', 'rare', 'special edition']
        
        return any(indicator in text for indicator in limited_indicators)
    
    def _extract_description(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract full description"""
        description_selectors = [
            '.description',
            '.item-description',
            '.product-description',
            '.pledge-description',
            '.overview'
        ]
        
        for selector in description_selectors:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        
        return None
    
    def _extract_short_description(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract short description"""
        short_desc_selectors = [
            '.short-description',
            '.summary',
            '.excerpt',
            '.tagline'
        ]
        
        for selector in short_desc_selectors:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        
        return None
    
    def _extract_technical_overview(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract technical overview"""
        tech_selectors = [
            '.technical-overview',
            '.tech-specs',
            '.specifications',
            '.stats'
        ]
        
        for selector in tech_selectors:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        
        return None
    
    def _extract_focus(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract ship focus"""
        return self._extract_spec_value(soup, ['focus', 'role', 'purpose'])
    
    def _extract_role(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract ship role"""
        return self._extract_spec_value(soup, ['role', 'classification', 'type'])
    
    def _extract_size(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract ship size"""
        return self._extract_spec_value(soup, ['size', 'class'])
    
    def _extract_dimension(self, soup: BeautifulSoup, dimension: str) -> Optional[float]:
        """Extract ship dimensions"""
        value = self._extract_spec_value(soup, [dimension])
        if value:
            # Extract numeric value
            match = re.search(r'([\d.]+)', value)
            if match:
                try:
                    return float(match.group(1))
                except ValueError:
                    pass
        return None
    
    def _extract_mass(self, soup: BeautifulSoup) -> Optional[float]:
        """Extract ship mass"""
        value = self._extract_spec_value(soup, ['mass', 'weight'])
        if value:
            # Extract numeric value
            match = re.search(r'([\d,]+\.?\d*)', value.replace(',', ''))
            if match:
                try:
                    return float(match.group(1))
                except ValueError:
                    pass
        return None
    
    def _extract_cargo_capacity(self, soup: BeautifulSoup) -> Optional[int]:
        """Extract cargo capacity"""
        value = self._extract_spec_value(soup, ['cargo', 'freight'])
        if value:
            # Extract numeric value
            match = re.search(r'(\d+)', value)
            if match:
                try:
                    return int(match.group(1))
                except ValueError:
                    pass
        return None
    
    def _extract_crew(self, soup: BeautifulSoup, crew_type: str) -> Optional[int]:
        """Extract crew information"""
        if crew_type == 'min':
            patterns = ['min crew', 'minimum crew', 'crew min']
        else:
            patterns = ['max crew', 'maximum crew', 'crew max']
        
        for pattern in patterns:
            value = self._extract_spec_value(soup, [pattern])
            if value:
                match = re.search(r'(\d+)', value)
                if match:
                    try:
                        return int(match.group(1))
                    except ValueError:
                        pass
        
        return None
    
    def _extract_speed(self, soup: BeautifulSoup, speed_type: str) -> Optional[int]:
        """Extract speed information"""
        speed_patterns = {
            'max': ['max speed', 'maximum speed', 'top speed'],
            'scm': ['scm speed', 'scm', 'cruise speed'],
            'afterburner': ['afterburner', 'boost speed', 'burst speed']
        }
        
        patterns = speed_patterns.get(speed_type, [])
        for pattern in patterns:
            value = self._extract_spec_value(soup, [pattern])
            if value:
                match = re.search(r'(\d+)', value)
                if match:
                    try:
                        return int(match.group(1))
                    except ValueError:
                        pass
        
        return None
    
    def _extract_spec_value(self, soup: BeautifulSoup, keywords: List[str]) -> Optional[str]:
        """Extract specification value by keywords"""
        text = soup.get_text().lower()
        
        for keyword in keywords:
            # Look for patterns like "Keyword: Value"
            pattern = rf'{keyword.lower()}[:\s]+([\w\s]+?)(?:\n|$|[|\-])'
            match = re.search(pattern, text)
            if match:
                return match.group(1).strip()
        
        return None
    
    def _extract_primary_image(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract primary/hero image"""
        image_selectors = [
            '.hero-image img',
            '.primary-image img',
            '.main-image img',
            '.featured-image img',
            '.product-image img'
        ]
        
        for selector in image_selectors:
            element = soup.select_one(selector)
            if element:
                src = element.get('src') or element.get('data-src')
                if src:
                    return urljoin(self.base_url, src)
        
        return None
    
    def _extract_thumbnail(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract thumbnail image"""
        thumb_selectors = [
            '.thumbnail img',
            '.thumb img',
            '.preview img'
        ]
        
        for selector in thumb_selectors:
            element = soup.select_one(selector)
            if element:
                src = element.get('src') or element.get('data-src')
                if src:
                    return urljoin(self.base_url, src)
        
        return None
    
    def _extract_all_images(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, Any]]:
        """Extract comprehensive image gallery from the page"""
        images = []
        seen_urls = set()
        
        # Enhanced selectors for RSI pledge store images
        image_selectors = [
            # Hero/primary images
            '.hero-image img', '.primary-image img', '.main-image img', '.featured-image img',
            # Gallery images
            '.gallery img', '.image-gallery img', '.screenshots img', '.media-gallery img',
            # Ship-specific selectors
            '.ship-gallery img', '.vehicle-gallery img', '.holoviewer img',
            # Concept art and technical drawings
            '.concept-art img', '.technical-overview img', '.blueprint img',
            # Product images
            '.product-image img', '.product-gallery img', '.pledge-image img',
            # General image containers
            '.media img', '.images img', '.visuals img',
            # React-based containers
            '[data-testid*="image"] img', '[data-testid*="gallery"] img',
            # All img tags with RSI CDN sources
            'img[src*="robertsspaceindustries.com"]', 'img[src*="media.robertsspaceindustries.com"]'
        ]
        
        # Extract images from specific selectors first
        for selector in image_selectors:
            elements = soup.select(selector)
            for idx, img in enumerate(elements):
                src = img.get('src') or img.get('data-src') or img.get('data-lazy-src')
                if src and self._is_valid_ship_image(src) and src not in seen_urls:
                    full_url = urljoin(base_url, src)
                    seen_urls.add(src)
                    
                    # Determine image type based on context
                    image_type = self._classify_image_type(img, selector)
                    
                    images.append({
                        'url': full_url,
                        'type': image_type,
                        'description': img.get('alt', '') or img.get('title', ''),
                        'sort_order': len(images)
                    })
        
        # Also check for images in data attributes and background images
        for element in soup.find_all(attrs={"data-background": True}):
            bg_url = element.get('data-background')
            if bg_url and self._is_valid_ship_image(bg_url) and bg_url not in seen_urls:
                full_url = urljoin(base_url, bg_url)
                seen_urls.add(bg_url)
                images.append({
                    'url': full_url,
                    'type': 'background',
                    'description': 'Background image',
                    'sort_order': len(images)
                })
        
        # Check inline styles for background images
        for element in soup.find_all(style=True):
            style = element.get('style', '')
            bg_match = re.search(r'background-image:\s*url\(["\']?([^"\']+)["\']?\)', style)
            if bg_match:
                bg_url = bg_match.group(1)
                if self._is_valid_ship_image(bg_url) and bg_url not in seen_urls:
                    full_url = urljoin(base_url, bg_url)
                    seen_urls.add(bg_url)
                    images.append({
                        'url': full_url,
                        'type': 'background',
                        'description': 'Inline background image',
                        'sort_order': len(images)
                    })
        
        # Sort by priority (hero images first, then gallery, then others)
        priority_order = {'hero': 0, 'primary': 1, 'gallery': 2, 'concept': 3, 'technical': 4, 'thumbnail': 5, 'background': 6}
        images.sort(key=lambda x: (priority_order.get(x['type'], 10), x['sort_order']))
        
        # Update sort order after sorting
        for idx, img in enumerate(images):
            img['sort_order'] = idx
        
        return images
    
    def _classify_image_type(self, img_element, selector: str) -> str:
        """Classify image type based on element context and selector"""
        classes = ' '.join(img_element.get('class', [])).lower()
        alt_text = img_element.get('alt', '').lower()
        selector_lower = selector.lower()
        
        # Priority classification based on selectors and classes
        if 'hero' in selector_lower or 'hero' in classes:
            return 'hero'
        elif 'primary' in selector_lower or 'main' in selector_lower:
            return 'primary'
        elif 'gallery' in selector_lower or 'screenshot' in selector_lower:
            return 'gallery'
        elif 'concept' in selector_lower or 'concept' in classes or 'concept' in alt_text:
            return 'concept'
        elif 'technical' in selector_lower or 'blueprint' in selector_lower or 'technical' in classes:
            return 'technical'
        elif 'thumbnail' in selector_lower or 'thumb' in classes:
            return 'thumbnail'
        elif 'holoviewer' in selector_lower:
            return 'holoviewer'
        else:
            return 'gallery'
    
    def _is_valid_ship_image(self, src: str) -> bool:
        """Enhanced image validation specifically for ship images"""
        if not src:
            return False
        
        # Must be an image file
        image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg']
        if not any(ext in src.lower() for ext in image_extensions):
            return False
        
        # Must be from RSI CDN or related domains
        valid_domains = [
            'robertsspaceindustries.com',
            'media.robertsspaceindustries.com',
            'cdn.robertsspaceindustries.com',
            'starcitizen-api.com'
        ]
        
        # Check if from valid domain
        is_valid_domain = any(domain in src.lower() for domain in valid_domains)
        
        # Include certain patterns that are likely ship images
        ship_keywords = [
            'ship', 'vehicle', 'concept', 'gallery', 'screenshot', 
            'holoviewer', 'blueprint', 'technical', 'pledge'
        ]
        has_ship_keywords = any(keyword in src.lower() for keyword in ship_keywords)
        
        # Exclude UI elements and icons (unless from valid domain)
        exclude_patterns = [
            'icon', 'logo', 'badge', 'avatar', 'button', 'ui',
            'nav', 'menu', 'social', 'favicon', 'sprite'
        ]
        
        # If from RSI domain, be more permissive
        if is_valid_domain:
            # Only exclude obvious UI elements from RSI domain
            for pattern in ['favicon', 'logo', 'icon-', 'ui-', 'nav-']:
                if pattern in src.lower():
                    return False
            return True
        
        # For external domains, require ship keywords and no exclude patterns
        if has_ship_keywords:
            for pattern in exclude_patterns:
                if pattern in src.lower():
                    return False
            return True
        
        return False
    
    def _is_valid_image(self, src: str) -> bool:
        """Check if image URL is valid for storage"""
        if not src:
            return False
        
        # Must be an image file
        image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.webp']
        if not any(ext in src.lower() for ext in image_extensions):
            return False
        
        # Exclude certain patterns
        exclude_patterns = ['icon', 'logo', 'badge', 'avatar']
        if any(pattern in src.lower() for pattern in exclude_patterns):
            return False
        
        return True
    
    def _save_item_data(self, item_data: Dict[str, Any]) -> bool:
        """Save item data to database, returns True if new item"""
        if not db_manager.use_postgresql:
            return False
        
        try:
            # Check if item exists
            existing_item = db_manager.fetchone(
                "SELECT id FROM rsi_pledge_items WHERE item_id = %s",
                (item_data['item_id'],)
            )
            
            images = item_data.pop('images', [])
            
            if existing_item:
                # Update existing item
                update_query = '''
                    UPDATE rsi_pledge_items SET
                        name = %s, slug = %s, type = %s, category = %s, subcategory = %s,
                        manufacturer = %s, price_usd = %s, original_price_usd = %s, 
                        warbond_price_usd = %s, availability = %s, lti_included = %s,
                        insurance_months = %s, flight_ready = %s, concept = %s,
                        limited = %s, description = %s, short_description = %s,
                        technical_overview = %s, focus = %s, role = %s, size = %s,
                        length = %s, beam = %s, height = %s, mass = %s,
                        cargo_capacity = %s, crew_min = %s, crew_max = %s,
                        max_speed = %s, scm_speed = %s, afterburner_speed = %s,
                        store_url = %s, primary_image_url = %s, thumbnail_url = %s,
                        last_updated = CURRENT_TIMESTAMP, is_active = TRUE
                    WHERE item_id = %s
                '''
                
                db_manager.execute_query(update_query, (
                    item_data['name'], item_data['slug'], item_data['type'],
                    item_data['category'], item_data['subcategory'], item_data['manufacturer'],
                    item_data['price_usd'], item_data['original_price_usd'], item_data['warbond_price_usd'],
                    item_data['availability'], item_data['lti_included'], item_data['insurance_months'],
                    item_data['flight_ready'], item_data['concept'], item_data['limited'],
                    item_data['description'], item_data['short_description'], item_data['technical_overview'],
                    item_data['focus'], item_data['role'], item_data['size'],
                    item_data['length'], item_data['beam'], item_data['height'], item_data['mass'],
                    item_data['cargo_capacity'], item_data['crew_min'], item_data['crew_max'],
                    item_data['max_speed'], item_data['scm_speed'], item_data['afterburner_speed'],
                    item_data['store_url'], item_data['primary_image_url'], item_data['thumbnail_url'],
                    item_data['item_id']
                ))
                
                is_new = False
                
            else:
                # Insert new item
                insert_query = '''
                    INSERT INTO rsi_pledge_items (
                        item_id, name, slug, type, category, subcategory, manufacturer,
                        price_usd, original_price_usd, warbond_price_usd, availability,
                        lti_included, insurance_months, flight_ready, concept, limited,
                        description, short_description, technical_overview, focus, role, size,
                        length, beam, height, mass, cargo_capacity, crew_min, crew_max,
                        max_speed, scm_speed, afterburner_speed, store_url, 
                        primary_image_url, thumbnail_url
                    ) VALUES (
                        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                        %s, %s, %s
                    )
                '''
                
                db_manager.execute_query(insert_query, (
                    item_data['item_id'], item_data['name'], item_data['slug'],
                    item_data['type'], item_data['category'], item_data['subcategory'],
                    item_data['manufacturer'], item_data['price_usd'], item_data['original_price_usd'],
                    item_data['warbond_price_usd'], item_data['availability'], item_data['lti_included'],
                    item_data['insurance_months'], item_data['flight_ready'], item_data['concept'],
                    item_data['limited'], item_data['description'], item_data['short_description'],
                    item_data['technical_overview'], item_data['focus'], item_data['role'],
                    item_data['size'], item_data['length'], item_data['beam'], item_data['height'],
                    item_data['mass'], item_data['cargo_capacity'], item_data['crew_min'],
                    item_data['crew_max'], item_data['max_speed'], item_data['scm_speed'],
                    item_data['afterburner_speed'], item_data['store_url'], 
                    item_data['primary_image_url'], item_data['thumbnail_url']
                ))
                
                is_new = True
            
            # Save images
            self._save_item_images(item_data['item_id'], images)
            
            return is_new
            
        except Exception as e:
            logger.error(f"❌ Error saving item data: {e}")
            return False
    
    def _save_item_images(self, item_id: str, images: List[Dict[str, Any]]):
        """Save item images to database"""
        if not db_manager.use_postgresql or not images:
            return
        
        try:
            # Delete existing images for this item
            db_manager.execute_query(
                "DELETE FROM rsi_pledge_images WHERE item_id = %s",
                (item_id,)
            )
            
            # Insert new images
            for image in images:
                db_manager.execute_query('''
                    INSERT INTO rsi_pledge_images (item_id, image_url, image_type, description, sort_order)
                    VALUES (%s, %s, %s, %s, %s)
                ''', (
                    item_id, image['url'], image['type'], 
                    image['description'], image['sort_order']
                ))
                
        except Exception as e:
            logger.error(f"❌ Error saving images for {item_id}: {e}")
    
    def _log_scrape_start(self) -> int:
        """Log scrape start and return log ID"""
        if not db_manager.use_postgresql:
            return 0
        
        try:
            result = db_manager.fetchone('''
                INSERT INTO rsi_scraping_log (scrape_start, status)
                VALUES (CURRENT_TIMESTAMP, 'running')
                RETURNING id
            ''')
            return result[0] if result else 0
        except Exception as e:
            logger.error(f"❌ Error logging scrape start: {e}")
            return 0
    
    def _log_scrape_end(self, scrape_id: int, processed: int, added: int, updated: int, errors: int):
        """Log scrape completion"""
        if not db_manager.use_postgresql or scrape_id == 0:
            return
        
        try:
            status = 'completed' if errors == 0 else 'completed_with_errors'
            
            db_manager.execute_query('''
                UPDATE rsi_scraping_log SET
                    scrape_end = CURRENT_TIMESTAMP,
                    items_processed = %s,
                    items_added = %s,
                    items_updated = %s,
                    errors_count = %s,
                    status = %s
                WHERE id = %s
            ''', (processed, added, updated, errors, status, scrape_id))
            
            logger.info(f"📊 Scraping completed: {processed} processed, {added} added, {updated} updated, {errors} errors")
            
        except Exception as e:
            logger.error(f"❌ Error logging scrape end: {e}")
    
    def _mark_inactive_items(self, scrape_id: int):
        """Mark items not seen in current scrape as inactive"""
        if not db_manager.use_postgresql:
            return
        
        try:
            # Mark items as inactive if they weren't updated in the last hour
            db_manager.execute_query('''
                UPDATE rsi_pledge_items SET is_active = FALSE
                WHERE last_updated < CURRENT_TIMESTAMP - INTERVAL '1 hour'
                AND is_active = TRUE
            ''')
            
        except Exception as e:
            logger.error(f"❌ Error marking inactive items: {e}")
    
    async def search_items(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Search pledge store items"""
        if not db_manager.use_postgresql:
            return []
        
        try:
            search_query = '''
                SELECT 
                    item_id, name, slug, type, category, subcategory, manufacturer,
                    price_usd, original_price_usd, warbond_price_usd, availability,
                    lti_included, insurance_months, flight_ready, concept, limited,
                    description, short_description, focus, role, size,
                    length, beam, height, mass, cargo_capacity, crew_min, crew_max,
                    max_speed, scm_speed, afterburner_speed, store_url,
                    primary_image_url, thumbnail_url, last_updated
                FROM rsi_pledge_items 
                WHERE is_active = TRUE
                  AND (
                    name ILIKE %s 
                    OR manufacturer ILIKE %s
                    OR to_tsvector('english', name || ' ' || COALESCE(manufacturer, '')) @@ plainto_tsquery('english', %s)
                  )
                ORDER BY 
                    CASE 
                        WHEN name ILIKE %s THEN 1
                        WHEN name ILIKE %s THEN 2
                        WHEN manufacturer ILIKE %s THEN 3
                        ELSE 4
                    END,
                    name
                LIMIT %s
            '''
            
            search_pattern = f"%{query}%"
            exact_pattern = query
            start_pattern = f"{query}%"
            
            results = db_manager.fetchall(search_query, (
                search_pattern, search_pattern, query,
                exact_pattern, start_pattern, search_pattern, limit
            ))
            
            items = []
            for row in results:
                item = {
                    'item_id': row[0],
                    'name': row[1],
                    'slug': row[2],
                    'type': row[3],
                    'category': row[4],
                    'subcategory': row[5],
                    'manufacturer': row[6],
                    'price_usd': float(row[7]) if row[7] else None,
                    'original_price_usd': float(row[8]) if row[8] else None,
                    'warbond_price_usd': float(row[9]) if row[9] else None,
                    'availability': row[10],
                    'lti_included': row[11],
                    'insurance_months': row[12],
                    'flight_ready': row[13],
                    'concept': row[14],
                    'limited': row[15],
                    'description': row[16],
                    'short_description': row[17],
                    'focus': row[18],
                    'role': row[19],
                    'size': row[20],
                    'length': float(row[21]) if row[21] else None,
                    'beam': float(row[22]) if row[22] else None,
                    'height': float(row[23]) if row[23] else None,
                    'mass': float(row[24]) if row[24] else None,
                    'cargo_capacity': row[25],
                    'crew_min': row[26],
                    'crew_max': row[27],
                    'max_speed': row[28],
                    'scm_speed': row[29],
                    'afterburner_speed': row[30],
                    'store_url': row[31],
                    'primary_image_url': row[32],
                    'thumbnail_url': row[33],
                    'last_updated': row[34]
                }
                
                # Get images for this item
                item['images'] = self._get_item_images(item['item_id'])
                
                items.append(item)
            
            return items
            
        except Exception as e:
            logger.error(f"❌ Error searching items: {e}")
            return []
    
    def _get_item_images(self, item_id: str) -> List[Dict[str, Any]]:
        """Get all images for an item"""
        if not db_manager.use_postgresql:
            return []
        
        try:
            results = db_manager.fetchall('''
                SELECT image_url, image_type, description, sort_order
                FROM rsi_pledge_images
                WHERE item_id = %s
                ORDER BY sort_order
            ''', (item_id,))
            
            return [
                {
                    'url': row[0],
                    'type': row[1],
                    'description': row[2],
                    'sort_order': row[3]
                }
                for row in results
            ]
            
        except Exception as e:
            logger.error(f"❌ Error getting images for {item_id}: {e}")
            return []

# Global instance
rsi_pledge_scraper = RSIPledgeScraper()