import aiohttp
import asyncio
import discord
import json
import logging
from datetime import datetime, timezone
from typing import List, Dict, Optional
import hashlib

logger = logging.getLogger(__name__)

class SCUpdateTracker:
    """Star Citizen Update Tracker - Monitors Comm-Links, Events, Status, and Game Updates"""
    
    def __init__(self, bot):
        self.bot = bot
        self.session = None
        self.running = False
        self.check_interval = 300  # 5 minutes
        self.guild_configs = {}  # guild_id -> config
        
        # API endpoints - Updated with working alternatives
        self.apis = {
            'rsi_commlinks': 'https://robertsspaceindustries.com/api/hub/getCommLinks',
            'rsi_ships': 'https://robertsspaceindustries.com/api/stats/getCCUBasePrice',
            'status_api': 'https://status.robertsspaceindustries.com/api/v2/status.json',
            'pledge_store': 'https://robertsspaceindustries.com/api/store/getStoreSkus',
            'spectrum_api': 'https://robertsspaceindustries.com/api/spectrum/forum/threads',
            'releases_api': 'https://api.github.com/repos/starcitizen-api/api/releases'
        }
        
        # Cache for tracking changes
        self.last_updates = {
            'commlinks': set(),
            'ships': set(), 
            'events': set(),
            'status': None,
            'patches': set()
        }
        
    async def initialize(self):
        """Initialize the update tracker system"""
        try:
            self.session = aiohttp.ClientSession()
            await self.load_guild_configs()
            logger.info("Star Citizen Update Tracker initialized")
        except Exception as e:
            logger.error(f"Failed to initialize SC Update Tracker: {e}")
    
    async def load_guild_configs(self):
        """Load guild configurations and populate initial cache data"""
        try:
            # Load initial data to prevent everything being "new"
            await self.populate_initial_cache()
            logger.info("✅ SC Update Tracker initial cache populated")
        except Exception as e:
            logger.error(f"❌ Error loading initial cache: {e}")
    
    async def populate_initial_cache(self):
        """Populate initial cache to prevent false positives"""
        try:
            # Load recent comm-links to cache
            url = self.apis['wiki_commlinks']
            async with self.session.get(url, timeout=30) as response:
                if response.status == 200:
                    data = await response.json()
                    commlinks = data.get('data', [])
                    for commlink in commlinks[:50]:  # Cache last 50
                        commlink_id = str(commlink.get('id'))
                        self.last_updates['commlinks'].add(commlink_id)
                    logger.info(f"🔄 Cached {len(self.last_updates['commlinks'])} existing comm-links")
            
            # Load recent ships to cache
            url = self.apis['wiki_ships']
            async with self.session.get(url, timeout=30) as response:
                if response.status == 200:
                    data = await response.json()
                    ships = data.get('data', [])
                    for ship in ships[:100]:  # Cache last 100
                        ship_id = str(ship.get('id'))
                        self.last_updates['ships'].add(ship_id)
                    logger.info(f"🔄 Cached {len(self.last_updates['ships'])} existing ships")
                        
            # Load recent events to cache
            url = self.apis['events_api']
            async with self.session.get(url, timeout=30) as response:
                if response.status == 200:
                    events = await response.json()
                    for event in events[:20]:  # Cache last 20
                        event_id = str(event.get('id'))
                        self.last_updates['events'].add(event_id)
                    logger.info(f"🔄 Cached {len(self.last_updates['events'])} existing events")
            
            # Get current status
            url = self.apis['status_api']
            async with self.session.get(url, timeout=30) as response:
                if response.status == 200:
                    data = await response.json()
                    self.last_updates['status'] = data.get('version', '')
                    logger.info(f"🔄 Cached current SC version: {self.last_updates['status']}")
                    
        except Exception as e:
            logger.error(f"❌ Error populating initial cache: {e}")
    
    async def start_monitoring(self):
        """Start monitoring for all Star Citizen updates"""
        if self.running:
            return
            
        self.running = True
        logger.info("Starting Star Citizen update monitoring (Comm-Links, Events, Ships, Status)")
        
        while self.running:
            try:
                await asyncio.gather(
                    self.check_commlinks(),
                    self.check_events(), 
                    self.check_ships(),
                    self.check_status_updates(),
                    return_exceptions=True
                )
                await asyncio.sleep(self.check_interval)
            except Exception as e:
                logger.error(f"Error in SC update monitoring loop: {e}")
                await asyncio.sleep(60)
    
    async def stop_monitoring(self):
        """Stop monitoring updates"""
        self.running = False
        if self.session and not self.session.closed:
            await self.session.close()
        logger.info("Star Citizen update tracking stopped")
    
    async def check_commlinks(self):
        """Check for new Comm-Links from RSI directly"""
        try:
            url = self.apis['rsi_commlinks']
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'application/json',
                'Referer': 'https://robertsspaceindustries.com/'
            }
            
            async with self.session.get(url, headers=headers, timeout=30) as response:
                if response.status == 200:
                    data = await response.json()
                    commlinks = data.get('data', [])
                    
                    new_commlinks = []
                    for commlink in commlinks[:10]:  # Check last 10
                        commlink_id = str(commlink.get('id', commlink.get('uid', '')))
                        if commlink_id and commlink_id not in self.last_updates['commlinks']:
                            new_commlinks.append(commlink)
                            self.last_updates['commlinks'].add(commlink_id)
                    
                    if new_commlinks:
                        await self.notify_commlinks(new_commlinks)
                        logger.info(f"📰 Found {len(new_commlinks)} new Comm-Links")
                else:
                    logger.warning(f"RSI Comm-Links API returned {response.status}")
                        
        except Exception as e:
            logger.error(f"Error checking Comm-Links: {e}")
            # Try alternate method - scraping main news page
            await self.check_commlinks_fallback()
    
    async def check_events(self):
        """Check for new Star Citizen events"""
        try:
            url = self.apis['events_api']
            
            async with self.session.get(url, timeout=30) as response:
                if response.status == 200:
                    events = await response.json()
                    
                    new_events = []
                    for event in events[:5]:  # Check recent events
                        event_id = str(event.get('id'))
                        if event_id not in self.last_updates['events']:
                            new_events.append(event)
                            self.last_updates['events'].add(event_id)
                    
                    if new_events:
                        await self.notify_events(new_events)
                        logger.info(f"Found {len(new_events)} new events")
                        
        except Exception as e:
            logger.error(f"Error checking events: {e}")
    
    async def check_ships(self):
        """Check for new or updated ships"""
        try:
            url = self.apis['wiki_ships']
            
            async with self.session.get(url, timeout=30) as response:
                if response.status == 200:
                    data = await response.json()
                    ships = data.get('data', [])
                    
                    new_ships = []
                    for ship in ships[:20]:  # Check recent ships
                        ship_id = str(ship.get('id'))
                        if ship_id not in self.last_updates['ships']:
                            new_ships.append(ship)
                            self.last_updates['ships'].add(ship_id)
                    
                    if new_ships:
                        await self.notify_ships(new_ships)
                        logger.info(f"Found {len(new_ships)} new/updated ships")
                        
        except Exception as e:
            logger.error(f"Error checking ships: {e}")
    
    async def check_status_updates(self):
        """Check for Star Citizen status/patch updates"""
        try:
            url = self.apis['status_api']
            
            async with self.session.get(url, timeout=30) as response:
                if response.status == 200:
                    data = await response.json()
                    current_version = data.get('version', '')
                    
                    if self.last_updates['status'] and self.last_updates['status'] != current_version:
                        await self.notify_status_update(data)
                        logger.info(f"Star Citizen version updated to: {current_version}")
                    
                    self.last_updates['status'] = current_version
                        
        except Exception as e:
            logger.error(f"Error checking status updates: {e}")
    
    async def notify_commlinks(self, commlinks: List[Dict]):
        """Send notifications for new Comm-Links"""
        for commlink in commlinks:
            embed = await self.create_commlink_embed(commlink)
            await self.send_to_guilds(embed, 'commlinks')
    
    async def notify_events(self, events: List[Dict]):
        """Send notifications for new events"""
        for event in events:
            embed = await self.create_event_embed(event)
            await self.send_to_guilds(embed, 'events')
    
    async def notify_ships(self, ships: List[Dict]):
        """Send notifications for new/updated ships"""
        for ship in ships:
            embed = await self.create_ship_embed(ship)
            await self.send_to_guilds(embed, 'ships')
    
    async def notify_status_update(self, status_data: Dict):
        """Send notifications for status/patch updates"""
        embed = await self.create_status_embed(status_data)
        await self.send_to_guilds(embed, 'status')
    
    async def create_commlink_embed(self, commlink: Dict) -> discord.Embed:
        """Create embed for Comm-Link update"""
        title = commlink.get('title', 'New Comm-Link')[:256]
        excerpt = commlink.get('excerpt', '')[:1024]
        url = commlink.get('url', '')
        
        embed = discord.Embed(
            title=f"📰 {title}",
            description=excerpt,
            url=url,
            color=0x00b4d8,
            timestamp=self.parse_timestamp(commlink.get('created_at'))
        )
        
        embed.set_author(
            name="Star Citizen Comm-Link",
            icon_url="https://robertsspaceindustries.com/favicon.ico"
        )
        
        if commlink.get('banner'):
            embed.set_image(url=commlink['banner'])
        
        embed.set_footer(text="📡 Star Citizen Wiki API • Comm-Links")
        return embed
    
    async def create_event_embed(self, event: Dict) -> discord.Embed:
        """Create embed for event update"""
        name = event.get('displayName', event.get('name', 'Star Citizen Event'))
        description = event.get('description', '')[:1024]
        start_date = event.get('startDateTime', '')
        end_date = event.get('endDateTime', '')
        
        embed = discord.Embed(
            title=f"🎉 {name}",
            description=description,
            color=0xff6b35
        )
        
        if start_date and end_date:
            embed.add_field(
                name="Event Duration",
                value=f"**Start:** {start_date[:10]}\n**End:** {end_date[:10]}",
                inline=True
            )
        
        embed.set_author(
            name="Star Citizen Events",
            icon_url="https://robertsspaceindustries.com/favicon.ico"
        )
        
        embed.set_footer(text="🎭 Star Citizen Events API")
        return embed
    
    async def create_ship_embed(self, ship: Dict) -> discord.Embed:
        """Create embed for ship update"""
        name = ship.get('name', 'Unknown Ship')
        manufacturer = ship.get('manufacturer', {}).get('name', 'Unknown')
        description = ship.get('description', '')[:1024]
        
        embed = discord.Embed(
            title=f"🚀 {name}",
            description=description,
            color=0x4a90e2
        )
        
        embed.add_field(name="Manufacturer", value=manufacturer, inline=True)
        
        if ship.get('length'):
            embed.add_field(name="Length", value=f"{ship['length']}m", inline=True)
        
        if ship.get('media'):
            images = ship['media'].get('images', [])
            if images:
                embed.set_image(url=images[0].get('source_url'))
        
        embed.set_author(
            name="Star Citizen Ship Matrix",
            icon_url="https://robertsspaceindustries.com/favicon.ico"
        )
        
        embed.set_footer(text="🚀 Star Citizen Wiki API • Ships")
        return embed
    
    async def create_status_embed(self, status_data: Dict) -> discord.Embed:
        """Create embed for status/patch update"""
        version = status_data.get('version', 'Unknown')
        
        embed = discord.Embed(
            title=f"🔄 Star Citizen Update",
            description=f"New version detected: **{version}**",
            color=0x00ff41,
            timestamp=datetime.now(timezone.utc)
        )
        
        embed.set_author(
            name="Star Citizen Status",
            icon_url="https://robertsspaceindustries.com/favicon.ico"
        )
        
        embed.set_footer(text="⚡ StarCitizen API • Status Updates")
        return embed
    
    async def send_to_guilds(self, embed: discord.Embed, update_type: str):
        """Send embed to configured guilds using setupdateschannel"""
        try:
            # Get all guilds with updates_channel_id configured
            conn = psycopg2.connect(os.getenv('DATABASE_URL'))
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            cur.execute("""
                SELECT guild_id, updates_channel_id 
                FROM guild_configs 
                WHERE updates_channel_id IS NOT NULL
            """)
            
            results = cur.fetchall()
            cur.close()
            conn.close()
            
            for row in results:
                try:
                    guild_id = int(row['guild_id'])
                    channel_id = int(row['updates_channel_id'])
                    
                    guild = self.bot.get_guild(guild_id)
                    if not guild:
                        continue
                        
                    channel = guild.get_channel(channel_id)
                    if not channel:
                        continue
                    
                    # Check bot permissions
                    if not channel.permissions_for(guild.me).send_messages:
                        continue
                    
                    # Use enhanced update sender for interactive buttons
                    from utils.enhanced_update_sender import EnhancedUpdateSender
                    enhanced_sender = EnhancedUpdateSender(self.bot)
                    
                    # Send with interactive buttons based on update type
                    if 'ship' in update_type.lower() or 'sale' in embed.title.lower():
                        await enhanced_sender.send_detailed_star_citizen_update(channel_id)
                    else:
                        # Create interactive view for general updates
                        view = discord.ui.View(timeout=None)
                        
                        # RSI Website Button
                        rsi_button = discord.ui.Button(
                            label="Visit RSI Website",
                            style=discord.ButtonStyle.link,
                            url="https://robertsspaceindustries.com",
                            emoji="🚀"
                        )
                        view.add_item(rsi_button)
                        
                        # Patch Notes Button  
                        patch_button = discord.ui.Button(
                            label="Full Patch Notes",
                            style=discord.ButtonStyle.link,
                            url="https://robertsspaceindustries.com/comm-link/patch-notes",
                            emoji="📋"
                        )
                        view.add_item(patch_button)
                        
                        # Server Status Button
                        status_button = discord.ui.Button(
                            label="Server Status",
                            style=discord.ButtonStyle.link,
                            url="https://status.robertsspaceindustries.com",
                            emoji="🟢"
                        )
                        view.add_item(status_button)
                        
                        await channel.send(embed=embed, view=view)
                        
                    logger.info(f"Sent SC update with buttons to {guild.name} #{channel.name}")
                    
                except Exception as e:
                    logger.error(f"Error sending SC update to guild {guild_id}: {e}")
                    
        except Exception as e:
            logger.error(f"Error in send_to_guilds: {e}")
    
    def parse_timestamp(self, timestamp_str: str) -> Optional[datetime]:
        """Parse timestamp string to datetime object"""
        try:
            if timestamp_str:
                return datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
        except:
            pass
        return None
    
    async def set_update_channel(self, guild_id: int, channel_id: int, update_type: str):
        """Set update channel for a guild and update type"""
        if guild_id not in self.guild_configs:
            self.guild_configs[guild_id] = {}
        
        self.guild_configs[guild_id][f'sc_{update_type}_channel_id'] = channel_id
        logger.info(f"Set SC {update_type} channel {channel_id} for guild {guild_id}")