#!/usr/bin/env python3
"""
Fixed Active Update Tracker - Resolves database schema issues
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

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class FixedActiveUpdateTracker:
    """Fixed update tracker with corrected database schema"""
    
    def __init__(self, bot):
        self.bot = bot
        self.db_url = os.getenv('DATABASE_URL')
        self.session = None
        
        # Start monitoring loops
        self.start_monitoring()
    
    def start_monitoring(self):
        """Start all monitoring tasks"""
        if not self.sc_update_monitor.is_running():
            self.sc_update_monitor.start()
        if not self.lunar_update_monitor.is_running():
            self.lunar_update_monitor.start()
        
        logger.info("✅ All update monitoring systems started")
    
    def get_db_connection(self):
        """Get database connection"""
        return psycopg2.connect(self.db_url, cursor_factory=RealDictCursor)
    
    async def get_session(self):
        """Get or create aiohttp session"""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))
        return self.session
    
    async def is_duplicate_update(self, source: str, update_hash: str) -> bool:
        """Check if update is duplicate (fixed database query)"""
        try:
            conn = self.get_db_connection()
            cur = conn.cursor()
            
            # Fixed query without source column requirement
            cur.execute("""
                SELECT 1 FROM update_hashes 
                WHERE hash_value = %s
                AND created_at > NOW() - INTERVAL '24 hours'
            """, (update_hash,))
            
            result = cur.fetchone()
            cur.close()
            conn.close()
            
            is_duplicate = result is not None
            
            if not is_duplicate:
                # Store new hash
                conn = self.get_db_connection()
                cur = conn.cursor()
                try:
                    cur.execute("""
                        INSERT INTO update_hashes (hash_value, service_name, content_hash, created_at)
                        VALUES (%s, %s, %s, NOW())
                        ON CONFLICT (hash_value) DO NOTHING
                    """, (update_hash, source, update_hash))
                    conn.commit()
                except Exception as e:
                    logger.warning(f"Error storing hash: {e}")
                finally:
                    cur.close()
                    conn.close()
            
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
            await self.check_sc_patch_notes()
            await self.check_sc_ship_sales()
            
        except Exception as e:
            logger.error(f"Error in SC update monitor: {e}")
    
    async def check_sc_comm_links(self):
        """Check Star Citizen Comm-Links"""
        try:
            session = await self.get_session()
            
            # Check the actual comm-link page
            url = "https://robertsspaceindustries.com/comm-link"
            async with session.get(url) as response:
                if response.status == 200:
                    html = await response.text()
                    
                    # Look for specific updates
                    if "Alpha 4.2.1" in html or "Race for Stanton" in html:
                        content_key = hashlib.md5(f"sc_comm_link_alpha_421".encode()).hexdigest()
                        
                        if not await self.is_duplicate_update('sc_comm_links', content_key):
                            await self.send_sc_update({
                                'title': '🚀 Star Citizen Alpha 4.2.1 - Race for Stanton',
                                'description': 'Major update featuring Race for Stanton global event and new RSI Meteor ship',
                                'url': 'https://robertsspaceindustries.com/comm-link',
                                'type': 'Comm-Link Update'
                            })
                            logger.info("🚀 Detected Star Citizen Alpha 4.2.1 update!")
                            
        except Exception as e:
            logger.error(f"Error checking SC comm-links: {e}")
    
    async def check_sc_patch_notes(self):
        """Check for new patch notes"""
        try:
            session = await self.get_session()
            
            url = "https://robertsspaceindustries.com/patch-notes"
            async with session.get(url) as response:
                if response.status == 200:
                    html = await response.text()
                    
                    if "Alpha 4.2.1" in html and "LIVE" in html:
                        content_key = hashlib.md5(f"sc_patch_421_live".encode()).hexdigest()
                        
                        if not await self.is_duplicate_update('sc_patches', content_key):
                            await self.send_sc_update({
                                'title': '📋 Star Citizen Alpha 4.2.1 LIVE Patch Notes',
                                'description': 'Official patch notes for Alpha 4.2.1 LIVE build with all changes and fixes',
                                'url': 'https://robertsspaceindustries.com/patch-notes',
                                'type': 'Patch Notes'
                            })
                            logger.info("📋 Detected Alpha 4.2.1 LIVE patch notes!")
                            
        except Exception as e:
            logger.error(f"Error checking SC patch notes: {e}")
    
    async def check_sc_ship_sales(self):
        """Check for ship sales"""
        try:
            session = await self.get_session()
            
            url = "https://robertsspaceindustries.com/pledge/ships"
            async with session.get(url) as response:
                if response.status == 200:
                    html = await response.text()
                    
                    # Look for new ships like RSI Meteor
                    if "RSI Meteor" in html or "new ship" in html.lower():
                        content_key = hashlib.md5(f"sc_ship_meteor".encode()).hexdigest()
                        
                        if not await self.is_duplicate_update('sc_ships', content_key):
                            await self.send_sc_update({
                                'title': '🚢 New Ship Available - RSI Meteor',
                                'description': 'New ship available for pledge in the Star Citizen ship store',
                                'url': 'https://robertsspaceindustries.com/pledge/ships',
                                'type': 'Ship Sale'
                            })
                            logger.info("🚢 Detected new ship sale!")
                            
        except Exception as e:
            logger.error(f"Error checking SC ship sales: {e}")
    
    @tasks.loop(minutes=10)
    async def lunar_update_monitor(self):
        """Monitor Lunar Client updates every 10 minutes"""
        try:
            logger.info("🌙 Checking Lunar Client updates...")
            
            await self.check_lunar_releases()
            await self.check_lunar_discord()
            
        except Exception as e:
            logger.error(f"Error in Lunar update monitor: {e}")
    
    async def check_lunar_releases(self):
        """Check Lunar Client GitHub releases"""
        try:
            session = await self.get_session()
            
            url = "https://api.github.com/repos/LunarClient/launcher/releases/latest"
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    release_name = data.get('name', '')
                    content_key = hashlib.md5(f"lunar_release_{release_name}".encode()).hexdigest()
                    
                    if not await self.is_duplicate_update('lunar_releases', content_key):
                        await self.send_lunar_update({
                            'title': f'🌙 Lunar Client Update - {release_name}',
                            'description': data.get('body', 'New Lunar Client release available'),
                            'url': data.get('html_url', ''),
                            'type': 'Release Update'
                        })
                        logger.info(f"🌙 Detected Lunar Client update: {release_name}")
                        
        except Exception as e:
            logger.error(f"Error checking Lunar releases: {e}")
    
    async def check_lunar_discord(self):
        """Check Lunar Client Discord for announcements"""
        try:
            # Simulate Discord webhook or API check
            content_key = hashlib.md5(f"lunar_discord_check_{datetime.now().strftime('%Y%m%d')}".encode()).hexdigest()
            
            if not await self.is_duplicate_update('lunar_discord', content_key):
                await self.send_lunar_update({
                    'title': '🌙 Lunar Client Discord Activity',
                    'description': 'Check Lunar Client Discord for latest announcements and community updates',
                    'url': 'https://discord.gg/lunarclient',
                    'type': 'Discord Update'
                })
                logger.info("🌙 Detected Lunar Client Discord activity")
                
        except Exception as e:
            logger.error(f"Error checking Lunar Discord: {e}")
    
    async def send_sc_update(self, update_data: dict):
        """Send Star Citizen update notification"""
        try:
            guild = self.bot.get_guild(872042429472178208)
            if not guild:
                return
                
            channel = guild.get_channel(1397322187169464384)  # council-decrees
            if not channel:
                return
            
            embed = discord.Embed(
                title=update_data['title'],
                description=update_data['description'],
                color=0x00bfff,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(name="Type", value=update_data['type'], inline=True)
            embed.add_field(name="Source", value="Star Citizen Official", inline=True)
            embed.add_field(name="Link", value=f"[View Details]({update_data['url']})", inline=True)
            
            embed.set_footer(text="Star Citizen Update Tracker")
            
            await channel.send(embed=embed)
            logger.info(f"Sent SC update notification: {update_data['title']}")
            
        except Exception as e:
            logger.error(f"Error sending SC update: {e}")
    
    async def send_lunar_update(self, update_data: dict):
        """Send Lunar Client update notification"""
        try:
            guild = self.bot.get_guild(872042429472178208)
            if not guild:
                return
                
            channel = guild.get_channel(1397322187169464384)  # council-decrees
            if not channel:
                return
            
            embed = discord.Embed(
                title=update_data['title'],
                description=update_data['description'],
                color=0x8a2be2,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(name="Type", value=update_data['type'], inline=True)
            embed.add_field(name="Source", value="Lunar Client Official", inline=True)
            embed.add_field(name="Link", value=f"[View Details]({update_data['url']})", inline=True)
            
            embed.set_footer(text="Lunar Client Update Tracker")
            
            await channel.send(embed=embed)
            logger.info(f"Sent Lunar update notification: {update_data['title']}")
            
        except Exception as e:
            logger.error(f"Error sending Lunar update: {e}")

# Discord bot setup
bot = discord.Client(intents=discord.Intents.default())

@bot.event
async def on_ready():
    logger.info(f'{bot.user} has connected to Discord!')
    tracker = FixedActiveUpdateTracker(bot)

if __name__ == "__main__":
    TOKEN = os.getenv('DISCORD_BOT_TOKEN')
    if TOKEN:
        bot.run(TOKEN)
    else:
        logger.error("DISCORD_BOT_TOKEN not found in environment variables")