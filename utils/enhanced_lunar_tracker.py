#!/usr/bin/env python3
"""Enhanced Lunar Client Tracker with Shop Items, Status Monitoring, and Real-time Updates"""

import asyncio
import aiohttp
import discord
import psycopg2
import logging
import json
from typing import Dict, List, Optional, Any
from datetime import datetime, timezone, timedelta
from psycopg2.extras import RealDictCursor, Json
from bs4 import BeautifulSoup
import os

logger = logging.getLogger(__name__)

class EnhancedLunarTracker:
    def __init__(self, bot):
        self.bot = bot
        self.database_url = os.environ.get('DATABASE_URL')
        self.session = None
        self.monitoring = False
        
        # Lunar Client endpoints
        self.api_base = "https://api.lunarclient.com"
        self.shop_api = f"{self.api_base}/cosmetics/v1/shop"
        self.status_api = f"{self.api_base}/status"
        self.versions_api = f"{self.api_base}/versions"
        self.news_api = f"{self.api_base}/news"
        
        # Lunar Client imagery
        self.lunar_images = {
            'logo': 'https://lunarclient.dev/logo.png',
            'banner': 'https://lunarclient.com/assets/img/hero-bg.jpg',
            'shop_banner': 'https://lunarclient.com/assets/img/cosmetics-banner.jpg',
            'status_banner': 'https://lunarclient.com/assets/img/status-banner.jpg',
            'update_banner': 'https://lunarclient.com/assets/img/updates-banner.jpg'
        }
        
        # Status monitoring message storage
        self.status_message_ids = {}
        
    async def initialize(self):
        """Initialize enhanced Lunar Client tracker"""
        try:
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=30),
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                }
            )
            
            await self.create_lunar_tracking_tables()
            logger.info("Enhanced Lunar Client Tracker initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing enhanced lunar tracker: {e}")
    
    async def create_lunar_tracking_tables(self):
        """Create PostgreSQL tables for enhanced tracking"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Shop items table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS lunar_shop_items (
                    id SERIAL PRIMARY KEY,
                    item_id VARCHAR(255) UNIQUE,
                    name VARCHAR(255),
                    category VARCHAR(100),
                    price_coins INTEGER,
                    price_usd DECIMAL(10,2),
                    rarity VARCHAR(50),
                    image_url TEXT,
                    preview_url TEXT,
                    description TEXT,
                    is_featured BOOLEAN DEFAULT FALSE,
                    is_limited BOOLEAN DEFAULT FALSE,
                    availability_start TIMESTAMP,
                    availability_end TIMESTAMP,
                    last_updated TIMESTAMP DEFAULT NOW(),
                    created_at TIMESTAMP DEFAULT NOW()
                )
            """)
            
            # Status monitoring table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS lunar_status_monitor (
                    id SERIAL PRIMARY KEY,
                    service_name VARCHAR(100) UNIQUE,
                    status VARCHAR(50),
                    response_time INTEGER,
                    uptime_percentage DECIMAL(5,2),
                    last_incident TEXT,
                    last_checked TIMESTAMP DEFAULT NOW()
                )
            """)
            
            # Live status messages table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS lunar_status_messages (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT,
                    channel_id BIGINT,
                    message_id BIGINT,
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT NOW()
                )
            """)
            
            # Shop change notifications
            cur.execute("""
                CREATE TABLE IF NOT EXISTS lunar_shop_notifications (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT,
                    channel_id BIGINT,
                    notification_type VARCHAR(100),
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT NOW()
                )
            """)
            
            conn.commit()
            cur.close()
            conn.close()
            logger.info("Enhanced lunar tracking tables created successfully")
            
        except Exception as e:
            logger.error(f"Error creating enhanced lunar tracking tables: {e}")
    
    async def start_monitoring(self):
        """Start comprehensive monitoring"""
        if self.monitoring:
            return
            
        self.monitoring = True
        logger.info("Starting enhanced Lunar Client monitoring")
        
        # Start all monitoring tasks
        asyncio.create_task(self.monitor_shop_items())
        asyncio.create_task(self.monitor_status_updates())
        asyncio.create_task(self.update_live_status_embeds())
        
    async def monitor_shop_items(self):
        """Monitor shop items for changes"""
        while self.monitoring:
            try:
                await self.check_shop_updates()
                await asyncio.sleep(300)  # Check every 5 minutes
                
            except Exception as e:
                logger.error(f"Error in shop monitoring: {e}")
                # Send error notification to lifecycle channels
                try:
                    import sys
                    sys.path.append('..')
                    from bot import send_error_to_lifecycle_channels
                    await send_error_to_lifecycle_channels(
                        "Lunar Client Monitor",
                        str(e),
                        "Enhanced Lunar Tracker",
                        {"error_type": "shop_monitoring_loop", "monitoring_status": "attempting_recovery"}
                    )
                except Exception as notify_error:
                    logger.error(f"Failed to send lunar monitor error notification: {notify_error}")
                await asyncio.sleep(60)
    
    async def monitor_status_updates(self):
        """Monitor service status"""
        while self.monitoring:
            try:
                await self.check_service_status()
                await asyncio.sleep(120)  # Check every 2 minutes
                
            except Exception as e:
                logger.error(f"Error in status monitoring: {e}")
                # Send error notification to lifecycle channels
                try:
                    import sys
                    sys.path.append('..')
                    from bot import send_error_to_lifecycle_channels
                    await send_error_to_lifecycle_channels(
                        "Lunar Client Status Monitor",
                        str(e),
                        "Enhanced Lunar Tracker",
                        {"error_type": "status_monitoring_loop", "monitoring_status": "attempting_recovery"}
                    )
                except Exception as notify_error:
                    logger.error(f"Failed to send lunar status error notification: {notify_error}")
                await asyncio.sleep(30)
    
    async def update_live_status_embeds(self):
        """Update live status embeds every 2 minutes"""
        while self.monitoring:
            try:
                await self.refresh_status_messages()
                await asyncio.sleep(120)  # Update every 2 minutes
                
            except Exception as e:
                logger.error(f"Error updating live status embeds: {e}")
                await asyncio.sleep(30)
    
    async def check_shop_updates(self):
        """Check for shop item changes"""
        try:
            # Fetch current shop data
            async with self.session.get(self.shop_api) as response:
                if response.status == 200:
                    shop_data = await response.json()
                    if shop_data:
                        await self.process_shop_data(shop_data)
                else:
                    logger.warning(f"Shop API returned {response.status}")
                    
        except Exception as e:
            logger.error(f"Error checking shop updates: {e}")
            # Send error notification to lifecycle channels
            try:
                import sys
                sys.path.append('..')
                from bot import send_error_to_lifecycle_channels
                await send_error_to_lifecycle_channels(
                    "Lunar Client Shop",
                    str(e),
                    "Enhanced Lunar Tracker",
                    {"error_type": "shop_updates", "connectivity": "check network connection"}
                )
            except Exception as notify_error:
                logger.error(f"Failed to send lunar shop error notification: {notify_error}")
    
    async def process_shop_data(self, shop_data):
        """Process shop data and detect changes"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            current_items = shop_data.get('items', [])
            featured_items = shop_data.get('featured', [])
            
            # Get existing items
            cur.execute("SELECT item_id FROM lunar_shop_items")
            existing_items = {row['item_id'] for row in cur.fetchall()}
            
            new_items = []
            updated_items = []
            current_item_ids = set()
            
            # Process all items
            for item in current_items + featured_items:
                item_id = item.get('id')
                current_item_ids.add(item_id)
                
                if item_id not in existing_items:
                    new_items.append(item)
                    await self.add_shop_item(item, item in featured_items)
                else:
                    # Check for updates
                    if await self.item_has_changes(item, item in featured_items):
                        updated_items.append(item)
                        await self.update_shop_item(item, item in featured_items)
            
            # Find removed items
            removed_items = existing_items - current_item_ids
            for item_id in removed_items:
                await self.remove_shop_item(item_id)
            
            # Send notifications
            if new_items:
                await self.send_new_items_notification(new_items)
            if updated_items:
                await self.send_updated_items_notification(updated_items)
            if removed_items:
                await self.send_removed_items_notification(removed_items)
            
            cur.close()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error processing shop data: {e}")
    
    async def add_shop_item(self, item, is_featured=False):
        """Add new shop item to database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            cur.execute("""
                INSERT INTO lunar_shop_items (
                    item_id, name, category, price_coins, price_usd, rarity,
                    image_url, preview_url, description, is_featured, is_limited,
                    availability_start, availability_end
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (item_id) DO NOTHING
            """, (
                item.get('id'),
                item.get('name'),
                item.get('category'),
                item.get('price_coins', 0),
                item.get('price_usd', 0),
                item.get('rarity'),
                item.get('image_url'),
                item.get('preview_url'),
                item.get('description'),
                is_featured,
                item.get('limited', False),
                item.get('availability_start'),
                item.get('availability_end')
            ))
            
            conn.commit()
            cur.close()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error adding shop item: {e}")
    
    async def send_new_items_notification(self, new_items):
        """Send notification for new shop items with detailed imagery"""
        try:
            channels = await self.get_notification_channels('new_items')
            
            for channel_id in channels:
                channel = self.bot.get_channel(channel_id)
                if not channel:
                    continue
                
                # Create comprehensive embed for new items
                embed = discord.Embed(
                    title="🆕 New Lunar Client Shop Items",
                    description=f"**{len(new_items)} new items** have been added to the Lunar Client cosmetics store!",
                    color=0x6366f1,
                    timestamp=datetime.now(timezone.utc)
                )
                
                embed.set_author(
                    name="Lunar Client Shop Update",
                    icon_url='https://cdn.discordapp.com/avatars/787348054977290250/a_d7d50dd6b2e23ed8ab78b81db5b6de5e.gif'
                )
                
                embed.set_image(url=self.lunar_images['shop_banner'])
                
                # Add details for each new item (limit to 5 for space)
                for i, item in enumerate(new_items[:5]):
                    name = item.get('name', 'Unknown Item')
                    category = item.get('category', 'Unknown')
                    price_coins = item.get('price_coins', 0)
                    rarity = item.get('rarity', 'Common')
                    
                    embed.add_field(
                        name=f"{self.get_rarity_emoji(rarity)} {name}",
                        value=f"**Category:** {category.title()}\n**Price:** {price_coins:,} coins\n**Rarity:** {rarity.title()}",
                        inline=True
                    )
                
                if len(new_items) > 5:
                    embed.add_field(
                        name="📦 Additional Items",
                        value=f"+ {len(new_items) - 5} more items in the shop",
                        inline=False
                    )
                
                embed.set_footer(text="🌙 Lunar Client Shop Tracker • New Items Available")
                
                # Add buttons
                view = discord.ui.View(timeout=None)
                
                shop_button = discord.ui.Button(
                    label="View Shop",
                    style=discord.ButtonStyle.link,
                    url="https://store.lunarclient.com",
                    emoji="🛒"
                )
                view.add_item(shop_button)
                
                client_button = discord.ui.Button(
                    label="Download Client",
                    style=discord.ButtonStyle.link,
                    url="https://www.lunarclient.com/download",
                    emoji="⬇️"
                )
                view.add_item(client_button)
                
                await channel.send(embed=embed, view=view)
                
        except Exception as e:
            logger.error(f"Error sending new items notification: {e}")
    
    async def get_shop_item(self, item_id: str) -> Optional[Dict[str, Any]]:
        """Get shop item from database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            cur.execute("SELECT * FROM lunar_shop_items WHERE item_id = %s", (item_id,))
            result = cur.fetchone()
            
            cur.close()
            conn.close()
            
            return dict(result) if result else None
            
        except Exception as e:
            logger.error(f"Error getting shop item: {e}")
            return None
    
    async def item_has_changes(self, existing_item: Dict[str, Any], new_item: Dict[str, Any]) -> bool:
        """Check if item has changes"""
        try:
            # Compare key fields
            comparison_fields = ['price_coins', 'price_usd', 'is_featured', 'is_limited']
            
            for field in comparison_fields:
                if existing_item.get(field) != new_item.get(field):
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error checking item changes: {e}")
            return False
    
    async def update_shop_item(self, item: Dict[str, Any]) -> bool:
        """Update shop item in database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            cur.execute("""
                UPDATE lunar_shop_items SET
                name = %s, category = %s, price_coins = %s, price_usd = %s,
                rarity = %s, image_url = %s, is_featured = %s, is_limited = %s,
                last_updated = NOW()
                WHERE item_id = %s
            """, (
                item.get('name', ''),
                item.get('category', ''),
                item.get('price_coins', 0),
                item.get('price_usd', 0.0),
                item.get('rarity', ''),
                item.get('image_url', ''),
                item.get('is_featured', False),
                item.get('is_limited', False),
                item.get('id', '')
            ))
            
            conn.commit()
            cur.close()
            conn.close()
            
            return True
            
        except Exception as e:
            logger.error(f"Error updating shop item: {e}")
            return False
    
    async def add_shop_item(self, item: Dict[str, Any]) -> bool:
        """Add new shop item to database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            cur.execute("""
                INSERT INTO lunar_shop_items (
                    item_id, name, category, price_coins, price_usd, rarity,
                    image_url, is_featured, is_limited
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (item_id) DO NOTHING
            """, (
                item.get('id', ''),
                item.get('name', ''),
                item.get('category', ''),
                item.get('price_coins', 0),
                item.get('price_usd', 0.0),
                item.get('rarity', ''),
                item.get('image_url', ''),
                item.get('is_featured', False),
                item.get('is_limited', False)
            ))
            
            conn.commit()
            cur.close()
            conn.close()
            
            return True
            
        except Exception as e:
            logger.error(f"Error adding shop item: {e}")
            return False
    
    async def check_removed_items(self, current_item_ids: List[str]) -> List[Dict[str, Any]]:
        """Check for removed items and return them"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            # Get items that are no longer in the current list
            if current_item_ids:
                placeholders = ','.join(['%s'] * len(current_item_ids))
                cur.execute(f"""
                    SELECT * FROM lunar_shop_items 
                    WHERE item_id NOT IN ({placeholders})
                """, current_item_ids)
            else:
                cur.execute("SELECT * FROM lunar_shop_items")
            
            removed_items = cur.fetchall()
            
            # Remove them from database
            if removed_items:
                removed_ids = [item['item_id'] for item in removed_items]
                if removed_ids:
                    placeholders = ','.join(['%s'] * len(removed_ids))
                    cur.execute(f"DELETE FROM lunar_shop_items WHERE item_id IN ({placeholders})", removed_ids)
                    conn.commit()
            
            cur.close()
            conn.close()
            
            return [dict(item) for item in removed_items]
            
        except Exception as e:
            logger.error(f"Error checking removed items: {e}")
            return []
    
    async def send_new_items_notification(self, items: List[Dict[str, Any]]):
        """Send notification for new items"""
        try:
            # Implement notification logic here
            logger.info(f"New Lunar Client shop items detected: {len(items)}")
            
        except Exception as e:
            logger.error(f"Error sending new items notification: {e}")
    
    async def send_updated_items_notification(self, items: List[Dict[str, Any]]):
        """Send notification for updated items"""
        try:
            # Implement notification logic here
            logger.info(f"Updated Lunar Client shop items detected: {len(items)}")
            
        except Exception as e:
            logger.error(f"Error sending updated items notification: {e}")
    
    async def send_removed_items_notification(self, items: List[Dict[str, Any]]):
        """Send notification for removed items"""
        try:
            # Implement notification logic here
            logger.info(f"Removed Lunar Client shop items detected: {len(items)}")
            
        except Exception as e:
            logger.error(f"Error sending removed items notification: {e}")
    
    async def check_service_status(self):
        """Check Lunar Client service status"""
        try:
            services = [
                {"name": "API", "url": self.api_base},
                {"name": "Authentication", "url": f"{self.api_base}/auth/status"},
                {"name": "Cosmetics", "url": self.shop_api},
                {"name": "Versions", "url": self.versions_api}
            ]
            
            for service in services:
                start_time = datetime.now()
                try:
                    async with self.session.get(service["url"]) as response:
                        response_time = int((datetime.now() - start_time).total_seconds() * 1000)
                        status = "operational" if response.status == 200 else "degraded"
                        
                        await self.update_service_status(service["name"], status, response_time)
                        
                except Exception:
                    await self.update_service_status(service["name"], "down", 0)
                    
        except Exception as e:
            logger.error(f"Error checking service status: {e}")
    
    async def update_service_status(self, service_name, status, response_time):
        """Update service status in database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            cur.execute("""
                INSERT INTO lunar_status_monitor (service_name, status, response_time)
                VALUES (%s, %s, %s)
                ON CONFLICT (service_name) DO UPDATE SET
                status = EXCLUDED.status,
                response_time = EXCLUDED.response_time,
                last_checked = NOW()
            """, (service_name, status, response_time))
            
            conn.commit()
            cur.close()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error updating service status: {e}")
            # Send error notification to lifecycle channels
            try:
                import sys
                sys.path.append('..')
                from bot import send_error_to_lifecycle_channels
                await send_error_to_lifecycle_channels(
                    "Lunar Client Tracker",
                    str(e),
                    "Enhanced Lunar Tracker",
                    {"error_type": "service_status_update", "database_constraint": "unique or exclusion constraint"}
                )
            except Exception as notify_error:
                logger.error(f"Failed to send lunar tracker error notification: {notify_error}")
    
    async def refresh_status_messages(self):
        """Refresh live status monitoring embeds"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            # Get active status messages
            cur.execute("""
                SELECT * FROM lunar_status_messages 
                WHERE is_active = TRUE
            """)
            
            status_messages = cur.fetchall()
            
            for msg_data in status_messages:
                await self.update_status_embed(msg_data)
            
            cur.close()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error refreshing status messages: {e}")
    
    async def update_status_embed(self, msg_data):
        """Update individual status embed"""
        try:
            channel = self.bot.get_channel(msg_data['channel_id'])
            if not channel:
                return
            
            try:
                message = await channel.fetch_message(msg_data['message_id'])
            except:
                # Message deleted, create new one
                message = None
            
            # Get current status data
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            cur.execute("""
                SELECT * FROM lunar_status_monitor 
                ORDER BY service_name
            """)
            
            services = cur.fetchall()
            cur.close()
            conn.close()
            
            # Create status embed
            embed = discord.Embed(
                title="🌙 Lunar Client Live Status",
                description="**Real-time service monitoring** • Updates every 2 minutes",
                color=self.get_overall_status_color(services),
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.set_author(
                name="Lunar Client Status Monitor",
                icon_url='https://cdn.discordapp.com/avatars/787348054977290250/a_d7d50dd6b2e23ed8ab78b81db5b6de5e.gif'
            )
            
            embed.set_thumbnail(url='https://cdn.discordapp.com/avatars/787348054977290250/a_d7d50dd6b2e23ed8ab78b81db5b6de5e.gif')
            embed.set_image(url=self.lunar_images['status_banner'])
            
            # Add service status fields
            operational_count = 0
            total_services = len(services)
            
            for service in services:
                status = service['status']
                response_time = service['response_time']
                
                if status == 'operational':
                    operational_count += 1
                    status_emoji = "🟢"
                    status_text = "Operational"
                elif status == 'degraded':
                    status_emoji = "🟡"
                    status_text = "Degraded"
                else:
                    status_emoji = "🔴"
                    status_text = "Down"
                
                embed.add_field(
                    name=f"{status_emoji} {service['service_name']}",
                    value=f"**{status_text}**\n{response_time}ms response",
                    inline=True
                )
            
            # Overall status
            if operational_count == total_services:
                overall_status = "🟢 All Systems Operational"
            elif operational_count >= total_services * 0.75:
                overall_status = "🟡 Minor Issues Detected"
            else:
                overall_status = "🔴 Major Service Disruption"
            
            embed.add_field(
                name="📊 Overall Status",
                value=f"{overall_status}\n{operational_count}/{total_services} services online",
                inline=False
            )
            
            embed.set_footer(text="🌙 Live Status Monitor • Next update in 2 minutes")
            
            # Add buttons
            view = discord.ui.View(timeout=None)
            
            status_button = discord.ui.Button(
                label="Full Status Page",
                style=discord.ButtonStyle.link,
                url="https://status.lunarclient.com",
                emoji="📊"
            )
            view.add_item(status_button)
            
            support_button = discord.ui.Button(
                label="Get Support",
                style=discord.ButtonStyle.link,
                url="https://support.lunarclient.com",
                emoji="💬"
            )
            view.add_item(support_button)
            
            if message:
                # Update existing message
                await message.edit(embed=embed, view=view)
            else:
                # Send new message and update database
                new_message = await channel.send(embed=embed, view=view)
                
                conn = psycopg2.connect(self.database_url)
                cur = conn.cursor()
                cur.execute("""
                    UPDATE lunar_status_messages 
                    SET message_id = %s 
                    WHERE id = %s
                """, (new_message.id, msg_data['id']))
                conn.commit()
                cur.close()
                conn.close()
                
        except Exception as e:
            logger.error(f"Error updating status embed: {e}")
    
    def get_overall_status_color(self, services):
        """Get color based on overall service status"""
        if not services:
            return 0x6c757d  # Gray
        
        operational_count = sum(1 for s in services if s['status'] == 'operational')
        total_services = len(services)
        
        if operational_count == total_services:
            return 0x28a745  # Green
        elif operational_count >= total_services * 0.75:
            return 0xffc107  # Yellow
        else:
            return 0xdc3545  # Red
    
    def get_rarity_emoji(self, rarity):
        """Get emoji for item rarity"""
        rarity_lower = rarity.lower() if rarity else 'common'
        
        if 'legendary' in rarity_lower:
            return "🔥"
        elif 'epic' in rarity_lower:
            return "💜"
        elif 'rare' in rarity_lower:
            return "💙"
        elif 'uncommon' in rarity_lower:
            return "💚"
        else:
            return "⚪"
    
    async def get_notification_channels(self, notification_type):
        """Get channels for specific notification type"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # First check for specific lunar notification channels
            cur.execute("""
                SELECT channel_id FROM lunar_shop_notifications 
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
    
    async def create_live_status_monitor(self, channel_id):
        """Create a new live status monitor embed"""
        try:
            channel = self.bot.get_channel(channel_id)
            if not channel:
                return False
            
            # Create initial status embed
            embed = discord.Embed(
                title="🌙 Lunar Client Live Status",
                description="**Initializing status monitor...** • Updates every 2 minutes",
                color=0x6366f1,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.set_author(
                name="Lunar Client Status Monitor",
                icon_url='https://cdn.discordapp.com/avatars/787348054977290250/a_d7d50dd6b2e23ed8ab78b81db5b6de5e.gif'
            )
            
            message = await channel.send(embed=embed)
            
            # Store in database
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            cur.execute("""
                INSERT INTO lunar_status_messages (guild_id, channel_id, message_id)
                VALUES (%s, %s, %s)
            """, (channel.guild.id, channel_id, message.id))
            
            conn.commit()
            cur.close()
            conn.close()
            
            logger.info(f"Created live status monitor in channel {channel_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error creating live status monitor: {e}")
            return False
    
    async def close(self):
        """Close the enhanced lunar tracker"""
        self.monitoring = False
        if self.session:
            await self.session.close()
        logger.info("Enhanced Lunar Client Tracker closed")