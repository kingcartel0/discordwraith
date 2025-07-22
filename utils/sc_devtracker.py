import aiohttp
import asyncio
import discord
import json
import logging
from datetime import datetime, timezone
from typing import List, Dict, Optional
import hashlib

logger = logging.getLogger(__name__)

class SCDevTracker:
    """Star Citizen Developer Tracker - Monitors developer posts from RSI Spectrum, Reddit, and Twitter"""
    
    def __init__(self, bot):
        self.bot = bot
        self.session = None
        self.api_base = "https://api.developertracker.com"
        self.running = False
        self.check_interval = 300  # 5 minutes
        self.last_post_ids = set()
        self.guild_configs = {}  # guild_id -> config
        
    async def initialize(self):
        """Initialize the dev tracker system"""
        try:
            self.session = aiohttp.ClientSession()
            await self.load_guild_configs()
            logger.info("Star Citizen Developer Tracker initialized")
        except Exception as e:
            logger.error(f"Failed to initialize SC DevTracker: {e}")
    
    async def load_guild_configs(self):
        """Load guild configurations for dev tracking"""
        # This would load from database in a real implementation
        # For now, we'll use a simple in-memory config
        pass
    
    async def start_monitoring(self):
        """Start monitoring for new developer posts"""
        if self.running:
            return
            
        self.running = True
        logger.info("Starting Star Citizen developer post monitoring")
        
        while self.running:
            try:
                await self.check_for_new_posts()
                await asyncio.sleep(self.check_interval)
            except Exception as e:
                logger.error(f"Error in dev tracker monitoring loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute before retrying
    
    async def stop_monitoring(self):
        """Stop monitoring developer posts"""
        self.running = False
        if self.session and not self.session.closed:
            await self.session.close()
        logger.info("Star Citizen developer tracking stopped")
    
    async def check_for_new_posts(self):
        """Check for new developer posts"""
        try:
            # Fetch latest posts from developertracker.com API
            posts = await self.fetch_latest_posts()
            
            if not posts:
                return
            
            # Process new posts
            new_posts = []
            for post in posts:
                post_id = post.get('id')
                if post_id and post_id not in self.last_post_ids:
                    new_posts.append(post)
                    self.last_post_ids.add(post_id)
            
            # Send notifications for new posts
            if new_posts:
                await self.notify_guilds(new_posts)
                logger.info(f"Processed {len(new_posts)} new developer posts")
                
        except Exception as e:
            logger.error(f"Error checking for new posts: {e}")
    
    async def fetch_latest_posts(self) -> List[Dict]:
        """Fetch latest Star Citizen developer posts"""
        try:
            # Using a public RSS feed or API endpoint for Star Citizen posts
            url = f"{self.api_base}/star-citizen"
            
            if not self.session:
                self.session = aiohttp.ClientSession()
            
            async with self.session.get(url, timeout=30) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get('posts', [])
                else:
                    logger.warning(f"DevTracker API returned status {response.status}")
                    return []
                    
        except Exception as e:
            logger.error(f"Error fetching dev posts: {e}")
            return []
    
    async def notify_guilds(self, posts: List[Dict]):
        """Send notifications to configured guilds"""
        for post in posts:
            embed = await self.create_post_embed(post)
            
            # Send to all configured guilds
            for guild_id, config in self.guild_configs.items():
                channel_id = config.get('devtracker_channel_id')
                if channel_id:
                    channel = self.bot.get_channel(channel_id)
                    if channel:
                        try:
                            await channel.send(embed=embed)
                        except Exception as e:
                            logger.error(f"Failed to send devtracker post to {guild_id}: {e}")
    
    async def create_post_embed(self, post: Dict) -> discord.Embed:
        """Create Discord embed for a developer post"""
        try:
            title = post.get('title', 'Developer Post')[:256]  # Discord limit
            content = post.get('content', '')[:2048]  # Discord limit
            url = post.get('url', '')
            author = post.get('author', {})
            author_name = author.get('name', 'Developer')
            timestamp_str = post.get('created_at', '')
            service = post.get('service', 'Unknown')
            
            # Create embed
            embed = discord.Embed(
                title=title,
                description=content,
                url=url,
                color=0x00b4d8,  # Star Citizen blue
                timestamp=self.parse_timestamp(timestamp_str)
            )
            
            # Set author
            embed.set_author(
                name=f"{author_name} ({service})",
                icon_url=author.get('avatar_url', '')
            )
            
            # Add service footer
            service_icons = {
                'rsi': '🌐',
                'reddit': '🔴',
                'twitter': '🐦',
                'spectrum': '📡'
            }
            
            service_icon = service_icons.get(service.lower(), '📝')
            embed.set_footer(
                text=f"{service_icon} {service.upper()} • Star Citizen DevTracker",
                icon_url="https://robertsspaceindustries.com/favicon.ico"
            )
            
            return embed
            
        except Exception as e:
            logger.error(f"Error creating post embed: {e}")
            # Return a basic embed if there's an error
            return discord.Embed(
                title="Developer Post",
                description="Error formatting post content",
                color=0xff0000
            )
    
    def parse_timestamp(self, timestamp_str: str) -> Optional[datetime]:
        """Parse timestamp string to datetime object"""
        try:
            if timestamp_str:
                return datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
        except:
            pass
        return None
    
    async def set_devtracker_channel(self, guild_id: int, channel_id: int):
        """Set the devtracker channel for a guild"""
        if guild_id not in self.guild_configs:
            self.guild_configs[guild_id] = {}
        
        self.guild_configs[guild_id]['devtracker_channel_id'] = channel_id
        logger.info(f"Set devtracker channel {channel_id} for guild {guild_id}")
    
    async def remove_devtracker_channel(self, guild_id: int):
        """Remove devtracker configuration for a guild"""
        if guild_id in self.guild_configs:
            self.guild_configs[guild_id].pop('devtracker_channel_id', None)
            logger.info(f"Removed devtracker channel for guild {guild_id}")
    
    async def get_recent_posts(self, limit: int = 5) -> List[Dict]:
        """Get recent developer posts for manual commands"""
        try:
            posts = await self.fetch_latest_posts()
            return posts[:limit] if posts else []
        except Exception as e:
            logger.error(f"Error getting recent posts: {e}")
            return []