#!/usr/bin/env python3
"""Star Citizen Ship Price Tracker and CCU Notification System"""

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

logger = logging.getLogger(__name__)

class SCShipTracker:
    def __init__(self, bot):
        self.bot = bot
        self.database_url = os.environ.get('DATABASE_URL')
        self.session = None
        self.monitoring = False
        
        # RSI Store endpoints
        self.store_api = "https://robertsspaceindustries.com/api/store/getShips"
        self.pledge_api = "https://robertsspaceindustries.com/api/store/getConsumerGoods"
        
        # Ship categories for tracking
        self.ship_categories = [
            'light-fighter', 'heavy-fighter', 'bomber', 'interceptor',
            'transport', 'cargo', 'mining', 'exploration', 'touring',
            'multi-crew', 'capital', 'starter', 'racing'
        ]
        
    async def initialize(self):
        """Initialize ship tracking database and session"""
        try:
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=30),
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                }
            )
            
            await self.create_ship_tracking_tables()
            logger.info("Star Citizen Ship Tracker initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing ship tracker: {e}")
            
    async def create_ship_tracking_tables(self):
        """Create PostgreSQL tables for ship tracking"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Ships table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sc_ships (
                    id SERIAL PRIMARY KEY,
                    ship_id VARCHAR(255) UNIQUE,
                    name VARCHAR(255),
                    manufacturer VARCHAR(100),
                    category VARCHAR(100),
                    price_usd DECIMAL(10,2),
                    price_uec BIGINT,
                    warbond_price DECIMAL(10,2),
                    availability VARCHAR(50),
                    is_warbond BOOLEAN DEFAULT FALSE,
                    is_ccu_eligible BOOLEAN DEFAULT TRUE,
                    image_url TEXT,
                    store_url TEXT,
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
                    ccu_price DECIMAL(10,2),
                    savings DECIMAL(10,2),
                    is_warbond BOOLEAN DEFAULT FALSE,
                    availability VARCHAR(50),
                    expires_at TIMESTAMP,
                    last_updated TIMESTAMP DEFAULT NOW(),
                    FOREIGN KEY (from_ship_id) REFERENCES sc_ships(ship_id),
                    FOREIGN KEY (to_ship_id) REFERENCES sc_ships(ship_id)
                )
            """)
            
            # Price history table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sc_price_history (
                    id SERIAL PRIMARY KEY,
                    ship_id VARCHAR(255),
                    price_usd DECIMAL(10,2),
                    warbond_price DECIMAL(10,2),
                    change_type VARCHAR(50),
                    changed_at TIMESTAMP DEFAULT NOW(),
                    FOREIGN KEY (ship_id) REFERENCES sc_ships(ship_id)
                )
            """)
            
            # Notifications configuration
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sc_ship_notifications (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT,
                    channel_id BIGINT,
                    notification_type VARCHAR(100),
                    ship_filter TEXT,
                    price_threshold DECIMAL(10,2),
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT NOW()
                )
            """)
            
            conn.commit()
            cur.close()
            conn.close()
            logger.info("Ship tracking database tables created successfully")
            
        except Exception as e:
            logger.error(f"Error creating ship tracking tables: {e}")
    
    async def start_monitoring(self):
        """Start ship price monitoring"""
        if self.monitoring:
            return
            
        self.monitoring = True
        logger.info("Starting Star Citizen ship price monitoring")
        
        # Initial full sync
        await self.sync_all_ships()
        
        # Start periodic monitoring
        asyncio.create_task(self.monitor_ship_prices())
        asyncio.create_task(self.monitor_ccu_opportunities())
        asyncio.create_task(self.monitor_warbond_sales())
        
    async def sync_all_ships(self):
        """Sync all ships from RSI store"""
        try:
            logger.info("Starting full ship database sync")
            
            # Fetch ships from RSI API
            async with self.session.get(self.store_api) as response:
                if response.status == 200:
                    data = await response.json()
                    ships = data.get('data', {}).get('ships', [])
                    
                    for ship in ships:
                        await self.process_ship_data(ship)
                        
                    logger.info(f"Synced {len(ships)} ships from RSI store")
                else:
                    logger.warning(f"Failed to fetch ships from RSI API: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error syncing ships: {e}")
    
    async def process_ship_data(self, ship_data):
        """Process individual ship data and update database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            ship_id = ship_data.get('id')
            name = ship_data.get('name', 'Unknown')
            manufacturer_data = ship_data.get('manufacturer', {})
            manufacturer = manufacturer_data.get('name', 'Unknown') if manufacturer_data else 'Unknown'
            category = ship_data.get('type', 'unknown')
            
            # Extract pricing information
            price_usd = float(ship_data.get('price', 0))
            price_uec = ship_data.get('price_uec', 0)
            warbond_price = float(ship_data.get('warbond_price', 0)) if ship_data.get('warbond_price') else None
            is_warbond = bool(warbond_price and warbond_price < price_usd)
            
            availability = ship_data.get('availability', 'unknown')
            image_url = ship_data.get('media', {}).get('images', [{}])[0].get('source_url', '')
            store_url = f"https://robertsspaceindustries.com/pledge/ships/{ship_data.get('slug', '')}"
            
            # Check if ship exists
            cur.execute("SELECT price_usd, warbond_price FROM sc_ships WHERE ship_id = %s", (ship_id,))
            existing = cur.fetchone()
            
            if existing:
                # Check for price changes
                old_price = float(existing['price_usd']) if existing['price_usd'] else 0
                old_warbond = float(existing['warbond_price']) if existing['warbond_price'] else 0
                
                price_changed = abs(old_price - price_usd) > 0.01
                warbond_changed = abs(old_warbond - (warbond_price or 0)) > 0.01
                
                if price_changed or warbond_changed:
                    # Record price change
                    await self.record_price_change(ship_id, price_usd, warbond_price, old_price, old_warbond)
                    
                    # Send notifications
                    await self.send_price_change_notification(ship_id, name, price_usd, warbond_price, old_price, old_warbond)
                
                # Update existing ship
                cur.execute("""
                    UPDATE sc_ships SET 
                    name = %s, manufacturer = %s, category = %s, price_usd = %s, 
                    price_uec = %s, warbond_price = %s, availability = %s, is_warbond = %s,
                    image_url = %s, store_url = %s, last_updated = NOW()
                    WHERE ship_id = %s
                """, (name, manufacturer, category, price_usd, price_uec, warbond_price, 
                     availability, is_warbond, image_url, store_url, ship_id))
            else:
                # Insert new ship
                cur.execute("""
                    INSERT INTO sc_ships (ship_id, name, manufacturer, category, price_usd, 
                    price_uec, warbond_price, availability, is_warbond, image_url, store_url)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (ship_id) DO NOTHING
                """, (ship_id, name, manufacturer, category, price_usd, price_uec,
                     warbond_price, availability, is_warbond, image_url, store_url))
                
                # Send new ship notification
                await self.send_new_ship_notification(ship_data)
            
            conn.commit()
            cur.close()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error processing ship data for {ship_data.get('name', 'unknown')}: {e}")
    
    async def record_price_change(self, ship_id, new_price, new_warbond, old_price, old_warbond):
        """Record price change in history"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            change_type = "price_increase" if new_price > old_price else "price_decrease"
            if new_warbond and old_warbond and new_warbond != old_warbond:
                change_type += "_warbond"
            
            cur.execute("""
                INSERT INTO sc_price_history (ship_id, price_usd, warbond_price, change_type)
                VALUES (%s, %s, %s, %s)
            """, (ship_id, new_price, new_warbond, change_type))
            
            conn.commit()
            cur.close()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error recording price change: {e}")
    
    async def send_price_change_notification(self, ship_id, name, new_price, new_warbond, old_price, old_warbond):
        """Send price change notification"""
        try:
            # Get notification channels
            channels = await self.get_notification_channels('price_change')
            
            for channel_id in channels:
                channel = self.bot.get_channel(channel_id)
                if not channel:
                    continue
                
                # Calculate changes
                price_diff = new_price - old_price
                price_change = "📈" if price_diff > 0 else "📉"
                
                embed = discord.Embed(
                    title=f"{price_change} {name} - Price Update",
                    description=f"**Ship price has changed!**",
                    color=0xff6b6b if price_diff > 0 else 0x51cf66,
                    timestamp=datetime.now(timezone.utc)
                )
                
                embed.add_field(
                    name="💰 Standard Price",
                    value=f"~~${old_price:.2f}~~ → **${new_price:.2f}**\n{'+' if price_diff > 0 else ''}${price_diff:.2f}",
                    inline=True
                )
                
                if new_warbond and old_warbond:
                    warbond_diff = new_warbond - old_warbond
                    embed.add_field(
                        name="🔥 Warbond Price",
                        value=f"~~${old_warbond:.2f}~~ → **${new_warbond:.2f}**\n{'+' if warbond_diff > 0 else ''}${warbond_diff:.2f}",
                        inline=True
                    )
                
                # Get ship data for image
                ship_data = await self.get_ship_data(ship_id)
                if ship_data and ship_data.get('image_url'):
                    embed.set_thumbnail(url=ship_data['image_url'])
                
                embed.set_footer(text="🚀 Star Citizen Ship Tracker")
                
                # Add buttons
                view = discord.ui.View(timeout=None)
                store_button = discord.ui.Button(
                    label="View in Store",
                    style=discord.ButtonStyle.link,
                    url=ship_data.get('store_url', 'https://robertsspaceindustries.com/pledge/ships'),
                    emoji="🛒"
                )
                view.add_item(store_button)
                
                await channel.send(embed=embed, view=view)
                
        except Exception as e:
            logger.error(f"Error sending price change notification: {e}")
    
    async def send_new_ship_notification(self, ship_data):
        """Send new ship announcement"""
        try:
            channels = await self.get_notification_channels('new_ship')
            
            for channel_id in channels:
                channel = self.bot.get_channel(channel_id)
                if not channel:
                    continue
                
                name = ship_data.get('name', 'Unknown Ship')
                manufacturer_data = ship_data.get('manufacturer', {})
                manufacturer = manufacturer_data.get('name', 'Unknown') if manufacturer_data else 'Unknown'
                price_usd = float(ship_data.get('price', 0))
                warbond_price = ship_data.get('warbond_price')
                
                embed = discord.Embed(
                    title=f"🆕 New Ship Available: {name}",
                    description=f"**{manufacturer}** has released a new ship in the RSI store!",
                    color=0x00d4ff,
                    timestamp=datetime.now(timezone.utc)
                )
                
                embed.add_field(
                    name="💰 Pricing",
                    value=f"**Standard:** ${price_usd:.2f}" + 
                          (f"\n**Warbond:** ${float(warbond_price):.2f}" if warbond_price else ""),
                    inline=True
                )
                
                embed.add_field(
                    name="🏭 Manufacturer",
                    value=manufacturer,
                    inline=True
                )
                
                category = ship_data.get('type', 'Unknown').replace('-', ' ').title()
                embed.add_field(
                    name="📋 Category",
                    value=category,
                    inline=True
                )
                
                # Add ship image
                image_url = ship_data.get('media', {}).get('images', [{}])[0].get('source_url', '')
                if image_url:
                    embed.set_image(url=image_url)
                
                embed.set_footer(text="🚀 Star Citizen Ship Tracker")
                
                # Add buttons
                view = discord.ui.View(timeout=None)
                store_button = discord.ui.Button(
                    label="View in Store",
                    style=discord.ButtonStyle.link,
                    url=f"https://robertsspaceindustries.com/pledge/ships/{ship_data.get('slug', '')}",
                    emoji="🛒"
                )
                view.add_item(store_button)
                
                await channel.send(embed=embed, view=view)
                
        except Exception as e:
            logger.error(f"Error sending new ship notification: {e}")
    
    async def monitor_ship_prices(self):
        """Monitor ship prices continuously"""
        while self.monitoring:
            try:
                await self.sync_all_ships()
                await asyncio.sleep(1800)  # Check every 30 minutes
                
            except Exception as e:
                logger.error(f"Error in ship price monitoring: {e}")
                await asyncio.sleep(300)  # Wait 5 minutes on error
    
    async def monitor_ccu_opportunities(self):
        """Monitor CCU upgrade opportunities"""
        while self.monitoring:
            try:
                await self.calculate_ccu_opportunities()
                await asyncio.sleep(3600)  # Check every hour
                
            except Exception as e:
                logger.error(f"Error in CCU monitoring: {e}")
                await asyncio.sleep(600)  # Wait 10 minutes on error
    
    async def monitor_warbond_sales(self):
        """Monitor warbond sales and limited time offers"""
        while self.monitoring:
            try:
                await self.check_warbond_sales()
                await asyncio.sleep(900)  # Check every 15 minutes
                
            except Exception as e:
                logger.error(f"Error in warbond monitoring: {e}")
                await asyncio.sleep(300)  # Wait 5 minutes on error
    
    async def calculate_ccu_opportunities(self):
        """Calculate and notify about profitable CCU chains"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            # Find profitable CCU opportunities
            cur.execute("""
                SELECT 
                    s1.ship_id as from_ship_id, s1.name as from_ship,
                    s2.ship_id as to_ship_id, s2.name as to_ship,
                    s1.price_usd as from_price, s2.price_usd as to_price,
                    (s2.price_usd - s1.price_usd) as ccu_price,
                    s2.warbond_price, s1.warbond_price as from_warbond
                FROM sc_ships s1
                CROSS JOIN sc_ships s2
                WHERE s1.price_usd < s2.price_usd
                AND s1.is_ccu_eligible = TRUE
                AND s2.is_ccu_eligible = TRUE
                AND (s2.price_usd - s1.price_usd) >= 5.00
                ORDER BY (s2.price_usd - s1.price_usd) ASC
                LIMIT 20
            """)
            
            opportunities = cur.fetchall()
            
            for opp in opportunities:
                # Check if this is a new opportunity
                if await self.is_new_ccu_opportunity(opp):
                    await self.send_ccu_notification(opp)
            
            cur.close()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error calculating CCU opportunities: {e}")
    
    async def check_warbond_sales(self):
        """Check for new warbond sales"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            # Find ships with new warbond prices
            cur.execute("""
                SELECT ship_id, name, price_usd, warbond_price, 
                       (price_usd - warbond_price) as savings,
                       manufacturer, image_url, store_url
                FROM sc_ships 
                WHERE is_warbond = TRUE 
                AND warbond_price IS NOT NULL
                AND (price_usd - warbond_price) >= 10.00
                AND last_updated >= NOW() - INTERVAL '1 hour'
                ORDER BY savings DESC
            """)
            
            warbond_ships = cur.fetchall()
            
            for ship in warbond_ships:
                await self.send_warbond_notification(ship)
            
            cur.close()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error checking warbond sales: {e}")
    
    async def send_warbond_notification(self, ship_data):
        """Send warbond sale notification"""
        try:
            channels = await self.get_notification_channels('warbond_sale')
            
            for channel_id in channels:
                channel = self.bot.get_channel(channel_id)
                if not channel:
                    continue
                
                savings = float(ship_data['savings'])
                name = ship_data['name']
                standard_price = float(ship_data['price_usd'])
                warbond_price = float(ship_data['warbond_price'])
                
                embed = discord.Embed(
                    title=f"🔥 Warbond Sale: {name}",
                    description=f"**Limited time warbond pricing available!**\nSave ${savings:.2f} with cash purchase",
                    color=0xff9500,
                    timestamp=datetime.now(timezone.utc)
                )
                
                embed.add_field(
                    name="💰 Pricing",
                    value=f"**Standard:** ${standard_price:.2f}\n**Warbond:** ${warbond_price:.2f}\n**Savings:** ${savings:.2f}",
                    inline=True
                )
                
                embed.add_field(
                    name="🏭 Manufacturer",
                    value=ship_data['manufacturer'],
                    inline=True
                )
                
                embed.add_field(
                    name="💳 Payment",
                    value="Cash only (no store credit)",
                    inline=True
                )
                
                if ship_data['image_url']:
                    embed.set_thumbnail(url=ship_data['image_url'])
                
                embed.set_footer(text="🔥 Warbond Sales Tracker • Limited time offer")
                
                # Add buttons
                view = discord.ui.View(timeout=None)
                buy_button = discord.ui.Button(
                    label="Buy Warbond",
                    style=discord.ButtonStyle.link,
                    url=ship_data['store_url'],
                    emoji="🔥"
                )
                view.add_item(buy_button)
                
                await channel.send(embed=embed, view=view)
                
        except Exception as e:
            logger.error(f"Error sending warbond notification: {e}")
    
    async def get_notification_channels(self, notification_type):
        """Get channels configured for specific notification types"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # First check for specific ship notification channels
            cur.execute("""
                SELECT channel_id FROM sc_ship_notifications 
                WHERE notification_type = %s AND is_active = TRUE
            """, (notification_type,))
            
            channels = [row[0] for row in cur.fetchall()]
            
            # If no specific channels, use guild update channels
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
            logger.error(f"Error getting notification channels: {e}")
            return []
    
    async def get_ship_data(self, ship_id):
        """Get ship data from database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            cur.execute("SELECT * FROM sc_ships WHERE ship_id = %s", (ship_id,))
            ship = cur.fetchone()
            
            cur.close()
            conn.close()
            return dict(ship) if ship else None
            
        except Exception as e:
            logger.error(f"Error getting ship data: {e}")
            return None
    
    async def is_new_ccu_opportunity(self, opportunity):
        """Check if CCU opportunity is new"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            cur.execute("""
                SELECT id FROM sc_ccu_opportunities 
                WHERE from_ship_id = %s AND to_ship_id = %s
                AND last_updated >= NOW() - INTERVAL '24 hours'
            """, (opportunity['from_ship_id'], opportunity['to_ship_id']))
            
            exists = cur.fetchone()
            
            cur.close()
            conn.close()
            return not exists
            
        except Exception as e:
            logger.error(f"Error checking CCU opportunity: {e}")
            return False
    
    async def send_ccu_notification(self, opportunity):
        """Send CCU opportunity notification"""
        try:
            channels = await self.get_notification_channels('ccu_opportunity')
            
            for channel_id in channels:
                channel = self.bot.get_channel(channel_id)
                if not channel:
                    continue
                
                from_ship = opportunity['from_ship']
                to_ship = opportunity['to_ship']
                ccu_price = float(opportunity['ccu_price'])
                
                embed = discord.Embed(
                    title=f"⬆️ CCU Opportunity",
                    description=f"**{from_ship} → {to_ship}**\nUpgrade available for ${ccu_price:.2f}",
                    color=0x4ecdc4,
                    timestamp=datetime.now(timezone.utc)
                )
                
                embed.add_field(
                    name="🚀 From Ship",
                    value=f"{from_ship}\n${float(opportunity['from_price']):.2f}",
                    inline=True
                )
                
                embed.add_field(
                    name="🎯 To Ship", 
                    value=f"{to_ship}\n${float(opportunity['to_price']):.2f}",
                    inline=True
                )
                
                embed.add_field(
                    name="💰 CCU Price",
                    value=f"${ccu_price:.2f}",
                    inline=True
                )
                
                embed.set_footer(text="⬆️ CCU Opportunity Tracker")
                
                # Add buttons
                view = discord.ui.View(timeout=None)
                ccu_button = discord.ui.Button(
                    label="View CCU",
                    style=discord.ButtonStyle.link,
                    url="https://robertsspaceindustries.com/pledge/ship-upgrades",
                    emoji="⬆️"
                )
                view.add_item(ccu_button)
                
                await channel.send(embed=embed, view=view)
                
        except Exception as e:
            logger.error(f"Error sending CCU notification: {e}")
    
    async def close(self):
        """Close the ship tracker"""
        self.monitoring = False
        if self.session:
            await self.session.close()
        logger.info("Star Citizen Ship Tracker closed")