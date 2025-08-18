#!/usr/bin/env python3
"""
Selenium-based RSI scraper for dynamic JavaScript content
Extracts ALL ship data, images, specifications, and details
"""

import os
import time
import json
import logging
import asyncio
from typing import Dict, List, Optional, Any
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from bs4 import BeautifulSoup
from .database_connection import db_manager

logger = logging.getLogger(__name__)

class SeleniumRSIScraper:
    """Selenium-based scraper for dynamic RSI content"""
    
    def __init__(self):
        self.base_url = "https://robertsspaceindustries.com"
        self.auth_token = os.getenv('RSI_AUTH_TOKEN')
        self.driver = None
        self.ship_data = {}
        
    def setup_driver(self):
        """Setup Chrome driver with authentication"""
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        try:
            self.driver = webdriver.Chrome(options=chrome_options)
            
            # Set authentication cookies if available
            if self.auth_token:
                self.driver.get(self.base_url)
                
                # Parse and set cookies
                for cookie_pair in self.auth_token.split(';'):
                    if '=' in cookie_pair:
                        key, value = cookie_pair.strip().split('=', 1)
                        try:
                            self.driver.add_cookie({
                                'name': key,
                                'value': value,
                                'domain': '.robertsspaceindustries.com'
                            })
                        except Exception:
                            pass  # Skip invalid cookies
                
                logger.info("🍪 Authentication cookies set")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to setup Chrome driver: {e}")
            return False
    
    def cleanup_driver(self):
        """Clean up driver resources"""
        if self.driver:
            try:
                self.driver.quit()
            except Exception:
                pass
    
    async def scrape_all_ships_selenium(self):
        """Scrape all ships using Selenium for JavaScript content"""
        if not self.setup_driver():
            logger.error("❌ Failed to setup Selenium driver")
            return
        
        try:
            logger.info("🚀 Starting Selenium-based RSI ship scraping...")
            
            # Get ship URLs from multiple sources
            ship_urls = await self._discover_ship_urls_selenium()
            logger.info(f"🔍 Found {len(ship_urls)} ship URLs to scrape")
            
            total_ships = 0
            total_images = 0
            
            for url in ship_urls[:50]:  # Limit for testing
                try:
                    ship_data = await self._scrape_ship_page_selenium(url)
                    if ship_data:
                        # Store in database
                        await self._store_ship_data_comprehensive(ship_data)
                        total_ships += 1
                        
                        # Store all images
                        if ship_data.get('images'):
                            for image in ship_data['images']:
                                await self._store_ship_image_comprehensive(ship_data['ship_id'], image)
                                total_images += 1
                        
                        logger.info(f"✅ Processed: {ship_data.get('name', 'Unknown')} ({len(ship_data.get('images', []))} images)")
                    
                    # Respectful delay
                    time.sleep(3)
                    
                except Exception as e:
                    logger.error(f"❌ Error processing {url}: {e}")
                    continue
            
            logger.info(f"🎉 Selenium scraping completed: {total_ships} ships, {total_images} images")
            
        finally:
            self.cleanup_driver()
    
    async def _discover_ship_urls_selenium(self) -> List[str]:
        """Discover ship URLs using Selenium"""
        ship_urls = set()
        
        # Known ship listing pages
        listing_pages = [
            "/pledge/ships",
            "/pledge/game-packages"
        ]
        
        for page_url in listing_pages:
            try:
                full_url = f"{self.base_url}{page_url}"
                logger.info(f"🔍 Scraping ship list from: {page_url}")
                
                self.driver.get(full_url)
                
                # Wait for content to load
                WebDriverWait(self.driver, 15).until(
                    EC.presence_of_element_located((By.TAG_NAME, "body"))
                )
                
                # Additional wait for JavaScript content
                time.sleep(5)
                
                # Get all links that might be ships
                ship_link_selectors = [
                    'a[href*="/ships/"]',
                    'a[href*="/pledge/ships/"]',
                    'a[href*="/skus/"]'
                ]
                
                for selector in ship_link_selectors:
                    try:
                        links = self.driver.find_elements(By.CSS_SELECTOR, selector)
                        for link in links:
                            href = link.get_attribute('href')
                            if href and self._is_valid_ship_url(href):
                                ship_urls.add(href)
                    except Exception:
                        continue
                
                # Also check for data attributes and JavaScript-loaded content
                try:
                    # Look for ship data in page source
                    page_source = self.driver.page_source
                    soup = BeautifulSoup(page_source, 'html.parser')
                    
                    # Extract URLs from scripts or data attributes
                    scripts = soup.find_all('script')
                    for script in scripts:
                        if script.string and 'ships' in script.string.lower():
                            # Try to extract URLs from JSON data
                            import re
                            url_pattern = r'["\'](?:/ships/[^"\']*|/pledge/ships/[^"\']*)["\']'
                            matches = re.findall(url_pattern, script.string)
                            for match in matches:
                                clean_url = match.strip('"\'')
                                if self._is_valid_ship_url(clean_url):
                                    ship_urls.add(f"{self.base_url}{clean_url}")
                
                except Exception as e:
                    logger.warning(f"⚠️ Error extracting from page source: {e}")
                
                logger.info(f"📋 Found {len(ship_urls)} total URLs from {page_url}")
                
            except Exception as e:
                logger.error(f"❌ Error scraping {page_url}: {e}")
                continue
        
        # Add known ship URLs from manufacturers
        known_manufacturers = [
            "aegis", "anvil", "argo", "banu", "crusader", "drake",
            "esperia", "gatac", "kruger", "misc", "origin", "rsi"
        ]
        
        for manufacturer in known_manufacturers:
            try:
                man_url = f"{self.base_url}/pledge/ships?manufacturer={manufacturer}"
                self.driver.get(man_url)
                time.sleep(3)
                
                links = self.driver.find_elements(By.CSS_SELECTOR, 'a[href*="/ships/"]')
                for link in links:
                    href = link.get_attribute('href')
                    if href and self._is_valid_ship_url(href):
                        ship_urls.add(href)
                        
            except Exception:
                continue
        
        return list(ship_urls)
    
    def _is_valid_ship_url(self, url: str) -> bool:
        """Check if URL is a valid ship page"""
        if not url:
            return False
        
        # Must contain ship indicators
        ship_indicators = ['/ships/', '/pledge/ships/']
        if not any(indicator in url for indicator in ship_indicators):
            return False
        
        # Exclude non-ship pages
        exclude_patterns = [
            'javascript:', 'mailto:', '#', '.pdf', '.jpg', '.png',
            '/search', '/compare', '/manufacturer'
        ]
        
        return not any(pattern in url.lower() for pattern in exclude_patterns)
    
    async def _scrape_ship_page_selenium(self, url: str) -> Optional[Dict[str, Any]]:
        """Scrape comprehensive ship data using Selenium"""
        try:
            logger.info(f"🔍 Scraping ship page: {url}")
            
            self.driver.get(url)
            
            # Wait for content to load
            WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Additional wait for JavaScript content
            time.sleep(5)
            
            # Get page source after JavaScript execution
            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')
            
            # Extract comprehensive ship data
            ship_data = {
                'ship_id': self._extract_ship_id_from_url(url),
                'name': self._extract_ship_name_selenium(soup),
                'manufacturer': self._extract_manufacturer_selenium(soup),
                'type': self._extract_type_selenium(soup),
                'role': self._extract_role_selenium(soup),
                'size': self._extract_size_selenium(soup),
                'description': self._extract_description_selenium(soup),
                'price_usd': self._extract_price_selenium(soup),
                'availability': self._extract_availability_selenium(soup),
                'concept': self._extract_concept_status_selenium(soup),
                'flight_ready': self._extract_flight_ready_status_selenium(soup),
                'length': self._extract_dimension_selenium(soup, 'length'),
                'beam': self._extract_dimension_selenium(soup, 'beam'),
                'height': self._extract_dimension_selenium(soup, 'height'),
                'mass': self._extract_mass_selenium(soup),
                'cargo_capacity': self._extract_cargo_capacity_selenium(soup),
                'crew_min': self._extract_crew_selenium(soup, 'min'),
                'crew_max': self._extract_crew_selenium(soup, 'max'),
                'max_speed': self._extract_speed_selenium(soup),
                'store_url': url,
                'images': await self._extract_all_images_selenium(soup, url),
                'specifications': self._extract_specifications_selenium(soup)
            }
            
            return ship_data
            
        except Exception as e:
            logger.error(f"❌ Error scraping ship page {url}: {e}")
            return None
    
    def _extract_ship_id_from_url(self, url: str) -> str:
        """Extract ship ID from URL"""
        parts = url.strip('/').split('/')
        if len(parts) >= 2:
            return f"{parts[-2]}_{parts[-1]}"
        return url.split('/')[-1] or "unknown_ship"
    
    def _extract_ship_name_selenium(self, soup: BeautifulSoup) -> str:
        """Extract ship name"""
        selectors = [
            'h1', '.title', '.ship-title', '.item-title',
            '[data-ship-name]', '.pledge-title'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                name = element.get_text(strip=True)
                if name and name not in ['Ships - Roberts Space Industries | Follow the development of Star Citizen and Squadron 42', '']:
                    return name
        
        return "Unknown Ship"
    
    def _extract_manufacturer_selenium(self, soup: BeautifulSoup) -> str:
        """Extract manufacturer"""
        selectors = [
            '.manufacturer', '.brand', '[data-manufacturer]'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        
        # Try to determine from text content
        text = soup.get_text().lower()
        manufacturers = ['aegis', 'anvil', 'argo', 'crusader', 'drake', 'misc', 'origin', 'rsi']
        for manufacturer in manufacturers:
            if manufacturer in text:
                return manufacturer.upper()
        
        return "Unknown"
    
    def _extract_type_selenium(self, soup: BeautifulSoup) -> str:
        """Extract ship type"""
        selectors = ['.type', '.category', '[data-type]']
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        
        return "Ship"
    
    def _extract_role_selenium(self, soup: BeautifulSoup) -> str:
        """Extract ship role"""
        selectors = ['.role', '.focus', '[data-role]']
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        
        return None
    
    def _extract_size_selenium(self, soup: BeautifulSoup) -> str:
        """Extract ship size"""
        text = soup.get_text().lower()
        if 'capital' in text:
            return 'Capital'
        elif 'large' in text:
            return 'Large'
        elif 'medium' in text:
            return 'Medium'
        elif 'small' in text:
            return 'Small'
        
        return None
    
    def _extract_description_selenium(self, soup: BeautifulSoup) -> str:
        """Extract ship description"""
        selectors = [
            '.description', '.overview', '.details',
            '.content', 'p'
        ]
        
        for selector in selectors:
            elements = soup.select(selector)
            for element in elements:
                desc = element.get_text(strip=True)
                if len(desc) > 50:  # Meaningful description
                    return desc
        
        return None
    
    def _extract_price_selenium(self, soup: BeautifulSoup) -> float:
        """Extract ship price"""
        import re
        
        text = soup.get_text()
        price_patterns = [
            r'\$(\d+(?:,\d+)*(?:\.\d+)?)',
            r'(\d+(?:,\d+)*(?:\.\d+)?)\s*USD',
            r'Price:?\s*\$?(\d+(?:,\d+)*(?:\.\d+)?)'
        ]
        
        for pattern in price_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                try:
                    return float(match.replace(',', ''))
                except ValueError:
                    continue
        
        return None
    
    def _extract_availability_selenium(self, soup: BeautifulSoup) -> str:
        """Extract availability status"""
        text = soup.get_text().lower()
        
        if 'limited' in text:
            return 'Limited'
        elif 'concept' in text:
            return 'Concept'
        elif 'flight ready' in text:
            return 'Flight Ready'
        
        return 'Available'
    
    def _extract_concept_status_selenium(self, soup: BeautifulSoup) -> bool:
        """Check if ship is concept"""
        text = soup.get_text().lower()
        return 'concept' in text or 'in development' in text
    
    def _extract_flight_ready_status_selenium(self, soup: BeautifulSoup) -> bool:
        """Check if ship is flight ready"""
        text = soup.get_text().lower()
        return 'flight ready' in text or 'flyable' in text
    
    def _extract_dimension_selenium(self, soup: BeautifulSoup, dimension: str) -> float:
        """Extract ship dimensions"""
        import re
        
        text = soup.get_text()
        pattern = rf'{dimension}:?\s*(\d+(?:\.\d+)?)\s*m'
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return float(match.group(1))
        
        return None
    
    def _extract_mass_selenium(self, soup: BeautifulSoup) -> float:
        """Extract ship mass"""
        import re
        
        text = soup.get_text()
        mass_patterns = [
            r'mass:?\s*(\d+(?:,\d+)*(?:\.\d+)?)\s*kg',
            r'weight:?\s*(\d+(?:,\d+)*(?:\.\d+)?)\s*kg'
        ]
        
        for pattern in mass_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return float(match.group(1).replace(',', ''))
        
        return None
    
    def _extract_cargo_capacity_selenium(self, soup: BeautifulSoup) -> int:
        """Extract cargo capacity"""
        import re
        
        text = soup.get_text()
        cargo_patterns = [
            r'cargo:?\s*(\d+)\s*scu',
            r'cargo capacity:?\s*(\d+)',
            r'(\d+)\s*scu'
        ]
        
        for pattern in cargo_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return int(match.group(1))
        
        return None
    
    def _extract_crew_selenium(self, soup: BeautifulSoup, crew_type: str) -> int:
        """Extract crew information"""
        import re
        
        text = soup.get_text()
        patterns = [
            rf'{crew_type} crew:?\s*(\d+)',
            rf'crew {crew_type}:?\s*(\d+)',
            rf'{crew_type}:?\s*(\d+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return int(match.group(1))
        
        return None
    
    def _extract_speed_selenium(self, soup: BeautifulSoup) -> int:
        """Extract max speed"""
        import re
        
        text = soup.get_text()
        speed_patterns = [
            r'max speed:?\s*(\d+)\s*m/s',
            r'speed:?\s*(\d+)\s*m/s',
            r'(\d+)\s*m/s'
        ]
        
        for pattern in speed_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return int(match.group(1))
        
        return None
    
    async def _extract_all_images_selenium(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, Any]]:
        """Extract all ship images"""
        images = []
        
        # Find all image elements
        img_elements = soup.find_all('img')
        
        for img in img_elements:
            src = img.get('src') or img.get('data-src')
            if src and self._is_ship_image(src):
                # Make URL absolute
                if src.startswith('//'):
                    src = f"https:{src}"
                elif src.startswith('/'):
                    src = f"https://robertsspaceindustries.com{src}"
                
                image_data = {
                    'url': src,
                    'type': self._classify_image_type(src),
                    'title': img.get('alt') or img.get('title'),
                    'width': self._parse_int(img.get('width')),
                    'height': self._parse_int(img.get('height'))
                }
                images.append(image_data)
        
        return images
    
    def _is_ship_image(self, src: str) -> bool:
        """Check if image is ship-related"""
        if not src:
            return False
        
        src_lower = src.lower()
        
        # Include ship-related images
        ship_indicators = ['ship', 'vehicle', 'pledge', 'media', 'gallery']
        has_ship_indicator = any(indicator in src_lower for indicator in ship_indicators)
        
        # Exclude UI elements
        exclude_patterns = ['logo', 'icon', 'button', 'ui', 'background', 'avatar']
        has_exclude_pattern = any(pattern in src_lower for pattern in exclude_patterns)
        
        return has_ship_indicator and not has_exclude_pattern
    
    def _classify_image_type(self, src: str) -> str:
        """Classify image type"""
        src_lower = src.lower()
        
        if 'thumb' in src_lower:
            return 'thumbnail'
        elif 'gallery' in src_lower:
            return 'gallery'
        elif 'concept' in src_lower:
            return 'concept'
        elif 'hero' in src_lower:
            return 'hero'
        else:
            return 'general'
    
    def _parse_int(self, value) -> Optional[int]:
        """Parse integer from string"""
        if value:
            try:
                return int(value)
            except ValueError:
                pass
        return None
    
    def _extract_specifications_selenium(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract all specifications as a dictionary"""
        specs = {}
        
        # Look for specification tables
        tables = soup.find_all('table')
        for table in tables:
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all(['td', 'th'])
                if len(cells) >= 2:
                    key = cells[0].get_text(strip=True)
                    value = cells[1].get_text(strip=True)
                    if key and value:
                        specs[key] = value
        
        return specs
    
    async def _store_ship_data_comprehensive(self, ship_data: Dict[str, Any]):
        """Store comprehensive ship data"""
        try:
            if not db_manager.use_postgresql:
                return
            
            # Store in the existing ship database table
            query = '''
                INSERT INTO rsi_comprehensive_ships (
                    ship_id, name, manufacturer, type, role, size,
                    description, price_usd, availability, concept, flight_ready,
                    length, beam, height, mass, cargo_capacity,
                    crew_min, crew_max, max_speed, store_url
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s, %s, %s, %s
                )
                ON CONFLICT (ship_id) DO UPDATE SET
                    name = EXCLUDED.name,
                    manufacturer = EXCLUDED.manufacturer,
                    type = EXCLUDED.type,
                    role = EXCLUDED.role,
                    size = EXCLUDED.size,
                    description = EXCLUDED.description,
                    price_usd = EXCLUDED.price_usd,
                    availability = EXCLUDED.availability,
                    concept = EXCLUDED.concept,
                    flight_ready = EXCLUDED.flight_ready,
                    length = EXCLUDED.length,
                    beam = EXCLUDED.beam,
                    height = EXCLUDED.height,
                    mass = EXCLUDED.mass,
                    cargo_capacity = EXCLUDED.cargo_capacity,
                    crew_min = EXCLUDED.crew_min,
                    crew_max = EXCLUDED.crew_max,
                    max_speed = EXCLUDED.max_speed,
                    store_url = EXCLUDED.store_url,
                    last_updated = CURRENT_TIMESTAMP
            '''
            
            db_manager.execute_query(query, (
                ship_data.get('ship_id'),
                ship_data.get('name'),
                ship_data.get('manufacturer'),
                ship_data.get('type'),
                ship_data.get('role'),
                ship_data.get('size'),
                ship_data.get('description'),
                ship_data.get('price_usd'),
                ship_data.get('availability'),
                ship_data.get('concept', False),
                ship_data.get('flight_ready', False),
                ship_data.get('length'),
                ship_data.get('beam'),
                ship_data.get('height'),
                ship_data.get('mass'),
                ship_data.get('cargo_capacity'),
                ship_data.get('crew_min'),
                ship_data.get('crew_max'),
                ship_data.get('max_speed'),
                ship_data.get('store_url')
            ))
            
        except Exception as e:
            logger.error(f"❌ Error storing ship data: {e}")
    
    async def _store_ship_image_comprehensive(self, ship_id: str, image_data: Dict[str, Any]):
        """Store ship image"""
        try:
            if not db_manager.use_postgresql:
                return
            
            query = '''
                INSERT INTO rsi_ship_images (
                    ship_id, image_url, image_type, title, width, height
                ) VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (ship_id, image_url) DO NOTHING
            '''
            
            db_manager.execute_query(query, (
                ship_id,
                image_data.get('url'),
                image_data.get('type'),
                image_data.get('title'),
                image_data.get('width'),
                image_data.get('height')
            ))
            
        except Exception as e:
            logger.error(f"❌ Error storing image: {e}")