"""
World of Warcraft Updates Integration
Fetches and posts WoW game data updates using Blizzard Battle.net API
"""

import asyncio
import aiohttp
import json
import os
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, List, Any
import discord
from discord.ext import commands

logger = logging.getLogger(__name__)

class WoWUpdatesTracker:
    """Tracks and posts World of Warcraft updates using Blizzard Battle.net API"""
    
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.client_id = os.environ.get('BLIZZARD_CLIENT_ID')
        self.client_secret = os.environ.get('BLIZZARD_CLIENT_SECRET')
        self.access_token = None
        self.token_expires_at = None
        self.base_url = "https://us.api.blizzard.com"
        self.oauth_url = "https://oauth.battle.net/token"
        
        # Default channel ID - can be configured
        self.wow_updates_channel_id = None
        
        # Cache for tracking posted updates
        self.posted_updates = set()
        
        if not self.client_id or not self.client_secret:
            logger.error("❌ BLIZZARD_CLIENT_ID or BLIZZARD_CLIENT_SECRET not found")
            return
            
        logger.info("✅ WoW Updates Tracker initialized")
    
    def set_updates_channel(self, channel_id: int):
        """Set the channel ID where WoW updates should be posted"""
        self.wow_updates_channel_id = channel_id
        logger.info(f"📺 WoW updates channel set to: {channel_id}")
    
    async def get_access_token(self) -> Optional[str]:
        """Get OAuth access token from Blizzard"""
        if self.access_token and self.token_expires_at and datetime.now() < self.token_expires_at:
            return self.access_token
            
        if not self.client_id or not self.client_secret:
            return None
            
        try:
            async with aiohttp.ClientSession() as session:
                auth = aiohttp.BasicAuth(self.client_id, self.client_secret)
                data = {'grant_type': 'client_credentials'}
                
                async with session.post(self.oauth_url, auth=auth, data=data) as response:
                    if response.status == 200:
                        token_data = await response.json()
                        self.access_token = token_data['access_token']
                        expires_in = token_data.get('expires_in', 3600)
                        self.token_expires_at = datetime.now() + timedelta(seconds=expires_in - 60)
                        logger.info("✅ Blizzard OAuth token obtained")
                        return self.access_token
                    else:
                        logger.error(f"❌ Failed to get Blizzard token: {response.status}")
                        return None
        except Exception as e:
            logger.error(f"❌ Error getting Blizzard token: {e}")
            return None
    
    async def make_api_request(self, endpoint: str, params: Dict = None) -> Optional[Dict]:
        """Make authenticated request to Blizzard API"""
        token = await self.get_access_token()
        if not token:
            return None
            
        headers = {
            'Authorization': f'Bearer {token}',
            'Battlenet-Namespace': 'dynamic-us'
        }
        
        if params is None:
            params = {}
        params['locale'] = 'en_US'
        
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}{endpoint}"
                async with session.get(url, headers=headers, params=params) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        logger.error(f"❌ API request failed: {response.status} - {endpoint}")
                        return None
        except Exception as e:
            logger.error(f"❌ Error making API request: {e}")
            return None
    
    async def get_wow_token_info(self) -> Optional[Dict]:
        """Get current WoW Token price and trends"""
        return await self.make_api_request("/data/wow/token/index")
    
    async def get_mythic_plus_season(self) -> Optional[Dict]:
        """Get current Mythic+ season information"""
        return await self.make_api_request("/data/wow/mythic-keystone/season/index")
    
    async def get_pvp_season(self) -> Optional[Dict]:
        """Get current PvP season information"""
        return await self.make_api_request("/data/wow/pvp-season/index")
    
    async def get_connected_realms(self) -> Optional[Dict]:
        """Get connected realms information"""
        return await self.make_api_request("/data/wow/connected-realm/index")
    
    async def get_wow_auctions(self, connected_realm_id: int) -> Optional[Dict]:
        """Get auction house data for a specific connected realm"""
        return await self.make_api_request(f"/data/wow/connected-realm/{connected_realm_id}/auctions")
    
    def format_wow_token_embed(self, token_data: Dict) -> discord.Embed:
        """Format WoW Token information into Discord embed"""
        embed = discord.Embed(
            title="🪙 WoW Token Update",
            color=0xF4C430,  # Gold color
            timestamp=datetime.now(timezone.utc)
        )
        
        price = token_data.get('price', 0)
        formatted_price = f"{price:,}" if price else "Unknown"
        
        last_updated = token_data.get('last_updated_timestamp')
        if last_updated:
            update_time = datetime.fromtimestamp(last_updated / 1000, tz=timezone.utc)
            embed.add_field(
                name="💰 Current Price",
                value=f"**{formatted_price}** gold",
                inline=True
            )
            embed.add_field(
                name="🕐 Last Updated",
                value=f"<t:{int(update_time.timestamp())}:R>",
                inline=True
            )
        else:
            embed.add_field(
                name="💰 Current Price",
                value=f"**{formatted_price}** gold",
                inline=False
            )
        
        embed.add_field(
            name="ℹ️ About WoW Token",
            value="The WoW Token can be purchased for real money and sold for gold, or purchased with gold and redeemed for Battle.net Balance.",
            inline=False
        )
        
        embed.set_footer(text="World of Warcraft • Blizzard Entertainment")
        embed.set_thumbnail(url="https://wow.zamimg.com/images/wow/icons/large/wow_token01.jpg")
        
        return embed
    
    def format_mythic_plus_embed(self, season_data: Dict) -> discord.Embed:
        """Format Mythic+ season information into Discord embed"""
        embed = discord.Embed(
            title="🏆 Mythic+ Season Update",
            color=0x9C27B0,  # Purple color
            timestamp=datetime.now(timezone.utc)
        )
        
        current_season = season_data.get('current_season', {})
        season_id = current_season.get('id', 'Unknown')
        
        embed.add_field(
            name="📅 Current Season",
            value=f"Season {season_id}",
            inline=True
        )
        
        seasons = season_data.get('seasons', [])
        if seasons:
            embed.add_field(
                name="🗂️ Total Seasons",
                value=f"{len(seasons)} seasons",
                inline=True
            )
        
        embed.add_field(
            name="🏃 Mythic+ Info",
            value="Check your weekly chest rewards and keystone progress!",
            inline=False
        )
        
        embed.set_footer(text="World of Warcraft • Mythic Keystone Dungeons")
        embed.set_thumbnail(url="https://wow.zamimg.com/images/wow/icons/large/achievement_bg_wineos_underxminutes.jpg")
        
        return embed
    
    def format_pvp_season_embed(self, pvp_data: Dict) -> discord.Embed:
        """Format PvP season information into Discord embed"""
        embed = discord.Embed(
            title="⚔️ PvP Season Update",
            color=0xF44336,  # Red color
            timestamp=datetime.now(timezone.utc)
        )
        
        current_season = pvp_data.get('current_season', {})
        season_id = current_season.get('id', 'Unknown')
        
        embed.add_field(
            name="🏅 Current Season",
            value=f"Season {season_id}",
            inline=True
        )
        
        seasons = pvp_data.get('seasons', [])
        if seasons:
            embed.add_field(
                name="📊 Total Seasons",
                value=f"{len(seasons)} seasons",
                inline=True
            )
        
        embed.add_field(
            name="⚔️ PvP Info",
            value="Arena and Rated Battleground seasons determine rewards and rankings!",
            inline=False
        )
        
        embed.set_footer(text="World of Warcraft • Player vs Player")
        embed.set_thumbnail(url="https://wow.zamimg.com/images/wow/icons/large/achievement_bg_winwsg.jpg")
        
        return embed
    
    async def post_wow_updates(self):
        """Fetch and post WoW updates to the configured channel"""
        if not self.wow_updates_channel_id:
            logger.warning("⚠️ No WoW updates channel configured")
            return
        
        channel = self.bot.get_channel(self.wow_updates_channel_id)
        if not channel or not hasattr(channel, 'send'):
            logger.error(f"❌ WoW updates channel not found or not a text channel: {self.wow_updates_channel_id}")
            return
        
        try:
            logger.info("🔍 Fetching WoW updates...")
            
            # Get WoW Token information
            token_data = await self.get_wow_token_info()
            if token_data:
                embed = self.format_wow_token_embed(token_data)
                update_id = f"token_{token_data.get('last_updated_timestamp', 0)}"
                
                if update_id not in self.posted_updates:
                    await channel.send(embed=embed)
                    self.posted_updates.add(update_id)
                    logger.info("✅ Posted WoW Token update")
            
            # Get Mythic+ season information
            mythic_data = await self.get_mythic_plus_season()
            if mythic_data:
                embed = self.format_mythic_plus_embed(mythic_data)
                current_season_id = mythic_data.get('current_season', {}).get('id', 0)
                update_id = f"mythic_{current_season_id}"
                
                if update_id not in self.posted_updates:
                    await channel.send(embed=embed)
                    self.posted_updates.add(update_id)
                    logger.info("✅ Posted Mythic+ season update")
            
            # Get PvP season information
            pvp_data = await self.get_pvp_season()
            if pvp_data:
                embed = self.format_pvp_season_embed(pvp_data)
                current_season_id = pvp_data.get('current_season', {}).get('id', 0)
                update_id = f"pvp_{current_season_id}"
                
                if update_id not in self.posted_updates:
                    await channel.send(embed=embed)
                    self.posted_updates.add(update_id)
                    logger.info("✅ Posted PvP season update")
            
            logger.info("✅ WoW updates check completed")
            
        except Exception as e:
            logger.error(f"❌ Error posting WoW updates: {e}")
    
    async def find_scrolls_of_note_channel(self, guild_id: int) -> Optional[int]:
        """Try to find the 'scrolls of note' channel by name"""
        guild = self.bot.get_guild(guild_id)
        if not guild:
            return None
        
        # Search for channels containing "scrolls" and "note"
        for channel in guild.text_channels:
            channel_name = channel.name.lower().replace('-', ' ').replace('_', ' ')
            if 'scrolls' in channel_name and 'note' in channel_name:
                logger.info(f"📜 Found 'scrolls of note' channel: #{channel.name} ({channel.id})")
                return channel.id
        
        # If not found, look for similar patterns
        for channel in guild.text_channels:
            channel_name = channel.name.lower()
            if 'scrolls' in channel_name or 'note' in channel_name or 'wow' in channel_name:
                logger.info(f"📜 Found potential channel: #{channel.name} ({channel.id})")
                return channel.id
        
        return None
    
    async def start_monitoring(self, guild_id: int = 872042429472178208):
        """Start monitoring WoW updates"""
        # Try to find the scrolls of note channel
        channel_id = await self.find_scrolls_of_note_channel(guild_id)
        if channel_id:
            self.set_updates_channel(channel_id)
        else:
            # Default to lifecycle channel if scrolls of note not found
            self.set_updates_channel(1328948377810894858)  # council-decrees channel
            logger.warning("⚠️ Could not find 'scrolls of note' channel, using council-decrees as fallback")
        
        # Post initial updates
        await self.post_wow_updates()
        
        # Set up periodic updates (every 4 hours)
        while True:
            try:
                await asyncio.sleep(4 * 60 * 60)  # 4 hours
                await self.post_wow_updates()
            except Exception as e:
                logger.error(f"❌ Error in WoW monitoring loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute on error