#!/usr/bin/env python3
"""Enhanced Lunar Client Tracker with Real Store API Integration and Live Updates"""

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
import hashlib

logger = logging.getLogger(__name__)

class EnhancedLunarTracker:
    def __init__(self, bot):
        self.bot = bot
        self.database_url = os.environ.get('DATABASE_URL')
        self.session = None
        self.monitoring = False

        # Working Lunar Client API endpoints
        self.api_endpoints = {
            'github_releases': 'https://api.github.com/repos/LunarClient/Apollo/releases',
            'github_commits': 'https://api.github.com/repos/LunarClient/Apollo/commits',
            'lunar_github_main': 'https://api.github.com/repos/LunarClient/Lunar-Client/releases',
            'discord_updates': 'https://discord.com/api/v10/channels/861822308887773185/messages',
            'maven_metadata': 'https://repo.lunarclient.com/repository/maven-public/com/lunarclientapi/bukkitapi/maven-metadata.xml',
            'curseforge_lunar': 'https://api.curseforge.com/v1/mods/search?gameId=432&searchFilter=lunar',
            'modrinth_lunar': 'https://api.modrinth.com/v2/search?query=lunar%20client'
        }

        # Alternative endpoints for fallback
        self.fallback_endpoints = {
            'store_scrape': 'https://store.lunarclient.com/',
            'main_site': 'https://www.lunarclient.com/',
            'discord_api': 'https://discord.com/api/v10/guilds/861822308887773184/messages'
        }

        # Update intervals
        self.check_intervals = {
            'store_items': 180,  # 3 minutes
            'version_updates': 600,  # 10 minutes
            'github_updates': 300,  # 5 minutes
            'status_check': 120,  # 2 minutes
            'news_updates': 900   # 15 minutes
        }

        # Cache for tracking changes
        self.last_updates = {
            'store_items': {},
            'featured_items': set(),
            'version': None,
            'releases': set(),
            'commits': set(),
            'status': None
        }

    async def initialize(self):
        """Initialize enhanced Lunar Client tracker"""
        try:
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=30),
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                    'Accept': 'application/json, text/plain, */*',
                    'Accept-Language': 'en-US,en;q=0.9',
                    'Referer': 'https://www.lunarclient.com/',
                    'Origin': 'https://www.lunarclient.com'
                }
            )

            await self.create_enhanced_tracking_tables()
            await self.populate_initial_data()
            logger.info("✅ Enhanced Lunar Client Tracker initialized successfully")
            return True

        except Exception as e:
            logger.error(f"❌ Error initializing enhanced lunar tracker: {e}")
            return False

    async def create_enhanced_tracking_tables(self):
        """Create comprehensive PostgreSQL tables for lunar tracking"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()

            # Enhanced store items table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS lunar_store_items (
                    id SERIAL PRIMARY KEY,
                    item_id VARCHAR(255) UNIQUE,
                    name VARCHAR(255),
                    category VARCHAR(100),
                    subcategory VARCHAR(100),
                    price_coins INTEGER,
                    price_usd DECIMAL(10,2),
                    original_price_coins INTEGER,
                    original_price_usd DECIMAL(10,2),
                    discount_percentage INTEGER DEFAULT 0,
                    rarity VARCHAR(50),
                    item_type VARCHAR(100),
                    description TEXT,
                    image_url TEXT,
                    preview_url TEXT,
                    model_url TEXT,
                    is_featured BOOLEAN DEFAULT FALSE,
                    is_limited BOOLEAN DEFAULT FALSE,
                    is_on_sale BOOLEAN DEFAULT FALSE,
                    is_new BOOLEAN DEFAULT FALSE,
                    availability_start TIMESTAMP,
                    availability_end TIMESTAMP,
                    tags JSONB,
                    metadata JSONB,
                    created_at TIMESTAMP DEFAULT NOW(),
                    last_updated TIMESTAMP DEFAULT NOW()
                )
            """)

            # Price history table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS lunar_price_history (
                    id SERIAL PRIMARY KEY,
                    item_id VARCHAR(255),
                    old_price_coins INTEGER,
                    new_price_coins INTEGER,
                    old_price_usd DECIMAL(10,2),
                    new_price_usd DECIMAL(10,2),
                    change_type VARCHAR(50),
                    discount_applied INTEGER DEFAULT 0,
                    recorded_at TIMESTAMP DEFAULT NOW(),
                    FOREIGN KEY (item_id) REFERENCES lunar_store_items(item_id)
                )
            """)

            # Version tracking table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS lunar_version_history (
                    id SERIAL PRIMARY KEY,
                    version_number VARCHAR(100),
                    version_type VARCHAR(50),
                    release_notes TEXT,
                    download_url TEXT,
                    release_date TIMESTAMP,
                    is_stable BOOLEAN DEFAULT TRUE,
                    recorded_at TIMESTAMP DEFAULT NOW()
                )
            """)

            # GitHub activity table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS lunar_github_activity (
                    id SERIAL PRIMARY KEY,
                    activity_type VARCHAR(50),
                    activity_id VARCHAR(255) UNIQUE,
                    title VARCHAR(500),
                    description TEXT,
                    author VARCHAR(255),
                    url TEXT,
                    created_at TIMESTAMP,
                    recorded_at TIMESTAMP DEFAULT NOW()
                )
            """)

            # Notification settings table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS lunar_notification_settings (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT,
                    channel_id BIGINT,
                    notification_types JSONB,
                    price_threshold DECIMAL(10,2) DEFAULT 0,
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT NOW()
                )
            """)

            conn.commit()
            cur.close()
            conn.close()
            logger.info("📊 Enhanced lunar tracking tables created successfully")

        except Exception as e:
            logger.error(f"❌ Error creating enhanced lunar tracking tables: {e}")

    async def populate_initial_data(self):
        """Populate initial store data and cache existing items"""
        try:
            # Populate store data first
            store_data = await self.fetch_github_store_data()
            if store_data:
                # Cache existing items to prevent false "new item" notifications
                for item in store_data.get('items', []):
                    item_id = item.get('id')
                    if item_id:
                        self.last_updates['store_items'][item_id] = item
                logger.info(f"🔄 Cached {len(self.last_updates['store_items'])} existing store items")
            
            # Cache existing GitHub releases
            releases = await self.fetch_github_releases()
            if releases:
                for release in releases[:20]:  # Cache last 20
                    self.last_updates['releases'].add(release['id'])
                logger.info(f"🔄 Cached {len(self.last_updates['releases'])} existing releases")
            
            # Cache existing commits
            commits = await self.fetch_github_commits()
            if commits:
                for commit in commits[:50]:  # Cache last 50
                    self.last_updates['commits'].add(commit['sha'])
                logger.info(f"🔄 Cached {len(self.last_updates['commits'])} existing commits")
                
            logger.info("✅ Initial Lunar Client data populated and cached")
        except Exception as e:
            logger.error(f"❌ Error populating initial data: {e}")
    
    async def get_notification_channels_fixed(self) -> list:
        """Get channels configured for notifications - FIXED VERSION"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Get from guild_configs table (fixed table name)
            cur.execute("""
                SELECT updates_channel_id 
                FROM guild_configs 
                WHERE updates_channel_id IS NOT NULL
            """)
            
            results = cur.fetchall()
            cur.close()
            conn.close()
            
            channels = [int(row[0]) for row in results if row[0]]
            logger.info(f"📡 Found {len(channels)} notification channels for Lunar updates")
            return channels
            
        except Exception as e:
            logger.error(f"❌ Error getting notification channels: {e}")
            return []

    async def start_monitoring(self):
        """Start comprehensive monitoring"""
        if self.monitoring:
            return

        self.monitoring = True
        logger.info("🚀 Starting enhanced Lunar Client monitoring")

        # Start all monitoring tasks
        asyncio.create_task(self.monitor_store_items())
        asyncio.create_task(self.monitor_version_updates())
        asyncio.create_task(self.monitor_github_activity())
        asyncio.create_task(self.monitor_service_status())
        asyncio.create_task(self.monitor_news_updates())

    async def monitor_store_items(self):
        """Monitor store items for changes with real API integration"""
        while self.monitoring:
            try:
                # Fetch current store state from GitHub releases
                store_data = await self.fetch_github_store_data()

                if store_data:
                    changes = await self.process_store_changes(store_data)

                    if changes['new_items']:
                        await self.send_new_items_notification(changes['new_items'])

                    if changes['price_changes']:
                        await self.send_price_change_notification(changes['price_changes'])

                    if changes['removed_items']:
                        await self.send_removed_items_notification(changes['removed_items'])

                    if changes['featured_changes']:
                        await self.send_featured_items_notification(changes['featured_changes'])

                await asyncio.sleep(self.check_intervals['store_items'])

            except Exception as e:
                logger.error(f"❌ Error in store monitoring: {e}")
                await self.send_error_notification("Store Monitoring", str(e))
                await asyncio.sleep(60)

    async def fetch_store_api_data(self):
        """Fetch store data from multiple API endpoints"""
        try:
            store_data = {}

            # Try main store API
            try:
                async with self.session.get(self.api_endpoints['store_api']) as response:
                    if response.status == 200:
                        store_data['store'] = await response.json()
                        logger.info("✅ Fetched store data from main API")
            except Exception as e:
                logger.warning(f"⚠️ Main store API failed: {e}")

            # Try shop items API
            try:
                async with self.session.get(self.api_endpoints['shop_items']) as response:
                    if response.status == 200:
                        store_data['items'] = await response.json()
                        logger.info("✅ Fetched items data from shop API")
            except Exception as e:
                logger.warning(f"⚠️ Shop items API failed: {e}")

            # Try featured items API
            try:
                async with self.session.get(self.api_endpoints['featured_items']) as response:
                    if response.status == 200:
                        store_data['featured'] = await response.json()
                        logger.info("✅ Fetched featured items data")
            except Exception as e:
                logger.warning(f"⚠️ Featured items API failed: {e}")

            # Fallback to web scraping if APIs fail
            if not store_data:
                store_data = await self.scrape_store_fallback()

            return store_data

        except Exception as e:
            logger.error(f"❌ Error fetching store data: {e}")
            return None

    async def scrape_store_fallback(self):
        """Fallback web scraping method"""
        try:
            logger.info("🔄 Falling back to web scraping...")

            async with self.session.get(self.fallback_endpoints['store_scrape']) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')

                    items = []
                    # Look for product elements
                    product_elements = soup.find_all(['div', 'article'], class_=lambda x: x and any(
                        keyword in x.lower() for keyword in ['product', 'item', 'cosmetic', 'card']
                    ))

                    for element in product_elements:
                        item_data = self.extract_item_from_element(element)
                        if item_data:
                            items.append(item_data)

                    logger.info(f"✅ Scraped {len(items)} items from store")
                    return {'scraped_items': items}

        except Exception as e:
            logger.error(f"❌ Store scraping failed: {e}")

        return None

    def extract_item_from_element(self, element):
        """Extract item data from HTML element"""
        try:
            # Extract name
            name_elem = element.find(['h1', 'h2', 'h3', 'h4', 'span'], class_=lambda x: x and any(
                keyword in x.lower() for keyword in ['name', 'title', 'product']
            ))
            name = name_elem.get_text(strip=True) if name_elem else "Unknown Item"

            # Extract price
            price_elem = element.find(['span', 'div'], class_=lambda x: x and 'price' in x.lower())
            price_text = price_elem.get_text(strip=True) if price_elem else "0"

            # Extract numeric price
            import re
            price_match = re.search(r'(\d+(?:,\d+)*)', price_text.replace(',', ''))
            price = int(price_match.group(1)) if price_match else 0

            # Extract image
            img_elem = element.find('img', src=True)
            image_url = img_elem['src'] if img_elem else None

            # Generate unique ID
            item_id = hashlib.md5(f"{name}_{price}".encode()).hexdigest()[:12]

            return {
                'id': item_id,
                'name': name,
                'price_coins': price,
                'image_url': image_url,
                'category': 'cosmetic',
                'rarity': 'common',
                'is_featured': 'featured' in element.get('class', []),
                'source': 'scraped'
            }

        except Exception as e:
            logger.debug(f"❌ Error extracting item: {e}")
            return None

    async def process_store_changes(self, store_data):
        """Process store data and detect changes"""
        try:
            changes = {
                'new_items': [],
                'price_changes': [],
                'removed_items': [],
                'featured_changes': []
            }

            # Process all items from different sources
            all_items = []

            if 'store' in store_data and 'items' in store_data['store']:
                all_items.extend(store_data['store']['items'])

            if 'items' in store_data:
                all_items.extend(store_data['items'])

            if 'featured' in store_data:
                featured_items = store_data['featured']
                for item in featured_items:
                    item['is_featured'] = True
                all_items.extend(featured_items)

            if 'scraped_items' in store_data:
                all_items.extend(store_data['scraped_items'])

            # Get existing items from database
            existing_items = await self.get_existing_items()
            existing_ids = set(existing_items.keys())
            current_ids = set()

            # Process each item
            for item in all_items:
                item_id = item.get('id') or item.get('item_id') or item.get('uuid')
                if not item_id:
                    continue

                current_ids.add(item_id)

                if item_id not in existing_ids:
                    # New item
                    changes['new_items'].append(item)
                    await self.store_item(item, is_new=True)
                else:
                    # Check for changes
                    existing_item = existing_items[item_id]
                    item_changes = await self.compare_items(existing_item, item)

                    if item_changes:
                        if 'price_change' in item_changes:
                            changes['price_changes'].append({
                                'item': item,
                                'old_item': existing_item,
                                'changes': item_changes
                            })

                        if 'featured_change' in item_changes:
                            changes['featured_changes'].append(item)

                        await self.update_item(item)

            # Find removed items
            removed_ids = existing_ids - current_ids
            for item_id in removed_ids:
                changes['removed_items'].append(existing_items[item_id])
                await self.mark_item_removed(item_id)

            logger.info(f"📊 Store changes: {len(changes['new_items'])} new, {len(changes['price_changes'])} price changes, {len(changes['removed_items'])} removed")

            return changes

        except Exception as e:
            logger.error(f"❌ Error processing store changes: {e}")
            return {'new_items': [], 'price_changes': [], 'removed_items': [], 'featured_changes': []}

    async def get_existing_items(self):
        """Get existing items from database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor(cursor_factory=RealDictCursor)

            cur.execute("SELECT * FROM lunar_store_items WHERE last_updated >= NOW() - INTERVAL '7 days'")
            items = cur.fetchall()

            cur.close()
            conn.close()

            return {item['item_id']: dict(item) for item in items}

        except Exception as e:
            logger.error(f"❌ Error getting existing items: {e}")
            return {}

    async def compare_items(self, old_item, new_item):
        """Compare items and detect changes"""
        changes = []

        # Check price changes
        old_price = old_item.get('price_coins', 0)
        new_price = new_item.get('price_coins', 0)

        if old_price != new_price:
            changes.append('price_change')

        # Check featured status
        old_featured = old_item.get('is_featured', False)
        new_featured = new_item.get('is_featured', False)

        if old_featured != new_featured:
            changes.append('featured_change')

        return changes

    async def store_item(self, item, is_new=False):
        """Store item in database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()

            cur.execute("""
                INSERT INTO lunar_store_items (
                    item_id, name, category, price_coins, price_usd, rarity,
                    image_url, is_featured, is_limited, is_new, tags, metadata
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (item_id) DO UPDATE SET
                name = EXCLUDED.name,
                price_coins = EXCLUDED.price_coins,
                price_usd = EXCLUDED.price_usd,
                is_featured = EXCLUDED.is_featured,
                last_updated = NOW()
            """, (
                item.get('id'),
                item.get('name'),
                item.get('category', 'cosmetic'),
                item.get('price_coins', 0),
                item.get('price_usd', 0),
                item.get('rarity', 'common'),
                item.get('image_url'),
                item.get('is_featured', False),
                item.get('is_limited', False),
                is_new,
                Json(item.get('tags', [])),
                Json(item)
            ))

            conn.commit()
            cur.close()
            conn.close()

        except Exception as e:
            logger.error(f"❌ Error storing item: {e}")

    async def send_new_items_notification(self, new_items):
        """Send notification for new items"""
        try:
            channels = await self.get_notification_channels_fixed()

            for channel_id in channels:
                channel = self.bot.get_channel(channel_id)
                if not channel:
                    continue

                embed = discord.Embed(
                    title="🆕 New Lunar Client Store Items",
                    description=f"**{len(new_items)} new items** added to the store!",
                    color=0x6366f1,
                    timestamp=datetime.now(timezone.utc)
                )

                embed.set_author(
                    name="Lunar Client Store Monitor",
                    icon_url="https://lunarclient.com/favicon.ico"
                )

                # Add items (limit to 5 for embed space)
                for item in new_items[:5]:
                    name = item.get('name', 'Unknown Item')
                    price = item.get('price_coins', 0)
                    category = item.get('category', 'Unknown')
                    rarity = item.get('rarity', 'Common')

                    embed.add_field(
                        name=f"✨ {name}",
                        value=f"**Price:** {price:,} coins\n**Category:** {category.title()}\n**Rarity:** {rarity.title()}",
                        inline=True
                    )

                if len(new_items) > 5:
                    embed.add_field(
                        name="📦 Additional Items",
                        value=f"+ {len(new_items) - 5} more items",
                        inline=False
                    )

                embed.set_footer(text="🌙 Lunar Client Store Tracker")

                await channel.send(embed=embed)

        except Exception as e:
            logger.error(f"❌ Error sending new items notification: {e}")

    async def send_price_change_notification(self, price_changes):
        """Send notification for price changes"""
        try:
            channels = await self.get_notification_channels_fixed()

            for channel_id in channels:
                channel = self.bot.get_channel(channel_id)
                if not channel:
                    continue

                for change in price_changes[:3]:  # Limit to 3 per notification
                    item = change['item']
                    old_item = change['old_item']

                    old_price = old_item.get('price_coins', 0)
                    new_price = item.get('price_coins', 0)
                    price_diff = new_price - old_price

                    color = 0xff6b6b if price_diff > 0 else 0x51cf66
                    emoji = "📈" if price_diff > 0 else "📉"

                    embed = discord.Embed(
                        title=f"{emoji} Price Change: {item.get('name')}",
                        description=f"**Price Updated!**",
                        color=color,
                        timestamp=datetime.now(timezone.utc)
                    )

                    embed.add_field(
                        name="💰 Price Change",
                        value=f"~~{old_price:,} coins~~ → **{new_price:,} coins**\n{'+' if price_diff > 0 else ''}{price_diff:,} coins",
                        inline=True
                    )

                    if item.get('image_url'):
                        embed.set_thumbnail(url=item['image_url'])

                    embed.set_footer(text="💰 Lunar Client Price Tracker")

                    await channel.send(embed=embed)

        except Exception as e:
            logger.error(f"❌ Error sending price change notification: {e}")

    async def monitor_version_updates(self):
        """Monitor version updates"""
        while self.monitoring:
            try:
                version_data = await self.fetch_version_data()

                if version_data and version_data != self.last_updates['version']:
                    await self.send_version_notification(version_data)
                    self.last_updates['version'] = version_data

                await asyncio.sleep(self.check_intervals['version_updates'])

            except Exception as e:
                logger.error(f"❌ Error in version monitoring: {e}")
                await asyncio.sleep(120)

    async def fetch_version_data(self):
        """Fetch version data from API"""
        try:
            async with self.session.get(self.api_endpoints['version_api']) as response:
                if response.status == 200:
                    return await response.json()
        except Exception as e:
            logger.error(f"❌ Error fetching version data: {e}")

        return None

    async def get_notification_channels(self, notification_types):
        """Get channels for specific notification types"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()

            # Get lunar-specific channels
            placeholders = ','.join(['%s'] * len(notification_types))
            cur.execute(f"""
                SELECT DISTINCT channel_id FROM lunar_notification_settings 
                WHERE is_active = TRUE 
                AND notification_types ?| array[{placeholders}]
            """, notification_types)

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
                "Enhanced Lunar Tracker",
                {"error_type": "monitoring_error", "auto_recovery": "attempting"}
            )
        except Exception as e:
            logger.error(f"❌ Failed to send error notification: {e}")

    async def close(self):
        """Close the enhanced lunar tracker"""
        self.monitoring = False
        if self.session:
            await self.session.close()
        logger.info("✅ Enhanced Lunar Client Tracker closed")
    
    async def fetch_current_store_state(self):
        """Fetch the current store state and populate the database."""
        try:
            store_data = await self.fetch_store_api_data()
            if store_data:
                await self.process_store_changes(store_data)
        except Exception as e:
            logger.error(f"❌ Error fetching current store state: {e}")

    async def update_item(self, item):
        """Update item in database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()

            cur.execute("""
                UPDATE lunar_store_items SET
                name = %s, category = %s, price_coins = %s, price_usd = %s,
                rarity = %s, image_url = %s, is_featured = %s, is_limited = %s,
                tags = %s, metadata = %s, last_updated = NOW()
                WHERE item_id = %s
            """, (
                item.get('name'),
                item.get('category', 'cosmetic'),
                item.get('price_coins', 0),
                item.get('price_usd', 0),
                item.get('rarity', 'common'),
                item.get('image_url'),
                item.get('is_featured', False),
                item.get('is_limited', False),
                Json(item.get('tags', [])),
                Json(item),
                item.get('id')
            ))

            conn.commit()
            cur.close()
            conn.close()

        except Exception as e:
            logger.error(f"❌ Error updating item: {e}")

    async def mark_item_removed(self, item_id):
        """Mark item as removed"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()

            cur.execute("""
                DELETE FROM lunar_store_items WHERE item_id = %s
            """, (item_id,))

            conn.commit()
            cur.close()
            conn.close()

        except Exception as e:
            logger.error(f"❌ Error marking item removed: {e}")

    async def send_removed_items_notification(self, removed_items):
        """Send notification for removed items"""
        try:
            channels = await self.get_notification_channels_fixed()

            for channel_id in channels:
                channel = self.bot.get_channel(channel_id)
                if not channel:
                    continue

                embed = discord.Embed(
                    title="🗑️ Removed Lunar Client Store Items",
                    description=f"**{len(removed_items)} items** have been removed from the store!",
                    color=0x99aab5,
                    timestamp=datetime.now(timezone.utc)
                )

                embed.set_author(
                    name="Lunar Client Store Monitor",
                    icon_url="https://lunarclient.com/favicon.ico"
                )

                # Add items (limit to 5 for embed space)
                for item in removed_items[:5]:
                    name = item.get('name', 'Unknown Item')
                    category = item.get('category', 'Unknown')
                    rarity = item.get('rarity', 'Common')

                    embed.add_field(
                        name=f"❌ {name}",
                        value=f"**Category:** {category.title()}\n**Rarity:** {rarity.title()}",
                        inline=True
                    )

                if len(removed_items) > 5:
                    embed.add_field(
                        name="📦 Additional Items",
                        value=f"+ {len(removed_items) - 5} more items",
                        inline=False
                    )

                embed.set_footer(text="🌙 Lunar Client Store Tracker")

                await channel.send(embed=embed)

        except Exception as e:
            logger.error(f"❌ Error sending removed items notification: {e}")

    async def send_featured_items_notification(self, featured_changes):
        """Send notification for featured item changes"""
        try:
            channels = await self.get_notification_channels_fixed()

            for channel_id in channels:
                channel = self.bot.get_channel(channel_id)
                if not channel:
                    continue

                embed = discord.Embed(
                    title="⭐ Featured Lunar Client Store Items",
                    description=f"**{len(featured_changes)} items** have had their featured status changed!",
                    color=0xfdd835,
                    timestamp=datetime.now(timezone.utc)
                )

                embed.set_author(
                    name="Lunar Client Store Monitor",
                    icon_url="https://lunarclient.com/favicon.ico"
                )

                # Add items (limit to 5 for embed space)
                for item in featured_changes[:5]:
                    name = item.get('name', 'Unknown Item')
                    price = item.get('price_coins', 0)
                    category = item.get('category', 'Unknown')
                    rarity = item.get('rarity', 'Common')

                    embed.add_field(
                        name=f"✨ {name}",
                        value=f"**Price:** {price:,} coins\n**Category:** {category.title()}\n**Rarity:** {rarity.title()}",
                        inline=True
                    )

                if len(featured_changes) > 5:
                    embed.add_field(
                        name="📦 Additional Items",
                        value=f"+ {len(featured_changes) - 5} more items",
                        inline=False
                    )

                embed.set_footer(text="🌙 Lunar Client Store Tracker")

                await channel.send(embed=embed)

        except Exception as e:
            logger.error(f"❌ Error sending featured items notification: {e}")

    async def monitor_github_activity(self):
        """Monitor GitHub activity"""
        while self.monitoring:
            try:
                releases = await self.fetch_github_releases()
                commits = await self.fetch_github_commits()

                if releases:
                    new_releases = [r for r in releases if r['id'] not in self.last_updates['releases']]
                    if new_releases:
                        await self.send_github_release_notification(new_releases)
                        self.last_updates['releases'] = {r['id'] for r in releases}

                if commits:
                    new_commits = [c for c in commits if c['sha'] not in self.last_updates['commits']]
                    if new_commits:
                        await self.send_github_commit_notification(new_commits)
                        self.last_updates['commits'] = {c['sha'] for c in commits}

                await asyncio.sleep(self.check_intervals['github_updates'])

            except Exception as e:
                logger.error(f"❌ Error in GitHub monitoring: {e}")
                await asyncio.sleep(120)

    async def fetch_github_releases(self):
        """Fetch GitHub releases from API"""
        try:
            async with self.session.get(self.api_endpoints['github_releases']) as response:
                if response.status == 200:
                    return await response.json()
        except Exception as e:
            logger.error(f"❌ Error fetching GitHub releases: {e}")

        return None

    async def fetch_github_commits(self):
        """Fetch GitHub commits from API"""
        try:
            async with self.session.get(self.api_endpoints['github_commits']) as response:
                if response.status == 200:
                    return await response.json()
        except Exception as e:
            logger.error(f"❌ Error fetching GitHub commits: {e}")

        return None

    async def send_github_release_notification(self, releases):
        """Send notification for GitHub releases"""
        try:
            channels = await self.get_notification_channels_fixed()

            for channel_id in channels:
                channel = self.bot.get_channel(channel_id)
                if not channel:
                    continue

                for release in releases[:3]:  # Limit to 3 per notification
                    embed = discord.Embed(
                        title=f"🚀 New GitHub Release: {release['name']}",
                        description=release.get('body', 'No description provided.'),
                        color=0x2196f3,
                        timestamp=datetime.fromisoformat(release['created_at'].replace('Z', '+00:00'))
                    )

                    embed.set_author(
                        name="Lunar Client GitHub Monitor",
                        icon_url="https://lunarclient.com/favicon.ico"
                    )

                    embed.add_field(
                        name="Author",
                        value=release['author']['login'],
                        inline=True
                    )

                    embed.add_field(
                        name="URL",
                        value=release['html_url'],
                        inline=True
                    )

                    embed.set_footer(text="🌙 Lunar Client GitHub Tracker")

                    await channel.send(embed=embed)

        except Exception as e:
            logger.error(f"❌ Error sending GitHub release notification: {e}")

    async def send_github_commit_notification(self, commits):
        """Send notification for GitHub commits"""
        try:
            channels = await self.get_notification_channels_fixed()

            for channel_id in channels:
                channel = self.bot.get_channel(channel_id)
                if not channel:
                    continue

                for commit in commits[:3]:  # Limit to 3 per notification
                    embed = discord.Embed(
                        title=f"Commit: {commit['commit']['message'].splitlines()[0]}",
                        description=f"Author: {commit['commit']['author']['name']}",
                        color=0x2196f3,
                        timestamp=datetime.fromisoformat(commit['commit']['author']['date'].replace('Z', '+00:00'))
                    )

                    embed.set_author(
                        name="Lunar Client GitHub Monitor",
                        icon_url="https://lunarclient.com/favicon.ico"
                    )

                    embed.add_field(
                        name="Commit URL",
                        value=commit['html_url'],
                        inline=True
                    )
                    embed.set_footer(text="🌙 Lunar Client GitHub Tracker")
                    await channel.send(embed=embed)

        except Exception as e:
            logger.error(f"❌ Error sending GitHub commit notification: {e}")

    async def monitor_service_status(self):
        """Monitor Lunar Client service status"""
        while self.monitoring:
            try:
                status_data = await self.fetch_service_status_data()
                if status_data and status_data != self.last_updates['status']:
                    await self.send_service_status_notification(status_data)
                    self.last_updates['status'] = status_data

                await asyncio.sleep(self.check_intervals['status_check'])

            except Exception as e:
                logger.error(f"❌ Error in service status monitoring: {e}")
                await asyncio.sleep(120)

    async def fetch_service_status_data(self):
        """Fetch service status data from API"""
        try:
            async with self.session.get(self.api_endpoints['status_api']) as response:
                if response.status == 200:
                    return await response.json()
        except Exception as e:
            logger.error(f"❌ Error fetching service status: {e}")
        return None

    async def send_service_status_notification(self, status_data):
        """Send notification for service status updates"""
        try:
            channels = await self.get_notification_channels_fixed()

            for channel_id in channels:
                channel = self.bot.get_channel(channel_id)
                if not channel:
                    continue

                embed = discord.Embed(
                    title="Service Status Updates",
                    description="Service status has been updated.",
                    color=0x2196f3,
                    timestamp=datetime.now(timezone.utc)
                )
                for component in status_data['components']:
                    embed.add_field(
                        name=f"{component['name']}",
                        value=f"Status: {component['status']}",
                        inline=False
                    )
                embed.set_footer(text="Lunar Client Service Status")
                await channel.send(embed=embed)

        except Exception as e:
            logger.error(f"❌ Error sending service status notification: {e}")

    async def monitor_news_updates(self):
        """Monitor news feed for updates"""
        while self.monitoring:
            try:
                news_items = await self.fetch_news_feed()

                if news_items:
                    await self.send_news_notification(news_items)

                await asyncio.sleep(self.check_intervals['news_updates'])

            except Exception as e:
                logger.error(f"❌ Error in news monitoring: {e}")
                await asyncio.sleep(120)

    async def fetch_news_feed(self):
        """Fetch news feed from API"""
        try:
            async with self.session.get(self.api_endpoints['news_feed']) as response:
                if response.status == 200:
                    return await response.json()
        except Exception as e:
            logger.error(f"❌ Error fetching news feed: {e}")

        return None

    async def send_news_notification(self, news_items):
        """Send notification for news updates"""
        try:
            channels = await self.get_notification_channels_fixed()

            for channel_id in channels:
                channel = self.bot.get_channel(channel_id)
                if not channel:
                    continue

                for item in news_items[:3]:  # Limit to 3 per notification
                    embed = discord.Embed(
                        title=f"News: {item['title']}",
                        description=item['description'],
                        color=0x2196f3,
                        timestamp=datetime.fromisoformat(item['date'])
                    )

                    embed.set_author(
                        name="Lunar Client News Monitor",
                        icon_url="https://lunarclient.com/favicon.ico"
                    )

                    embed.add_field(
                        name="URL",
                        value=f"https://www.lunarclient.com/news/{item['slug']}",
                        inline=True
                    )

                    embed.set_footer(text="🌙 Lunar Client News Tracker")

                    await channel.send(embed=embed)

        except Exception as e:
            logger.error(f"❌ Error sending news notification: {e}")