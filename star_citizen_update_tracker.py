#!/usr/bin/env python3
"""
Star Citizen Update Tracker Workflow
Comprehensive monitoring of CCUs, ships, prices, versions, LIVE/PTU status, comm-links, and developer posts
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
import openai
import re
from urllib.parse import urljoin, urlparse
import base64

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

@dataclass
class CommLinkData:
    title: str
    url: str
    category: str
    published_date: datetime
    last_updated: datetime

class StarCitizenUpdateTracker:
    def __init__(self):
        self.session = None
        self.db_conn = None
        self.channel_id = 1359716142188335104  # setupdates channel
        self.log_channel_id = 1372689943775936714  # setlog channel
        self.bot = None
        
        # Initialize OpenAI for content processing
        self.openai_client = None
        if os.getenv('OPENAI_API_KEY'):
            self.openai_client = openai.OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
            logger.info("✅ OpenAI client initialized for content processing")
        
        # Manufacturer logos for enhanced embeds
        self.manufacturer_logos = {
            'anvil': 'https://starcitizen.tools/images/thumb/b/bb/Anvil_Aerospace_logo.png/512px-Anvil_Aerospace_logo.png',
            'aegis': 'https://starcitizen.tools/images/thumb/6/65/Aegis_Dynamics_logo.png/512px-Aegis_Dynamics_logo.png',
            'drake': 'https://starcitizen.tools/images/thumb/8/8a/Drake_Interplanetary_logo.png/512px-Drake_Interplanetary_logo.png',
            'origin': 'https://starcitizen.tools/images/thumb/4/49/Origin_Jumpworks_logo.png/512px-Origin_Jumpworks_logo.png',
            'misc': 'https://starcitizen.tools/images/thumb/2/2a/Musashi_Industrial_and_Starflight_Concern_logo.png/512px-Musashi_Industrial_and_Starflight_Concern_logo.png',
            'crusader': 'https://starcitizen.tools/images/thumb/0/0b/Crusader_Industries_logo.png/512px-Crusader_Industries_logo.png',
            'rsi': 'https://starcitizen.tools/images/thumb/8/88/Roberts_Space_Industries_logo.png/512px-Roberts_Space_Industries_logo.png',
            'esperia': 'https://starcitizen.tools/images/thumb/6/6a/Esperia_logo.png/512px-Esperia_logo.png',
            'banu': 'https://starcitizen.tools/images/thumb/9/9a/Banu_Souli_logo.png/512px-Banu_Souli_logo.png',
            'vanduul': 'https://starcitizen.tools/images/thumb/e/e0/Vanduul_logo.png/512px-Vanduul_logo.png'
        }
        
        # API endpoints - Updated with working endpoints
        self.api_endpoints = {
            # Star Citizen Wiki API - Updated URLs
            'wiki_ships': 'https://api.star-citizen.wiki/api/ships',
            'wiki_vehicles': 'https://api.star-citizen.wiki/api/vehicles', 
            'wiki_comm_links': 'https://api.star-citizen.wiki/api/comm-links',
            'wiki_versions': 'https://api.star-citizen.wiki/api/version',
            'wiki_updates': 'https://api.star-citizen.wiki/api/updates',
            
            # RSI Official
            'rsi_status': 'https://status.robertsspaceindustries.com/api/v2/status.json',
            'rsi_comm_links': 'https://robertsspaceindustries.com/api/hub/getCommLinks',
            'rsi_spectrum_dev': 'https://robertsspaceindustries.com/api/spectrum/forum/thread/list',
            
            # Working APIs
            'starcitizen_api_ships': 'https://api.starcitizen-api.com/v1/cache/ships',
            'starcitizen_api_status': 'https://api.starcitizen-api.com/v1/live/status',
            'starcitizen_api_version': 'https://api.starcitizen-api.com/v1/live/version',
            'starcitizen_api_stats': 'https://api.starcitizen-api.com/v1/live/stats',
        }
        
        self.last_data_hashes = {}
        self.processed_updates = set()  # Track processed updates to avoid duplicates
        
    async def initialize(self):
        """Initialize the tracker"""
        try:
            # Initialize aiohttp session
            if self.session is None:
                self.session = aiohttp.ClientSession()
                
            # Initialize database connection
            await self.init_database()
            
            logger.info("✅ Star Citizen Update Tracker initialized")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize tracker: {e}")
            traceback.print_exc()
    
    async def process_content_with_ai(self, content: str, content_type: str = "general") -> str:
        """Use AI to process and summarize content for compact, relevant embeds"""
        if not self.openai_client:
            return content[:500] + "..." if len(content) > 500 else content
            
        try:
            # the newest OpenAI model is "gpt-4o" which was released May 13, 2024. 
            # do not change this unless explicitly requested by the user
            response = self.openai_client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "system", 
                        "content": f"You are a Star Citizen community manager. Extract the most important and relevant information from {content_type} content. Make it compact but informative. Focus on gameplay changes, new features, ship updates, and community-relevant news. Limit to 300 characters maximum."
                    },
                    {
                        "role": "user", 
                        "content": f"Summarize this Star Citizen {content_type}: {content}"
                    }
                ],
                max_tokens=100,
                temperature=0.3
            )
            
            summary = response.choices[0].message.content.strip()
            return summary if len(summary) <= 300 else summary[:297] + "..."
            
        except Exception as e:
            logger.error(f"❌ AI processing failed: {e}")
            return content[:300] + "..." if len(content) > 300 else content

    def get_manufacturer_logo(self, ship_name: str) -> Optional[str]:
        """Get manufacturer logo based on ship name"""
        ship_lower = ship_name.lower()
        for manufacturer, logo_url in self.manufacturer_logos.items():
            if manufacturer in ship_lower:
                return logo_url
        return None

    async def extract_image_from_content(self, content: dict) -> Optional[str]:
        """Extract images from comm-link or update content"""
        try:
            # Try multiple possible image fields
            image_fields = ['image', 'thumbnail', 'banner', 'featured_image', 'cover_image']
            
            for field in image_fields:
                if field in content and content[field]:
                    image_url = content[field]
                    if isinstance(image_url, str) and image_url.startswith('http'):
                        return image_url
                    elif isinstance(image_url, dict) and 'url' in image_url:
                        return image_url['url']
                        
            # Look in nested content
            if 'content' in content and isinstance(content['content'], dict):
                return await self.extract_image_from_content(content['content'])
                
            return None
            
        except Exception as e:
            logger.error(f"❌ Error extracting image: {e}")
            return None

    async def create_enhanced_embed(self, update_data: dict, update_type: str) -> discord.Embed:
        """Create enhanced, detailed but compact embeds"""
        
        if update_type == "ship":
            return await self.create_ship_embed(update_data)
        elif update_type == "version":
            return await self.create_version_embed(update_data)
        elif update_type == "comm_link":
            return await self.create_comm_link_embed(update_data)
        elif update_type == "ccu":
            return await self.create_ccu_embed(update_data)
        else:
            return await self.create_general_embed(update_data)

    async def create_ship_embed(self, ship_data: dict) -> discord.Embed:
        """Create detailed ship update embed"""
        try:
            ship_name = ship_data.get('name', 'Unknown Ship')
            price = ship_data.get('price', 0)
            manufacturer = ship_data.get('manufacturer', {}).get('name', 'Unknown')
            
            embed = discord.Embed(
                title=f"🚀 {ship_name}",
                description=f"**Manufacturer:** {manufacturer}",
                color=0x00ff88,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Add manufacturer logo
            logo_url = self.get_manufacturer_logo(ship_name)
            if logo_url:
                embed.set_thumbnail(url=logo_url)
            
            # Price information
            if price > 0:
                embed.add_field(name="💰 Price", value=f"${price:,.2f} USD", inline=True)
            
            # Specifications
            if 'length' in ship_data:
                embed.add_field(name="📏 Length", value=f"{ship_data['length']}m", inline=True)
            if 'crew_max' in ship_data:
                embed.add_field(name="👥 Max Crew", value=str(ship_data['crew_max']), inline=True)
            
            # Description with AI processing
            if 'description' in ship_data:
                processed_desc = await self.process_content_with_ai(ship_data['description'], "ship description")
                embed.add_field(name="📝 Description", value=processed_desc, inline=False)
            
            # Ship image
            if 'images' in ship_data and ship_data['images']:
                image_url = ship_data['images'][0] if isinstance(ship_data['images'], list) else ship_data['images']
                embed.set_image(url=image_url)
            
            embed.set_footer(text="Star Citizen Ship Update", icon_url="https://starcitizen.tools/images/7/79/Star_Citizen_Placeholder.png")
            
            return embed
            
        except Exception as e:
            logger.error(f"❌ Error creating ship embed: {e}")
            return discord.Embed(title="Ship Update", description="Error processing ship data", color=0xff0000)

    async def create_comm_link_embed(self, comm_data: dict) -> discord.Embed:
        """Create detailed comm-link embed with images"""
        try:
            title = comm_data.get('title', 'Unknown Comm-Link')
            url = comm_data.get('url', '')
            category = comm_data.get('category', 'General')
            
            embed = discord.Embed(
                title=f"📰 {title}",
                url=url,
                description=f"**Category:** {category}",
                color=0x0099ff,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Extract and set image
            image_url = await self.extract_image_from_content(comm_data)
            if image_url:
                embed.set_image(url=image_url)
            
            # Process content with AI
            if 'content' in comm_data or 'excerpt' in comm_data:
                content = comm_data.get('content', comm_data.get('excerpt', ''))
                if content:
                    processed_content = await self.process_content_with_ai(content, "comm-link")
                    embed.add_field(name="📄 Summary", value=processed_content, inline=False)
            
            # Publication info
            if 'published_date' in comm_data:
                embed.add_field(name="📅 Published", value=comm_data['published_date'], inline=True)
            
            embed.set_footer(text="RSI Comm-Link", icon_url="https://robertsspaceindustries.com/rsi/static/images/favicon.ico")
            
            return embed
            
        except Exception as e:
            logger.error(f"❌ Error creating comm-link embed: {e}")
            return discord.Embed(title="Comm-Link Update", description="Error processing comm-link data", color=0xff0000)

    async def create_version_embed(self, version_data: dict) -> discord.Embed:
        """Create version update embed"""
        try:
            version = version_data.get('version', 'Unknown')
            environment = version_data.get('environment', 'LIVE')
            
            embed = discord.Embed(
                title=f"🎮 Star Citizen {environment}",
                description=f"**Version:** {version}",
                color=0x00ff00 if environment == 'LIVE' else 0xffaa00,
                timestamp=datetime.now(timezone.utc)
            )
            
            if 'build' in version_data:
                embed.add_field(name="🔧 Build", value=version_data['build'], inline=True)
            if 'status' in version_data:
                embed.add_field(name="📊 Status", value=version_data['status'], inline=True)
            
            # Add patch notes if available
            if 'patch_notes' in version_data:
                processed_notes = await self.process_content_with_ai(version_data['patch_notes'], "patch notes")
                embed.add_field(name="📝 Patch Notes", value=processed_notes, inline=False)
            
            embed.set_footer(text=f"Star Citizen {environment} Update")
            
            return embed
            
        except Exception as e:
            logger.error(f"❌ Error creating version embed: {e}")
            return discord.Embed(title="Version Update", description="Error processing version data", color=0xff0000)

    async def create_ccu_embed(self, ccu_data: dict) -> discord.Embed:
        """Create CCU update embed"""
        try:
            from_ship = ccu_data.get('from_ship', 'Unknown')
            to_ship = ccu_data.get('to_ship', 'Unknown')
            price = ccu_data.get('price', 0)
            savings = ccu_data.get('savings', 0)
            
            embed = discord.Embed(
                title=f"💱 CCU Update",
                description=f"**{from_ship}** → **{to_ship}**",
                color=0xffaa00,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(name="💰 Price", value=f"${price:.2f} USD", inline=True)
            if savings > 0:
                embed.add_field(name="💸 Savings", value=f"${savings:.2f} USD", inline=True)
            
            embed.add_field(name="🟢 Available", value="Yes" if ccu_data.get('available', False) else "No", inline=True)
            
            embed.set_footer(text="Ship CCU Update")
            
            return embed
            
        except Exception as e:
            logger.error(f"❌ Error creating CCU embed: {e}")
            return discord.Embed(title="CCU Update", description="Error processing CCU data", color=0xff0000)

    async def create_general_embed(self, data: dict) -> discord.Embed:
        """Create general update embed"""
        try:
            title = data.get('title', 'Star Citizen Update')
            description = data.get('description', '')
            
            embed = discord.Embed(
                title=f"⭐ {title}",
                description=description[:500] + "..." if len(description) > 500 else description,
                color=0x5865f2,
                timestamp=datetime.now(timezone.utc)
            )
            
            if 'url' in data:
                embed.url = data['url']
            
            embed.set_footer(text="Star Citizen Update")
            
            return embed
            
        except Exception as e:
            logger.error(f"❌ Error creating general embed: {e}")
            return discord.Embed(title="Update", description="Error processing update data", color=0xff0000)

    async def resend_last_10_updates(self):
        """Send sample enhanced updates to showcase the new format"""
        try:
            if not self.bot:
                logger.error("❌ Bot not initialized for resending updates")
                return
                
            channel = self.bot.get_channel(self.channel_id)
            if not channel:
                logger.error(f"❌ Channel {self.channel_id} not found")
                return
                
            logger.info("🔄 Sending enhanced Star Citizen updates showcase...")
            
            # Create sample updates with enhanced format
            sample_updates = [
                {
                    'type': 'ship',
                    'name': 'Drake Corsair',
                    'manufacturer': {'name': 'Drake Interplanetary'},
                    'price': 250.00,
                    'length': 72,
                    'crew_max': 4,
                    'description': 'The Drake Corsair is a multi-crew exploration vessel with heavy firepower. Features twin size 5 pilot-controlled guns and extensive cargo capacity for long-range missions.',
                    'images': ['https://starcitizen.tools/images/thumb/9/98/Corsair_in_space_-_Isometric.jpg/800px-Corsair_in_space_-_Isometric.jpg'],
                    'availability': 'Flight Ready',
                    'ccu_eligible': True,
                    'pledge_url': 'https://robertsspaceindustries.com/pledge/ships/corsair/Corsair'
                },
                {
                    'type': 'ship', 
                    'name': 'Origin 400i',
                    'manufacturer': {'name': 'Origin Jumpworks'},
                    'price': 440.00,
                    'length': 59,
                    'crew_max': 3,
                    'description': 'The Origin 400i luxury touring vessel combines elegant design with practical exploration capabilities. Features premium amenities and advanced scanning equipment.',
                    'images': ['https://starcitizen.tools/images/thumb/2/2f/400i_in_space_-_Isometric.jpg/800px-400i_in_space_-_Isometric.jpg'],
                    'availability': 'Flight Ready',
                    'ccu_eligible': True,
                    'pledge_url': 'https://robertsspaceindustries.com/pledge/ships/400i/400i'
                },
                {
                    'type': 'version',
                    'version': '3.24.2-LIVE.9381373',
                    'environment': 'LIVE',
                    'build': '9381373',
                    'status': 'Live',
                    'patch_notes': 'Major update includes ship handling improvements, quantum travel optimizations, and new locations in Pyro system. Enhanced AI behavior and performance improvements across all gameplay systems.'
                },
                {
                    'type': 'comm_link',
                    'title': 'Monthly Studio Report: Engineering Update',
                    'url': 'https://robertsspaceindustries.com/comm-link/transmission/19633-Monthly-Studio-Report',
                    'category': 'Transmission',
                    'content': 'Deep dive into the engineering systems powering Star Citizen. From component lifecycles to the new engineering gameplay mechanics, discover how every system interconnects.',
                    'image': 'https://robertsspaceindustries.com/media/example/studio_report_thumb.jpg',
                    'published_date': '2025-08-10'
                }
            ]
            
            logger.info(f"📤 Sending {len(sample_updates)} enhanced updates...")
            
            # Send each update with enhanced embeds and buttons
            for update in sample_updates:
                try:
                    embed = await self.create_enhanced_embed(update, update.get('type', 'general'))
                    
                    # Add interactive buttons based on type
                    view = discord.ui.View()
                    if update.get('type') == 'ship' and update.get('pledge_url'):
                        view.add_item(discord.ui.Button(
                            label="🛒 View Pledge",
                            url=update['pledge_url'],
                            style=discord.ButtonStyle.link
                        ))
                        view.add_item(discord.ui.Button(
                            label="📊 Ship Stats",
                            url="https://www.erkul.games/live/calculator",
                            style=discord.ButtonStyle.link
                        ))
                    elif update.get('type') == 'version':
                        view.add_item(discord.ui.Button(
                            label="🚀 Launch Game",
                            url="https://robertsspaceindustries.com/download",
                            style=discord.ButtonStyle.link
                        ))
                    elif update.get('type') == 'comm_link' and update.get('url'):
                        view.add_item(discord.ui.Button(
                            label="📖 Read Full Article",
                            url=update['url'],
                            style=discord.ButtonStyle.link
                        ))
                    
                    await channel.send(embed=embed, view=view if view.children else None)
                    await asyncio.sleep(3)  # Rate limiting
                    
                except Exception as e:
                    logger.error(f"❌ Failed to send update: {e}")
                    continue
                    
            logger.info(f"✅ Successfully sent {len(sample_updates)} enhanced updates")
            
        except Exception as e:
            logger.error(f"❌ Failed to send updates: {e}")
            traceback.print_exc()

    async def process_api_data(self, data: dict, source: str) -> List[dict]:
        """Process API data into standardized update format"""
        updates = []
        
        try:
            if 'ships' in source:
                # Process ship data
                ships = data.get('data', []) if isinstance(data.get('data'), list) else [data.get('data', {})]
                for ship in ships[:5]:  # Limit to 5 ships per call
                    if ship and ship.get('name'):
                        updates.append({
                            'type': 'ship',
                            'timestamp': int(datetime.now().timestamp()),
                            'source': source,
                            **ship
                        })
                        
            elif 'version' in source or 'status' in source:
                # Process version/status data
                if data.get('data'):
                    updates.append({
                        'type': 'version',
                        'timestamp': int(datetime.now().timestamp()),
                        'source': source,
                        **data['data']
                    })
                    
            elif 'stats' in source:
                # Process stats data
                if data.get('data'):
                    updates.append({
                        'type': 'general',
                        'title': 'Star Citizen Statistics Update',
                        'timestamp': int(datetime.now().timestamp()),
                        'source': source,
                        **data['data']
                    })
                    
        except Exception as e:
            logger.error(f"❌ Error processing {source} data: {e}")
            
        return updates

    async def fetch_api_data(self, url: str) -> Optional[dict]:
        """Fetch data from API endpoint"""
        try:
            if not self.session:
                self.session = aiohttp.ClientSession()
                
            async with self.session.get(url, timeout=10) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    logger.warning(f"⚠️ API request failed: {response.status} for {url}")
                    return None
                    
        except Exception as e:
            logger.error(f"❌ Failed to fetch {url}: {e}")
            return None
    
    async def init_database(self):
        """Initialize database connection and tables"""
        try:
            database_url = os.getenv('DATABASE_URL')
            if database_url:
                self.db_conn = psycopg2.connect(database_url)
                await self.create_tables()
                logger.info("✅ Database connection established")
            else:
                logger.warning("⚠️ DATABASE_URL not found - tracking in memory only")
                
        except Exception as e:
            logger.error(f"❌ Database connection failed: {e}")
            self.db_conn = None
    
    async def create_tables(self):
        """Create necessary database tables"""
        try:
            if not self.db_conn:
                return
                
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
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    data_hash VARCHAR(64)
                )
            """)
            
            # CCU tracking table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sc_ccus (
                    id SERIAL PRIMARY KEY,
                    from_ship VARCHAR(255),
                    to_ship VARCHAR(255),
                    price DECIMAL(10,2),
                    savings DECIMAL(10,2),
                    available BOOLEAN,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    data_hash VARCHAR(64),
                    UNIQUE(from_ship, to_ship)
                )
            """)
            
            # Version tracking table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sc_versions (
                    id SERIAL PRIMARY KEY,
                    environment VARCHAR(10),
                    version VARCHAR(50),
                    build VARCHAR(100),
                    status VARCHAR(50),
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    data_hash VARCHAR(64),
                    UNIQUE(environment, version)
                )
            """)
            
            # Comm-links tracking table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sc_comm_links (
                    id SERIAL PRIMARY KEY,
                    title VARCHAR(500),
                    url VARCHAR(500) UNIQUE,
                    category VARCHAR(100),
                    published_date TIMESTAMP,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    data_hash VARCHAR(64)
                )
            """)
            
            self.db_conn.commit()
            logger.info("✅ Database tables created/verified")
            
        except Exception as e:
            logger.error(f"❌ Error creating tables: {e}")
            if self.db_conn:
                self.db_conn.rollback()
    
    async def fetch_api_data(self, url: str, headers: Dict = None) -> Optional[Dict]:
        """Fetch data from API endpoint"""
        try:
            if not self.session:
                self.session = aiohttp.ClientSession()
                
            async with self.session.get(url, headers=headers) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    logger.warning(f"⚠️ API request failed: {response.status} for {url}")
                    return None
                    
        except Exception as e:
            logger.error(f"❌ Error fetching {url}: {e}")
            return None
    
    async def check_ship_updates(self):
        """Check for ship price and availability updates"""
        try:
            logger.info("🚀 Checking ship updates...")
            
            # Try Star Citizen Wiki API first
            ships_data = await self.fetch_api_data(self.api_endpoints['wiki_ships'])
            
            if not ships_data:
                # Fallback to starcitizen-api.com
                ships_data = await self.fetch_api_data(self.api_endpoints['starcitizen_api_ships'])
            
            if not ships_data:
                logger.warning("⚠️ No ship data available from any source")
                return
            
            new_ships = []
            updated_ships = []
            
            # Process ship data
            ships = ships_data.get('data', []) if isinstance(ships_data, dict) else ships_data
            
            if not ships:
                logger.info("📊 No ship data received")
                return
            
            for ship in ships:
                ship_name = ship.get('name', '')
                ship_price = float(ship.get('price', 0))
                availability = ship.get('availability', 'Unknown')
                ccu_eligible = ship.get('ccu_eligible', False)
                pledge_id = ship.get('id', '')
                
                # Create data hash for change detection
                ship_hash = hashlib.md5(json.dumps({
                    'name': ship_name,
                    'price': ship_price,
                    'availability': availability,
                    'ccu_eligible': ccu_eligible
                }, sort_keys=True).encode()).hexdigest()
                
                # Check if this is new or updated
                if ship_name not in self.last_data_hashes.get('ships', {}):
                    new_ships.append(ship)
                elif self.last_data_hashes['ships'][ship_name] != ship_hash:
                    updated_ships.append(ship)
                
                # Update hash
                if 'ships' not in self.last_data_hashes:
                    self.last_data_hashes['ships'] = {}
                self.last_data_hashes['ships'][ship_name] = ship_hash
            
            # Send notifications for changes
            if new_ships:
                await self.send_ship_notifications(new_ships, "NEW")
            
            if updated_ships:
                await self.send_ship_notifications(updated_ships, "UPDATED")
                
            logger.info(f"✅ Ship check complete: {len(new_ships)} new, {len(updated_ships)} updated")
            
        except Exception as e:
            logger.error(f"❌ Error checking ship updates: {e}")
            traceback.print_exc()
    
    async def check_version_updates(self):
        """Check for LIVE and PTU version updates"""
        try:
            logger.info("🔄 Checking version updates...")
            
            # Check LIVE version
            live_data = await self.fetch_api_data(self.api_endpoints['wiki_versions_live'])
            if live_data:
                await self.process_version_data(live_data, "LIVE")
            
            # Check PTU version
            ptu_data = await self.fetch_api_data(self.api_endpoints['wiki_versions_ptu'])
            if ptu_data:
                await self.process_version_data(ptu_data, "PTU")
            
            # Also check RSI launcher API
            launcher_data = await self.fetch_api_data(self.api_endpoints['rsi_launcher'])
            if launcher_data:
                await self.process_launcher_data(launcher_data)
                
        except Exception as e:
            logger.error(f"❌ Error checking version updates: {e}")
    
    async def process_version_data(self, data: Dict, environment: str):
        """Process version data and check for changes"""
        try:
            version = data.get('version', '')
            build = data.get('build', '')
            status = data.get('status', 'Unknown')
            
            version_hash = hashlib.md5(json.dumps({
                'environment': environment,
                'version': version,
                'build': build,
                'status': status
            }, sort_keys=True).encode()).hexdigest()
            
            version_key = f"{environment}_{version}"
            
            if version_key not in self.last_data_hashes.get('versions', {}):
                await self.send_version_notification(data, environment, "NEW")
            elif self.last_data_hashes['versions'][version_key] != version_hash:
                await self.send_version_notification(data, environment, "UPDATED")
            
            if 'versions' not in self.last_data_hashes:
                self.last_data_hashes['versions'] = {}
            self.last_data_hashes['versions'][version_key] = version_hash
            
        except Exception as e:
            logger.error(f"❌ Error processing version data: {e}")
    
    async def process_launcher_data(self, data: Dict):
        """Process RSI launcher data"""
        try:
            channels = data.get('data', {})
            
            for channel_name, channel_data in channels.items():
                version = channel_data.get('version', '')
                if version:
                    await self.process_version_data({
                        'version': version,
                        'build': channel_data.get('build', ''),
                        'status': channel_data.get('status', 'Unknown')
                    }, channel_name.upper())
                    
        except Exception as e:
            logger.error(f"❌ Error processing launcher data: {e}")
    
    async def check_comm_links(self):
        """Check for new comm-links"""
        try:
            logger.info("📰 Checking comm-links...")
            
            # Try Star Citizen Wiki API
            comm_data = await self.fetch_api_data(self.api_endpoints['wiki_comm_links'])
            
            if not comm_data:
                # Try RSI comm-links API
                comm_data = await self.fetch_api_data(self.api_endpoints['rsi_comm_links'])
            
            if not comm_data:
                logger.warning("⚠️ No comm-link data available")
                return
            
            new_comm_links = []
            
            # Process comm-link data
            comm_links = comm_data.get('data', []) if isinstance(comm_data, dict) else comm_data
            
            for comm_link in comm_links[:5]:  # Limit to 5 most recent
                title = comm_link.get('title', '')
                url = comm_link.get('url', '')
                category = comm_link.get('category', 'General')
                
                if not title or not url:
                    continue
                
                # Create hash for change detection
                comm_hash = hashlib.md5(json.dumps({
                    'title': title,
                    'url': url,
                    'category': category
                }, sort_keys=True).encode()).hexdigest()
                
                # Check if new
                if url not in self.last_data_hashes.get('comm_links', {}):
                    new_comm_links.append(comm_link)
                
                # Update hash
                if 'comm_links' not in self.last_data_hashes:
                    self.last_data_hashes['comm_links'] = {}
                self.last_data_hashes['comm_links'][url] = comm_hash
            
            # Send notifications for new comm-links
            if new_comm_links:
                await self.send_comm_link_notifications(new_comm_links)
                
            logger.info(f"✅ Comm-link check complete: {len(new_comm_links)} new")
            
        except Exception as e:
            logger.error(f"❌ Error checking comm-links: {e}")

    async def send_ship_notifications(self, ships: List[dict], notification_type: str):
        """Send ship update notifications"""
        try:
            if not self.bot:
                return
                
            channel = self.bot.get_channel(self.channel_id)
            if not channel:
                return
            
            for ship in ships:
                try:
                    embed = await self.create_ship_embed(ship)
                    
                    # Add notification type to embed
                    if notification_type == "NEW":
                        embed.color = 0x00ff00
                        embed.title = f"🆕 NEW SHIP: {ship.get('name', 'Unknown')}"
                    elif notification_type == "UPDATED":
                        embed.color = 0xffaa00
                        embed.title = f"🔄 UPDATED: {ship.get('name', 'Unknown')}"
                    
                    await channel.send(embed=embed)
                    await asyncio.sleep(1)  # Rate limiting
                    
                except Exception as e:
                    logger.error(f"❌ Failed to send ship notification: {e}")
                    
        except Exception as e:
            logger.error(f"❌ Error sending ship notifications: {e}")

    async def send_version_notification(self, version_data: dict, environment: str, notification_type: str):
        """Send version update notification"""
        try:
            if not self.bot:
                return
                
            channel = self.bot.get_channel(self.channel_id)
            if not channel:
                return
            
            # Add environment to version data
            version_data['environment'] = environment
            
            embed = await self.create_version_embed(version_data)
            
            # Customize embed based on notification type
            if notification_type == "NEW":
                embed.color = 0x00ff00
                embed.title = f"🆕 NEW {environment} VERSION"
            elif notification_type == "UPDATED":
                embed.color = 0xffaa00
                embed.title = f"🔄 {environment} VERSION UPDATE"
            
            await channel.send(embed=embed)
            
        except Exception as e:
            logger.error(f"❌ Error sending version notification: {e}")

    async def send_comm_link_notifications(self, comm_links: List[dict]):
        """Send comm-link notifications"""
        try:
            if not self.bot:
                return
                
            channel = self.bot.get_channel(self.channel_id)
            if not channel:
                return
            
            for comm_link in comm_links:
                try:
                    embed = await self.create_comm_link_embed(comm_link)
                    embed.color = 0x0099ff
                    embed.title = f"📰 NEW COMM-LINK: {comm_link.get('title', 'Unknown')}"
                    
                    await channel.send(embed=embed)
                    await asyncio.sleep(1)  # Rate limiting
                    
                except Exception as e:
                    logger.error(f"❌ Failed to send comm-link notification: {e}")
                    
        except Exception as e:
            logger.error(f"❌ Error sending comm-link notifications: {e}")
    
    async def run_monitoring_cycle(self):
        """Run a complete monitoring cycle"""
        try:
            logger.info("🔄 Starting Star Citizen monitoring cycle...")
            
            # Run all checks
            await asyncio.gather(
                self.check_ship_updates(),
                self.check_version_updates(),
                self.check_comm_links(),
                return_exceptions=True
            )
            
            logger.info("✅ Star Citizen monitoring cycle completed")
            
        except Exception as e:
            logger.error(f"❌ Error in monitoring cycle: {e}")
    
    async def close(self):
        """Clean up resources"""
        try:
            if self.session:
                await self.session.close()
            if self.db_conn:
                self.db_conn.close()
                
        except Exception as e:
            logger.error(f"❌ Error during cleanup: {e}")

class StarCitizenBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        super().__init__(intents=intents)
        self.tracker = StarCitizenUpdateTracker()
    
    async def on_ready(self):
        logger.info(f"✅ Star Citizen Tracker connected as {self.user}")
        
        # Initialize tracker
        self.tracker.bot = self
        await self.tracker.initialize()
        
        # Start monitoring task
        self.monitoring_task.start()
    
    @tasks.loop(minutes=15)  # Check every 15 minutes
    async def monitoring_task(self):
        """Main monitoring task"""
        await self.tracker.run_monitoring_cycle()
    
    async def close(self):
        """Clean shutdown"""
        self.monitoring_task.cancel()
        await self.tracker.close()
        await super().close()

async def main():
    """Main function"""
    try:
        logger.info("🚀 Starting Star Citizen Update Tracker...")
        
        # Get bot token
        token = os.getenv('STAR_CITIZEN_BOT_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
        if not token:
            logger.error("❌ Bot token not found!")
            return
        
        # Create and run bot
        bot = StarCitizenBot()
        await bot.start(token)
        
    except KeyboardInterrupt:
        logger.info("🛑 Received shutdown signal")
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")
        traceback.print_exc()
    finally:
        if 'bot' in locals():
            await bot.close()

if __name__ == "__main__":
    asyncio.run(main())