
#!/usr/bin/env python3
"""Star Citizen Ship Price Tracker with Real RSI API Integration and CCU Monitoring"""

import asyncio
import aiohttp
import discord
import psycopg2
import logging
import json
from datetime import datetime, timezone, timedelta
from psycopg2.extras import RealDictCursor, Json
from bs4 import BeautifulSoup
import os
import re
import hashlib

logger = logging.getLogger(__name__)

class SCShipTracker:
    def __init__(self, bot):
        self.bot = bot
        self.database_url = os.environ.get('DATABASE_URL')
        self.session = None
        self.monitoring = False
        
        # RSI API endpoints
        self.api_endpoints = {
            'store_api': 'https://robertsspaceindustries.com/api/store/getShips',
            'pledge_api': 'https://robertsspaceindustries.com/api/store/getConsumerGoods',
            'ship_matrix': 'https://robertsspaceindustries.com/api/ship-matrix/getShipMatrix',
            'ccu_api': 'https://robertsspaceindustries.com/api/store/getCCUs',
            'ship_upgrades': 'https://robertsspaceindustries.com/api/store/getShipUpgrades',
            'pledge_store': 'https://robertsspaceindustries.com/pledge/ships',
            'warbond_api': 'https://robertsspaceindustries.com/api/store/getWarbonds'
        }
        
        # Scraping endpoints for fallback
        self.scrape_endpoints = {
            'pledge_store': 'https://robertsspaceindustries.com/pledge/ships',
            'ship_upgrades': 'https://robertsspaceindustries.com/pledge/ship-upgrades',
            'standalone_ships': 'https://robertsspaceindustries.com/pledge/Standalone-Ships',
            'game_packages': 'https://robertsspaceindustries.com/pledge/Game-Packages'
        }
        
        # Update intervals
        self.check_intervals = {
            'ship_prices': 300,    # 5 minutes
            'ccu_opportunities': 180,  # 3 minutes
            'warbond_sales': 240,  # 4 minutes
            'pledge_updates': 360, # 6 minutes
            'ship_matrix': 1800    # 30 minutes
        }
        
        # Tracking cache
        self.last_updates = {
            'ships': {},
            'ccus': {},
            'warbonds': set(),
            'matrix_hash': None
        }
        
    async def initialize(self):
        """Initialize ship tracking system"""
        try:
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=30),
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                    'Accept': 'application/json, text/html, */*',
                    'Accept-Language': 'en-US,en;q=0.9',
                    'Referer': 'https://robertsspaceindustries.com/',
                    'Origin': 'https://robertsspaceindustries.com'
                }
            )
            
            await self.create_enhanced_ship_tables()
            await self.populate_initial_ship_data()
            logger.info("✅ Star Citizen Ship Tracker initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error initializing ship tracker: {e}")
            return False
    
    async def create_enhanced_ship_tables(self):
        """Create enhanced PostgreSQL tables for ship tracking"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Enhanced ships table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sc_ships_enhanced (
                    id SERIAL PRIMARY KEY,
                    ship_id VARCHAR(255) UNIQUE,
                    name VARCHAR(255),
                    manufacturer VARCHAR(100),
                    series VARCHAR(100),
                    variant VARCHAR(100),
                    category VARCHAR(100),
                    subcategory VARCHAR(100),
                    role VARCHAR(100),
                    size VARCHAR(50),
                    price_usd DECIMAL(10,2),
                    price_uec BIGINT,
                    warbond_price DECIMAL(10,2),
                    original_price DECIMAL(10,2),
                    ccu_price DECIMAL(10,2),
                    melting_value DECIMAL(10,2),
                    availability VARCHAR(50),
                    is_warbond BOOLEAN DEFAULT FALSE,
                    is_ccu_eligible BOOLEAN DEFAULT TRUE,
                    is_limited BOOLEAN DEFAULT FALSE,
                    is_flight_ready BOOLEAN DEFAULT FALSE,
                    concept_sale BOOLEAN DEFAULT FALSE,
                    lti_available BOOLEAN DEFAULT FALSE,
                    upgrade_eligible BOOLEAN DEFAULT TRUE,
                    image_url TEXT,
                    holoviewer_url TEXT,
                    store_url TEXT,
                    specifications JSONB,
                    variants JSONB,
                    sale_details JSONB,
                    last_updated TIMESTAMP DEFAULT NOW(),
                    created_at TIMESTAMP DEFAULT NOW()
                )
            """)
            
            # CCU opportunities table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sc_ccu_opportunities (
                    id SERIAL PRIMARY KEY,
                    from_ship_id VARCHAR(255),
                    to_ship_id VARCHAR(255),
                    from_ship_name VARCHAR(255),
                    to_ship_name VARCHAR(255),
                    ccu_price DECIMAL(10,2),
                    savings DECIMAL(10,2),
                    discount_percentage DECIMAL(5,2),
                    is_warbond BOOLEAN DEFAULT FALSE,
                    is_limited BOOLEAN DEFAULT FALSE,
                    availability VARCHAR(50),
                    expires_at TIMESTAMP,
                    chain_position INTEGER DEFAULT 1,
                    is_profitable BOOLEAN DEFAULT FALSE,
                    last_updated TIMESTAMP DEFAULT NOW(),
                    created_at TIMESTAMP DEFAULT NOW()
                )
            """)
            
            # Enhanced price history
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sc_price_history_enhanced (
                    id SERIAL PRIMARY KEY,
                    ship_id VARCHAR(255),
                    price_type VARCHAR(50),
                    old_value DECIMAL(10,2),
                    new_value DECIMAL(10,2),
                    change_amount DECIMAL(10,2),
                    change_percentage DECIMAL(5,2),
                    change_reason VARCHAR(255),
                    is_sale BOOLEAN DEFAULT FALSE,
                    is_warbond BOOLEAN DEFAULT FALSE,
                    availability_change VARCHAR(100),
                    recorded_at TIMESTAMP DEFAULT NOW()
                )
            """)
            
            # Warbond sales tracking
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sc_warbond_sales (
                    id SERIAL PRIMARY KEY,
                    sale_id VARCHAR(255) UNIQUE,
                    ship_id VARCHAR(255),
                    ship_name VARCHAR(255),
                    warbond_price DECIMAL(10,2),
                    regular_price DECIMAL(10,2),
                    savings DECIMAL(10,2),
                    sale_start TIMESTAMP,
                    sale_end TIMESTAMP,
                    is_active BOOLEAN DEFAULT TRUE,
                    is_limited_quantity BOOLEAN DEFAULT FALSE,
                    remaining_quantity INTEGER,
                    sale_details JSONB,
                    last_updated TIMESTAMP DEFAULT NOW()
                )
            """)
            
            # Ship matrix changes
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sc_ship_matrix_changes (
                    id SERIAL PRIMARY KEY,
                    ship_id VARCHAR(255),
                    field_name VARCHAR(100),
                    old_value TEXT,
                    new_value TEXT,
                    change_type VARCHAR(50),
                    patch_version VARCHAR(50),
                    recorded_at TIMESTAMP DEFAULT NOW()
                )
            """)
            
            conn.commit()
            cur.close()
            conn.close()
            logger.info("📊 Enhanced ship tracking tables created successfully")
            
        except Exception as e:
            logger.error(f"❌ Error creating enhanced ship tables: {e}")
    
    async def populate_initial_ship_data(self):
        """Populate initial ship data from RSI"""
        try:
            await self.sync_ship_data()
            logger.info("✅ Initial ship data populated")
        except Exception as e:
            logger.error(f"❌ Error populating initial ship data: {e}")
    
    async def start_monitoring(self):
        """Start comprehensive ship monitoring"""
        if self.monitoring:
            return
            
        self.monitoring = True
        logger.info("🚀 Starting Star Citizen ship monitoring")
        
        # Start all monitoring tasks
        asyncio.create_task(self.monitor_ship_prices())
        asyncio.create_task(self.monitor_ccu_opportunities())
        asyncio.create_task(self.monitor_warbond_sales())
        asyncio.create_task(self.monitor_pledge_updates())
        asyncio.create_task(self.monitor_ship_matrix())
        
    async def monitor_ship_prices(self):
        """Monitor ship prices and availability"""
        while self.monitoring:
            try:
                ship_data = await self.fetch_ship_data()
                
                if ship_data:
                    changes = await self.process_ship_changes(ship_data)
                    
                    if changes['price_changes']:
                        await self.send_price_change_notifications(changes['price_changes'])
                    
                    if changes['new_ships']:
                        await self.send_new_ship_notifications(changes['new_ships'])
                    
                    if changes['availability_changes']:
                        await self.send_availability_notifications(changes['availability_changes'])
                
                await asyncio.sleep(self.check_intervals['ship_prices'])
                
            except Exception as e:
                logger.error(f"❌ Error in ship price monitoring: {e}")
                await self.send_error_notification("Ship Price Monitoring", str(e))
                await asyncio.sleep(120)
    
    async def fetch_ship_data(self):
        """Fetch comprehensive ship data from multiple sources"""
        try:
            ship_data = {}
            
            # Try RSI Store API
            try:
                async with self.session.get(self.api_endpoints['store_api']) as response:
                    if response.status == 200:
                        api_data = await response.json()
                        ship_data['store_api'] = api_data
                        logger.info("✅ Fetched ship data from store API")
            except Exception as e:
                logger.warning(f"⚠️ Store API failed: {e}")
            
            # Try Pledge API
            try:
                async with self.session.get(self.api_endpoints['pledge_api']) as response:
                    if response.status == 200:
                        pledge_data = await response.json()
                        ship_data['pledge_api'] = pledge_data
                        logger.info("✅ Fetched pledge data")
            except Exception as e:
                logger.warning(f"⚠️ Pledge API failed: {e}")
            
            # Try Ship Matrix API
            try:
                async with self.session.get(self.api_endpoints['ship_matrix']) as response:
                    if response.status == 200:
                        matrix_data = await response.json()
                        ship_data['matrix'] = matrix_data
                        logger.info("✅ Fetched ship matrix data")
            except Exception as e:
                logger.warning(f"⚠️ Ship matrix API failed: {e}")
            
            # Fallback to web scraping
            if not ship_data:
                ship_data = await self.scrape_ship_data()
            
            return ship_data
            
        except Exception as e:
            logger.error(f"❌ Error fetching ship data: {e}")
            return None
    
    async def scrape_ship_data(self):
        """Fallback web scraping for ship data"""
        try:
            logger.info("🔄 Falling back to ship data scraping...")
            scraped_data = {}
            
            # Scrape pledge store
            async with self.session.get(self.scrape_endpoints['pledge_store']) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    ships = []
                    ship_elements = soup.find_all(['div', 'article'], class_=lambda x: x and any(
                        keyword in x.lower() for keyword in ['ship', 'pledge', 'product', 'item']
                    ))
                    
                    for element in ship_elements:
                        ship_info = self.extract_ship_from_element(element)
                        if ship_info:
                            ships.append(ship_info)
                    
                    scraped_data['pledge_store'] = ships
                    logger.info(f"✅ Scraped {len(ships)} ships from pledge store")
            
            return scraped_data
            
        except Exception as e:
            logger.error(f"❌ Ship scraping failed: {e}")
            return None
    
    def extract_ship_from_element(self, element):
        """Extract ship data from HTML element"""
        try:
            # Extract ship name
            name_elem = element.find(['h1', 'h2', 'h3'], class_=lambda x: x and any(
                keyword in x.lower() for keyword in ['name', 'title', 'ship']
            ))
            name = name_elem.get_text(strip=True) if name_elem else "Unknown Ship"
            
            # Extract price
            price_elem = element.find(['span', 'div'], class_=lambda x: x and 'price' in x.lower())
            price_text = price_elem.get_text(strip=True) if price_elem else "$0"
            
            # Extract USD price
            price_match = re.search(r'\$(\d+(?:,\d+)*(?:\.\d{2})?)', price_text.replace(',', ''))
            price_usd = float(price_match.group(1)) if price_match else 0
            
            # Extract warbond price
            warbond_elem = element.find(text=re.compile(r'warbond', re.I))
            warbond_price = None
            if warbond_elem:
                warbond_parent = warbond_elem.parent if warbond_elem.parent else warbond_elem
                warbond_match = re.search(r'\$(\d+(?:,\d+)*(?:\.\d{2})?)', str(warbond_parent))
                if warbond_match:
                    warbond_price = float(warbond_match.group(1))
            
            # Extract image
            img_elem = element.find('img', src=True)
            image_url = img_elem['src'] if img_elem else None
            if image_url and not image_url.startswith('http'):
                image_url = f"https://robertsspaceindustries.com{image_url}"
            
            # Extract manufacturer
            manufacturer = self.extract_manufacturer_from_name(name)
            
            # Generate ship ID
            ship_id = hashlib.md5(f"{name}_{price_usd}".encode()).hexdigest()[:12]
            
            return {
                'id': ship_id,
                'name': name,
                'manufacturer': manufacturer,
                'price_usd': price_usd,
                'warbond_price': warbond_price,
                'image_url': image_url,
                'availability': 'available',
                'is_warbond': bool(warbond_price),
                'source': 'scraped'
            }
            
        except Exception as e:
            logger.debug(f"❌ Error extracting ship: {e}")
            return None
    
    def extract_manufacturer_from_name(self, ship_name):
        """Extract manufacturer from ship name"""
        manufacturers = {
            'Anvil': ['Anvil', 'F7C', 'F8C', 'Hurricane', 'Hawk', 'Gladiator', 'Hornet'],
            'Aegis': ['Aegis', 'Avenger', 'Gladius', 'Sabre', 'Vanguard', 'Hammerhead', 'Javelin', 'Reclaimer'],
            'Drake': ['Drake', 'Cutlass', 'Buccaneer', 'Herald', 'Caterpillar', 'Corsair', 'Vulture'],
            'Origin': ['Origin', '300i', '325a', '350r', '85X', '890', 'M50', 'G12'],
            'RSI': ['RSI', 'Aurora', 'Constellation', 'Mantis', 'Polaris', 'Perseus'],
            'MISC': ['Hull', 'Freelancer', 'Starfarer', 'Prospector', 'Reliant', 'Odyssey'],
            'Crusader': ['Mercury', 'Hercules', 'Genesis', 'Ares', 'Spirit', 'Intrepid'],
            'Banu': ['Merchantman', 'Defender'],
            'Vanduul': ['Scythe', 'Glaive', 'Blade'],
            'Xi\'an': ['Scout', 'Nox', 'San\'tok.yāi'],
            'Esperia': ['Prowler', 'Talon', 'Glaive'],
            'Gatac': ['Railen', 'Syulen']
        }
        
        ship_upper = ship_name.upper()
        for manufacturer, keywords in manufacturers.items():
            for keyword in keywords:
                if keyword.upper() in ship_upper:
                    return manufacturer
        
        return 'Unknown'
    
    async def process_ship_changes(self, ship_data):
        """Process ship data and detect changes"""
        try:
            changes = {
                'price_changes': [],
                'new_ships': [],
                'availability_changes': []
            }
            
            # Process all ships from different sources
            all_ships = []
            
            if 'store_api' in ship_data and 'data' in ship_data['store_api']:
                if 'ships' in ship_data['store_api']['data']:
                    all_ships.extend(ship_data['store_api']['data']['ships'])
            
            if 'pledge_api' in ship_data:
                all_ships.extend(ship_data['pledge_api'])
            
            if 'pledge_store' in ship_data:
                all_ships.extend(ship_data['pledge_store'])
            
            # Get existing ships
            existing_ships = await self.get_existing_ships()
            existing_ids = set(existing_ships.keys())
            current_ids = set()
            
            # Process each ship
            for ship in all_ships:
                ship_id = ship.get('id') or ship.get('ship_id')
                if not ship_id:
                    continue
                
                current_ids.add(ship_id)
                
                if ship_id not in existing_ids:
                    # New ship
                    changes['new_ships'].append(ship)
                    await self.store_ship(ship, is_new=True)
                else:
                    # Check for changes
                    existing_ship = existing_ships[ship_id]
                    ship_changes = await self.compare_ships(existing_ship, ship)
                    
                    if ship_changes:
                        if 'price_change' in ship_changes:
                            changes['price_changes'].append({
                                'ship': ship,
                                'old_ship': existing_ship,
                                'changes': ship_changes
                            })
                        
                        if 'availability_change' in ship_changes:
                            changes['availability_changes'].append({
                                'ship': ship,
                                'old_ship': existing_ship,
                                'changes': ship_changes
                            })
                        
                        await self.update_ship(ship)
            
            logger.info(f"📊 Ship changes: {len(changes['new_ships'])} new, {len(changes['price_changes'])} price changes")
            
            return changes
            
        except Exception as e:
            logger.error(f"❌ Error processing ship changes: {e}")
            return {'price_changes': [], 'new_ships': [], 'availability_changes': []}
    
    async def monitor_ccu_opportunities(self):
        """Monitor CCU upgrade opportunities"""
        while self.monitoring:
            try:
                ccu_data = await self.fetch_ccu_data()
                
                if ccu_data:
                    opportunities = await self.calculate_ccu_opportunities(ccu_data)
                    
                    if opportunities:
                        await self.send_ccu_notifications(opportunities)
                
                await asyncio.sleep(self.check_intervals['ccu_opportunities'])
                
            except Exception as e:
                logger.error(f"❌ Error in CCU monitoring: {e}")
                await asyncio.sleep(120)
    
    async def fetch_ccu_data(self):
        """Fetch CCU data from RSI"""
        try:
            # Try CCU API
            try:
                async with self.session.get(self.api_endpoints['ccu_api']) as response:
                    if response.status == 200:
                        ccu_data = await response.json()
                        logger.info("✅ Fetched CCU data from API")
                        return ccu_data
            except Exception as e:
                logger.warning(f"⚠️ CCU API failed: {e}")
            
            # Fallback to ship upgrades scraping
            async with self.session.get(self.scrape_endpoints['ship_upgrades']) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    ccus = self.extract_ccus_from_html(soup)
                    logger.info(f"✅ Scraped {len(ccus)} CCUs")
                    return {'ccus': ccus}
            
        except Exception as e:
            logger.error(f"❌ Error fetching CCU data: {e}")
            
        return None
    
    def extract_ccus_from_html(self, soup):
        """Extract CCU data from HTML"""
        try:
            ccus = []
            
            # Look for CCU elements
            ccu_elements = soup.find_all(['div', 'tr'], class_=lambda x: x and any(
                keyword in x.lower() for keyword in ['upgrade', 'ccu', 'ship-upgrade']
            ))
            
            for element in ccu_elements:
                ccu_info = self.extract_ccu_from_element(element)
                if ccu_info:
                    ccus.append(ccu_info)
            
            return ccus
            
        except Exception as e:
            logger.error(f"❌ Error extracting CCUs: {e}")
            return []
    
    def extract_ccu_from_element(self, element):
        """Extract CCU info from HTML element"""
        try:
            # Extract from and to ships
            ship_elements = element.find_all(text=re.compile(r'[A-Z][a-z]+.*(?:Fighter|Hauler|Mining|Explorer)', re.I))
            
            if len(ship_elements) >= 2:
                from_ship = ship_elements[0].strip()
                to_ship = ship_elements[1].strip()
                
                # Extract price
                price_elem = element.find(['span', 'div'], class_=lambda x: x and 'price' in x.lower())
                price_text = price_elem.get_text(strip=True) if price_elem else "$0"
                
                price_match = re.search(r'\$(\d+(?:,\d+)*(?:\.\d{2})?)', price_text.replace(',', ''))
                ccu_price = float(price_match.group(1)) if price_match else 0
                
                return {
                    'from_ship': from_ship,
                    'to_ship': to_ship,
                    'ccu_price': ccu_price,
                    'source': 'scraped'
                }
            
        except Exception as e:
            logger.debug(f"❌ Error extracting CCU: {e}")
            
        return None
    
    async def send_price_change_notifications(self, price_changes):
        """Send price change notifications"""
        try:
            channels = await self.get_notification_channels(['price_changes', 'ship_updates'])
            
            for channel_id in channels:
                channel = self.bot.get_channel(channel_id)
                if not channel:
                    continue
                
                for change in price_changes[:3]:  # Limit notifications
                    ship = change['ship']
                    old_ship = change['old_ship']
                    
                    old_price = float(old_ship.get('price_usd', 0))
                    new_price = float(ship.get('price_usd', 0))
                    price_diff = new_price - old_price
                    
                    color = 0xff6b6b if price_diff > 0 else 0x51cf66
                    emoji = "📈" if price_diff > 0 else "📉"
                    
                    embed = discord.Embed(
                        title=f"{emoji} {ship.get('name')} - Price Update",
                        description=f"**Ship price has changed!**",
                        color=color,
                        timestamp=datetime.now(timezone.utc)
                    )
                    
                    embed.add_field(
                        name="💰 Price Change",
                        value=f"~~${old_price:.2f}~~ → **${new_price:.2f}**\n{'+' if price_diff > 0 else ''}${price_diff:.2f}",
                        inline=True
                    )
                    
                    # Add warbond pricing if available
                    if ship.get('warbond_price'):
                        warbond_price = float(ship['warbond_price'])
                        savings = new_price - warbond_price
                        embed.add_field(
                            name="🔥 Warbond Price",
                            value=f"**${warbond_price:.2f}**\nSave ${savings:.2f}",
                            inline=True
                        )
                    
                    if ship.get('image_url'):
                        embed.set_thumbnail(url=ship['image_url'])
                    
                    embed.set_footer(text="🚀 Star Citizen Ship Tracker")
                    
                    await channel.send(embed=embed)
                    
        except Exception as e:
            logger.error(f"❌ Error sending price change notifications: {e}")
    
    async def get_notification_channels(self, notification_types):
        """Get channels for specific notification types"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Get SC-specific channels first
            cur.execute("""
                SELECT channel_id FROM sc_ship_notifications 
                WHERE notification_type = ANY(%s) AND is_active = TRUE
            """, (notification_types,))
            
            channels = [row[0] for row in cur.fetchall()]
            
            # Fallback to guild update channels
            if not channels:
                cur.execute("""
                    SELECT updates_channel_id FROM guild_configurations 
                    WHERE updates_channel_id IS NOT NULL
                """)
                channels = [row[0] for row in cur.fetchall() if row[0]]
            
            cur.close()
            conn.close()
            return channels
            
        except Exception as e:
            logger.error(f"❌ Error getting notification channels: {e}")
            return []
    
    async def send_error_notification(self, system_name, error_message):
        """Send error notification to lifecycle channels"""
        try:
            import sys
            sys.path.append('..')
            from bot import send_error_to_lifecycle_channels
            await send_error_to_lifecycle_channels(
                system_name,
                error_message,
                "Star Citizen Ship Tracker",
                {"error_type": "monitoring_error", "auto_recovery": "attempting"}
            )
        except Exception as e:
            logger.error(f"❌ Failed to send error notification: {e}")
    
    async def close(self):
        """Close the ship tracker"""
        self.monitoring = False
        if self.session:
            await self.session.close()
        logger.info("✅ Star Citizen Ship Tracker closed")
