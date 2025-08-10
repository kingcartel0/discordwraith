
#!/usr/bin/env python3
"""
Comprehensive Star Citizen Monitor
- Integrates ALL Star Citizen APIs and GitHub repositories
- Monitors ShinyHobo, Post-Tracker, StarCitizenTools, VerseTime
- Tracks all updates, commits, releases, and changes
- Posts detailed embeds with images, icons, timestamps, and buttons
"""

import discord
from discord.ext import commands, tasks
import aiohttp
import asyncio
import json
import logging
import os
import re
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any, Set
import hashlib
from dataclasses import dataclass, asdict
import base64
from urllib.parse import urlparse, quote
import psycopg2
from psycopg2.extras import RealDictCursor
import time

logger = logging.getLogger(__name__)

@dataclass
class SCUpdate:
    """Universal Star Citizen update data structure"""
    title: str
    description: str
    source: str
    url: str
    timestamp: datetime
    update_type: str
    author: str = "Unknown"
    image_url: str = None
    icon_url: str = None
    color: int = 0x0099ff
    priority: int = 1  # 1-5, higher is more important

class ComprehensiveSCMonitor:
    """Comprehensive Star Citizen monitoring system"""

    def __init__(self, bot):
        self.bot = bot
        self.session = None
        self.db_conn = None
        
        # Channel configuration
        self.updates_channel_id = 1359716142188335104
        self.log_channel_id = 1372689943775936714
        
        # Monitoring interval (5 minutes)
        self.monitor_interval = 5 * 60
        
        # Track processed updates to avoid duplicates
        self.processed_updates: Set[str] = set()
        
        # GitHub repositories to monitor
        self.github_repos = {
            'shinyhobo_site': {
                'repo': 'ShinyHobo/shinyhobo.github.io',
                'name': 'ShinyHobo Star Citizen Tools',
                'icon': 'https://github.com/ShinyHobo.png',
                'priority': 4
            },
            'post_tracker': {
                'repo': 'post-tracker/site',
                'name': 'Star Citizen Post Tracker',
                'icon': 'https://github.com/post-tracker.png',
                'priority': 5
            },
            'starcitizen_tools': {
                'repo': 'StarCitizenTools/mediawiki',
                'name': 'Star Citizen Tools MediaWiki',
                'icon': 'https://github.com/StarCitizenTools.png',
                'priority': 3
            },
            'verse_time': {
                'repo': 'dydrmr/VerseTime',
                'name': 'VerseTime Star Citizen',
                'icon': 'https://github.com/dydrmr.png',
                'priority': 3
            }
        }
        
        # API endpoints with comprehensive coverage
        self.api_endpoints = {
            # GitHub APIs for repository monitoring
            'github_shinyhobo_commits': 'https://api.github.com/repos/ShinyHobo/shinyhobo.github.io/commits',
            'github_shinyhobo_releases': 'https://api.github.com/repos/ShinyHobo/shinyhobo.github.io/releases',
            'github_posttracker_commits': 'https://api.github.com/repos/post-tracker/site/commits',
            'github_posttracker_releases': 'https://api.github.com/repos/post-tracker/site/releases',
            'github_sctools_commits': 'https://api.github.com/repos/StarCitizenTools/mediawiki/commits',
            'github_sctools_releases': 'https://api.github.com/repos/StarCitizenTools/mediawiki/releases',
            'github_versetime_commits': 'https://api.github.com/repos/dydrmr/VerseTime/commits',
            'github_versetime_releases': 'https://api.github.com/repos/dydrmr/VerseTime/releases',
            
            # Star Citizen official APIs
            'rsi_status': 'https://status.robertsspaceindustries.com/api/v2/status.json',
            'rsi_components': 'https://status.robertsspaceindustries.com/api/v2/components.json',
            'rsi_launcher': 'https://robertsspaceindustries.com/api/launcher/v3/games/SC/channels',
            
            # Community APIs
            'sc_api_versions': 'https://api.starcitizen-api.com/v1/version/live',
            'sc_api_ships': 'https://api.starcitizen-api.com/v1/ships',
            'fleetyards_ships': 'https://api.fleetyards.net/v1/models',
            'fleetyards_manufacturers': 'https://api.fleetyards.net/v1/manufacturers',
            'uexcorp_commodities': 'https://uexcorp.space/api/2.0/commodities',
            'uexcorp_news': 'https://uexcorp.space/api/2.0/news',
            
            # Additional monitoring endpoints
            'spectrum_api': 'https://robertsspaceindustries.com/api/spectrum/community/SC/search',
            'erkul_api': 'https://www.erkul.games/api/ships',
        }
        
        # Monitoring task
        self.monitoring_task = None
        
    def get_db_connection(self):
        """Get PostgreSQL database connection"""
        if not self.db_conn or self.db_conn.closed:
            try:
                self.db_conn = psycopg2.connect(
                    os.getenv('DATABASE_URL'),
                    cursor_factory=RealDictCursor
                )
                self.init_monitoring_database()
                logger.info("✅ SC Monitor database connected")
            except Exception as e:
                logger.error(f"❌ Database connection failed: {e}")
                return None
        return self.db_conn

    def init_monitoring_database(self):
        """Initialize monitoring database tables"""
        if not self.db_conn:
            return

        cursor = self.db_conn.cursor()

        # Create comprehensive monitoring table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sc_comprehensive_updates (
                id SERIAL PRIMARY KEY,
                source VARCHAR(100) NOT NULL,
                update_type VARCHAR(50) NOT NULL,
                title VARCHAR(500) NOT NULL,
                description TEXT,
                url TEXT,
                author VARCHAR(200),
                content_hash VARCHAR(64) UNIQUE,
                priority INTEGER DEFAULT 1,
                timestamp TIMESTAMP NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        self.db_conn.commit()
        cursor.close()
        logger.info("✅ SC Monitor database tables initialized")

    async def create_session(self):
        """Create HTTP session with proper headers"""
        if not self.session:
            headers = {
                'User-Agent': 'SC-Monitor-Bot/1.0 (Discord Bot)',
                'Accept': 'application/json, application/vnd.github.v3+json',
                'Accept-Language': 'en-US,en;q=0.9',
            }
            
            # Add GitHub token if available
            github_token = os.getenv('GITHUB_TOKEN')
            if github_token:
                headers['Authorization'] = f'token {github_token}'
            
            connector = aiohttp.TCPConnector(limit=50, limit_per_host=10)
            self.session = aiohttp.ClientSession(
                headers=headers,
                connector=connector,
                timeout=aiohttp.ClientTimeout(total=30)
            )

    async def close_session(self):
        """Close HTTP session"""
        if self.session and not self.session.closed:
            await self.session.close()
            self.session = None

    async def fetch_data(self, url: str, headers: dict = None) -> Optional[dict]:
        """Fetch data from API with comprehensive error handling"""
        if not self.session:
            await self.create_session()

        try:
            async with self.session.get(url, headers=headers) as response:
                if response.status == 200:
                    return await response.json()
                elif response.status == 403:
                    logger.warning(f"Rate limited or forbidden: {url}")
                elif response.status == 404:
                    logger.warning(f"Not found: {url}")
                else:
                    logger.warning(f"API request failed: {response.status} for {url}")
        except Exception as e:
            logger.error(f"Error fetching {url}: {e}")
        return None

    async def monitor_github_repository(self, repo_key: str, repo_info: dict) -> List[SCUpdate]:
        """Monitor a specific GitHub repository for updates"""
        updates = []
        repo_name = repo_info['repo']
        
        try:
            # Check for new commits
            commits_url = f"https://api.github.com/repos/{repo_name}/commits"
            commits_data = await self.fetch_data(commits_url)
            
            if commits_data and isinstance(commits_data, list):
                # Check latest 5 commits
                for commit in commits_data[:5]:
                    commit_hash = commit['sha'][:8]
                    content_hash = hashlib.md5(f"{repo_name}_commit_{commit['sha']}".encode()).hexdigest()
                    
                    if content_hash not in self.processed_updates:
                        commit_date = datetime.fromisoformat(commit['commit']['committer']['date'].replace('Z', '+00:00'))
                        
                        # Only process commits from last 24 hours
                        if (datetime.now(timezone.utc) - commit_date).days < 1:
                            update = SCUpdate(
                                title=f"🔄 New Commit - {repo_info['name']}",
                                description=f"**Commit:** `{commit_hash}`\n**Message:** {commit['commit']['message'][:200]}\n**Author:** {commit['commit']['author']['name']}",
                                source=repo_info['name'],
                                url=commit['html_url'],
                                timestamp=commit_date,
                                update_type='commit',
                                author=commit['commit']['author']['name'],
                                icon_url=repo_info['icon'],
                                color=0x24292e,
                                priority=repo_info['priority']
                            )
                            updates.append(update)
                            self.processed_updates.add(content_hash)

            # Check for new releases
            releases_url = f"https://api.github.com/repos/{repo_name}/releases"
            releases_data = await self.fetch_data(releases_url)
            
            if releases_data and isinstance(releases_data, list):
                for release in releases_data[:3]:
                    content_hash = hashlib.md5(f"{repo_name}_release_{release['id']}".encode()).hexdigest()
                    
                    if content_hash not in self.processed_updates:
                        release_date = datetime.fromisoformat(release['published_at'].replace('Z', '+00:00'))
                        
                        # Only process releases from last 7 days
                        if (datetime.now(timezone.utc) - release_date).days < 7:
                            update = SCUpdate(
                                title=f"🚀 New Release - {repo_info['name']}",
                                description=f"**Version:** {release['tag_name']}\n**Release:** {release['name']}\n\n{release['body'][:300]}",
                                source=repo_info['name'],
                                url=release['html_url'],
                                timestamp=release_date,
                                update_type='release',
                                author=release['author']['login'],
                                icon_url=repo_info['icon'],
                                color=0x28a745,
                                priority=repo_info['priority'] + 1
                            )
                            updates.append(update)
                            self.processed_updates.add(content_hash)

        except Exception as e:
            logger.error(f"Error monitoring GitHub repo {repo_name}: {e}")

        return updates

    async def monitor_api_endpoints(self) -> List[SCUpdate]:
        """Monitor all API endpoints for updates"""
        updates = []
        
        # Monitor RSI Status
        try:
            status_data = await self.fetch_data(self.api_endpoints['rsi_status'])
            if status_data:
                status = status_data.get('status', {}).get('indicator', 'unknown')
                if status != 'none':  # There's an incident
                    content_hash = hashlib.md5(f"rsi_status_{status}_{int(time.time() // 3600)}".encode()).hexdigest()
                    
                    if content_hash not in self.processed_updates:
                        update = SCUpdate(
                            title="🚨 RSI Service Status Alert",
                            description=f"**Status:** {status.upper()}\n**Description:** {status_data.get('status', {}).get('description', 'Service status change detected')}",
                            source="RSI Status",
                            url="https://status.robertsspaceindustries.com",
                            timestamp=datetime.now(timezone.utc),
                            update_type='status',
                            icon_url="https://robertsspaceindustries.com/favicon.ico",
                            color=0xff4444,
                            priority=5
                        )
                        updates.append(update)
                        self.processed_updates.add(content_hash)
        except Exception as e:
            logger.error(f"Error monitoring RSI status: {e}")

        # Monitor UEXCorp News
        try:
            uexcorp_api_key = os.getenv("UEXCORP_API_KEY")
            if uexcorp_api_key:
                headers = {'Authorization': f'Bearer {uexcorp_api_key}'}
                news_data = await self.fetch_data(self.api_endpoints['uexcorp_news'], headers)
                
                if news_data and 'data' in news_data:
                    for news_item in news_data['data'][:3]:
                        content_hash = hashlib.md5(f"uexcorp_news_{news_item.get('id', 'unknown')}".encode()).hexdigest()
                        
                        if content_hash not in self.processed_updates:
                            update = SCUpdate(
                                title=f"📰 UEXCorp News - {news_item.get('title', 'Update')}",
                                description=news_item.get('content', 'New update from UEXCorp')[:300],
                                source="UEXCorp",
                                url=news_item.get('url', 'https://uexcorp.space'),
                                timestamp=datetime.now(timezone.utc),
                                update_type='news',
                                icon_url="https://uexcorp.space/favicon.ico",
                                color=0x00ff88,
                                priority=3
                            )
                            updates.append(update)
                            self.processed_updates.add(content_hash)
        except Exception as e:
            logger.error(f"Error monitoring UEXCorp news: {e}")

        return updates

    def create_comprehensive_embed(self, update: SCUpdate) -> discord.Embed:
        """Create detailed embed with all requested features"""
        embed = discord.Embed(
            title=update.title,
            description=update.description,
            url=update.url,
            color=update.color,
            timestamp=update.timestamp
        )

        # Set author with icon
        embed.set_author(
            name=update.source,
            icon_url=update.icon_url or "https://robertsspaceindustries.com/favicon.ico"
        )

        # Add fields based on update type
        if update.update_type == 'commit':
            embed.add_field(
                name="📊 Type",
                value="Code Commit",
                inline=True
            )
        elif update.update_type == 'release':
            embed.add_field(
                name="🚀 Type",
                value="New Release",
                inline=True
            )
        elif update.update_type == 'news':
            embed.add_field(
                name="📰 Type",
                value="News Update",
                inline=True
            )

        embed.add_field(
            name="👤 Author",
            value=update.author,
            inline=True
        )

        embed.add_field(
            name="⏰ Updated",
            value=f"<t:{int(update.timestamp.timestamp())}:R>",
            inline=True
        )

        # Priority indicator
        priority_emojis = {1: "🔵", 2: "🟢", 3: "🟡", 4: "🟠", 5: "🔴"}
        embed.add_field(
            name="🎯 Priority",
            value=f"{priority_emojis.get(update.priority, '🔵')} {update.priority}/5",
            inline=True
        )

        # Set thumbnail for different sources
        if "github" in update.source.lower():
            embed.set_thumbnail(url="https://github.githubassets.com/images/modules/logos_page/GitHub-Mark.png")
        elif "rsi" in update.source.lower():
            embed.set_thumbnail(url="https://robertsspaceindustries.com/favicon.ico")
        elif "uexcorp" in update.source.lower():
            embed.set_thumbnail(url="https://uexcorp.space/favicon.ico")

        embed.set_footer(
            text="Comprehensive SC Monitor • Every 5 Minutes",
            icon_url="https://media.robertsspaceindustries.com/assets/star_citizen_logo.png"
        )

        return embed

    def create_update_view(self, update: SCUpdate) -> discord.ui.View:
        """Create interactive view with buttons"""
        view = discord.ui.View(timeout=None)

        # View Source button
        view.add_item(discord.ui.Button(
            label="View Source",
            url=update.url,
            emoji="🔗",
            style=discord.ButtonStyle.link
        ))

        # Additional buttons based on update type
        if update.update_type == 'commit' and 'github.com' in update.url:
            # Add diff view button
            diff_url = update.url.replace('/commit/', '/commit/') + '.diff'
            view.add_item(discord.ui.Button(
                label="View Diff",
                url=diff_url,
                emoji="📝",
                style=discord.ButtonStyle.link
            ))

        return view

    async def send_update_notification(self, update: SCUpdate):
        """Send update notification to the updates channel"""
        channel = self.bot.get_channel(self.updates_channel_id)
        if not channel:
            logger.error(f"Updates channel {self.updates_channel_id} not found")
            return

        try:
            embed = self.create_comprehensive_embed(update)
            view = self.create_update_view(update)
            
            await channel.send(embed=embed, view=view)
            logger.info(f"✅ Sent update: {update.title}")

            # Store in database
            if self.get_db_connection():
                cursor = self.db_conn.cursor()
                content_hash = hashlib.md5(f"{update.source}_{update.title}_{update.timestamp}".encode()).hexdigest()
                
                cursor.execute("""
                    INSERT INTO sc_comprehensive_updates 
                    (source, update_type, title, description, url, author, content_hash, priority, timestamp)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (content_hash) DO NOTHING
                """, (
                    update.source, update.update_type, update.title, 
                    update.description, update.url, update.author, 
                    content_hash, update.priority, update.timestamp
                ))
                
                self.db_conn.commit()
                cursor.close()

        except Exception as e:
            logger.error(f"Error sending update notification: {e}")

    async def comprehensive_monitoring_cycle(self):
        """Run comprehensive monitoring cycle"""
        logger.info("🔄 Starting comprehensive Star Citizen monitoring cycle...")
        
        try:
            await self.create_session()
            all_updates = []

            # Monitor all GitHub repositories
            for repo_key, repo_info in self.github_repos.items():
                logger.info(f"🔍 Monitoring {repo_info['name']}...")
                repo_updates = await self.monitor_github_repository(repo_key, repo_info)
                all_updates.extend(repo_updates)

            # Monitor API endpoints
            logger.info("🔍 Monitoring API endpoints...")
            api_updates = await self.monitor_api_endpoints()
            all_updates.extend(api_updates)

            # Sort updates by priority and timestamp
            all_updates.sort(key=lambda x: (x.priority, x.timestamp), reverse=True)

            # Send notifications for new updates
            for update in all_updates[:10]:  # Limit to top 10 updates per cycle
                await self.send_update_notification(update)
                await asyncio.sleep(0.5)  # Rate limiting

            logger.info(f"✅ Monitoring cycle completed - {len(all_updates)} updates processed")

        except Exception as e:
            logger.error(f"❌ Error in monitoring cycle: {e}")
        finally:
            await self.close_session()

    def start_monitoring(self):
        """Start the comprehensive monitoring system"""
        if not self.monitoring_task or self.monitoring_task.done():
            self.monitoring_task = asyncio.create_task(self._monitoring_loop())
            # Send immediate test update
            asyncio.create_task(self._send_startup_notification())
            logger.info("🚀 Started comprehensive SC monitoring (5-minute intervals)")

    async def _send_startup_notification(self):
        """Send startup notification"""
        try:
            await asyncio.sleep(3)  # Wait for bot to be ready
            
            startup_update = SCUpdate(
                title="🚀 Comprehensive Star Citizen Monitor Started",
                description=f"**Monitoring Sources:**\n• ShinyHobo Tools\n• Post Tracker\n• StarCitizen Tools\n• VerseTime\n• RSI APIs\n• UEXCorp\n• Community APIs\n\n**Update Frequency:** Every 5 minutes\n**Channel:** <#{self.updates_channel_id}>",
                source="System",
                url="https://github.com/ShinyHobo/shinyhobo.github.io",
                timestamp=datetime.now(timezone.utc),
                update_type="system",
                author="Comprehensive Monitor",
                icon_url="https://media.robertsspaceindustries.com/assets/star_citizen_logo.png",
                color=0x00ff00,
                priority=5
            )
            
            await self.send_update_notification(startup_update)
            logger.info("✅ Sent startup notification")
            
        except Exception as e:
            logger.error(f"❌ Error sending startup notification: {e}")

    async def _monitoring_loop(self):
        """Continuous monitoring loop"""
        while True:
            try:
                await self.comprehensive_monitoring_cycle()
                await asyncio.sleep(self.monitor_interval)  # 5 minutes
            except Exception as e:
                logger.error(f"❌ Error in monitoring loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute before retrying

    def stop_monitoring(self):
        """Stop the monitoring system"""
        if self.monitoring_task and not self.monitoring_task.done():
            self.monitoring_task.cancel()
            logger.info("🛑 Stopped comprehensive SC monitoring")
