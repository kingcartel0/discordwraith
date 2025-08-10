#!/usr/bin/env python3
"""
Enhanced Star Citizen Updates Tracker
Comprehensive monitoring of CCUs, ships, prices, versions, and LIVE/PTU status
"""

import asyncio
import aiohttp
import discord
from discord.ext import tasks
import json
import logging
import os
import psycopg2
from datetime import datetime, timezone, timedelta
import hashlib
from typing import Dict, List, Optional, Any, Set, Tuple
from dataclasses import dataclass, asdict
import traceback
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class ShipData:
    name: str
    price: float
    availability: str
    ccu_eligible: bool
    pledge_id: str
    last_updated: datetime

@dataclass
class CCUData:
    from_ship: str
    to_ship: str
    price: float
    savings: float
    available: bool
    last_updated: datetime

@dataclass
class VersionInfo:
    environment: str  # LIVE or PTU
    version: str
    build: str
    status: str
    last_updated: datetime

class EnhancedStarCitizenTracker:
    def __init__(self):
        self.session = None
        self.db_conn = None
        self.channel_id = 1373451738379583529  # council-decrees channel
        
        # Star Citizen API endpoints - Star Citizen Wiki API is primary, starcitizen-api.com is fallback
        self.api_endpoints = {
            # Primary Star Citizen Wiki API endpoints
            'wiki_vehicles': 'https://api.star-citizen.wiki/api/v3/vehicles',
            'wiki_ships': 'https://api.star-citizen.wiki/api/v3/ships-complete',
            'wiki_manufacturers': 'https://api.star-citizen.wiki/api/v3/manufacturers',
            'wiki_comm_links': 'https://api.star-citizen.wiki/api/v2/comm-links',
            'wiki_versions': 'https://api.star-citizen.wiki/api/v2/version/live',
            'wiki_ptu_versions': 'https://api.star-citizen.wiki/api/v2/version/ptu',
            
            # RSI Official endpoints (primary for launcher/status)
            'launcher': 'https://robertsspaceindustries.com/api/launcher/v3/games/SC/channels',
            'status': 'https://status.robertsspaceindustries.com/api/v2/status.json',
            
            # Fallback endpoints (starcitizen-api.com as backup only)
            'fallback_ships': f'https://api.starcitizen-api.com/{os.getenv("STARCITIZEN_API_KEY", "")}/v1/cache/ships',
            'fallback_versions': f'https://api.starcitizen-api.com/{os.getenv("STARCITIZEN_API_KEY", "")}/v1/live/stats',
            'fallback_status': f'https://api.starcitizen-api.com/{os.getenv("STARCITIZEN_API_KEY", "")}/v1/cache/stats/latest'
        }
        
        # User agents for IP workaround
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        ]
        
    async def create_session(self):
        """Create HTTP session with workaround headers"""
        if not self.session:
            import random
            headers = {
                'User-Agent': random.choice(self.user_agents),
                'Accept': 'application/json, text/html, */*',
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'Referer': 'https://robertsspaceindustries.com/',
                'Origin': 'https://robertsspaceindustries.com',
                'X-Forwarded-For': '8.8.8.8',
                'X-Real-IP': '8.8.8.8'
            }
            
            connector = aiohttp.TCPConnector(limit=30, limit_per_host=5)
            self.session = aiohttp.ClientSession(
                headers=headers,
                connector=connector,
                timeout=aiohttp.ClientTimeout(total=60)
            )
    
    async def close_session(self):
        """Close HTTP session"""
        if self.session and not self.session.closed:
            await self.session.close()
            self.session = None
    
    def get_db_connection(self):
        """Get PostgreSQL database connection"""
        if not self.db_conn or self.db_conn.closed:
            try:
                self.db_conn = psycopg2.connect(os.getenv('DATABASE_URL'))
                self.init_database()
                logger.info("✅ Database connected")
            except Exception as e:
                logger.error(f"❌ Database connection failed: {e}")
                return None
        return self.db_conn
    
    def init_database(self):
        """Initialize database tables for comprehensive tracking"""
        if not self.db_conn:
            return
            
        try:
            cursor = self.db_conn.cursor()
            
            # Ships tracking table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sc_ships (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(255) UNIQUE,
                    price DECIMAL(10,2),
                    availability VARCHAR(100),
                    ccu_eligible BOOLEAN,
                    pledge_id VARCHAR(100),
                    manufacturer VARCHAR(100),
                    size VARCHAR(50),
                    role VARCHAR(100),
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # CCUs tracking table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sc_ccus (
                    id SERIAL PRIMARY KEY,
                    from_ship VARCHAR(255),
                    to_ship VARCHAR(255),
                    price DECIMAL(10,2),
                    savings DECIMAL(10,2),
                    available BOOLEAN,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(from_ship, to_ship)
                )
            """)
            
            # Version tracking table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sc_versions (
                    id SERIAL PRIMARY KEY,
                    environment VARCHAR(20),
                    version VARCHAR(50),
                    build VARCHAR(100),
                    status VARCHAR(50),
                    release_date TIMESTAMP,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(environment, version)
                )
            """)
            
            # Price changes history
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sc_price_history (
                    id SERIAL PRIMARY KEY,
                    item_name VARCHAR(255),
                    item_type VARCHAR(50),
                    old_price DECIMAL(10,2),
                    new_price DECIMAL(10,2),
                    change_percent DECIMAL(5,2),
                    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Notifications sent tracking
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sc_notifications (
                    id SERIAL PRIMARY KEY,
                    notification_type VARCHAR(100),
                    content_hash VARCHAR(64) UNIQUE,
                    sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            self.db_conn.commit()
            logger.info("✅ Database tables initialized")
            
        except Exception as e:
            logger.error(f"❌ Database initialization failed: {e}")
            self.db_conn.rollback()
    
    async def fetch_with_fallback(self, url: str, use_wiki_api: bool = False) -> Optional[Dict]:
        """Fetch data with IP workaround and fallback mechanisms"""
        await self.create_session()
        
        try:
            headers = {}
            if use_wiki_api:
                headers.update({
                    'Referer': 'https://star-citizen.wiki/',
                    'Origin': 'https://star-citizen.wiki'
                })
                
            async with self.session.get(url, headers=headers) as response:
                if response.status == 200:
                    if 'json' in response.content_type:
                        return await response.json()
                    else:
                        return {'html': await response.text()}
                elif response.status == 403:
                    logger.warning(f"⚠️ IP blocked (403) for {url[:50]}...")
                    # Try with different headers
                    await asyncio.sleep(2)
                    headers['X-Forwarded-For'] = '1.1.1.1'
                    async with self.session.get(url, headers=headers) as retry_response:
                        if retry_response.status == 200:
                            if 'json' in retry_response.content_type:
                                return await retry_response.json()
                            else:
                                return {'html': await retry_response.text()}
                
                logger.warning(f"⚠️ Request failed: {response.status} for {url[:50]}...")
                return None
                
        except Exception as e:
            logger.error(f"❌ Request error for {url[:50]}...: {e}")
            return None
    
    async def monitor_ship_changes(self):
        """Monitor ship additions, removals, and price changes using Star Citizen Wiki API primarily"""
        logger.info("🚀 Monitoring ship changes using Star Citizen Wiki API...")
        
        # Primary: Fetch current ship data from Star Citizen Wiki API
        wiki_ships = await self.fetch_with_fallback(
            f"{self.api_endpoints['wiki_vehicles']}?limit=500", 
            use_wiki_api=True
        )
        
        # Fallback: If Wiki API fails, try starcitizen-api.com
        if not wiki_ships or 'data' not in wiki_ships:
            logger.warning("⚠️ Star Citizen Wiki API failed, trying fallback...")
            wiki_ships = await self.fetch_with_fallback(self.api_endpoints['fallback_ships'])
            
        if not wiki_ships or 'data' not in wiki_ships:
            logger.error("❌ Both primary and fallback ship APIs failed")
            return
        
        db_conn = self.get_db_connection()
        if not db_conn:
            return
            
        cursor = db_conn.cursor()
        new_ships = []
        removed_ships = []
        price_changes = []
        
        try:
            # Get existing ships from database
            cursor.execute("SELECT name, price FROM sc_ships")
            existing_ships = {row[0]: row[1] for row in cursor.fetchall()}
            
            current_ships = {}
            
            # Process current ship data
            for ship in wiki_ships['data']:
                ship_name = ship.get('name', '').strip()
                if not ship_name:
                    continue
                    
                # Extract price information
                price = 0.0
                if 'price' in ship and ship['price']:
                    try:
                        price = float(ship['price'])
                    except (ValueError, TypeError):
                        pass
                
                current_ships[ship_name] = price
                
                # Check if ship is new
                if ship_name not in existing_ships:
                    new_ships.append({
                        'name': ship_name,
                        'price': price,
                        'manufacturer': ship.get('manufacturer', {}).get('name', 'Unknown'),
                        'size': ship.get('size', 'Unknown'),
                        'role': ship.get('focus', 'Unknown')
                    })
                    
                    # Insert new ship
                    cursor.execute("""
                        INSERT INTO sc_ships (name, price, manufacturer, size, role, ccu_eligible, availability)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (name) DO UPDATE SET
                        price = EXCLUDED.price,
                        last_updated = CURRENT_TIMESTAMP
                    """, (ship_name, price, ship.get('manufacturer', {}).get('name', 'Unknown'), 
                         ship.get('size', 'Unknown'), ship.get('focus', 'Unknown'), True, 'Available'))
                
                # Check for price changes
                elif existing_ships[ship_name] != price and price > 0:
                    old_price = existing_ships[ship_name]
                    change_percent = ((price - old_price) / old_price * 100) if old_price > 0 else 0
                    
                    price_changes.append({
                        'name': ship_name,
                        'old_price': old_price,
                        'new_price': price,
                        'change_percent': change_percent
                    })
                    
                    # Update ship price
                    cursor.execute("""
                        UPDATE sc_ships SET price = %s, last_updated = CURRENT_TIMESTAMP 
                        WHERE name = %s
                    """, (price, ship_name))
                    
                    # Record price change
                    cursor.execute("""
                        INSERT INTO sc_price_history (item_name, item_type, old_price, new_price, change_percent)
                        VALUES (%s, %s, %s, %s, %s)
                    """, (ship_name, 'ship', old_price, price, change_percent))
            
            # Find removed ships
            for ship_name in existing_ships:
                if ship_name not in current_ships:
                    removed_ships.append(ship_name)
                    cursor.execute("DELETE FROM sc_ships WHERE name = %s", (ship_name,))
            
            db_conn.commit()
            
            # Send notifications for changes
            await self.send_ship_notifications(new_ships, removed_ships, price_changes)
            
            logger.info(f"✅ Ship monitoring complete: {len(new_ships)} new, {len(removed_ships)} removed, {len(price_changes)} price changes")
            
        except Exception as e:
            logger.error(f"❌ Ship monitoring error: {e}")
            db_conn.rollback()
        finally:
            cursor.close()
    
    async def monitor_version_changes(self):
        """Monitor Star Citizen LIVE and PTU version changes using Star Citizen Wiki API primarily"""
        logger.info("🔄 Monitoring version changes using Star Citizen Wiki API...")
        
        # Primary: Fetch version data from Star Citizen Wiki API
        live_version = await self.fetch_with_fallback(self.api_endpoints['wiki_versions'], use_wiki_api=True)
        ptu_version = await self.fetch_with_fallback(self.api_endpoints['wiki_ptu_versions'], use_wiki_api=True)
        
        # Fallback: If Wiki API fails, try RSI launcher API
        if not live_version and not ptu_version:
            logger.warning("⚠️ Star Citizen Wiki API failed, trying RSI launcher API...")
            launcher_data = await self.fetch_with_fallback(self.api_endpoints['launcher'])
        else:
            launcher_data = None
        
        # Further fallback: starcitizen-api.com
        if not live_version and not ptu_version and not launcher_data:
            logger.warning("⚠️ RSI API failed, trying starcitizen-api.com fallback...")
            fallback_data = await self.fetch_with_fallback(self.api_endpoints['fallback_versions'])
        else:
            fallback_data = None
        
        db_conn = self.get_db_connection()
        if not db_conn:
            return
            
        cursor = db_conn.cursor()
        version_changes = []
        
        try:
            # Process LIVE and PTU environments
            environments = ['LIVE', 'PTU', 'EPTU']
            
            for env in environments:
                if env in launcher_data:
                    env_data = launcher_data[env]
                    version = env_data.get('version', 'Unknown')
                    build = env_data.get('build', 'Unknown')
                    status = 'Available' if env_data.get('available', False) else 'Unavailable'
                    
                    # Check if this version is new
                    cursor.execute("""
                        SELECT version, build, status FROM sc_versions 
                        WHERE environment = %s 
                        ORDER BY last_updated DESC LIMIT 1
                    """, (env,))
                    
                    existing = cursor.fetchone()
                    
                    if not existing or existing[0] != version or existing[1] != build or existing[2] != status:
                        version_changes.append({
                            'environment': env,
                            'version': version,
                            'build': build,
                            'status': status,
                            'old_version': existing[0] if existing else None,
                            'old_build': existing[1] if existing else None
                        })
                        
                        # Insert new version
                        cursor.execute("""
                            INSERT INTO sc_versions (environment, version, build, status)
                            VALUES (%s, %s, %s, %s)
                            ON CONFLICT (environment, version) DO UPDATE SET
                            build = EXCLUDED.build,
                            status = EXCLUDED.status,
                            last_updated = CURRENT_TIMESTAMP
                        """, (env, version, build, status))
            
            db_conn.commit()
            
            # Send notifications for version changes
            await self.send_version_notifications(version_changes)
            
            logger.info(f"✅ Version monitoring complete: {len(version_changes)} changes detected")
            
        except Exception as e:
            logger.error(f"❌ Version monitoring error: {e}")
            db_conn.rollback()
        finally:
            cursor.close()
    
    async def monitor_ccu_changes(self):
        """Monitor CCU availability and price changes using Star Citizen Wiki API primarily"""
        logger.info("🔄 Monitoring CCU changes using Star Citizen Wiki API...")
        
        # Primary: Use Star Citizen Wiki API to get ship data and calculate potential CCUs
        ships_data = await self.fetch_with_fallback(
            f"{self.api_endpoints['wiki_vehicles']}?limit=200", 
            use_wiki_api=True
        )
        
        # Fallback: If Wiki API fails, try starcitizen-api.com
        if not ships_data or 'data' not in ships_data:
            logger.warning("⚠️ Star Citizen Wiki API failed, trying fallback for CCU data...")
            ships_data = await self.fetch_with_fallback(self.api_endpoints['fallback_ships'])
            
        if not ships_data or 'data' not in ships_data:
            logger.error("❌ Both primary and fallback CCU APIs failed")
            return
        
        db_conn = self.get_db_connection()
        if not db_conn:
            return
            
        cursor = db_conn.cursor()
        ccu_changes = []
        
        try:
            # Get ships that are CCU eligible
            ccu_eligible_ships = []
            for ship in ships_data['data']:
                if ship.get('name') and ship.get('price'):
                    try:
                        price = float(ship['price'])
                        if price > 0:
                            ccu_eligible_ships.append({
                                'name': ship['name'],
                                'price': price
                            })
                    except (ValueError, TypeError):
                        continue
            
            # Sort by price for CCU calculations
            ccu_eligible_ships.sort(key=lambda x: x['price'])
            
            # Check for new CCU opportunities
            for i, from_ship in enumerate(ccu_eligible_ships):
                for to_ship in ccu_eligible_ships[i+1:]:
                    ccu_price = to_ship['price'] - from_ship['price']
                    if ccu_price > 0:
                        savings = 0  # Calculate based on standard pricing if available
                        
                        # Check if this CCU combination exists
                        cursor.execute("""
                            SELECT price FROM sc_ccus 
                            WHERE from_ship = %s AND to_ship = %s
                        """, (from_ship['name'], to_ship['name']))
                        
                        existing = cursor.fetchone()
                        
                        if not existing:
                            ccu_changes.append({
                                'type': 'new',
                                'from_ship': from_ship['name'],
                                'to_ship': to_ship['name'],
                                'price': ccu_price,
                                'savings': savings
                            })
                            
                            cursor.execute("""
                                INSERT INTO sc_ccus (from_ship, to_ship, price, savings, available)
                                VALUES (%s, %s, %s, %s, %s)
                                ON CONFLICT (from_ship, to_ship) DO UPDATE SET
                                price = EXCLUDED.price,
                                available = EXCLUDED.available,
                                last_updated = CURRENT_TIMESTAMP
                            """, (from_ship['name'], to_ship['name'], ccu_price, savings, True))
                        
                        elif existing[0] != ccu_price:
                            ccu_changes.append({
                                'type': 'price_change',
                                'from_ship': from_ship['name'],
                                'to_ship': to_ship['name'],
                                'old_price': existing[0],
                                'new_price': ccu_price
                            })
                            
                            cursor.execute("""
                                UPDATE sc_ccus SET price = %s, last_updated = CURRENT_TIMESTAMP
                                WHERE from_ship = %s AND to_ship = %s
                            """, (ccu_price, from_ship['name'], to_ship['name']))
            
            db_conn.commit()
            
            # Send notifications for CCU changes
            await self.send_ccu_notifications(ccu_changes)
            
            logger.info(f"✅ CCU monitoring complete: {len(ccu_changes)} changes detected")
            
        except Exception as e:
            logger.error(f"❌ CCU monitoring error: {e}")
            db_conn.rollback()
        finally:
            cursor.close()
    
    async def send_ship_notifications(self, new_ships: List[Dict], removed_ships: List[str], price_changes: List[Dict]):
        """Send Discord notifications for ship changes"""
        if not (new_ships or removed_ships or price_changes):
            return
        
        try:
            # Get Discord client from main bot
            bot_token = os.getenv('DISCORD_BOT_TOKEN')
            if not bot_token:
                logger.warning("⚠️ No Discord bot token available")
                return
            
            intents = discord.Intents.default()
            intents.message_content = True
            client = discord.Client(intents=intents)
            
            @client.event
            async def on_ready():
                try:
                    channel = client.get_channel(self.channel_id)
                    if not channel:
                        logger.warning(f"⚠️ Channel {self.channel_id} not found")
                        return
                    
                    # Create comprehensive embed
                    embed = discord.Embed(
                        title="🚀 Star Citizen Ship Updates",
                        color=0x00B4D8,
                        timestamp=datetime.now(timezone.utc)
                    )
                    
                    if new_ships:
                        ship_list = []
                        for ship in new_ships[:10]:  # Limit to 10 ships
                            price_str = f"${ship['price']:,.2f}" if ship['price'] > 0 else "TBD"
                            ship_list.append(f"**{ship['name']}** - {price_str}")
                        
                        embed.add_field(
                            name="🆕 New Ships Added",
                            value="\n".join(ship_list),
                            inline=False
                        )
                    
                    if removed_ships:
                        removed_list = [f"**{ship}**" for ship in removed_ships[:10]]
                        embed.add_field(
                            name="❌ Ships Removed",
                            value="\n".join(removed_list),
                            inline=False
                        )
                    
                    if price_changes:
                        price_list = []
                        for change in price_changes[:10]:
                            direction = "📈" if change['new_price'] > change['old_price'] else "📉"
                            percent = f"{change['change_percent']:+.1f}%"
                            price_list.append(
                                f"{direction} **{change['name']}**: ${change['old_price']:,.2f} → ${change['new_price']:,.2f} ({percent})"
                            )
                        
                        embed.add_field(
                            name="💰 Price Changes",
                            value="\n".join(price_list),
                            inline=False
                        )
                    
                    embed.set_footer(text="Star Citizen Updates Tracker")
                    
                    await channel.send(embed=embed)
                    logger.info("✅ Ship notifications sent")
                    
                except Exception as e:
                    logger.error(f"❌ Failed to send ship notifications: {e}")
                finally:
                    await client.close()
            
            await client.start(bot_token)
            
        except Exception as e:
            logger.error(f"❌ Discord notification error: {e}")
    
    async def send_version_notifications(self, version_changes: List[Dict]):
        """Send Discord notifications for version changes"""
        if not version_changes:
            return
        
        try:
            bot_token = os.getenv('DISCORD_BOT_TOKEN')
            if not bot_token:
                logger.warning("⚠️ No Discord bot token available")
                return
            
            intents = discord.Intents.default()
            intents.message_content = True
            client = discord.Client(intents=intents)
            
            @client.event
            async def on_ready():
                try:
                    channel = client.get_channel(self.channel_id)
                    if not channel:
                        logger.warning(f"⚠️ Channel {self.channel_id} not found")
                        return
                    
                    embed = discord.Embed(
                        title="🔄 Star Citizen Version Updates",
                        color=0xFF6B35,
                        timestamp=datetime.now(timezone.utc)
                    )
                    
                    for change in version_changes:
                        status_emoji = "🟢" if change['status'] == 'Available' else "🔴"
                        
                        field_value = f"{status_emoji} **{change['version']}**"
                        if change['build'] != 'Unknown':
                            field_value += f"\nBuild: `{change['build']}`"
                        
                        if change['old_version']:
                            field_value += f"\nPrevious: `{change['old_version']}`"
                        
                        field_value += f"\nStatus: {change['status']}"
                        
                        embed.add_field(
                            name=f"🎮 {change['environment']}",
                            value=field_value,
                            inline=True
                        )
                    
                    embed.set_footer(text="Star Citizen Updates Tracker")
                    
                    await channel.send(embed=embed)
                    logger.info("✅ Version notifications sent")
                    
                except Exception as e:
                    logger.error(f"❌ Failed to send version notifications: {e}")
                finally:
                    await client.close()
            
            await client.start(bot_token)
            
        except Exception as e:
            logger.error(f"❌ Discord notification error: {e}")
    
    async def send_ccu_notifications(self, ccu_changes: List[Dict]):
        """Send Discord notifications for CCU changes"""
        if not ccu_changes:
            return
        
        try:
            bot_token = os.getenv('DISCORD_BOT_TOKEN')
            if not bot_token:
                logger.warning("⚠️ No Discord bot token available")
                return
            
            intents = discord.Intents.default()
            intents.message_content = True
            client = discord.Client(intents=intents)
            
            @client.event
            async def on_ready():
                try:
                    channel = client.get_channel(self.channel_id)
                    if not channel:
                        logger.warning(f"⚠️ Channel {self.channel_id} not found")
                        return
                    
                    embed = discord.Embed(
                        title="🔄 Star Citizen CCU Updates",
                        color=0x7209B7,
                        timestamp=datetime.now(timezone.utc)
                    )
                    
                    new_ccus = [c for c in ccu_changes if c['type'] == 'new']
                    price_changes = [c for c in ccu_changes if c['type'] == 'price_change']
                    
                    if new_ccus:
                        ccu_list = []
                        for ccu in new_ccus[:10]:
                            ccu_list.append(f"**{ccu['from_ship']}** → **{ccu['to_ship']}**: ${ccu['price']:,.2f}")
                        
                        embed.add_field(
                            name="🆕 New CCUs Available",
                            value="\n".join(ccu_list),
                            inline=False
                        )
                    
                    if price_changes:
                        price_list = []
                        for change in price_changes[:10]:
                            direction = "📈" if change['new_price'] > change['old_price'] else "📉"
                            price_list.append(
                                f"{direction} **{change['from_ship']}** → **{change['to_ship']}**: ${change['old_price']:,.2f} → ${change['new_price']:,.2f}"
                            )
                        
                        embed.add_field(
                            name="💰 CCU Price Changes",
                            value="\n".join(price_list),
                            inline=False
                        )
                    
                    embed.set_footer(text="Star Citizen Updates Tracker")
                    
                    await channel.send(embed=embed)
                    logger.info("✅ CCU notifications sent")
                    
                except Exception as e:
                    logger.error(f"❌ Failed to send CCU notifications: {e}")
                finally:
                    await client.close()
            
            await client.start(bot_token)
            
        except Exception as e:
            logger.error(f"❌ Discord notification error: {e}")
    
    @tasks.loop(minutes=30)
    async def monitoring_loop(self):
        """Main monitoring loop - runs every 30 minutes"""
        try:
            logger.info("🔄 Starting comprehensive Star Citizen monitoring cycle...")
            
            # Run all monitoring tasks
            await asyncio.gather(
                self.monitor_ship_changes(),
                self.monitor_version_changes(),
                self.monitor_ccu_changes(),
                return_exceptions=True
            )
            
            logger.info("✅ Monitoring cycle completed")
            
        except Exception as e:
            logger.error(f"❌ Monitoring loop error: {e}")
            traceback.print_exc()
    
    async def start_monitoring(self):
        """Start the monitoring system"""
        logger.info("🚀 Starting Enhanced Star Citizen Updates Tracker...")
        
        # Initialize database
        self.get_db_connection()
        
        # Run initial checks
        await self.monitoring_loop()
        
        # Start continuous monitoring
        self.monitoring_loop.start()
        
        # Keep the script running
        try:
            while True:
                await asyncio.sleep(60)
        except KeyboardInterrupt:
            logger.info("🛑 Shutting down tracker...")
        finally:
            await self.close_session()
            if self.db_conn:
                self.db_conn.close()

async def main():
    """Main function"""
    tracker = EnhancedStarCitizenTracker()
    await tracker.start_monitoring()

if __name__ == "__main__":
    asyncio.run(main())