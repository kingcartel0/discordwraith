import aiohttp
import asyncio
import discord
import json
import logging
from datetime import datetime, timezone
from typing import List, Dict, Optional
import hashlib

logger = logging.getLogger(__name__)

class LunarClientTracker:
    """Lunar Client Update Tracker - Monitors client updates, Apollo API changes, and releases"""
    
    def __init__(self, bot):
        self.bot = bot
        self.session = None
        self.running = False
        self.check_interval = 300  # 5 minutes
        self.guild_configs = {}  # guild_id -> config
        
        # API endpoints
        self.apis = {
            'github_releases': 'https://api.github.com/repos/LunarClient/Apollo/releases',
            'github_commits': 'https://api.github.com/repos/LunarClient/Apollo/commits',
            'maven_metadata': 'https://repo.lunarclient.dev/repository/maven-public/com/lunarclient/apollo/apollo-api/maven-metadata.xml',
            'docs_api': 'https://lunarclient.dev/api/docs',
            'version_api': 'https://api.lunarclient.com/launcher/launch'
        }
        
        # Cache for tracking changes
        self.last_updates = {
            'releases': set(),
            'commits': set(),
            'versions': {},
            'docs': set()
        }
        
    async def initialize(self):
        """Initialize the Lunar Client tracker system"""
        try:
            self.session = aiohttp.ClientSession()
            await self.load_guild_configs()
            logger.info("Lunar Client Update Tracker initialized")
        except Exception as e:
            logger.error(f"Failed to initialize Lunar Client Tracker: {e}")
    
    async def load_guild_configs(self):
        """Load guild configurations for Lunar Client tracking"""
        # This would load from database in a real implementation
        pass
    
    async def start_monitoring(self):
        """Start monitoring for all Lunar Client updates"""
        if self.running:
            return
            
        self.running = True
        logger.info("Starting Lunar Client update monitoring (Releases, Commits, Versions, Docs)")
        
        while self.running:
            try:
                await asyncio.gather(
                    self.check_github_releases(),
                    self.check_github_commits(),
                    self.check_version_updates(),
                    self.check_documentation_updates(),
                    return_exceptions=True
                )
                await asyncio.sleep(self.check_interval)
            except Exception as e:
                logger.error(f"Error in Lunar Client monitoring loop: {e}")
                await asyncio.sleep(60)
    
    async def stop_monitoring(self):
        """Stop monitoring updates"""
        self.running = False
        if self.session and not self.session.closed:
            await self.session.close()
        logger.info("Lunar Client update tracking stopped")
    
    async def check_github_releases(self):
        """Check for new GitHub releases from Apollo repository"""
        try:
            url = self.apis['github_releases']
            
            async with self.session.get(url, timeout=30) as response:
                if response.status == 200:
                    releases = await response.json()
                    
                    new_releases = []
                    for release in releases[:5]:  # Check last 5 releases
                        release_id = str(release.get('id'))
                        if release_id not in self.last_updates['releases']:
                            new_releases.append(release)
                            self.last_updates['releases'].add(release_id)
                    
                    if new_releases:
                        await self.notify_releases(new_releases)
                        logger.info(f"Found {len(new_releases)} new Lunar Client releases")
                        
        except Exception as e:
            logger.error(f"Error checking GitHub releases: {e}")
    
    async def check_github_commits(self):
        """Check for new commits to Apollo repository"""
        try:
            url = self.apis['github_commits']
            
            async with self.session.get(url, timeout=30) as response:
                if response.status == 200:
                    commits = await response.json()
                    
                    new_commits = []
                    for commit in commits[:10]:  # Check last 10 commits
                        commit_sha = commit.get('sha', '')[:8]  # Short SHA
                        if commit_sha not in self.last_updates['commits']:
                            new_commits.append(commit)
                            self.last_updates['commits'].add(commit_sha)
                    
                    if new_commits:
                        await self.notify_commits(new_commits)
                        logger.info(f"Found {len(new_commits)} new Apollo commits")
                        
        except Exception as e:
            logger.error(f"Error checking GitHub commits: {e}")
    
    async def check_version_updates(self):
        """Check for Lunar Client version updates"""
        try:
            # This would check Lunar Client's version API
            # For now, we'll check the launcher API for version info
            url = self.apis['version_api']
            
            async with self.session.get(url, timeout=30) as response:
                if response.status == 200:
                    data = await response.json()
                    current_version = data.get('version', '')
                    
                    if self.last_updates['versions'].get('client') and self.last_updates['versions']['client'] != current_version:
                        await self.notify_version_update(current_version)
                        logger.info(f"Lunar Client version updated to: {current_version}")
                    
                    self.last_updates['versions']['client'] = current_version
                        
        except Exception as e:
            logger.error(f"Error checking version updates: {e}")
    
    async def check_documentation_updates(self):
        """Check for documentation updates"""
        try:
            # Check for changes in the documentation structure
            url = 'https://lunarclient.dev/apollo/introduction'
            
            async with self.session.get(url, timeout=30) as response:
                if response.status == 200:
                    content = await response.text()
                    content_hash = hashlib.md5(content.encode()).hexdigest()
                    
                    if self.last_updates['docs'] and content_hash not in self.last_updates['docs']:
                        await self.notify_docs_update()
                        logger.info("Lunar Client documentation updated")
                    
                    self.last_updates['docs'].add(content_hash)
                        
        except Exception as e:
            logger.error(f"Error checking documentation updates: {e}")
    
    async def notify_releases(self, releases: List[Dict]):
        """Send notifications for new releases"""
        for release in releases:
            embed = await self.create_release_embed(release)
            await self.send_to_guilds(embed, 'releases')
    
    async def notify_commits(self, commits: List[Dict]):
        """Send notifications for new commits"""
        for commit in commits:
            embed = await self.create_commit_embed(commit)
            await self.send_to_guilds(embed, 'commits')
    
    async def notify_version_update(self, version: str):
        """Send notifications for version updates"""
        embed = await self.create_version_embed(version)
        await self.send_to_guilds(embed, 'versions')
    
    async def notify_docs_update(self):
        """Send notifications for documentation updates"""
        embed = await self.create_docs_embed()
        await self.send_to_guilds(embed, 'docs')
    
    async def create_release_embed(self, release: Dict) -> discord.Embed:
        """Create embed for GitHub release"""
        name = release.get('name', 'Lunar Client Release')
        tag = release.get('tag_name', '')
        body = release.get('body', '')[:1024]
        url = release.get('html_url', '')
        published_at = release.get('published_at', '')
        
        embed = discord.Embed(
            title=f"🚀 {name}",
            description=f"**Tag:** `{tag}`\n\n{body}",
            url=url,
            color=0x6366f1,  # Lunar Client purple
            timestamp=self.parse_timestamp(published_at)
        )
        
        embed.set_author(
            name="Lunar Client Release",
            icon_url="https://www.lunarclient.com/favicon.ico"
        )
        
        # Add download info if available
        assets = release.get('assets', [])
        if assets:
            download_count = sum(asset.get('download_count', 0) for asset in assets)
            embed.add_field(
                name="Downloads",
                value=f"{download_count:,}",
                inline=True
            )
        
        embed.set_footer(text="🌙 Lunar Client • GitHub Releases")
        return embed
    
    async def create_commit_embed(self, commit: Dict) -> discord.Embed:
        """Create embed for GitHub commit"""
        message = commit.get('commit', {}).get('message', 'No message')
        sha = commit.get('sha', '')[:8]
        url = commit.get('html_url', '')
        author = commit.get('commit', {}).get('author', {})
        author_name = author.get('name', 'Unknown')
        commit_date = commit.get('commit', {}).get('author', {}).get('date', '')
        
        embed = discord.Embed(
            title=f"💻 Apollo Commit `{sha}`",
            description=message[:1024],
            url=url,
            color=0x4f46e5,
            timestamp=self.parse_timestamp(commit_date)
        )
        
        embed.set_author(
            name=f"Commit by {author_name}",
            icon_url="https://github.com/favicon.ico"
        )
        
        embed.set_footer(text="⚡ Lunar Client Apollo • GitHub Commits")
        return embed
    
    async def create_version_embed(self, version: str) -> discord.Embed:
        """Create embed for version update"""
        embed = discord.Embed(
            title=f"🔄 Lunar Client Update",
            description=f"New version detected: **{version}**",
            color=0x10b981,
            timestamp=datetime.now(timezone.utc)
        )
        
        embed.set_author(
            name="Lunar Client Version",
            icon_url="https://www.lunarclient.com/favicon.ico"
        )
        
        embed.set_footer(text="🌙 Lunar Client • Version Updates")
        return embed
    
    async def create_docs_embed(self) -> discord.Embed:
        """Create embed for documentation update"""
        embed = discord.Embed(
            title=f"📚 Documentation Updated",
            description="Lunar Client developer documentation has been updated with new content.",
            url="https://lunarclient.dev/",
            color=0x8b5cf6,
            timestamp=datetime.now(timezone.utc)
        )
        
        embed.set_author(
            name="Lunar Client Docs",
            icon_url="https://www.lunarclient.com/favicon.ico"
        )
        
        embed.set_footer(text="📖 Lunar Client • Documentation")
        return embed
    
    async def send_to_guilds(self, embed: discord.Embed, update_type: str):
        """Send embed to configured guilds"""
        for guild_id, config in self.guild_configs.items():
            channel_id = config.get(f'lunar_{update_type}_channel_id')
            if channel_id:
                channel = self.bot.get_channel(channel_id)
                if channel:
                    try:
                        await channel.send(embed=embed)
                    except Exception as e:
                        logger.error(f"Failed to send Lunar Client update to {guild_id}: {e}")
    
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
        
        self.guild_configs[guild_id][f'lunar_{update_type}_channel_id'] = channel_id
        logger.info(f"Set Lunar Client {update_type} channel {channel_id} for guild {guild_id}")