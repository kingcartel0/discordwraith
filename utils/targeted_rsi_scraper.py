#!/usr/bin/env python3
"""
Targeted RSI scraper using authenticated requests and known ship URLs
Extracts comprehensive ship data, images, and specifications
"""

import os
import asyncio
import aiohttp
import json
import re
import logging
from typing import Dict, List, Optional, Any
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from .database_connection import db_manager

logger = logging.getLogger(__name__)

class TargetedRSIScraper:
    """Targeted scraper for known RSI ship data"""
    
    def __init__(self):
        self.base_url = "https://robertsspaceindustries.com"
        self.auth_token = os.getenv('RSI_AUTH_TOKEN')
        self.ship_data = {}
        self.known_ships = self._get_known_ship_urls()
        
        if self.auth_token:
            logger.info("🔑 Authenticated RSI scraper initialized")
        
        self.init_comprehensive_database()
    
    def _get_known_ship_urls(self) -> List[str]:
        """Get known ship URLs from various sources"""
        ships = [
            # AEGIS SHIPS
            "/pledge/ships/aegis-avenger-titan/Avenger-Titan",
            "/pledge/ships/aegis-gladius/Gladius", 
            "/pledge/ships/aegis-sabre/Sabre",
            "/pledge/ships/aegis-vanguard-warden/Vanguard-Warden",
            "/pledge/ships/aegis-retaliator-bomber/Retaliator-Bomber",
            "/pledge/ships/aegis-hammerhead/Hammerhead",
            "/pledge/ships/aegis-javelin/Javelin",
            "/pledge/ships/aegis-idris-p/Idris-P",
            
            # ANVIL SHIPS
            "/pledge/ships/anvil-carrack/Carrack",
            "/pledge/ships/anvil-hornet-f7c/Hornet-F7C",
            "/pledge/ships/anvil-super-hornet/Super-Hornet",
            "/pledge/ships/anvil-gladiator/Gladiator",
            "/pledge/ships/anvil-terrapin/Terrapin",
            "/pledge/ships/anvil-valkyrie/Valkyrie",
            "/pledge/ships/anvil-pisces/Pisces",
            "/pledge/ships/anvil-ballista/Ballista",
            
            # ARGO SHIPS  
            "/pledge/ships/argo-cargo/MPUV-Cargo",
            "/pledge/ships/argo-personnel/MPUV-Personnel",
            "/pledge/ships/argo-mole/MOLE",
            "/pledge/ships/argo-raft/RAFT",
            
            # CRUSADER SHIPS
            "/pledge/ships/crusader-mercury-star-runner/Mercury-Star-Runner",
            "/pledge/ships/crusader-hercules-starlifter-a2/Hercules-Starlifter-A2",
            "/pledge/ships/crusader-hercules-starlifter-c2/Hercules-Starlifter-C2",
            "/pledge/ships/crusader-hercules-starlifter-m2/Hercules-Starlifter-M2",
            "/pledge/ships/crusader-ares-ion/Ares-Ion",
            "/pledge/ships/crusader-ares-inferno/Ares-Inferno",
            "/pledge/ships/crusader-spirit-a1/Spirit-A1",
            "/pledge/ships/crusader-spirit-c1/Spirit-C1",
            "/pledge/ships/crusader-starlancer-max/Starlancer-MAX",
            
            # DRAKE SHIPS
            "/pledge/ships/drake-cutlass-black/Cutlass-Black",
            "/pledge/ships/drake-cutlass-blue/Cutlass-Blue", 
            "/pledge/ships/drake-cutlass-red/Cutlass-Red",
            "/pledge/ships/drake-buccaneer/Buccaneer",
            "/pledge/ships/drake-herald/Herald",
            "/pledge/ships/drake-caterpillar/Caterpillar",
            "/pledge/ships/drake-dragonfly-black/Dragonfly-Black",
            "/pledge/ships/drake-dragonfly-yellow/Dragonfly-Yellow",
            "/pledge/ships/drake-vulture/Vulture",
            "/pledge/ships/drake-corsair/Corsair",
            "/pledge/ships/drake-mule/Mule",
            
            # MISC SHIPS
            "/pledge/ships/misc-freelancer/Freelancer",
            "/pledge/ships/misc-freelancer-dur/Freelancer-DUR",
            "/pledge/ships/misc-freelancer-max/Freelancer-MAX",
            "/pledge/ships/misc-freelancer-mis/Freelancer-MIS",
            "/pledge/ships/misc-starfarer/Starfarer",
            "/pledge/ships/misc-starfarer-gemini/Starfarer-Gemini",
            "/pledge/ships/misc-prospector/Prospector",
            "/pledge/ships/misc-hull-a/Hull-A",
            "/pledge/ships/misc-hull-b/Hull-B",
            "/pledge/ships/misc-hull-c/Hull-C",
            "/pledge/ships/misc-hull-d/Hull-D",
            "/pledge/ships/misc-hull-e/Hull-E",
            "/pledge/ships/misc-reliant-kore/Reliant-Kore",
            "/pledge/ships/misc-reliant-tana/Reliant-Tana",
            "/pledge/ships/misc-reliant-sen/Reliant-Sen",
            "/pledge/ships/misc-reliant-mako/Reliant-Mako",
            "/pledge/ships/misc-razor/Razor",
            "/pledge/ships/misc-razor-ex/Razor-EX",
            "/pledge/ships/misc-razor-lx/Razor-LX",
            "/pledge/ships/misc-endeavor/Endeavor",
            "/pledge/ships/misc-odyssey/Odyssey",
            
            # ORIGIN SHIPS
            "/pledge/ships/origin-100i/100i",
            "/pledge/ships/origin-125a/125a", 
            "/pledge/ships/origin-135c/135c",
            "/pledge/ships/origin-300i/300i",
            "/pledge/ships/origin-315p/315p",
            "/pledge/ships/origin-325a/325a",
            "/pledge/ships/origin-350r/350r",
            "/pledge/ships/origin-600i-explorer/600i-Explorer",
            "/pledge/ships/origin-600i-touring/600i-Touring",
            "/pledge/ships/origin-890-jump/890-Jump",
            "/pledge/ships/origin-m50/M50",
            "/pledge/ships/origin-x1/X1",
            "/pledge/ships/origin-x1-velocity/X1-Velocity",
            "/pledge/ships/origin-x1-force/X1-Force",
            
            # RSI SHIPS
            "/pledge/ships/rsi-constellation-andromeda/Constellation-Andromeda",
            "/pledge/ships/rsi-constellation-aquila/Constellation-Aquila",
            "/pledge/ships/rsi-constellation-phoenix/Constellation-Phoenix",
            "/pledge/ships/rsi-constellation-taurus/Constellation-Taurus",
            "/pledge/ships/rsi-aurora-mr/Aurora-MR",
            "/pledge/ships/rsi-aurora-lx/Aurora-LX",
            "/pledge/ships/rsi-aurora-cl/Aurora-CL",
            "/pledge/ships/rsi-aurora-ln/Aurora-LN",
            "/pledge/ships/rsi-aurora-es/Aurora-ES",
            "/pledge/ships/rsi-mantis/Mantis",
            "/pledge/ships/rsi-apollo-medivac/Apollo-Medivac",
            "/pledge/ships/rsi-apollo-triage/Apollo-Triage",
            "/pledge/ships/rsi-polaris/Polaris",
            "/pledge/ships/rsi-orion/Orion",
            "/pledge/ships/rsi-bengal/Bengal",
            
            # BANU SHIPS
            "/pledge/ships/banu-merchantman/Merchantman",
            "/pledge/ships/banu-defender/Defender",
            
            # GATAC SHIPS
            "/pledge/ships/gatac-railen/Railen",
            
            # KRUGER SHIPS
            "/pledge/ships/kruger-p-52-merlin/P-52-Merlin",
            "/pledge/ships/kruger-p-72-archimedes/P-72-Archimedes",
            "/pledge/ships/kruger-l-21-wolf/L-21-Wolf",
            
            # CONSOLIDATED OUTLAND
            "/pledge/ships/consolidated-outland-mustang-alpha/Mustang-Alpha",
            "/pledge/ships/consolidated-outland-mustang-beta/Mustang-Beta", 
            "/pledge/ships/consolidated-outland-mustang-gamma/Mustang-Gamma",
            "/pledge/ships/consolidated-outland-mustang-delta/Mustang-Delta",
            "/pledge/ships/consolidated-outland-mustang-omega/Mustang-Omega",
            "/pledge/ships/consolidated-outland-pioneer/Pioneer",
            "/pledge/ships/consolidated-outland-nomad/Nomad",
            
            # ESPERIA SHIPS
            "/pledge/ships/esperia-prowler/Prowler",
            "/pledge/ships/esperia-blade/Blade",
            "/pledge/ships/esperia-glaive/Glaive",
            "/pledge/ships/esperia-scythe/Scythe",
            
            # XI'AN SHIPS
            "/pledge/ships/aopoa-khartu-al/Khartu-Al",
            "/pledge/ships/aopoa-nox/Nox",
            "/pledge/ships/aopoa-nox-kue/Nox-Kue",
            "/pledge/ships/aopoa-san-tok-yai/San-Tok-Yai"
        ]
        
        return [f"{self.base_url}{ship}" for ship in ships]
    
    def init_comprehensive_database(self):
        """Initialize comprehensive ship database"""
        try:
            if not db_manager.use_postgresql:
                logger.warning("PostgreSQL not available")
                return
            
            # Enhanced ships table
            create_ships_table = '''
                CREATE TABLE IF NOT EXISTS rsi_comprehensive_ships (
                    id SERIAL PRIMARY KEY,
                    ship_id VARCHAR(255) UNIQUE NOT NULL,
                    name VARCHAR(500) NOT NULL,
                    manufacturer VARCHAR(255),
                    focus VARCHAR(255),
                    role VARCHAR(255),
                    size VARCHAR(100),
                    type VARCHAR(100),
                    description TEXT,
                    short_description TEXT,
                    technical_overview TEXT,
                    price_usd DECIMAL(10,2),
                    original_price DECIMAL(10,2),
                    warbond_price DECIMAL(10,2),
                    availability VARCHAR(100),
                    concept BOOLEAN DEFAULT FALSE,
                    flight_ready BOOLEAN DEFAULT FALSE,
                    limited BOOLEAN DEFAULT FALSE,
                    lti_included BOOLEAN DEFAULT FALSE,
                    insurance_months INTEGER,
                    length DECIMAL(8,2),
                    beam DECIMAL(8,2),
                    height DECIMAL(8,2),
                    mass DECIMAL(12,2),
                    cargo_capacity INTEGER,
                    fuel_capacity INTEGER,
                    quantum_fuel_capacity INTEGER,
                    crew_min INTEGER,
                    crew_max INTEGER,
                    max_speed INTEGER,
                    scm_speed INTEGER,
                    afterburner_speed INTEGER,
                    pitch_max DECIMAL(8,2),
                    yaw_max DECIMAL(8,2),
                    roll_max DECIMAL(8,2),
                    shields_hp INTEGER,
                    hull_hp INTEGER,
                    store_url TEXT,
                    holoviewer_url TEXT,
                    primary_image_url TEXT,
                    thumbnail_url TEXT,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            '''
            db_manager.execute_query(create_ships_table)
            
            # Ship images table
            create_images_table = '''
                CREATE TABLE IF NOT EXISTS rsi_ship_images (
                    id SERIAL PRIMARY KEY,
                    ship_id VARCHAR(255) NOT NULL,
                    image_url TEXT NOT NULL,
                    image_type VARCHAR(100),
                    title VARCHAR(255),
                    description TEXT,
                    width INTEGER,
                    height INTEGER,
                    sort_order INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(ship_id, image_url)
                )
            '''
            db_manager.execute_query(create_images_table)
            
            logger.info("✅ Comprehensive RSI database initialized")
            
        except Exception as e:
            logger.error(f"❌ Error initializing database: {e}")
    
    async def scrape_all_known_ships(self):
        """Scrape all known ships with authentication"""
        logger.info(f"🚀 Starting targeted RSI scraping for {len(self.known_ships)} known ships...")
        
        # Setup authenticated session
        cookies = {}
        if self.auth_token:
            for pair in self.auth_token.split(';'):
                if '=' in pair:
                    key, value = pair.strip().split('=', 1)
                    cookies[key] = value
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Referer': 'https://robertsspaceindustries.com/'
        }
        
        total_ships = 0
        total_images = 0
        successful_ships = []
        
        async with aiohttp.ClientSession(headers=headers, cookies=cookies) as session:
            
            for ship_url in self.known_ships:
                try:
                    logger.info(f"🔍 Scraping: {ship_url}")
                    
                    ship_data = await self._scrape_ship_comprehensive(session, ship_url)
                    if ship_data and ship_data.get('name') != 'Unknown Ship':
                        # Store ship data
                        await self._store_ship_data(ship_data)
                        total_ships += 1
                        
                        # Store all images
                        if ship_data.get('images'):
                            for image in ship_data['images']:
                                await self._store_ship_image(ship_data['ship_id'], image)
                                total_images += 1
                        
                        successful_ships.append(ship_data['name'])
                        logger.info(f"✅ {ship_data['name']} - {len(ship_data.get('images', []))} images")
                    else:
                        logger.warning(f"⚠️ No valid data extracted from {ship_url}")
                    
                    # Respectful delay
                    await asyncio.sleep(2)
                    
                except Exception as e:
                    logger.error(f"❌ Error processing {ship_url}: {e}")
                    continue
            
            logger.info(f"🎉 Targeted scraping completed!")
            logger.info(f"📊 Results: {total_ships} ships, {total_images} images")
            logger.info(f"✅ Successfully scraped ships: {', '.join(successful_ships[:10])}{'...' if len(successful_ships) > 10 else ''}")
    
    async def _scrape_ship_comprehensive(self, session, url: str) -> Optional[Dict[str, Any]]:
        """Scrape comprehensive ship data from a ship page"""
        try:
            async with session.get(url) as response:
                if response.status != 200:
                    logger.warning(f"HTTP {response.status} for {url}")
                    return None
                
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Extract comprehensive ship data
                ship_data = {
                    'ship_id': self._extract_ship_id(url),
                    'name': self._extract_ship_name(soup),
                    'manufacturer': self._extract_manufacturer(soup),
                    'focus': self._extract_focus(soup),
                    'role': self._extract_role(soup),
                    'size': self._extract_size(soup),
                    'type': self._extract_type(soup),
                    'description': self._extract_description(soup),
                    'short_description': self._extract_short_description(soup),
                    'technical_overview': self._extract_technical_overview(soup),
                    'price_usd': self._extract_price(soup),
                    'original_price': self._extract_original_price(soup),
                    'warbond_price': self._extract_warbond_price(soup),
                    'availability': self._extract_availability(soup),
                    'concept': self._extract_concept_status(soup),
                    'flight_ready': self._extract_flight_ready_status(soup),
                    'limited': self._extract_limited_status(soup),
                    'lti_included': self._extract_lti_status(soup),
                    'insurance_months': self._extract_insurance_months(soup),
                    'length': self._extract_dimension(soup, 'length'),
                    'beam': self._extract_dimension(soup, 'beam'),
                    'height': self._extract_dimension(soup, 'height'),
                    'mass': self._extract_mass(soup),
                    'cargo_capacity': self._extract_cargo_capacity(soup),
                    'fuel_capacity': self._extract_fuel_capacity(soup),
                    'quantum_fuel_capacity': self._extract_quantum_fuel_capacity(soup),
                    'crew_min': self._extract_crew(soup, 'min'),
                    'crew_max': self._extract_crew(soup, 'max'),
                    'max_speed': self._extract_speed(soup, 'max'),
                    'scm_speed': self._extract_speed(soup, 'scm'),
                    'afterburner_speed': self._extract_speed(soup, 'afterburner'),
                    'pitch_max': self._extract_maneuverability(soup, 'pitch'),
                    'yaw_max': self._extract_maneuverability(soup, 'yaw'),
                    'roll_max': self._extract_maneuverability(soup, 'roll'),
                    'shields_hp': self._extract_shields(soup),
                    'hull_hp': self._extract_hull_hp(soup),
                    'store_url': url,
                    'holoviewer_url': self._extract_holoviewer_url(soup),
                    'primary_image_url': self._extract_primary_image(soup),
                    'thumbnail_url': self._extract_thumbnail(soup),
                    'images': await self._extract_all_images(session, soup, url)
                }
                
                return ship_data
                
        except Exception as e:
            logger.error(f"❌ Error scraping ship {url}: {e}")
            return None
    
    # Extraction methods (simplified versions focusing on what RSI actually provides)
    def _extract_ship_id(self, url: str) -> str:
        """Extract ship ID from URL"""
        parts = url.strip('/').split('/')
        if len(parts) >= 2:
            return f"{parts[-2]}_{parts[-1]}"
        return url.split('/')[-1] or "unknown_ship"
    
    def _extract_ship_name(self, soup: BeautifulSoup) -> str:
        """Extract ship name"""
        # Try title tag first
        title = soup.find('title')
        if title:
            title_text = title.get_text()
            if 'Ships - Roberts Space Industries' not in title_text:
                # Extract ship name from title
                parts = title_text.split(' - ')
                if len(parts) > 1:
                    return parts[0].strip()
        
        # Try various selectors
        selectors = [
            'h1', '.title', '.ship-title', '.item-title',
            '.pledge-title', '.product-title'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                name = element.get_text(strip=True)
                if name and 'Ships - Roberts Space Industries' not in name:
                    return name
        
        return "Unknown Ship"
    
    def _extract_manufacturer(self, soup: BeautifulSoup) -> str:
        """Extract manufacturer from URL or content"""
        # Extract from URL path
        url_text = str(soup)
        manufacturers = [
            ('aegis', 'Aegis'), ('anvil', 'Anvil'), ('argo', 'Argo'),
            ('crusader', 'Crusader'), ('drake', 'Drake'), ('misc', 'MISC'),
            ('origin', 'Origin'), ('rsi', 'RSI'), ('banu', 'Banu'),
            ('consolidated-outland', 'Consolidated Outland'), ('gatac', 'Gatac'),
            ('kruger', 'Kruger'), ('esperia', 'Esperia'), ('aopoa', 'Aopoa')
        ]
        
        for key, name in manufacturers:
            if key in url_text.lower():
                return name
        
        return "Unknown"
    
    def _extract_focus(self, soup: BeautifulSoup) -> str:
        """Extract ship focus/role"""
        text = soup.get_text().lower()
        focus_keywords = {
            'exploration': 'Exploration',
            'combat': 'Combat', 
            'cargo': 'Cargo',
            'mining': 'Mining',
            'racing': 'Racing',
            'transport': 'Transport',
            'medical': 'Medical',
            'stealth': 'Stealth'
        }
        
        for keyword, focus in focus_keywords.items():
            if keyword in text:
                return focus
        
        return None
    
    def _extract_role(self, soup: BeautifulSoup) -> str:
        """Extract ship role"""
        text = soup.get_text().lower()
        
        if 'fighter' in text:
            return 'Fighter'
        elif 'bomber' in text:
            return 'Bomber'
        elif 'freighter' in text or 'hauler' in text:
            return 'Freighter'
        elif 'explorer' in text:
            return 'Explorer'
        elif 'miner' in text:
            return 'Miner'
        elif 'racer' in text:
            return 'Racer'
        
        return None
    
    def _extract_size(self, soup: BeautifulSoup) -> str:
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
    
    def _extract_type(self, soup: BeautifulSoup) -> str:
        """Extract ship type"""
        return "Ship"  # Default for now
    
    def _extract_description(self, soup: BeautifulSoup) -> str:
        """Extract ship description"""
        # Look for meaningful paragraphs
        paragraphs = soup.find_all('p')
        for p in paragraphs:
            text = p.get_text(strip=True)
            if len(text) > 100:  # Meaningful description
                return text
        
        return None
    
    def _extract_short_description(self, soup: BeautifulSoup) -> str:
        """Extract short description"""
        return None  # RSI doesn't typically have separate short descriptions
    
    def _extract_technical_overview(self, soup: BeautifulSoup) -> str:
        """Extract technical overview"""
        return None  # Would need specific page structure analysis
    
    def _extract_price(self, soup: BeautifulSoup) -> float:
        """Extract ship price"""
        text = soup.get_text()
        
        # Look for price patterns
        price_patterns = [
            r'\$(\d+(?:,\d+)*(?:\.\d+)?)',
            r'(\d+(?:,\d+)*(?:\.\d+)?)\s*USD'
        ]
        
        for pattern in price_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                try:
                    return float(match.replace(',', ''))
                except ValueError:
                    continue
        
        return None
    
    def _extract_original_price(self, soup: BeautifulSoup) -> float:
        """Extract original price"""
        return None  # Would need specific analysis
    
    def _extract_warbond_price(self, soup: BeautifulSoup) -> float:
        """Extract warbond price"""
        return None  # Would need specific analysis
    
    def _extract_availability(self, soup: BeautifulSoup) -> str:
        """Extract availability"""
        text = soup.get_text().lower()
        
        if 'limited' in text:
            return 'Limited'
        elif 'concept' in text:
            return 'Concept'
        elif 'flight ready' in text:
            return 'Flight Ready'
        
        return 'Available'
    
    def _extract_concept_status(self, soup: BeautifulSoup) -> bool:
        """Check if ship is concept"""
        text = soup.get_text().lower()
        return 'concept' in text
    
    def _extract_flight_ready_status(self, soup: BeautifulSoup) -> bool:
        """Check if ship is flight ready"""
        text = soup.get_text().lower()
        return 'flight ready' in text or 'flyable' in text
    
    def _extract_limited_status(self, soup: BeautifulSoup) -> bool:
        """Check if ship is limited"""
        text = soup.get_text().lower()
        return 'limited' in text
    
    def _extract_lti_status(self, soup: BeautifulSoup) -> bool:
        """Check if ship includes LTI"""
        text = soup.get_text().lower()
        return 'lti' in text or 'lifetime insurance' in text
    
    def _extract_insurance_months(self, soup: BeautifulSoup) -> int:
        """Extract insurance months"""
        text = soup.get_text()
        match = re.search(r'(\d+)\s*month[s]?\s*insurance', text, re.IGNORECASE)
        if match:
            return int(match.group(1))
        return None
    
    # Simplified extraction methods for dimensions and specs
    def _extract_dimension(self, soup: BeautifulSoup, dimension: str) -> float:
        """Extract dimensions"""
        return None  # Would need detailed spec parsing
    
    def _extract_mass(self, soup: BeautifulSoup) -> float:
        """Extract mass"""
        return None
    
    def _extract_cargo_capacity(self, soup: BeautifulSoup) -> int:
        """Extract cargo capacity"""
        return None
    
    def _extract_fuel_capacity(self, soup: BeautifulSoup) -> int:
        """Extract fuel capacity"""
        return None
    
    def _extract_quantum_fuel_capacity(self, soup: BeautifulSoup) -> int:
        """Extract quantum fuel capacity"""
        return None
    
    def _extract_crew(self, soup: BeautifulSoup, crew_type: str) -> int:
        """Extract crew info"""
        return None
    
    def _extract_speed(self, soup: BeautifulSoup, speed_type: str) -> int:
        """Extract speed info"""
        return None
    
    def _extract_maneuverability(self, soup: BeautifulSoup, axis: str) -> float:
        """Extract maneuverability"""
        return None
    
    def _extract_shields(self, soup: BeautifulSoup) -> int:
        """Extract shields"""
        return None
    
    def _extract_hull_hp(self, soup: BeautifulSoup) -> int:
        """Extract hull HP"""
        return None
    
    def _extract_holoviewer_url(self, soup: BeautifulSoup) -> str:
        """Extract holoviewer URL"""
        return None
    
    def _extract_primary_image(self, soup: BeautifulSoup) -> str:
        """Extract primary image"""
        img_tags = soup.find_all('img')
        for img in img_tags:
            src = img.get('src') or img.get('data-src')
            if src and self._is_ship_image(src):
                if src.startswith('//'):
                    return f"https:{src}"
                elif src.startswith('/'):
                    return f"https://robertsspaceindustries.com{src}"
                elif src.startswith('http'):
                    return src
        return None
    
    def _extract_thumbnail(self, soup: BeautifulSoup) -> str:
        """Extract thumbnail"""
        return None
    
    async def _extract_all_images(self, session, soup: BeautifulSoup, base_url: str) -> List[Dict[str, Any]]:
        """Extract all ship images"""
        images = []
        img_tags = soup.find_all('img')
        
        for img in img_tags:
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
        ship_indicators = ['ship', 'vehicle', 'pledge', 'media', 'store']
        has_ship_indicator = any(indicator in src_lower for indicator in ship_indicators)
        
        # Exclude UI elements
        exclude_patterns = ['logo', 'icon', 'button', 'ui', 'background', 'avatar', 'header', 'footer']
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
    
    async def _store_ship_data(self, ship_data: Dict[str, Any]):
        """Store ship data in database"""
        try:
            if not db_manager.use_postgresql:
                return
            
            query = '''
                INSERT INTO rsi_comprehensive_ships (
                    ship_id, name, manufacturer, focus, role, size, type,
                    description, short_description, technical_overview,
                    price_usd, original_price, warbond_price, availability,
                    concept, flight_ready, limited, lti_included, insurance_months,
                    length, beam, height, mass, cargo_capacity, fuel_capacity,
                    quantum_fuel_capacity, crew_min, crew_max, max_speed,
                    scm_speed, afterburner_speed, pitch_max, yaw_max, roll_max,
                    shields_hp, hull_hp, store_url, holoviewer_url,
                    primary_image_url, thumbnail_url
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s, %s, %s
                )
                ON CONFLICT (ship_id) DO UPDATE SET
                    name = EXCLUDED.name,
                    manufacturer = EXCLUDED.manufacturer,
                    focus = EXCLUDED.focus,
                    role = EXCLUDED.role,
                    size = EXCLUDED.size,
                    type = EXCLUDED.type,
                    description = EXCLUDED.description,
                    short_description = EXCLUDED.short_description,
                    technical_overview = EXCLUDED.technical_overview,
                    price_usd = EXCLUDED.price_usd,
                    original_price = EXCLUDED.original_price,
                    warbond_price = EXCLUDED.warbond_price,
                    availability = EXCLUDED.availability,
                    concept = EXCLUDED.concept,
                    flight_ready = EXCLUDED.flight_ready,
                    limited = EXCLUDED.limited,
                    lti_included = EXCLUDED.lti_included,
                    insurance_months = EXCLUDED.insurance_months,
                    length = EXCLUDED.length,
                    beam = EXCLUDED.beam,
                    height = EXCLUDED.height,
                    mass = EXCLUDED.mass,
                    cargo_capacity = EXCLUDED.cargo_capacity,
                    fuel_capacity = EXCLUDED.fuel_capacity,
                    quantum_fuel_capacity = EXCLUDED.quantum_fuel_capacity,
                    crew_min = EXCLUDED.crew_min,
                    crew_max = EXCLUDED.crew_max,
                    max_speed = EXCLUDED.max_speed,
                    scm_speed = EXCLUDED.scm_speed,
                    afterburner_speed = EXCLUDED.afterburner_speed,
                    pitch_max = EXCLUDED.pitch_max,
                    yaw_max = EXCLUDED.yaw_max,
                    roll_max = EXCLUDED.roll_max,
                    shields_hp = EXCLUDED.shields_hp,
                    hull_hp = EXCLUDED.hull_hp,
                    store_url = EXCLUDED.store_url,
                    holoviewer_url = EXCLUDED.holoviewer_url,
                    primary_image_url = EXCLUDED.primary_image_url,
                    thumbnail_url = EXCLUDED.thumbnail_url,
                    last_updated = CURRENT_TIMESTAMP
            '''
            
            db_manager.execute_query(query, (
                ship_data.get('ship_id'),
                ship_data.get('name'),
                ship_data.get('manufacturer'),
                ship_data.get('focus'),
                ship_data.get('role'),
                ship_data.get('size'),
                ship_data.get('type'),
                ship_data.get('description'),
                ship_data.get('short_description'),
                ship_data.get('technical_overview'),
                ship_data.get('price_usd'),
                ship_data.get('original_price'),
                ship_data.get('warbond_price'),
                ship_data.get('availability'),
                ship_data.get('concept', False),
                ship_data.get('flight_ready', False),
                ship_data.get('limited', False),
                ship_data.get('lti_included', False),
                ship_data.get('insurance_months'),
                ship_data.get('length'),
                ship_data.get('beam'),
                ship_data.get('height'),
                ship_data.get('mass'),
                ship_data.get('cargo_capacity'),
                ship_data.get('fuel_capacity'),
                ship_data.get('quantum_fuel_capacity'),
                ship_data.get('crew_min'),
                ship_data.get('crew_max'),
                ship_data.get('max_speed'),
                ship_data.get('scm_speed'),
                ship_data.get('afterburner_speed'),
                ship_data.get('pitch_max'),
                ship_data.get('yaw_max'),
                ship_data.get('roll_max'),
                ship_data.get('shields_hp'),
                ship_data.get('hull_hp'),
                ship_data.get('store_url'),
                ship_data.get('holoviewer_url'),
                ship_data.get('primary_image_url'),
                ship_data.get('thumbnail_url')
            ))
            
        except Exception as e:
            logger.error(f"❌ Error storing ship data: {e}")
    
    async def _store_ship_image(self, ship_id: str, image_data: Dict[str, Any]):
        """Store ship image in database"""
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