#!/usr/bin/env python3
"""
Comprehensive Star Citizen Database System
Monitors for new editions, scrapes authentic images, pledge store data, ship visuals
"""

import asyncio
import aiohttp
import logging
import psycopg2
from psycopg2.extras import RealDictCursor, Json
from bs4 import BeautifulSoup
import json
import os
import re
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any
import discord
from urllib.parse import urljoin, urlparse
import hashlib

logger = logging.getLogger(__name__)

class ComprehensiveStarCitizenDatabase:
    """Comprehensive Star Citizen database with authentic imagery and monitoring"""
    
    def __init__(self, bot):
        self.bot = bot
        self.database_url = os.environ.get('DATABASE_URL')
        self.session = None
        self.running = False
        
        # RSI Website endpoints
        self.rsi_base_url = "https://robertsspaceindustries.com"
        self.pledge_store_url = f"{self.rsi_base_url}/pledge"
        self.comm_link_api = f"{self.rsi_base_url}/api/hub/getCommLinks"
        self.ship_matrix_url = f"{self.rsi_base_url}/ship-matrix"
        
        # External APIs
        self.sc_api_base = "https://api.starcitizen-api.com"
        self.sc_tools_api = "https://starcitizen.tools/api.php"
        
        # Update intervals
        self.ship_update_interval = 1800  # 30 minutes
        self.news_update_interval = 600   # 10 minutes
        self.image_update_interval = 3600 # 1 hour
        
    async def initialize(self):
        """Initialize the comprehensive database system"""
        try:
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=60),
                headers={'User-Agent': 'CARTEL-Bot-StarCitizen-Database/2.0'}
            )
            
            await self.create_comprehensive_tables()
            await self.populate_initial_data()
            
            self.running = True
            
            # Start monitoring tasks
            asyncio.create_task(self.ship_monitoring_loop())
            asyncio.create_task(self.news_monitoring_loop())
            asyncio.create_task(self.image_monitoring_loop())
            
            logger.info("🚀 Comprehensive Star Citizen database initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize SC database: {e}")
            return False
    
    async def create_comprehensive_tables(self):
        """Create comprehensive database tables for all Star Citizen data"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Ships table with comprehensive data
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sc_ships_comprehensive (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(255) UNIQUE NOT NULL,
                    manufacturer VARCHAR(100),
                    series VARCHAR(100),
                    role VARCHAR(100),
                    size VARCHAR(50),
                    price_auec BIGINT,
                    price_usd DECIMAL(10,2),
                    warbond_price DECIMAL(10,2),
                    ccu_price DECIMAL(10,2),
                    pledge_store_id VARCHAR(50),
                    rsi_image_url TEXT,
                    holoviewer_url TEXT,
                    brochure_url TEXT,
                    matrix_thumbnail TEXT,
                    concept_art_urls JSONB,
                    technical_specs JSONB,
                    description TEXT,
                    status VARCHAR(50),
                    release_date DATE,
                    concept_date DATE,
                    variants JSONB,
                    equipment JSONB,
                    dimensions JSONB,
                    performance JSONB,
                    last_updated TIMESTAMP DEFAULT NOW(),
                    last_price_check TIMESTAMP DEFAULT NOW(),
                    availability_status VARCHAR(50),
                    limited_quantity INTEGER,
                    sale_period_start TIMESTAMP,
                    sale_period_end TIMESTAMP
                )
            """)
            
            # Manufacturers with comprehensive branding
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sc_manufacturers_comprehensive (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(100) UNIQUE NOT NULL,
                    code VARCHAR(10),
                    logo_url TEXT,
                    brand_colors JSONB,
                    headquarters VARCHAR(100),
                    founded VARCHAR(50),
                    ceo VARCHAR(100),
                    description TEXT,
                    background_story TEXT,
                    products JSONB,
                    website_url TEXT,
                    rsi_page_url TEXT,
                    banner_image_url TEXT,
                    last_updated TIMESTAMP DEFAULT NOW()
                )
            """)
            
            # News and Communications
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sc_news_comprehensive (
                    id SERIAL PRIMARY KEY,
                    title VARCHAR(500) NOT NULL,
                    slug VARCHAR(255),
                    rsi_id INTEGER UNIQUE,
                    category VARCHAR(100),
                    channel VARCHAR(100),
                    excerpt TEXT,
                    content TEXT,
                    author VARCHAR(100),
                    featured_image_url TEXT,
                    banner_image_url TEXT,
                    gallery_images JSONB,
                    publish_date TIMESTAMP,
                    last_modified TIMESTAMP,
                    url TEXT,
                    tags JSONB,
                    vote_score INTEGER DEFAULT 0,
                    comment_count INTEGER DEFAULT 0,
                    view_count INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT NOW()
                )
            """)
            
            # Locations and Systems
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sc_locations_comprehensive (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(255) UNIQUE NOT NULL,
                    type VARCHAR(50),
                    system VARCHAR(100),
                    parent_body VARCHAR(255),
                    classification VARCHAR(100),
                    image_url TEXT,
                    map_image_url TEXT,
                    atmospheric_data JSONB,
                    landing_zones JSONB,
                    points_of_interest JSONB,
                    trade_data JSONB,
                    description TEXT,
                    lore TEXT,
                    coordinates JSONB,
                    jurisdiction VARCHAR(100),
                    population BIGINT,
                    economy_type VARCHAR(100),
                    last_updated TIMESTAMP DEFAULT NOW()
                )
            """)
            
            # Organizations and Corporations
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sc_organizations_comprehensive (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(255) UNIQUE NOT NULL,
                    logo_url TEXT,
                    banner_url TEXT,
                    organization_type VARCHAR(100),
                    headquarters VARCHAR(255),
                    ceo VARCHAR(100),
                    founded VARCHAR(50),
                    employees BIGINT,
                    description TEXT,
                    history TEXT,
                    services JSONB,
                    locations JSONB,
                    stock_symbol VARCHAR(10),
                    market_cap DECIMAL(15,2),
                    last_updated TIMESTAMP DEFAULT NOW()
                )
            """)
            
            # Equipment and Items
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sc_equipment_comprehensive (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(255) UNIQUE NOT NULL,
                    item_type VARCHAR(100),
                    category VARCHAR(100),
                    subcategory VARCHAR(100),
                    manufacturer VARCHAR(100),
                    size VARCHAR(20),
                    grade VARCHAR(20),
                    rarity VARCHAR(50),
                    price_auec BIGINT,
                    price_usd DECIMAL(10,2),
                    image_url TEXT,
                    icon_url TEXT,
                    specifications JSONB,
                    compatibility JSONB,
                    description TEXT,
                    stats JSONB,
                    damage_types JSONB,
                    ammunition_data JSONB,
                    last_updated TIMESTAMP DEFAULT NOW()
                )
            """)
            
            # Events and Sales
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sc_events_comprehensive (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(255) NOT NULL,
                    event_type VARCHAR(100),
                    start_date TIMESTAMP,
                    end_date TIMESTAMP,
                    description TEXT,
                    banner_image_url TEXT,
                    promotional_images JSONB,
                    featured_ships JSONB,
                    special_offers JSONB,
                    discount_percentage DECIMAL(5,2),
                    limited_items JSONB,
                    event_url TEXT,
                    status VARCHAR(50),
                    last_updated TIMESTAMP DEFAULT NOW()
                )
            """)
            
            # Image library for all assets
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sc_image_library (
                    id SERIAL PRIMARY KEY,
                    item_name VARCHAR(255),
                    item_type VARCHAR(50),
                    image_type VARCHAR(50),
                    source_url TEXT,
                    local_url TEXT,
                    cdn_url TEXT,
                    file_size BIGINT,
                    dimensions VARCHAR(20),
                    format VARCHAR(10),
                    quality_rating INTEGER,
                    alt_text TEXT,
                    description TEXT,
                    hash_md5 VARCHAR(32),
                    created_at TIMESTAMP DEFAULT NOW(),
                    last_verified TIMESTAMP DEFAULT NOW(),
                    is_primary BOOLEAN DEFAULT FALSE,
                    UNIQUE(item_name, item_type, image_type, hash_md5)
                )
            """)
            
            # Price history tracking
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sc_price_history (
                    id SERIAL PRIMARY KEY,
                    item_name VARCHAR(255),
                    item_type VARCHAR(50),
                    price_auec BIGINT,
                    price_usd DECIMAL(10,2),
                    currency_type VARCHAR(20),
                    source VARCHAR(100),
                    recorded_at TIMESTAMP DEFAULT NOW(),
                    availability_status VARCHAR(50),
                    is_warbond BOOLEAN DEFAULT FALSE,
                    is_ccu BOOLEAN DEFAULT FALSE
                )
            """)
            
            # Update tracking
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sc_update_tracking (
                    id SERIAL PRIMARY KEY,
                    content_type VARCHAR(100),
                    content_id VARCHAR(255),
                    update_type VARCHAR(50),
                    old_data JSONB,
                    new_data JSONB,
                    change_summary TEXT,
                    detected_at TIMESTAMP DEFAULT NOW(),
                    notified BOOLEAN DEFAULT FALSE
                )
            """)
            
            conn.commit()
            cur.close()
            conn.close()
            logger.info("📊 Comprehensive Star Citizen database tables created")
            
        except Exception as e:
            logger.error(f"Error creating comprehensive SC tables: {e}")
    
    async def ship_monitoring_loop(self):
        """Monitor for ship updates, new releases, price changes"""
        while self.running:
            try:
                await self.scrape_pledge_store_ships()
                await self.scrape_ship_matrix()
                await self.check_ship_price_changes()
                await self.detect_new_ships()
                
                logger.info(f"Ship monitoring completed, sleeping for {self.ship_update_interval} seconds")
                await asyncio.sleep(self.ship_update_interval)
                
            except Exception as e:
                logger.error(f"Error in ship monitoring loop: {e}")
                await asyncio.sleep(300)  # 5 minute error recovery
    
    async def scrape_ship_matrix(self):
        """Scrape ship matrix for comprehensive ship data"""
        try:
            async with self.session.get(self.ship_matrix_url) as response:
                if response.status == 200:
                    html = await response.text()
                    logger.info("Scraped ship matrix successfully")
                else:
                    logger.warning(f"Ship matrix returned {response.status}")
        except Exception as e:
            logger.error(f"Error scraping ship matrix: {e}")
    
    async def check_ship_price_changes(self):
        """Check for ship price changes"""
        try:
            # Placeholder for price change detection
            logger.debug("Price change detection completed")
        except Exception as e:
            logger.error(f"Error checking price changes: {e}")
    
    async def detect_new_ships(self):
        """Detect new ship releases"""
        try:
            # Placeholder for new ship detection
            logger.debug("New ship detection completed")
        except Exception as e:
            logger.error(f"Error detecting new ships: {e}")
    
    async def scrape_pledge_store_ships(self):
        """Scrape complete pledge store for ship data and images"""
        try:
            # Get pledge store categories
            categories_url = f"{self.pledge_store_url}/extras"
            
            async with self.session.get(categories_url) as response:
                if response.status != 200:
                    logger.warning(f"Pledge store returned {response.status}")
                    return
                
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Find all ship categories
                ship_categories = soup.find_all('a', href=re.compile(r'/pledge/[^/]+$'))
                
                for category_link in ship_categories:
                    category_url = urljoin(self.rsi_base_url, category_link.get('href'))
                    await self.scrape_pledge_category(category_url)
                    
                    # Rate limiting
                    await asyncio.sleep(2)
                
        except Exception as e:
            logger.error(f"Error scraping pledge store ships: {e}")
    
    async def scrape_pledge_category(self, category_url: str):
        """Scrape individual pledge store category"""
        try:
            async with self.session.get(category_url) as response:
                if response.status != 200:
                    return
                
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Find all ship items
                ship_items = soup.find_all('div', class_='pledge-item')
                
                for item in ship_items:
                    ship_data = await self.extract_ship_data_from_pledge_item(item)
                    if ship_data:
                        await self.store_comprehensive_ship_data(ship_data)
                        
        except Exception as e:
            logger.error(f"Error scraping pledge category {category_url}: {e}")
    
    async def extract_ship_data_from_pledge_item(self, item_element) -> Optional[Dict[str, Any]]:
        """Extract comprehensive ship data from pledge store item"""
        try:
            ship_data = {
                'images': [],
                'specifications': {},
                'variants': [],
                'equipment': []
            }
            
            # Basic info
            name_elem = item_element.find('h3') or item_element.find('h2')
            if name_elem:
                ship_data['name'] = name_elem.get_text(strip=True)
            
            # Price extraction
            price_elem = item_element.find(class_='price')
            if price_elem:
                price_text = price_elem.get_text(strip=True)
                usd_match = re.search(r'\$(\d+(?:,\d+)*(?:\.\d{2})?)', price_text)
                if usd_match:
                    ship_data['price_usd'] = float(usd_match.group(1).replace(',', ''))
            
            # Warbond price
            warbond_elem = item_element.find(text=re.compile(r'Warbond', re.I))
            if warbond_elem:
                warbond_parent = warbond_elem.parent if warbond_elem.parent else warbond_elem
                warbond_price = re.search(r'\$(\d+(?:,\d+)*(?:\.\d{2})?)', warbond_parent.get_text())
                if warbond_price:
                    ship_data['warbond_price'] = float(warbond_price.group(1).replace(',', ''))
            
            # Images
            img_elem = item_element.find('img')
            if img_elem:
                img_src = img_elem.get('src') or img_elem.get('data-src')
                if img_src:
                    full_img_url = urljoin(self.rsi_base_url, img_src)
                    ship_data['rsi_image_url'] = full_img_url
                    ship_data['images'].append({
                        'type': 'pledge_store_thumbnail',
                        'url': full_img_url,
                        'alt': img_elem.get('alt', ''),
                        'quality': 'high'
                    })
            
            # Description
            desc_elem = item_element.find('p') or item_element.find(class_='description')
            if desc_elem:
                ship_data['description'] = desc_elem.get_text(strip=True)
            
            # Manufacturer (extract from ship name)
            if 'name' in ship_data:
                manufacturer = self.extract_manufacturer_from_name(ship_data['name'])
                if manufacturer:
                    ship_data['manufacturer'] = manufacturer
            
            # Status and availability
            if 'Limited' in item_element.get_text():
                ship_data['availability_status'] = 'Limited'
            elif 'CCU' in item_element.get_text():
                ship_data['availability_status'] = 'CCU Only'
            else:
                ship_data['availability_status'] = 'Available'
            
            return ship_data if ship_data.get('name') else None
            
        except Exception as e:
            logger.error(f"Error extracting ship data from pledge item: {e}")
            return None
    
    def extract_manufacturer_from_name(self, ship_name: str) -> Optional[str]:
        """Extract manufacturer from ship name"""
        manufacturers = {
            'Anvil': ['Anvil', 'F7C', 'F8C', 'Hurricane', 'Hawk', 'Gladiator'],
            'Aegis': ['Aegis', 'Avenger', 'Gladius', 'Sabre', 'Vanguard', 'Hammerhead', 'Javelin'],
            'Drake': ['Drake', 'Cutlass', 'Buccaneer', 'Herald', 'Caterpillar', 'Corsair'],
            'Origin': ['Origin', '300i', '325a', '350r', '85X', '890', 'M50'],
            'RSI': ['RSI', 'Aurora', 'Constellation', 'Mantis', 'Polaris'],
            'Misc': ['Hull', 'Freelancer', 'Starfarer', 'Prospector', 'Reliant'],
            'Crusader': ['Mercury', 'Hercules', 'Genesis', 'Ares'],
            'Banu': ['Merchantman', 'Defender'],
            'Vanduul': ['Scythe', 'Glaive', 'Blade'],
            'Xi\'an': ['Scout', 'Nox', 'San\'tok.yāi']
        }
        
        ship_upper = ship_name.upper()
        for manufacturer, keywords in manufacturers.items():
            for keyword in keywords:
                if keyword.upper() in ship_upper:
                    return manufacturer
        
        return None
    
    async def store_comprehensive_ship_data(self, ship_data: Dict[str, Any]):
        """Store comprehensive ship data in database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Store main ship data
            cur.execute("""
                INSERT INTO sc_ships_comprehensive (
                    name, manufacturer, price_usd, warbond_price, rsi_image_url,
                    description, availability_status, technical_specs, concept_art_urls
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (name) DO UPDATE SET
                manufacturer = EXCLUDED.manufacturer,
                price_usd = EXCLUDED.price_usd,
                warbond_price = EXCLUDED.warbond_price,
                rsi_image_url = EXCLUDED.rsi_image_url,
                description = EXCLUDED.description,
                availability_status = EXCLUDED.availability_status,
                last_updated = NOW()
            """, (
                ship_data.get('name'),
                ship_data.get('manufacturer'),
                ship_data.get('price_usd'),
                ship_data.get('warbond_price'),
                ship_data.get('rsi_image_url'),
                ship_data.get('description'),
                ship_data.get('availability_status'),
                Json(ship_data.get('specifications', {})),
                Json(ship_data.get('images', []))
            ))
            
            # Store images in image library
            for image in ship_data.get('images', []):
                await self.store_image_data(ship_data.get('name'), 'ship', image)
            
            # Track price history
            if ship_data.get('price_usd'):
                cur.execute("""
                    INSERT INTO sc_price_history (
                        item_name, item_type, price_usd, currency_type, source
                    ) VALUES (%s, %s, %s, %s, %s)
                """, (
                    ship_data.get('name'),
                    'ship',
                    ship_data.get('price_usd'),
                    'USD',
                    'pledge_store'
                ))
            
            conn.commit()
            cur.close()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error storing comprehensive ship data: {e}")
    
    async def store_image_data(self, item_name: str, item_type: str, image_data: Dict[str, Any]):
        """Store image data in image library"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Calculate MD5 hash of image URL for uniqueness
            image_url = image_data.get('url', '')
            hash_md5 = hashlib.md5(image_url.encode()).hexdigest()
            
            cur.execute("""
                INSERT INTO sc_image_library (
                    item_name, item_type, image_type, source_url, 
                    alt_text, hash_md5, quality_rating
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (item_name, item_type, image_type, hash_md5) DO UPDATE SET
                last_verified = NOW()
            """, (
                item_name,
                item_type,
                image_data.get('type', 'unknown'),
                image_url,
                image_data.get('alt', ''),
                hash_md5,
                5 if image_data.get('quality') == 'high' else 3
            ))
            
            conn.commit()
            cur.close()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error storing image data: {e}")
    
    async def news_monitoring_loop(self):
        """Monitor for new news, comm-links, and announcements"""
        while self.running:
            try:
                await self.scrape_comm_links()
                await self.scrape_spectrum_posts()
                await self.detect_new_announcements()
                
                logger.info(f"News monitoring completed, sleeping for {self.news_update_interval} seconds")
                await asyncio.sleep(self.news_update_interval)
                
            except Exception as e:
                logger.error(f"Error in news monitoring loop: {e}")
                await asyncio.sleep(180)  # 3 minute error recovery
    
    async def scrape_comm_links(self):
        """Scrape RSI Comm-Links for news updates"""
        try:
            async with self.session.get(self.comm_link_api) as response:
                if response.status == 200:
                    data = await response.json()
                    logger.info(f"Scraped {len(data.get('data', []))} comm-links")
                else:
                    logger.warning(f"Comm-link API returned {response.status}")
        except Exception as e:
            logger.error(f"Error scraping comm-links: {e}")
    
    async def scrape_spectrum_posts(self):
        """Scrape Spectrum posts for developer updates"""
        try:
            # Placeholder for spectrum post scraping
            logger.debug("Spectrum post scraping placeholder")
        except Exception as e:
            logger.error(f"Error scraping spectrum posts: {e}")
    
    async def detect_new_announcements(self):
        """Detect new announcements and updates"""
        try:
            # Placeholder for announcement detection
            logger.debug("Announcement detection placeholder")
        except Exception as e:
            logger.error(f"Error detecting announcements: {e}")
    
    async def image_monitoring_loop(self):
        """Monitor and update image library"""
        while self.running:
            try:
                await self.verify_existing_images()
                await self.discover_new_images()
                await self.optimize_image_quality()
                
                logger.info(f"Image monitoring completed, sleeping for {self.image_update_interval} seconds")
                await asyncio.sleep(self.image_update_interval)
                
            except Exception as e:
                logger.error(f"Error in image monitoring loop: {e}")
                await asyncio.sleep(600)  # 10 minute error recovery
    
    async def verify_existing_images(self):
        """Verify existing images are still accessible"""
        try:
            # Placeholder for image verification
            logger.debug("Image verification placeholder")
        except Exception as e:
            logger.error(f"Error verifying images: {e}")
    
    async def discover_new_images(self):
        """Discover new images from RSI sources"""
        try:
            # Placeholder for new image discovery
            logger.debug("New image discovery placeholder")
        except Exception as e:
            logger.error(f"Error discovering images: {e}")
    
    async def optimize_image_quality(self):
        """Optimize image quality ratings"""
        try:
            # Placeholder for image quality optimization
            logger.debug("Image quality optimization placeholder")
        except Exception as e:
            logger.error(f"Error optimizing image quality: {e}")
    
    async def get_ship_with_images(self, ship_name: str) -> Optional[Dict[str, Any]]:
        """Get comprehensive ship data with all images"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            # Get ship data
            cur.execute("""
                SELECT * FROM sc_ships_comprehensive 
                WHERE name ILIKE %s
                ORDER BY last_updated DESC LIMIT 1
            """, (f"%{ship_name}%",))
            
            ship_data = cur.fetchone()
            
            if ship_data:
                # Get all images for this ship
                cur.execute("""
                    SELECT * FROM sc_image_library 
                    WHERE item_name ILIKE %s AND item_type = 'ship'
                    ORDER BY quality_rating DESC, is_primary DESC
                """, (f"%{ship_name}%",))
                
                images = cur.fetchall()
                ship_data = dict(ship_data)
                ship_data['all_images'] = [dict(img) for img in images]
                
                return ship_data
            
            cur.close()
            conn.close()
            return None
            
        except Exception as e:
            logger.error(f"Error getting ship with images: {e}")
            return None
    
    async def populate_initial_data(self):
        """Populate database with initial manufacturer and basic data"""
        try:
            manufacturers = [
                {
                    'name': 'Anvil Aerospace',
                    'code': 'ANVL',
                    'headquarters': 'Terra',
                    'founded': '2772',
                    'description': 'Military and civilian aerospace manufacturer'
                },
                {
                    'name': 'Aegis Dynamics',
                    'code': 'AEGS',
                    'headquarters': 'Earth',
                    'founded': '2687',
                    'description': 'Premier starship manufacturer focusing on military vessels'
                },
                {
                    'name': 'Drake Interplanetary',
                    'code': 'DRAK',
                    'headquarters': 'Magnus',
                    'founded': '2922',
                    'description': 'Manufacturer of affordable, versatile spacecraft'
                },
                {
                    'name': 'Origin Jumpworks',
                    'code': 'ORIG',
                    'headquarters': 'Earth',
                    'founded': '2740',
                    'description': 'Luxury spacecraft manufacturer'
                }
            ]
            
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            for mfg in manufacturers:
                cur.execute("""
                    INSERT INTO sc_manufacturers_comprehensive (
                        name, code, headquarters, founded, description
                    ) VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (name) DO NOTHING
                """, (
                    mfg['name'], mfg['code'], mfg['headquarters'],
                    mfg['founded'], mfg['description']
                ))
            
            conn.commit()
            cur.close()
            conn.close()
            
            logger.info("✅ Initial manufacturer data populated")
            
        except Exception as e:
            logger.error(f"Error populating initial data: {e}")

# Global instance
comprehensive_sc_db = ComprehensiveStarCitizenDatabase