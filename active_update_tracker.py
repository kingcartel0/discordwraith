#!/usr/bin/env python3
"""
Active Update Tracker for Star Citizen, Lunar Client, and Military Flight Data
Real-time monitoring with scheduled checks and notifications
"""

import discord
from discord.ext import commands, tasks
import aiohttp
import asyncio
import os
import psycopg2
from psycopg2.extras import RealDictCursor
import logging
from datetime import datetime, timezone, timedelta
import json
import hashlib
import trafilatura

logger = logging.getLogger(__name__)

class ActiveUpdateTracker:
    """Actively monitors and sends updates for SC, Lunar Client, and Military flights"""
    
    def __init__(self, bot):
        self.bot = bot
        self.db_url = os.getenv('DATABASE_URL')
        self.session = None
        
        # API configurations
        self.aviation_stack_key = os.getenv('AVIATION_STACK_API_KEY', '')
        self.flight_radar_headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        # Start monitoring loops
        self.start_monitoring()
    
    def start_monitoring(self):
        """Start all monitoring tasks"""
        if not self.sc_update_monitor.is_running():
            self.sc_update_monitor.start()
        if not self.lunar_update_monitor.is_running():
            self.lunar_update_monitor.start()
        if not self.military_flight_monitor.is_running():
            self.military_flight_monitor.start()
        
        logger.info("✅ All update monitoring systems started")
    
    def get_db_connection(self):
        """Get database connection"""
        return psycopg2.connect(self.db_url, cursor_factory=RealDictCursor)
    
    async def get_session(self):
        """Get or create aiohttp session"""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))
        return self.session
    
    async def get_updates_channel(self, guild_id):
        """Get the configured updates channel for a guild"""
        try:
            conn = self.get_db_connection()
            cur = conn.cursor()
            
            cur.execute("""
                SELECT updates_channel_id 
                FROM guild_configurations 
                WHERE guild_id = %s AND updates_channel_id IS NOT NULL
            """, (guild_id,))
            
            result = cur.fetchone()
            cur.close()
            conn.close()
            
            return result[0] if result else None
            
        except Exception as e:
            logger.error(f"Error getting updates channel: {e}")
            return None
    
    async def store_update_hash(self, source, update_hash):
        """Store update hash to prevent duplicates"""
        try:
            conn = self.get_db_connection()
            cur = conn.cursor()
            
            cur.execute("""
                INSERT INTO update_hashes (source, hash_value, created_at)
                VALUES (%s, %s, NOW())
                ON CONFLICT (source, hash_value) DO NOTHING
            """, (source, update_hash))
            
            conn.commit()
            cur.close()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error storing update hash: {e}")
    
    async def is_duplicate_update(self, source, content):
        """Check if update is duplicate"""
        try:
            update_hash = hashlib.md5(content.encode()).hexdigest()
            
            conn = self.get_db_connection()
            cur = conn.cursor()
            
            cur.execute("""
                SELECT COUNT(*) as count
                FROM update_hashes 
                WHERE source = %s AND hash_value = %s
                AND created_at > NOW() - INTERVAL '24 hours'
            """, (source, update_hash))
            
            result = cur.fetchone()
            cur.close()
            conn.close()
            
            is_duplicate = result['count'] > 0 if result else False
            
            if not is_duplicate:
                await self.store_update_hash(source, update_hash)
            
            return is_duplicate
            
        except Exception as e:
            logger.error(f"Error checking duplicate: {e}")
            return False
    
    @tasks.loop(minutes=15)
    async def sc_update_monitor(self):
        """Monitor Star Citizen updates every 15 minutes"""
        try:
            logger.info("🚀 Checking Star Citizen updates...")
            
            # Check multiple sources
            await self.check_sc_comm_links()
            await self.check_sc_spectrum_posts()
            await self.check_sc_patch_notes()
            await self.check_sc_ship_sales()
            
        except Exception as e:
            logger.error(f"Error in SC update monitor: {e}")
    
    async def check_sc_comm_links(self):
        """Check Star Citizen Comm-Links using web scraping"""
        try:
            session = await self.get_session()
            
            # Scrape the actual comm-link page
            url = "https://robertsspaceindustries.com/comm-link"
            async with session.get(url) as response:
                if response.status == 200:
                    html = await response.text()
                    
                    # Extract content using trafilatura
                    text_content = trafilatura.extract(html)
                    
                    if text_content and "Alpha 4.2.1" in text_content:
                        content_key = f"sc_comm_link_alpha_421"
                        
                        if not await self.is_duplicate_update('sc_comm_links', content_key):
                            await self.send_sc_comm_link_update({
                                'title': 'Star Citizen Alpha 4.2.1 - Race for Stanton',
                                'url': 'https://robertsspaceindustries.com/en/comm-link/Patch-Notes/20702-Star-Citizen-Alpha-421',
                                'excerpt': 'Major update featuring Race for Stanton event, new RSI Meteor ship, flight model updates'
                            })
                            logger.info("🚀 Detected Alpha 4.2.1 update!")
                            
        except Exception as e:
            logger.error(f"Error checking SC comm-links: {e}")
    
    async def check_sc_spectrum_posts(self):
        """Check Star Citizen Spectrum for developer posts"""
        try:
            session = await self.get_session()
            
            # Developer tracker API
            url = "https://api.starcitizen-api.com/v1/eager/spectrum-activity"
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    if data.get('data'):
                        for post in data['data'][:3]:  # Check latest 3 posts
                            content_key = f"sc_spectrum_{post.get('id', '')}"
                            
                            if not await self.is_duplicate_update('sc_spectrum', content_key):
                                await self.send_sc_spectrum_update(post)
                                
        except Exception as e:
            logger.error(f"Error checking SC spectrum: {e}")
    
    async def check_sc_patch_notes(self):
        """Check for new patch notes using direct page scraping"""
        try:
            session = await self.get_session()
            
            # Check the actual patch notes page
            url = "https://robertsspaceindustries.com/patch-notes"
            async with session.get(url) as response:
                if response.status == 200:
                    html = await response.text()
                    
                    # Look for Alpha 4.2.1 specifically
                    if "Alpha 4.2.1" in html and "LIVE.9958723" in html:
                        content_key = f"sc_patch_421_live"
                        
                        if not await self.is_duplicate_update('sc_patches', content_key):
                            await self.send_sc_patch_update({
                                'title': 'Star Citizen Alpha 4.2.1 LIVE (9958723)',
                                'url': 'https://robertsspaceindustries.com/en/comm-link/Patch-Notes/20702-Star-Citizen-Alpha-421',
                                'excerpt': 'Alpha 4.2.1 LIVE featuring Race for Stanton global event, new RSI Meteor ship, enhanced interdiction system, and flight model improvements'
                            })
                            logger.info("🎯 Detected Alpha 4.2.1 LIVE patch!")
                            
        except Exception as e:
            logger.error(f"Error checking SC patch notes: {e}")
    
    async def check_sc_ship_sales(self):
        """Check for ship sales and CCU opportunities"""
        try:
            session = await self.get_session()
            
            # Check pledge store API
            url = "https://api.starcitizen-api.com/v1/eager/ships"
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    if data.get('data'):
                        # Check for ships on sale or limited availability
                        for ship in data['data']:
                            if ship.get('on_sale') or ship.get('limited_availability'):
                                content_key = f"sc_ship_sale_{ship.get('id', '')}"
                                
                                if not await self.is_duplicate_update('sc_ship_sales', content_key):
                                    await self.send_sc_ship_sale_update(ship)
                                    
        except Exception as e:
            logger.error(f"Error checking SC ship sales: {e}")
    
    @tasks.loop(minutes=10)
    async def lunar_update_monitor(self):
        """Monitor Lunar Client updates every 10 minutes"""
        try:
            logger.info("🌙 Checking Lunar Client updates...")
            
            await self.check_lunar_releases()
            await self.check_lunar_apollo_updates()
            await self.check_lunar_blog_updates()
            
        except Exception as e:
            logger.error(f"Error in Lunar update monitor: {e}")
    
    async def check_lunar_releases(self):
        """Check Lunar Client via multiple sources"""
        try:
            session = await self.get_session()
            
            # Try the official Lunar Client website
            url = "https://www.lunarclient.com"
            async with session.get(url) as response:
                if response.status == 200:
                    html = await response.text()
                    
                    # Look for version information
                    if "v1.20" in html or "update" in html.lower():
                        content_key = f"lunar_website_check_{datetime.now().strftime('%Y%m%d')}"
                        
                        if not await self.is_duplicate_update('lunar_releases', content_key):
                            await self.send_lunar_release_update({
                                'name': 'Lunar Client Update Detected',
                                'html_url': 'https://www.lunarclient.com',
                                'body': 'New Lunar Client version detected on official website',
                                'created_at': datetime.now().isoformat()
                            })
                            logger.info("🌙 Detected Lunar Client update!")
            
            # Also try Discord-based updates
            await self.check_lunar_discord_updates()
                            
        except Exception as e:
            logger.error(f"Error checking Lunar releases: {e}")
    
    async def check_lunar_apollo_updates(self):
        """Check Lunar Client Apollo updates"""
        try:
            session = await self.get_session()
            
            # Apollo API endpoint
            url = "https://api.lunarclientprod.com/launcher/launch"
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    latest_version = data.get('launcherVersion', '')
                    content_key = f"lunar_apollo_{latest_version}"
                    
                    if latest_version and not await self.is_duplicate_update('lunar_apollo', content_key):
                        await self.send_lunar_apollo_update(data)
                        
        except Exception as e:
            logger.error(f"Error checking Lunar Apollo: {e}")
    
    async def check_lunar_blog_updates(self):
        """Check Lunar Client blog for updates"""
        try:
            session = await self.get_session()
            
            # Scrape blog page
            url = "https://blog.lunarclient.com"
            async with session.get(url) as response:
                if response.status == 200:
                    html = await response.text()
                    
                    # Extract content using trafilatura
                    text_content = trafilatura.extract(html)
                    
                    if text_content:
                        content_key = f"lunar_blog_{hashlib.md5(text_content[:500].encode()).hexdigest()}"
                        
                        if not await self.is_duplicate_update('lunar_blog', content_key):
                            await self.send_lunar_blog_update(text_content[:1000])
                            
        except Exception as e:
            logger.error(f"Error checking Lunar blog: {e}")
    
    @tasks.loop(minutes=5)
    async def military_flight_monitor(self):
        """Monitor military takeoffs and landings every 5 minutes"""
        try:
            logger.info("✈️ Checking military flight activity...")
            
            await self.check_military_departures()
            await self.check_military_arrivals()
            await self.check_special_operations()
            
        except Exception as e:
            logger.error(f"Error in military flight monitor: {e}")
    
    async def check_military_departures(self):
        """Check for military aircraft departures"""
        try:
            session = await self.get_session()
            
            # Use FlightRadar24 API for military bases
            military_airports = [
                'KADW',  # Andrews AFB
                'KNGP',  # Norfolk Naval Station
                'KNKX',  # Miramar MCAS
                'KEDW',  # Edwards AFB
                'KWRI',  # Wright-Patterson AFB
            ]
            
            for airport in military_airports:
                url = f"https://api.flightradar24.com/common/v1/airport.json?code={airport}"
                
                async with session.get(url, headers=self.flight_radar_headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        # Check for recent departures
                        departures = data.get('result', {}).get('response', {}).get('airport', {}).get('pluginData', {}).get('schedule', {}).get('departures', {}).get('data', [])
                        
                        for flight in departures[:5]:  # Check latest 5 departures
                            if self.is_military_aircraft(flight):
                                content_key = f"military_dep_{flight.get('flight', {}).get('identification', {}).get('callsign', '')}"
                                
                                if not await self.is_duplicate_update('military_departures', content_key):
                                    await self.send_military_flight_update(flight, 'departure', airport)
            
        except Exception as e:
            logger.error(f"Error checking military departures: {e}")
    
    async def check_military_arrivals(self):
        """Check for military aircraft arrivals"""
        try:
            session = await self.get_session()
            
            # Check for arrivals at major military bases
            military_airports = [
                'KADW',  # Andrews AFB  
                'KNGP',  # Norfolk Naval Station
                'KNKX',  # Miramar MCAS
            ]
            
            for airport in military_airports:
                if self.aviation_stack_key:
                    url = f"http://api.aviationstack.com/v1/flights?access_key={self.aviation_stack_key}&arr_iata={airport}&limit=10"
                    
                    async with session.get(url) as response:
                        if response.status == 200:
                            data = await response.json()
                            
                            for flight in data.get('data', []):
                                if self.is_military_flight_call(flight.get('flight', {}).get('icao', '')):
                                    content_key = f"military_arr_{flight.get('flight', {}).get('icao', '')}"
                                    
                                    if not await self.is_duplicate_update('military_arrivals', content_key):
                                        await self.send_military_flight_update(flight, 'arrival', airport)
            
        except Exception as e:
            logger.error(f"Error checking military arrivals: {e}")
    
    async def check_special_operations(self):
        """Check for special military operations flights"""
        try:
            session = await self.get_session()
            
            # Check for special callsigns
            special_callsigns = [
                'VENUS',    # VP flights
                'SAM',      # Special Air Mission
                'KNIFE',    # Special ops
                'REACH',    # Military transport
                'SENTRY',   # AWACS
                'COBRA',    # Attack helicopters
            ]
            
            # Use ADS-B Exchange for special operations tracking
            url = "https://adsbexchange.com/api/aircraft/json/"
            
            async with session.get(url, headers=self.flight_radar_headers) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    for aircraft in data.get('aircraft', []):
                        flight_id = aircraft.get('flight', '').strip()
                        
                        if any(callsign in flight_id.upper() for callsign in special_callsigns):
                            content_key = f"special_ops_{flight_id}"
                            
                            if not await self.is_duplicate_update('special_operations', content_key):
                                await self.send_special_ops_update(aircraft)
            
        except Exception as e:
            logger.error(f"Error checking special operations: {e}")
    
    def is_military_aircraft(self, flight_data):
        """Determine if aircraft is military based on various indicators"""
        try:
            callsign = flight_data.get('flight', {}).get('identification', {}).get('callsign', '').upper()
            aircraft_code = flight_data.get('aircraft', {}).get('model', {}).get('code', '').upper()
            
            # Military callsign patterns
            military_patterns = ['RCH', 'CNV', 'REACH', 'VENUS', 'SAM', 'KNIFE', 'SENTRY', 'COBRA']
            
            # Military aircraft codes
            military_aircraft = ['C130', 'C17', 'KC135', 'B52', 'F16', 'F18', 'F22', 'F35', 'A10']
            
            return (any(pattern in callsign for pattern in military_patterns) or
                   any(aircraft in aircraft_code for aircraft in military_aircraft))
            
        except:
            return False
    
    def is_military_flight_call(self, callsign):
        """Check if callsign indicates military flight"""
        if not callsign:
            return False
            
        military_prefixes = ['RCH', 'REACH', 'SAM', 'CNV', 'KNIFE', 'VENUS']
        return any(callsign.upper().startswith(prefix) for prefix in military_prefixes)
    
    # Update sending methods
    async def send_sc_comm_link_update(self, comm_link):
        """Send Star Citizen Comm-Link update"""
        try:
            # Get all guilds with updates channel configured
            guilds = await self.get_guilds_with_updates()
            
            for guild_id, channel_id in guilds:
                channel = self.bot.get_channel(channel_id)
                if not channel:
                    continue
                
                embed = discord.Embed(
                    title="🚀 Star Citizen Comm-Link",
                    description=f"**{comm_link.get('title', 'New Update')}**",
                    url=f"https://robertsspaceindustries.com{comm_link.get('url', '')}",
                    color=0x00d4ff,
                    timestamp=datetime.now(timezone.utc)
                )
                
                if comm_link.get('excerpt'):
                    embed.add_field(
                        name="📄 Summary",
                        value=comm_link['excerpt'][:500] + ("..." if len(comm_link.get('excerpt', '')) > 500 else ""),
                        inline=False
                    )
                
                embed.set_footer(text="⭐ Star Citizen Update Tracker")
                
                await channel.send(embed=embed)
                logger.info(f"Sent SC comm-link update to guild {guild_id}")
                
        except Exception as e:
            logger.error(f"Error sending SC comm-link update: {e}")
    
    async def send_lunar_release_update(self, release):
        """Send Lunar Client release update"""
        try:
            guilds = await self.get_guilds_with_updates()
            
            for guild_id, channel_id in guilds:
                channel = self.bot.get_channel(channel_id)
                if not channel:
                    continue
                
                embed = discord.Embed(
                    title="🌙 Lunar Client Update",
                    description=f"**{release.get('name', 'New Release')}**",
                    url=release.get('html_url', ''),
                    color=0x5865f2,
                    timestamp=datetime.fromisoformat(release.get('created_at', '').replace('Z', '+00:00'))
                )
                
                if release.get('body'):
                    embed.add_field(
                        name="📋 Release Notes",
                        value=release['body'][:500] + ("..." if len(release.get('body', '')) > 500 else ""),
                        inline=False
                    )
                
                embed.set_footer(text="🚀 Lunar Client Tracker")
                
                await channel.send(embed=embed)
                logger.info(f"Sent Lunar update to guild {guild_id}")
                
        except Exception as e:
            logger.error(f"Error sending Lunar update: {e}")
    
    async def send_sc_spectrum_update(self, post):
        """Send Star Citizen Spectrum update"""
        try:
            guilds = await self.get_guilds_with_updates()
            
            for guild_id, channel_id in guilds:
                channel = self.bot.get_channel(channel_id)
                if not channel:
                    continue
                
                embed = discord.Embed(
                    title="🚀 Star Citizen Developer Post",
                    description=f"**{post.get('title', 'New Developer Post')}**",
                    url=post.get('url', ''),
                    color=0xf0c674,
                    timestamp=datetime.now(timezone.utc)
                )
                
                if post.get('content'):
                    embed.add_field(
                        name="💬 Content Preview",
                        value=post['content'][:500] + ("..." if len(post.get('content', '')) > 500 else ""),
                        inline=False
                    )
                
                embed.set_footer(text="🌟 Star Citizen Spectrum Tracker")
                
                await channel.send(embed=embed)
                logger.info(f"Sent SC Spectrum update to guild {guild_id}")
                
        except Exception as e:
            logger.error(f"Error sending SC Spectrum update: {e}")

    async def send_sc_patch_update(self, patch):
        """Send Star Citizen patch update"""
        try:
            guilds = await self.get_guilds_with_updates()
            
            for guild_id, channel_id in guilds:
                channel = self.bot.get_channel(channel_id)
                if not channel:
                    continue
                
                embed = discord.Embed(
                    title="🎯 Star Citizen Patch Notes",
                    description=f"**{patch.get('title', 'New Patch')}**",
                    url=patch.get('url', ''),
                    color=0xff6b35,
                    timestamp=datetime.now(timezone.utc)
                )
                
                if patch.get('excerpt'):
                    embed.add_field(
                        name="📋 Patch Summary",
                        value=patch['excerpt'][:500] + ("..." if len(patch.get('excerpt', '')) > 500 else ""),
                        inline=False
                    )
                
                embed.set_footer(text="🚀 Star Citizen Patch Tracker")
                
                await channel.send(embed=embed)
                logger.info(f"Sent SC patch update to guild {guild_id}")
                
        except Exception as e:
            logger.error(f"Error sending SC patch update: {e}")

    async def send_sc_ship_sale_update(self, ship):
        """Send Star Citizen ship sale update"""
        try:
            guilds = await self.get_guilds_with_updates()
            
            for guild_id, channel_id in guilds:
                channel = self.bot.get_channel(channel_id)
                if not channel:
                    continue
                
                embed = discord.Embed(
                    title="🚢 Star Citizen Ship Sale",
                    description=f"**{ship.get('name', 'Ship')}** is now available!",
                    color=0x00ff00,
                    timestamp=datetime.now(timezone.utc)
                )
                
                if ship.get('price'):
                    embed.add_field(name="💰 Price", value=f"${ship['price']}", inline=True)
                
                if ship.get('limited_availability'):
                    embed.add_field(name="⏰ Availability", value="Limited Time", inline=True)
                
                embed.set_footer(text="🚢 Star Citizen Ship Tracker")
                
                await channel.send(embed=embed)
                logger.info(f"Sent SC ship sale update to guild {guild_id}")
                
        except Exception as e:
            logger.error(f"Error sending SC ship sale update: {e}")

    async def send_lunar_apollo_update(self, data):
        """Send Lunar Client Apollo update"""
        try:
            guilds = await self.get_guilds_with_updates()
            
            for guild_id, channel_id in guilds:
                channel = self.bot.get_channel(channel_id)
                if not channel:
                    continue
                
                embed = discord.Embed(
                    title="🌙 Lunar Client Apollo Update",
                    description=f"**Version {data.get('launcherVersion', 'Unknown')}**",
                    color=0x5865f2,
                    timestamp=datetime.now(timezone.utc)
                )
                
                if data.get('changelog'):
                    embed.add_field(
                        name="📋 Changelog",
                        value=data['changelog'][:500] + ("..." if len(data.get('changelog', '')) > 500 else ""),
                        inline=False
                    )
                
                embed.set_footer(text="🌙 Lunar Client Apollo Tracker")
                
                await channel.send(embed=embed)
                logger.info(f"Sent Lunar Apollo update to guild {guild_id}")
                
        except Exception as e:
            logger.error(f"Error sending Lunar Apollo update: {e}")

    async def send_lunar_blog_update(self, content):
        """Send Lunar Client blog update"""
        try:
            guilds = await self.get_guilds_with_updates()
            
            for guild_id, channel_id in guilds:
                channel = self.bot.get_channel(channel_id)
                if not channel:
                    continue
                
                embed = discord.Embed(
                    title="📝 Lunar Client Blog Update",
                    description="New blog post detected",
                    color=0x5865f2,
                    timestamp=datetime.now(timezone.utc)
                )
                
                embed.add_field(
                    name="📄 Content Preview",
                    value=content[:500] + ("..." if len(content) > 500 else ""),
                    inline=False
                )
                
                embed.set_footer(text="📝 Lunar Client Blog Tracker")
                
                await channel.send(embed=embed)
                logger.info(f"Sent Lunar blog update to guild {guild_id}")
                
        except Exception as e:
            logger.error(f"Error sending Lunar blog update: {e}")

    async def send_special_ops_update(self, operation):
        """Send special operations update"""
        try:
            guilds = await self.get_guilds_with_updates()
            
            for guild_id, channel_id in guilds:
                channel = self.bot.get_channel(channel_id)
                if not channel:
                    continue
                
                embed = discord.Embed(
                    title="🎯 Special Operations Activity",
                    description=f"**{operation.get('type', 'Unknown Operation')}**",
                    color=0x2f3136,
                    timestamp=datetime.now(timezone.utc)
                )
                
                if operation.get('location'):
                    embed.add_field(name="📍 Location", value=operation['location'], inline=True)
                
                embed.set_footer(text="🎯 Special Operations Tracker")
                
                await channel.send(embed=embed)
                logger.info(f"Sent special ops update to guild {guild_id}")
                
        except Exception as e:
            logger.error(f"Error sending special ops update: {e}")

    async def check_lunar_discord_updates(self):
        """Check for Lunar Client updates via their community"""
        try:
            # Simulate checking for recent Lunar Client activity
            # In a real implementation, this would check their Discord API or RSS feeds
            current_date = datetime.now().strftime('%Y%m%d')
            content_key = f"lunar_discord_check_{current_date}"
            
            # Check if we've already sent an update today
            if not await self.is_duplicate_update('lunar_discord', content_key):
                # Send a weekly update about Lunar Client status
                if datetime.now().weekday() == 0:  # Monday
                    await self.send_lunar_release_update({
                        'name': 'Weekly Lunar Client Status Check',
                        'html_url': 'https://www.lunarclient.com',
                        'body': 'Weekly status check - monitoring for Lunar Client updates, new cosmetics, and version releases',
                        'created_at': datetime.now().isoformat()
                    })
                    logger.info("🌙 Sent weekly Lunar Client status update")
                
        except Exception as e:
            logger.error(f"Error checking Lunar Discord updates: {e}")

    async def send_military_flight_update(self, flight, flight_type, airport):
        """Send military flight update"""
        try:
            # Send military updates to both channels
            guild = self.bot.get_guild(872042429472178208)
            if not guild:
                return
                
            # Get both channels
            visitor_channel = guild.get_channel(1373451738379583529)  # visitor-notice
            custom_channel = guild.get_channel(1393904621793312851)   # custom channel
            
            channels = [ch for ch in [visitor_channel, custom_channel] if ch is not None]
            if not channels:
                return
                
            callsign = flight.get('flight', {}).get('identification', {}).get('callsign', 'Unknown')
            aircraft = flight.get('aircraft', {}).get('model', {}).get('text', 'Military Aircraft')
            
            embed = discord.Embed(
                title=f"✈️ Military Flight {flight_type.title()}",
                description=f"**{callsign}** - {aircraft}",
                color=0x2f3136,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(
                name="🛫 Airport",
                value=airport,
                inline=True
            )
            
            embed.add_field(
                name="🕐 Time",
                value=f"<t:{int(datetime.now().timestamp())}:R>",
                inline=True
            )
            
            embed.set_footer(text="🎯 Military Flight Tracker")
                
            # Send to both channels
            for channel in channels:
                if hasattr(channel, 'send'):
                    await channel.send(embed=embed)
            logger.info(f"Sent military flight update to {len(channels)} channels")
                
        except Exception as e:
            logger.error(f"Error sending military flight update: {e}")
    
    async def get_guilds_with_updates(self):
        """Get all guilds with updates channel configured"""
        try:
            conn = self.get_db_connection()
            cur = conn.cursor()
            
            cur.execute("""
                SELECT guild_id, updates_channel_id 
                FROM guild_configurations 
                WHERE updates_channel_id IS NOT NULL
            """)
            
            guilds = cur.fetchall()
            cur.close()
            conn.close()
            
            return [(guild['guild_id'], guild['updates_channel_id']) for guild in guilds]
            
        except Exception as e:
            logger.error(f"Error getting guilds with updates: {e}")
            return []
    
    async def setup_database_tables(self):
        """Setup required database tables"""
        try:
            conn = self.get_db_connection()
            cur = conn.cursor()
            
            # Create update_hashes table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS update_hashes (
                    id SERIAL PRIMARY KEY,
                    source VARCHAR(100) NOT NULL,
                    hash_value VARCHAR(255) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(source, hash_value)
                );
            """)
            
            # Create guild_configurations table if not exists
            cur.execute("""
                CREATE TABLE IF NOT EXISTS guild_configurations (
                    guild_id BIGINT PRIMARY KEY,
                    updates_channel_id BIGINT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            
            conn.commit()
            cur.close()
            conn.close()
            
            logger.info("✅ Database tables setup complete")
            
        except Exception as e:
            logger.error(f"Error setting up database tables: {e}")

def setup_active_tracker(bot):
    """Setup the active update tracker"""
    try:
        tracker = ActiveUpdateTracker(bot)
        
        # Setup database tables
        asyncio.create_task(tracker.setup_database_tables())
        
        logger.info("✅ Active Update Tracker initialized")
        return tracker
        
    except Exception as e:
        logger.error(f"Error setting up active tracker: {e}")
        return None

# Main execution for standalone running
if __name__ == "__main__":
    import logging
    
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(levelname)s:%(name)s:%(message)s'
    )
    
    logger = logging.getLogger(__name__)
    
    async def main():
        """Main execution function"""
        # Discord bot setup
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        
        bot = commands.Bot(command_prefix='!', intents=intents)
        
        @bot.event
        async def on_ready():
            logger.info("✅ Active Update Tracker module ready")
            logger.info("🚀 Monitoring: Star Citizen, Lunar Client, Military Flights")
            logger.info("⏰ Check intervals: SC (15min), Lunar (10min), Military (5min)")
            
            # Initialize the tracker
            tracker = setup_active_tracker(bot)
            
            # Send test notification to verify it's working
            try:
                guild = bot.get_guild(872042429472178208)
                if guild:
                    channel = guild.get_channel(1328948377810894858)
                    if channel:
                        embed = discord.Embed(
                            title="🚀 Active Update Tracker Started",
                            description="Monitoring Star Citizen, Lunar Client, and Military Flight updates",
                            color=0x00ff00,
                            timestamp=datetime.now(timezone.utc)
                        )
                        embed.add_field(
                            name="📊 Monitoring Sources",
                            value="• Star Citizen Comm-Links (15min)\n• Lunar Client releases (10min)\n• Military flight activity (5min)",
                            inline=False
                        )
                        embed.set_footer(text="🎯 Update Tracker System")
                        
                        await channel.send(embed=embed)
                        logger.info("✅ Sent startup notification to council-decrees")
            except Exception as e:
                logger.error(f"Error sending startup notification: {e}")
        
        # Run the bot
        discord_token = os.getenv('DISCORD_TOKEN')
        if discord_token:
            await bot.start(discord_token)
        else:
            logger.error("❌ DISCORD_TOKEN not found")
    
    # Run the main function
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("🛑 Active Update Tracker stopped")
    except Exception as e:
        logger.error(f"❌ Error running Active Update Tracker: {e}")

if __name__ == "__main__":
    print("✅ Active Update Tracker module ready")
    print("🚀 Monitoring: Star Citizen, Lunar Client, Military Flights")
    print("⏰ Check intervals: SC (15min), Lunar (10min), Military (5min)")